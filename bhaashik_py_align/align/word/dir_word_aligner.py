"""
Directory-level word alignment API.

Handles alignment of nested parallel directory structures.
"""

import logging
from pathlib import Path
from typing import List, Optional, Tuple

from .file_word_aligner import FileWordAligner
from .word_aligner import WordAligner

logger = logging.getLogger(__name__)


class DirectoryWordAligner:
    """
    Align parallel nested directory structures.

    Expects mirrored directory structures with parallel files having matching
    relative paths and language code suffixes.

    Directory structure (input):
        src_root/
            chapter1/file.eng (or file.eng.txt)
            chapter2/file.eng
        tgt_root/
            chapter1/file.fra (or file.fra.txt)
            chapter2/file.fra

    Directory structure (output, mirrored):
        output_root/
            chapter1/
                file.src-tgt.A3.final
                file.tgt-src.A3.final
                file.sym.A3.final
            chapter2/
                file.src-tgt.A3.final
                file.tgt-src.A3.final
                file.sym.A3.final

    Args:
        word_aligner: WordAligner instance to use
        strict: Raise error on line count mismatch (default: True)

    Example:
        >>> aligner = WordAligner()
        >>> dir_aligner = DirectoryWordAligner(aligner)
        >>> dir_aligner.align_directories(
        ...     Path("data/eng"),
        ...     Path("data/fra"),
        ...     Path("output"),
        ...     src_lang="eng",
        ...     tgt_lang="fra",
        ...     verbose=True
        ... )
    """

    def __init__(self, word_aligner: WordAligner, strict: bool = True) -> None:
        """Initialize directory word aligner."""
        self.word_aligner = word_aligner
        self.file_aligner = FileWordAligner(word_aligner)
        self.strict = strict

    def _find_parallel_files(
        self,
        src_root: Path,
        tgt_root: Path,
        src_lang: str,
        tgt_lang: str,
        src_extension: Optional[str] = None,
        tgt_extension: Optional[str] = None,
    ) -> List[Tuple[Path, Path, Path]]:
        """
        Find parallel files in mirrored directory structures.

        Args:
            src_root: Source directory root
            tgt_root: Target directory root
            src_lang: Source language code
            tgt_lang: Target language code
            src_extension: Optional additional extension (e.g., '.txt')
            tgt_extension: Optional additional extension (e.g., '.txt')

        Returns:
            List of tuples: (src_file, tgt_file, relative_path)
        """
        parallel_files = []

        # Build search patterns
        if src_extension:
            src_pattern = f"*.{src_lang}{src_extension}"
        else:
            src_pattern = f"*.{src_lang}"

        if tgt_extension:
            tgt_pattern = f"*.{tgt_lang}{tgt_extension}"
        else:
            tgt_pattern = f"*.{tgt_lang}"

        # Find all source files
        for src_file in src_root.rglob(src_pattern):
            if not src_file.is_file():
                continue

            # Compute relative path
            rel_path = src_file.relative_to(src_root)

            # Find corresponding target file
            tgt_file = tgt_root / rel_path

            if tgt_file.exists() and tgt_file.is_file():
                parallel_files.append((src_file, tgt_file, rel_path))

        return parallel_files

    def align_directories(
        self,
        src_root: Path,
        tgt_root: Path,
        output_root: Path,
        src_lang: str,
        tgt_lang: str,
        src_extension: Optional[str] = None,
        tgt_extension: Optional[str] = None,
        verbose: bool = False,
        dry_run: bool = False,
    ) -> Tuple[int, int]:
        """
        Align all parallel files in nested directory structures.

        Creates mirrored directory structure in output_root with alignment files
        in each leaf directory.

        Args:
            src_root: Source directory root
            tgt_root: Target directory root
            output_root: Output directory root (mirrored structure)
            src_lang: Source language code (e.g., 'eng')
            tgt_lang: Target language code (e.g., 'fra')
            src_extension: Optional additional extension (e.g., '.txt' for '.eng.txt' files)
            tgt_extension: Optional additional extension (e.g., '.txt' for '.fra.txt' files)
            verbose: Print progress messages
            dry_run: Don't write files, just report what would be done

        Returns:
            Tuple of (processed_count, skipped_count)

        Raises:
            ValueError: If roots don't exist or aren't directories
            FileNotFoundError: If required files are missing

        Example:
            >>> aligner = WordAligner()
            >>> dir_aligner = DirectoryWordAligner(aligner)
            >>> processed, skipped = dir_aligner.align_directories(
            ...     Path("data/eng"),
            ...     Path("data/fra"),
            ...     Path("output"),
            ...     src_lang="eng",
            ...     tgt_lang="fra",
            ...     src_extension=".txt",  # for .eng.txt files
            ...     verbose=True
            ... )
            >>> print(f"Processed: {processed}, Skipped: {skipped}")
        """
        logger.info(f"Aligning directories: {src_root} + {tgt_root} -> {output_root}")
        logger.debug(f"Languages: {src_lang} + {tgt_lang}")
        logger.debug(f"Extensions: {src_extension}, {tgt_extension}")

        if not src_root.is_dir():
            error_msg = f"Source root is not a directory: {src_root}"
            logger.error(error_msg)
            raise ValueError(error_msg)
        if not tgt_root.is_dir():
            error_msg = f"Target root is not a directory: {tgt_root}"
            logger.error(error_msg)
            raise ValueError(error_msg)

        # Find all parallel files
        logger.info(f"Searching for parallel files")
        parallel_files = self._find_parallel_files(
            src_root, tgt_root, src_lang, tgt_lang, src_extension, tgt_extension
        )

        if not parallel_files:
            warning_msg = f"No parallel files found in {src_root} and {tgt_root}"
            logger.warning(warning_msg)
            if verbose:
                print(f"[warning] {warning_msg}")
            return 0, 0

        logger.info(f"Found {len(parallel_files)} parallel file pairs")
        processed = 0
        skipped = 0

        for src_file, tgt_file, rel_path in parallel_files:
            try:
                # Create mirrored output directory
                output_dir = output_root / rel_path.parent

                if dry_run:
                    if verbose:
                        print(f"[dry-run] Would align: {rel_path}")
                    processed += 1
                    continue

                # Align the file pair
                # Extract basename without language code and extension
                basename = src_file.stem
                if basename.endswith(f".{src_lang}"):
                    basename = basename[: -len(f".{src_lang}")]

                self.file_aligner.align_file_pair(
                    src_file,
                    tgt_file,
                    output_dir,
                    output_basename=basename,
                    strict=self.strict,
                    verbose=verbose,
                )

                processed += 1

            except ValueError as exc:
                if self.strict:
                    raise
                skipped += 1
                if verbose:
                    print(f"[skip] {rel_path}: {exc}")

            except Exception as exc:
                skipped += 1
                if verbose:
                    print(f"[error] {rel_path}: {exc}")

        if verbose or dry_run:
            print(f"[summary] processed={processed}, skipped={skipped}")

        return processed, skipped
