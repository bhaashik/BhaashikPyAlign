"""
Metadata for word-aligned sentence string pairs.

Ported from Java BhaashikAlignmentAPI.
"""

from dataclasses import dataclass, field
from typing import Optional
from .alignment_ds_metadata import AlignmentDSMetaData


@dataclass
class WrdAlignSenPairStrMetaData(AlignmentDSMetaData[str, str, str, str]):
    """
    Metadata for word-aligned sentence string pairs.

    Stores additional metadata specific to word-aligned sentence pairs,
    including positions, lengths, scores, and sentence strings.
    """

    sentence_pair_position: int = 0
    sentence_pair_id: int = 0
    src_sentence_length: int = 0
    tgt_sentence_length: int = 0
    source_sentence: Optional[str] = None
    target_sentence: Optional[str] = None
    source_sentence_with_alignments: Optional[str] = None
    target_sentence_with_alignments: Optional[str] = None
    src_to_tgt_sentence_pair_metadata: Optional[str] = None
    tgt_to_src_sentence_pair_metadata: Optional[str] = None
    src_to_tgt_alignment_score: float = 0.0
    tgt_to_src_alignment_score: float = 0.0
