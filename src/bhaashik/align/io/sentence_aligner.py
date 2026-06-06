"""Sentence alignment system for CPG-SSF and UD-CoNLL-U treebanks.

Aligns sentences based on triplet: (Hindi text, IAST transliteration, sentence ID)
"""

from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass
from pathlib import Path
import re
from difflib import SequenceMatcher


@dataclass
class SentenceMetadata:
    """Metadata for sentence alignment."""
    sent_id: str
    text: str  # Hindi Devanagari
    translit: str  # IAST transliteration
    source: str  # File path
    line_number: int = 0

    def similarity_score(self, other: "SentenceMetadata") -> float:
        """Calculate similarity score with another sentence (0.0 to 1.0)."""
        scores = []

        # Compare text (Devanagari)
        if self.text and other.text:
            text_sim = SequenceMatcher(None, self.text, other.text).ratio()
            scores.append(text_sim * 0.5)  # 50% weight

        # Compare transliteration
        if self.translit and other.translit:
            translit_sim = SequenceMatcher(None, self.translit, other.translit).ratio()
            scores.append(translit_sim * 0.4)  # 40% weight

        # Compare sentence ID
        if self.sent_id and other.sent_id:
            id_sim = 1.0 if self.sent_id == other.sent_id else 0.0
            scores.append(id_sim * 0.1)  # 10% weight

        return sum(scores) if scores else 0.0

    def __hash__(self):
        """Make hashable for set operations."""
        return hash((self.sent_id, self.text, self.translit))


@dataclass
class AlignedSentencePair:
    """A pair of aligned sentences from CPG-SSF and UD."""
    cpg_metadata: SentenceMetadata
    ud_metadata: SentenceMetadata
    cpg_content: str  # Full SSF sentence content
    ud_content: str  # Full CoNLL-U sentence content
    similarity: float
    aligned_by: str  # "exact_match", "fuzzy_match", "position"


class SentenceAligner:
    """Aligns sentences between CPG-SSF and UD-CoNLL-U treebanks."""

    def __init__(self):
        """Initialize aligner."""
        self.cpg_sentences: Dict[str, Tuple[SentenceMetadata, str]] = {}
        self.ud_sentences: Dict[str, Tuple[SentenceMetadata, str]] = {}

    def extract_ssf_metadata(self, ssf_content: str, source_file: str) -> List[Tuple[SentenceMetadata, str]]:
        """Extract metadata and content from SSF file.

        Returns list of (metadata, sentence_content) tuples.
        """
        sentences = []

        # Split by <Sentence> tags
        sentence_pattern = r'<Sentence\s+id=["\']([^"\']+)["\']>(.*?)</Sentence>'
        matches = re.finditer(sentence_pattern, ssf_content, re.DOTALL)

        for match in matches:
            sent_id = match.group(1)
            sent_content = match.group(2).strip()

            # Extract plain text (Hindi Devanagari) from SSF
            text = self._extract_text_from_ssf(sent_content)

            # Try to extract transliteration (may be in comments)
            translit = self._extract_translit_from_ssf(sent_content)

            metadata = SentenceMetadata(
                sent_id=sent_id,
                text=text,
                translit=translit,
                source=source_file
            )

            sentences.append((metadata, sent_content))

        return sentences

    def _extract_text_from_ssf(self, ssf_content: str) -> str:
        """Extract Hindi text from SSF content by reading word forms."""
        words = []

        # Parse each line
        for line in ssf_content.split('\n'):
            line = line.strip()
            if not line or line.startswith('((') or line.startswith('))'):
                continue

            # Extract word (second field in leaf nodes)
            parts = re.split(r'\t+', line)
            if len(parts) >= 3:
                # parts[0] = ID, parts[1] = word, parts[2] = POS
                word = parts[1].strip()
                if word and not word.startswith('(('):
                    words.append(word)

        return ' '.join(words)

    def _extract_translit_from_ssf(self, ssf_content: str) -> str:
        """Extract transliteration from SSF content (if available in comments)."""
        # Look for transliteration in comments
        translit_match = re.search(r'#\s*translit\s*[=:]\s*(.+)', ssf_content, re.IGNORECASE)
        if translit_match:
            return translit_match.group(1).strip()

        # If not found, return empty (will generate later if needed)
        return ""

    def extract_conllu_metadata(self, conllu_content: str, source_file: str) -> List[Tuple[SentenceMetadata, str]]:
        """Extract metadata and content from CoNLL-U file.

        Returns list of (metadata, sentence_content) tuples.
        """
        sentences = []

        # Split by blank lines
        sent_texts = re.split(r'\n\s*\n', conllu_content)

        for sent_text in sent_texts:
            sent_text = sent_text.strip()
            if not sent_text:
                continue

            # Extract metadata from comments
            sent_id = ""
            text = ""
            translit = ""

            for line in sent_text.split('\n'):
                if line.startswith('# sent_id'):
                    sent_id = line.split('=', 1)[1].strip()
                elif line.startswith('# text'):
                    text = line.split('=', 1)[1].strip()
                elif line.startswith('# translit'):
                    translit = line.split('=', 1)[1].strip()

            if sent_id or text:  # Valid sentence
                metadata = SentenceMetadata(
                    sent_id=sent_id,
                    text=text,
                    translit=translit,
                    source=source_file
                )
                sentences.append((metadata, sent_text))

        return sentences

    def load_cpg_treebank(self, data_dir: Path) -> int:
        """Load all CPG-SSF files from data directory.

        Returns number of sentences loaded.
        """
        count = 0

        # Recursively find all SSF files
        for ssf_file in data_dir.rglob('*.txt'):
            try:
                with open(ssf_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                sentences = self.extract_ssf_metadata(content, str(ssf_file))

                for metadata, sent_content in sentences:
                    # Use text as key for matching
                    key = self._normalize_text(metadata.text)
                    self.cpg_sentences[key] = (metadata, sent_content)
                    count += 1

            except Exception as e:
                print(f"Warning: Failed to load {ssf_file}: {e}")

        return count

    def load_ud_treebank(self, conllu_files: List[Path]) -> int:
        """Load UD-CoNLL-U files.

        Returns number of sentences loaded.
        """
        count = 0

        for conllu_file in conllu_files:
            try:
                with open(conllu_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                sentences = self.extract_conllu_metadata(content, str(conllu_file))

                for metadata, sent_content in sentences:
                    # Use text as key for matching
                    key = self._normalize_text(metadata.text)
                    self.ud_sentences[key] = (metadata, sent_content)
                    count += 1

            except Exception as e:
                print(f"Warning: Failed to load {conllu_file}: {e}")

        return count

    def _normalize_text(self, text: str) -> str:
        """Normalize text for matching (remove extra whitespace, punctuation)."""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        # Normalize punctuation
        text = text.replace('।', '.').replace('॥', '.')

        return text.lower()

    def align_sentences(self, min_similarity: float = 0.8) -> List[AlignedSentencePair]:
        """Align CPG and UD sentences based on text similarity.

        Args:
            min_similarity: Minimum similarity score (0.0 to 1.0)

        Returns:
            List of aligned sentence pairs
        """
        aligned = []
        ud_matched = set()

        # Try exact match first
        for cpg_key, (cpg_meta, cpg_content) in self.cpg_sentences.items():
            if cpg_key in self.ud_sentences:
                ud_meta, ud_content = self.ud_sentences[cpg_key]

                aligned.append(AlignedSentencePair(
                    cpg_metadata=cpg_meta,
                    ud_metadata=ud_meta,
                    cpg_content=cpg_content,
                    ud_content=ud_content,
                    similarity=1.0,
                    aligned_by="exact_match"
                ))
                ud_matched.add(cpg_key)

        # Try fuzzy matching for unmatched sentences
        unmatched_cpg = [
            (k, v) for k, v in self.cpg_sentences.items()
            if k not in self.ud_sentences
        ]

        unmatched_ud = [
            (k, v) for k, v in self.ud_sentences.items()
            if k not in ud_matched
        ]

        for cpg_key, (cpg_meta, cpg_content) in unmatched_cpg:
            best_match = None
            best_similarity = 0.0

            for ud_key, (ud_meta, ud_content) in unmatched_ud:
                similarity = cpg_meta.similarity_score(ud_meta)
                if similarity > best_similarity and similarity >= min_similarity:
                    best_similarity = similarity
                    best_match = (ud_key, ud_meta, ud_content)

            if best_match:
                ud_key, ud_meta, ud_content = best_match
                aligned.append(AlignedSentencePair(
                    cpg_metadata=cpg_meta,
                    ud_metadata=ud_meta,
                    cpg_content=cpg_content,
                    ud_content=ud_content,
                    similarity=best_similarity,
                    aligned_by="fuzzy_match"
                ))
                # Remove from unmatched
                unmatched_ud = [(k, v) for k, v in unmatched_ud if k != ud_key]

        return aligned

    def get_alignment_statistics(self, aligned: List[AlignedSentencePair]) -> Dict[str, any]:
        """Get statistics about alignment."""
        stats = {
            'total_cpg_sentences': len(self.cpg_sentences),
            'total_ud_sentences': len(self.ud_sentences),
            'aligned_sentences': len(aligned),
            'exact_matches': sum(1 for a in aligned if a.aligned_by == "exact_match"),
            'fuzzy_matches': sum(1 for a in aligned if a.aligned_by == "fuzzy_match"),
            'unaligned_cpg': len(self.cpg_sentences) - len(aligned),
            'unaligned_ud': len(self.ud_sentences) - len(aligned),
            'alignment_rate': len(aligned) / len(self.cpg_sentences) if self.cpg_sentences else 0.0
        }

        return stats
