"""
Transformers-based Alignment Wrapper for BhaashikPyAlign

This module provides alignment using standard HuggingFace Transformers,
allowing ANY BERT-based model to be used (not limited to awesome-align's hardcoded list).

This wrapper works with:
- Any BERT model (bert-base-*, bert-large-*, etc.)
- XLM-RoBERTa models (xlm-roberta-base, xlm-roberta-large)
- Language-specific BERT models (camembert-base, indic-bert, etc.)
- Domain-specific BERT models (scibert, biobert, etc.)
- Custom fine-tuned BERT models

Usage:
    aligner = TransformersAlignWrapper(model_name="ai4bharat/indic-bert")
    aligned_pair = aligner.align_sentences("the cat sat", "बिल्ली बैठी")
"""

import torch
import itertools
from typing import List, Tuple, Optional, Dict
from transformers import AutoTokenizer, AutoModel
import torch.nn.functional as F

from ..core.align_pair import WordAlignedSentenceStringPair
from ..utils.scorer import AlignmentScorer
from .device import assert_torch_device_usable


class TransformersAlignWrapper:
    """
    Word alignment wrapper using standard HuggingFace Transformers.

    This wrapper can use ANY BERT-based model from HuggingFace Hub, unlike
    awesome-align which has a hardcoded list of supported models.

    The alignment algorithm:
    1. Tokenizes source and target sentences into subwords
    2. Feeds them through BERT to get contextual embeddings
    3. Computes attention-based alignments from the specified layer
    4. Maps subword alignments back to word-level alignments
    5. Applies threshold to filter low-confidence alignments

    Attributes:
        model: The loaded BERT model
        tokenizer: BERT tokenizer for subword tokenization
        device: torch device (cuda or cpu)
        align_layer: Which transformer layer to use for alignment
        threshold: Confidence threshold for alignment
    """

    def __init__(
        self,
        model_name: str = "bert-base-multilingual-cased",
        cache_dir: Optional[str] = None,
        align_layer: int = 8,
        threshold: float = 0.001,
        device: Optional[str] = None,
        compute_scores: bool = True,
        scoring_method: str = 'normalized_product'
    ):
        """
        Initialize the Transformers alignment wrapper.

        Args:
            model_name: HuggingFace model name (supports ANY BERT-based model)
            cache_dir: Optional directory to cache downloaded models
            align_layer: Which transformer layer to use for alignment (default: 8)
            threshold: Threshold for alignment confidence (default: 0.001)
            device: Device to use ('cuda' or 'cpu'). If None, auto-detect
            compute_scores: Whether to compute sentence-level alignment scores (default: True)
            scoring_method: Method for computing alignment scores (default: 'normalized_product')

        Examples:
            # Default multilingual BERT
            aligner = TransformersAlignWrapper()

            # Indic BERT
            aligner = TransformersAlignWrapper("ai4bharat/indic-bert")

            # XLM-RoBERTa
            aligner = TransformersAlignWrapper("xlm-roberta-base")

            # Scientific BERT
            aligner = TransformersAlignWrapper("allenai/scibert_scivocab_uncased")
        """
        # Set device
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)
        assert_torch_device_usable(torch, self.device)

        # Alignment parameters
        self.align_layer = align_layer
        self.threshold = threshold
        self.model_name = model_name
        self.compute_scores = compute_scores

        # Initialize alignment scorer
        self.scorer = AlignmentScorer(method=scoring_method) if compute_scores else None

        # Load tokenizer (works with ANY model)
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            cache_dir=cache_dir
        )

        # Load model (works with ANY model)
        self.model = AutoModel.from_pretrained(
            model_name,
            cache_dir=cache_dir,
            output_hidden_states=True,
            output_attentions=True
        )

        self.model.to(self.device)
        self.model.eval()

        # Adjust align_layer if it exceeds the model's number of layers
        num_layers = self.model.config.num_hidden_layers
        if self.align_layer >= num_layers:
            # Use the middle layer for models with fewer layers
            self.align_layer = num_layers // 2
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Model has {num_layers} layers. Using layer {self.align_layer} for alignment.")

    def _prepare_sentence_pair(
        self,
        src_sentence: str,
        tgt_sentence: str
    ) -> Tuple[torch.Tensor, torch.Tensor, List[int], List[int], List[str], List[str]]:
        """
        Prepare a sentence pair for alignment.

        Args:
            src_sentence: Source sentence (space-separated words)
            tgt_sentence: Target sentence (space-separated words)

        Returns:
            Tuple of (ids_src, ids_tgt, bpe2word_map_src, bpe2word_map_tgt, sent_src, sent_tgt)
        """
        # Split into words
        sent_src = src_sentence.strip().split()
        sent_tgt = tgt_sentence.strip().split()

        # Tokenize each word into subwords
        token_src = [self.tokenizer.tokenize(word) for word in sent_src]
        token_tgt = [self.tokenizer.tokenize(word) for word in sent_tgt]

        # Convert tokens to IDs
        wid_src = [self.tokenizer.convert_tokens_to_ids(x) for x in token_src]
        wid_tgt = [self.tokenizer.convert_tokens_to_ids(x) for x in token_tgt]

        # Prepare input IDs with special tokens
        inputs_src = self.tokenizer.prepare_for_model(
            list(itertools.chain(*wid_src)),
            return_tensors='pt',
            max_length=self.tokenizer.model_max_length,
            truncation=True
        )
        inputs_tgt = self.tokenizer.prepare_for_model(
            list(itertools.chain(*wid_tgt)),
            return_tensors='pt',
            max_length=self.tokenizer.model_max_length,
            truncation=True
        )

        # Extract 1D tensors (prepare_for_model returns 1D with return_tensors='pt')
        ids_src = inputs_src['input_ids']
        ids_tgt = inputs_tgt['input_ids']

        # Create BPE-to-word mappings
        bpe2word_map_src = []
        for i, word_list in enumerate(token_src):
            bpe2word_map_src += [i for _ in word_list]

        bpe2word_map_tgt = []
        for i, word_list in enumerate(token_tgt):
            bpe2word_map_tgt += [i for _ in word_list]

        return ids_src, ids_tgt, bpe2word_map_src, bpe2word_map_tgt, sent_src, sent_tgt

    def _get_attention_alignments(
        self,
        ids_src: torch.Tensor,
        ids_tgt: torch.Tensor,
        bpe2word_map_src: List[int],
        bpe2word_map_tgt: List[int]
    ) -> List[Tuple[int, int, float]]:
        """
        Extract word alignments from BERT attention.

        Args:
            ids_src: Source token IDs (1D tensor)
            ids_tgt: Target token IDs (1D tensor)
            bpe2word_map_src: Mapping from BPE tokens to source words
            bpe2word_map_tgt: Mapping from BPE tokens to target words

        Returns:
            List of (src_idx, tgt_idx, probability) word alignment tuples
        """
        # Prepare inputs - add batch dimension and create attention masks
        ids_src_batch = ids_src.unsqueeze(0).to(self.device)  # [1, seq_len]
        ids_tgt_batch = ids_tgt.unsqueeze(0).to(self.device)  # [1, seq_len]

        # Create attention masks (all 1s since we have no padding)
        attn_mask_src = torch.ones_like(ids_src_batch)
        attn_mask_tgt = torch.ones_like(ids_tgt_batch)

        # Get model outputs
        with torch.no_grad():
            # Source forward pass
            outputs_src = self.model(
                input_ids=ids_src_batch,
                attention_mask=attn_mask_src
            )
            hidden_states_src = outputs_src.hidden_states[self.align_layer]  # Use specified layer

            # Target forward pass
            outputs_tgt = self.model(
                input_ids=ids_tgt_batch,
                attention_mask=attn_mask_tgt
            )
            hidden_states_tgt = outputs_tgt.hidden_states[self.align_layer]

        # Remove batch dimension and special tokens
        # Assuming first and last tokens are [CLS] and [SEP]
        src_hidden = hidden_states_src[0, 1:len(bpe2word_map_src)+1, :]  # Remove [CLS] and [SEP]
        tgt_hidden = hidden_states_tgt[0, 1:len(bpe2word_map_tgt)+1, :]

        # Compute similarity matrix (cosine similarity)
        src_norm = F.normalize(src_hidden, p=2, dim=1)
        tgt_norm = F.normalize(tgt_hidden, p=2, dim=1)
        similarity = torch.matmul(src_norm, tgt_norm.t())  # [src_len, tgt_len]

        # Apply softmax to get alignment probabilities
        alignment_probs = F.softmax(similarity, dim=1)  # Normalize over target

        # Extract alignments above threshold
        alignments = []

        # Aggregate BPE-level alignments to word-level
        src_len = max(bpe2word_map_src) + 1
        tgt_len = max(bpe2word_map_tgt) + 1

        # Create word-level alignment matrix
        word_align_matrix = torch.zeros(src_len, tgt_len)

        for src_bpe_idx, src_word_idx in enumerate(bpe2word_map_src):
            for tgt_bpe_idx, tgt_word_idx in enumerate(bpe2word_map_tgt):
                prob = alignment_probs[src_bpe_idx, tgt_bpe_idx].item()
                word_align_matrix[src_word_idx, tgt_word_idx] += prob

        # Normalize by number of BPE tokens per word
        src_word_counts = torch.bincount(torch.tensor(bpe2word_map_src), minlength=src_len)
        tgt_word_counts = torch.bincount(torch.tensor(bpe2word_map_tgt), minlength=tgt_len)

        for src_idx in range(src_len):
            for tgt_idx in range(tgt_len):
                if src_word_counts[src_idx] > 0 and tgt_word_counts[tgt_idx] > 0:
                    word_align_matrix[src_idx, tgt_idx] /= (src_word_counts[src_idx] * tgt_word_counts[tgt_idx])

        # Extract alignments above threshold (with probabilities)
        alignments_with_probs = []
        for src_idx in range(src_len):
            for tgt_idx in range(tgt_len):
                prob = word_align_matrix[src_idx, tgt_idx]
                if prob > self.threshold:
                    alignments_with_probs.append((src_idx, tgt_idx, float(prob)))

        return sorted(alignments_with_probs, key=lambda x: (x[0], x[1]))

    def align_sentences_raw(
        self,
        src_sentence: str,
        tgt_sentence: str
    ) -> List[Tuple[int, int, float]]:
        """
        Get raw alignment indices with probabilities.

        Args:
            src_sentence: Source sentence (space-separated words)
            tgt_sentence: Target sentence (space-separated words)

        Returns:
            List of (src_idx, tgt_idx, probability) tuples representing word alignments

        Example:
            >>> aligner = TransformersAlignWrapper("ai4bharat/indic-bert")
            >>> alignments = aligner.align_sentences_raw("the cat", "बिल्ली")
            >>> print(alignments)  # [(1, 0, 0.95)]
        """
        # Prepare inputs
        ids_src, ids_tgt, bpe2word_map_src, bpe2word_map_tgt, sent_src, sent_tgt = \
            self._prepare_sentence_pair(src_sentence, tgt_sentence)

        # Get alignments with probabilities
        alignments = self._get_attention_alignments(
            ids_src, ids_tgt, bpe2word_map_src, bpe2word_map_tgt
        )

        return alignments

    def align_sentences(
        self,
        src_sentence: str,
        tgt_sentence: str,
        sentence_pair_position: int = 1
    ) -> WordAlignedSentenceStringPair:
        """
        Align a source and target sentence.

        Args:
            src_sentence: Source sentence (space-separated words)
            tgt_sentence: Target sentence (space-separated words)
            sentence_pair_position: Position/ID for the sentence pair (default: 1)

        Returns:
            WordAlignedSentenceStringPair with alignment information

        Example:
            >>> aligner = TransformersAlignWrapper("xlm-roberta-base")
            >>> pair = aligner.align_sentences("the cat", "le chat")
            >>> print(pair.get_aligned_targets(0))  # Targets aligned to "the"
        """
        # Split into words
        sent_src = src_sentence.strip().split()
        sent_tgt = tgt_sentence.strip().split()

        # Get alignments with probabilities
        alignments = self.align_sentences_raw(src_sentence, tgt_sentence)

        # Convert to GIZA++ A3.final format
        src_len = len(sent_src)
        tgt_len = len(sent_tgt)

        # Compute sentence-level alignment score if enabled
        if self.compute_scores and self.scorer is not None:
            alignment_score = self.scorer.score_alignments(alignments, src_len, tgt_len)
        else:
            alignment_score = 1.0  # Default score if scoring disabled

        metadata = f"# Sentence pair ({sentence_pair_position}) source length {src_len} target length {tgt_len} alignment score : {alignment_score}"

        # Source sentence
        src_line = " ".join(sent_src)

        # Build target sentence with alignments in GIZA++ format
        tgt_alignments: Dict[int, List[int]] = {i: [] for i in range(tgt_len)}

        # Fill in alignments (extract just indices, ignore probabilities)
        for src_idx, tgt_idx, prob in alignments:
            if tgt_idx < tgt_len:  # Sanity check
                tgt_alignments[tgt_idx].append(src_idx)

        # Format as GIZA++ target line
        tgt_words_with_alignments = []
        for tgt_idx in range(tgt_len):
            tgt_word = sent_tgt[tgt_idx]
            aligned_src_indices = sorted(tgt_alignments[tgt_idx])
            if aligned_src_indices:
                indices_str = " ".join(str(idx) for idx in aligned_src_indices)
                tgt_words_with_alignments.append(f"{tgt_word} ({{ {indices_str} }})")
            else:
                tgt_words_with_alignments.append(f"{tgt_word} ({{ }})")

        tgt_line = " ".join(tgt_words_with_alignments)

        # Create and return WordAlignedSentenceStringPair
        return WordAlignedSentenceStringPair(metadata, src_line, tgt_line)
