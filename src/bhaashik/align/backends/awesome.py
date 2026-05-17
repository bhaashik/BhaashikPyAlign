"""
AwesomeAlign Wrapper for BhaashikPyAlign

This module provides integration with awesome-align for automatic word alignment
using neural models based on multilingual BERT.

Usage:
    aligner = AwesomeAlignWrapper()
    aligned_pair = aligner.align_sentences("the cat sat", "le chat assis")
"""

import torch
import itertools
from typing import List, Tuple, Optional, Dict
from pathlib import Path

from awesome_align.modeling import BertForMaskedLM
from awesome_align.configuration_bert import BertConfig
from awesome_align.tokenization_bert import BertTokenizer
from awesome_align import modeling

from ..core.align_pair import WordAlignedSentenceStringPair
from ..utils.scorer import AlignmentScorer
from .device import assert_torch_device_usable


class AwesomeAlignWrapper:
    """
    Wrapper for awesome-align neural word aligner.

    This class provides a simple interface to awesome-align for generating
    word alignments between parallel sentences. It uses a pre-trained
    multilingual BERT model to compute attention-based alignments.

    Attributes:
        model: The loaded BERT model for alignment
        tokenizer: BERT tokenizer for subword tokenization
        device: torch device (cuda or cpu)
        align_layer: Which transformer layer to use for alignment (default: 8)
        extraction: Extraction method ('softmax' or 'entmax15')
        threshold: Softmax threshold for alignment confidence (default: 0.001)
    """

    def __init__(
        self,
        model_name_or_path: str = "bert-base-multilingual-cased",
        cache_dir: Optional[str] = None,
        align_layer: int = 8,
        extraction: str = 'softmax',
        softmax_threshold: float = 0.001,
        device: Optional[str] = None,
        compute_scores: bool = True,
        scoring_method: str = 'normalized_product'
    ):
        """
        Initialize the AwesomeAlign wrapper.

        Args:
            model_name_or_path: HuggingFace model name or path to local model
                              (default: "bert-base-multilingual-cased")
            cache_dir: Optional directory to cache downloaded models
            align_layer: Which transformer layer to use for alignment (default: 8)
            extraction: Extraction method - 'softmax' or 'entmax15' (default: 'softmax')
            softmax_threshold: Threshold for alignment confidence (default: 0.001)
            device: Device to use ('cuda' or 'cpu'). If None, auto-detect
            compute_scores: Whether to compute sentence-level alignment scores (default: True)
            scoring_method: Method for computing alignment scores (default: 'normalized_product')
        """
        # Set device
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)
        assert_torch_device_usable(torch, self.device)

        # Alignment parameters
        self.align_layer = align_layer
        self.extraction = extraction
        self.softmax_threshold = softmax_threshold
        self.compute_scores = compute_scores

        # Initialize alignment scorer
        self.scorer = AlignmentScorer(method=scoring_method) if compute_scores else None

        # Load tokenizer
        self.tokenizer = BertTokenizer.from_pretrained(
            model_name_or_path,
            cache_dir=cache_dir
        )

        # Ensure model_max_length is set (awesome-align tokenizer may not have it)
        if not hasattr(self.tokenizer, 'model_max_length') or self.tokenizer.model_max_length is None:
            self.tokenizer.model_max_length = 512  # Standard BERT max length

        # Set global token IDs for awesome-align modeling module
        modeling.PAD_ID = self.tokenizer.pad_token_id
        modeling.CLS_ID = self.tokenizer.cls_token_id
        modeling.SEP_ID = self.tokenizer.sep_token_id

        # Load config
        config = BertConfig.from_pretrained(
            model_name_or_path,
            cache_dir=cache_dir
        )

        # Load model
        self.model = BertForMaskedLM.from_pretrained(
            model_name_or_path,
            config=config,
            cache_dir=cache_dir
        )

        self.model.to(self.device)
        self.model.eval()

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
        ids_src = self.tokenizer.prepare_for_model(
            list(itertools.chain(*wid_src)),
            return_tensors='pt',
            max_length=self.tokenizer.model_max_length
        )['input_ids']

        ids_tgt = self.tokenizer.prepare_for_model(
            list(itertools.chain(*wid_tgt)),
            return_tensors='pt',
            max_length=self.tokenizer.model_max_length
        )['input_ids']

        # Create BPE-to-word mappings
        bpe2word_map_src = []
        for i, word_list in enumerate(token_src):
            bpe2word_map_src += [i for _ in word_list]

        bpe2word_map_tgt = []
        for i, word_list in enumerate(token_tgt):
            bpe2word_map_tgt += [i for _ in word_list]

        return ids_src[0], ids_tgt[0], bpe2word_map_src, bpe2word_map_tgt, sent_src, sent_tgt

    def get_alignment_probabilities(
        self,
        src_sentence: str,
        tgt_sentence: str
    ) -> Tuple[List[Tuple[int, int, float]], int, int]:
        """
        Get word alignments with probabilities.

        Args:
            src_sentence: Source sentence (space-separated words)
            tgt_sentence: Target sentence (space-separated words)

        Returns:
            Tuple of:
                - List of (src_idx, tgt_idx, probability) tuples
                - Source sentence length
                - Target sentence length

        Example:
            >>> aligner = AwesomeAlignWrapper()
            >>> alignments, src_len, tgt_len = aligner.get_alignment_probabilities(
            ...     "the cat", "le chat"
            ... )
            >>> for src_idx, tgt_idx, prob in alignments:
            ...     print(f"{src_idx} -> {tgt_idx}: {prob:.4f}")
        """
        # Prepare inputs
        ids_src, ids_tgt, bpe2word_map_src, bpe2word_map_tgt, sent_src, sent_tgt = \
            self._prepare_sentence_pair(src_sentence, tgt_sentence)

        # Move to device
        ids_src = ids_src.unsqueeze(0).to(self.device)
        ids_tgt = ids_tgt.unsqueeze(0).to(self.device)

        # Get alignments WITH probabilities
        with torch.no_grad():
            word_aligns_list = self.model.get_aligned_word(
                ids_src,
                ids_tgt,
                [bpe2word_map_src],
                [bpe2word_map_tgt],
                self.device,
                0,  # threshold for intersection
                0,  # threshold for union
                align_layer=self.align_layer,
                extraction=self.extraction,
                softmax_threshold=self.softmax_threshold,
                test=True,
                output_prob=True  # Enable probability output
            )

        # Extract alignments with probabilities
        word_aligns = word_aligns_list[0]

        # Convert to list of (src_idx, tgt_idx, probability) tuples
        alignments_with_probs = []
        for alignment_key, prob in word_aligns.items():
            if isinstance(alignment_key, tuple) and alignment_key[0] != -1:
                src_idx, tgt_idx = alignment_key
                if tgt_idx < len(sent_tgt):  # Sanity check
                    alignments_with_probs.append((src_idx, tgt_idx, float(prob)))

        return alignments_with_probs, len(sent_src), len(sent_tgt)

    def align_sentences(
        self,
        src_sentence: str,
        tgt_sentence: str,
        sentence_pair_position: int = 1
    ) -> WordAlignedSentenceStringPair:
        """
        Align a source and target sentence using awesome-align.

        Args:
            src_sentence: Source sentence (space-separated words)
            tgt_sentence: Target sentence (space-separated words)
            sentence_pair_position: Position/ID for the sentence pair (default: 1)

        Returns:
            WordAlignedSentenceStringPair with alignment information

        Example:
            >>> aligner = AwesomeAlignWrapper()
            >>> pair = aligner.align_sentences("the cat sat", "le chat assis")
            >>> print(pair.get_aligned_targets(0))  # Targets aligned to "the"
        """
        # Prepare inputs
        ids_src, ids_tgt, bpe2word_map_src, bpe2word_map_tgt, sent_src, sent_tgt = \
            self._prepare_sentence_pair(src_sentence, tgt_sentence)

        # Move to device
        ids_src = ids_src.unsqueeze(0).to(self.device)
        ids_tgt = ids_tgt.unsqueeze(0).to(self.device)

        # Get alignments
        with torch.no_grad():
            word_aligns_list = self.model.get_aligned_word(
                ids_src,
                ids_tgt,
                [bpe2word_map_src],
                [bpe2word_map_tgt],
                self.device,
                0,  # threshold for intersection
                0,  # threshold for union
                align_layer=self.align_layer,
                extraction=self.extraction,
                softmax_threshold=self.softmax_threshold,
                test=True,
                output_prob=False
            )

        # Extract alignments (awesome-align returns list of batches)
        word_aligns = word_aligns_list[0]

        # Convert to GIZA++ A3.final format
        # awesome-align format: {(src_idx, tgt_idx): prob, ...}
        # GIZA++ format: target words with alignment indices

        # Create metadata line
        src_len = len(sent_src)
        tgt_len = len(sent_tgt)

        # Compute sentence-level alignment score if enabled
        if self.compute_scores and self.scorer is not None:
            # Get alignments with probabilities
            alignments_with_probs, _, _ = self.get_alignment_probabilities(src_sentence, tgt_sentence)
            alignment_score = self.scorer.score_alignments(alignments_with_probs, src_len, tgt_len)
        else:
            alignment_score = 1.0  # Default score if scoring disabled

        metadata = f"# Sentence pair ({sentence_pair_position}) source length {src_len} target length {tgt_len} alignment score : {alignment_score}"

        # Source sentence
        src_line = " ".join(sent_src)

        # Build target sentence with alignments in GIZA++ format
        # Initialize with empty alignments
        tgt_alignments: Dict[int, List[int]] = {i: [] for i in range(tgt_len)}

        # Fill in alignments from awesome-align output
        for alignment_key in word_aligns:
            if isinstance(alignment_key, tuple) and alignment_key[0] != -1:
                src_idx, tgt_idx = alignment_key
                if tgt_idx < tgt_len:  # Sanity check
                    tgt_alignments[tgt_idx].append(src_idx)

        # Format as GIZA++ target line with alignment indices
        # Format: word ({ idx1 idx2 }) word2 ({ idx3 })
        tgt_words_with_alignments = []
        for tgt_idx in range(tgt_len):
            tgt_word = sent_tgt[tgt_idx]
            aligned_src_indices = sorted(tgt_alignments[tgt_idx])
            if aligned_src_indices:
                indices_str = " ".join(str(idx) for idx in aligned_src_indices)
                tgt_words_with_alignments.append(f"{tgt_word} ({{ {indices_str} }})")
            else:
                # No alignment (NULL alignment)
                tgt_words_with_alignments.append(f"{tgt_word} ({{ }})")

        tgt_line = " ".join(tgt_words_with_alignments)

        # Create and return WordAlignedSentenceStringPair
        return WordAlignedSentenceStringPair(metadata, src_line, tgt_line)

    def align_sentences_raw(
        self,
        src_sentence: str,
        tgt_sentence: str
    ) -> List[Tuple[int, int]]:
        """
        Get raw alignment indices without creating a WordAlignedSentenceStringPair.

        Args:
            src_sentence: Source sentence (space-separated words)
            tgt_sentence: Target sentence (space-separated words)

        Returns:
            List of (src_idx, tgt_idx) tuples representing word alignments

        Example:
            >>> aligner = AwesomeAlignWrapper()
            >>> alignments = aligner.align_sentences_raw("the cat", "le chat")
            >>> print(alignments)  # [(0, 0), (1, 1)]
        """
        # Prepare inputs
        ids_src, ids_tgt, bpe2word_map_src, bpe2word_map_tgt, sent_src, sent_tgt = \
            self._prepare_sentence_pair(src_sentence, tgt_sentence)

        # Move to device
        ids_src = ids_src.unsqueeze(0).to(self.device)
        ids_tgt = ids_tgt.unsqueeze(0).to(self.device)

        # Get alignments
        with torch.no_grad():
            word_aligns_list = self.model.get_aligned_word(
                ids_src,
                ids_tgt,
                [bpe2word_map_src],
                [bpe2word_map_tgt],
                self.device,
                0,
                0,
                align_layer=self.align_layer,
                extraction=self.extraction,
                softmax_threshold=self.softmax_threshold,
                test=True,
                output_prob=False
            )

        # Extract and return alignments
        word_aligns = word_aligns_list[0]
        alignments = []
        for alignment_key in word_aligns:
            if isinstance(alignment_key, tuple) and alignment_key[0] != -1:
                alignments.append(alignment_key)

        return sorted(alignments)
