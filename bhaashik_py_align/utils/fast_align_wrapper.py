"""
FastAlign wrapper for BhaashikPyAlign.

Provides a thin subprocess-based interface to the `fast_align` binary to produce
word alignments, returning results as WordAlignedSentenceStringPair instances.
"""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

from ..dto.datastr.word_aligned_sentence_string_pair import WordAlignedSentenceStringPair

logger = logging.getLogger(__name__)


class FastAlignWrapper:
    """
    Wrapper around the `fast_align` command-line tool.

    Requires a `fast_align`-compatible binary on the system. The wrapper
    executes the binary with a single sentence pair as input and parses the
    produced alignment string (e.g., ``0-0 1-1 2-2``).

    By default, uses recommended fast_align flags: -v (Dirichlet prior),
    -d (favor diagonal), -o (optimize diagonal).
    """

    def __init__(
        self,
        binary_path: str = "fast_align",
        extra_args: Optional[Iterable[str]] = None,
        encoding: str = "utf-8",
        use_defaults: bool = True,
    ):
        """
        Args:
            binary_path: Path or name of the `fast_align` executable.
            extra_args: Additional CLI args to pass to `fast_align`.
            encoding: Encoding for stdin/stdout.
            use_defaults: If True and extra_args is None, use recommended flags (-v -d -o).
        """
        self.binary_path = binary_path

        # Use recommended defaults if no extra args provided
        if extra_args is not None:
            self.extra_args = list(extra_args)
        elif use_defaults:
            # Recommended flags from fast_align documentation
            self.extra_args = ["-v", "-d", "-o"]
            logger.debug("Using default fast_align flags: -v -d -o")
        else:
            self.extra_args = []

        self.encoding = encoding
        logger.debug(f"FastAlignWrapper initialized: binary={binary_path}, args={self.extra_args}")

    def _run_fast_align(self, src_sentence: str, tgt_sentence: str) -> str:
        """
        Execute fast_align on a single sentence pair and return the raw output line.
        """
        input_line = f"{src_sentence} ||| {tgt_sentence}\n"
        cmd = [self.binary_path, *self.extra_args]

        logger.debug(f"Running fast_align command: {' '.join(cmd)}")
        logger.debug(f"Input: {input_line.strip()}")

        try:
            proc = subprocess.run(
                cmd,
                input=input_line.encode(self.encoding),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
            )
            output = proc.stdout.decode(self.encoding).strip()
            logger.debug(f"fast_align output: {output}")
            return output

        except FileNotFoundError as exc:
            error_msg = (
                f"fast_align binary not found at '{self.binary_path}'. "
                "Install fast_align from https://github.com/clab/fast_align and ensure "
                "the binary is in your PATH or set FAST_ALIGN_BIN environment variable."
            )
            logger.error(error_msg)
            raise RuntimeError(error_msg) from exc

        except subprocess.CalledProcessError as exc:
            stderr_output = exc.stderr.decode(self.encoding, errors='ignore')
            error_msg = (
                f"fast_align failed with exit code {exc.returncode}\n"
                f"Command: {' '.join(cmd)}\n"
                f"Input: {input_line.strip()}\n"
                f"Error output: {stderr_output}"
            )
            logger.error(error_msg)
            raise RuntimeError(error_msg) from exc

    @staticmethod
    def _parse_alignment_line(output_line: str) -> Tuple[str, str, List[Tuple[int, int]]]:
        """
        Parse a single fast_align output line into source/target strings and alignment pairs.
        """
        parts = [p.strip() for p in output_line.split("|||")]
        if len(parts) < 3:
            raise ValueError(f"Unexpected fast_align output format: '{output_line}'")

        src_sentence, tgt_sentence, alignment_str = parts[0], parts[1], parts[2]

        alignments: List[Tuple[int, int]] = []
        if alignment_str:
            for token in alignment_str.split():
                if "-" in token:
                    try:
                        src_idx, tgt_idx = token.split("-")
                        alignments.append((int(src_idx), int(tgt_idx)))
                    except ValueError:
                        # Skip malformed tokens
                        continue

        return src_sentence, tgt_sentence, alignments

    def align_sentences_raw(self, src_sentence: str, tgt_sentence: str) -> List[Tuple[int, int]]:
        """
        Run fast_align and return raw (src_idx, tgt_idx) pairs.
        """
        output_line = self._run_fast_align(src_sentence, tgt_sentence)
        _, _, alignments = self._parse_alignment_line(output_line)
        return alignments

    def align_sentences(
        self, src_sentence: str, tgt_sentence: str, sentence_pair_position: int = 1
    ) -> WordAlignedSentenceStringPair:
        """
        Align a source and target sentence using fast_align and return a
        WordAlignedSentenceStringPair.
        """
        output_line = self._run_fast_align(src_sentence, tgt_sentence)
        src_sent, tgt_sent, alignments = self._parse_alignment_line(output_line)

        src_tokens = src_sent.split()
        tgt_tokens = tgt_sent.split()

        # Build GIZA++ target line with indices
        tgt_alignments = {i: [] for i in range(len(tgt_tokens))}
        for src_idx, tgt_idx in alignments:
            if tgt_idx in tgt_alignments:
                tgt_alignments[tgt_idx].append(src_idx)

        tgt_words_with_alignments: List[str] = []
        for tgt_idx, tgt_word in enumerate(tgt_tokens):
            aligned_src_indices = sorted(tgt_alignments[tgt_idx])
            if aligned_src_indices:
                indices_str = " ".join(str(idx) for idx in aligned_src_indices)
                tgt_words_with_alignments.append(f"{tgt_word} ({{ {indices_str} }})")
            else:
                tgt_words_with_alignments.append(f"{tgt_word} ({{ }})")

        metadata = (
            f"# Sentence pair ({sentence_pair_position}) "
            f"source length {len(src_tokens)} target length {len(tgt_tokens)} alignment score : 1.0"
        )

        return WordAlignedSentenceStringPair(
            metadata,
            " ".join(src_tokens),
            " ".join(tgt_words_with_alignments),
        )
