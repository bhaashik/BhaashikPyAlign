"""
File preprocessing for parallel corpora.

Handles tokenization of parallel files and directory structures.
"""

from pathlib import Path
from typing import Optional, Tuple

from .tokenizer import Tokenizer, TokenizerChoice


class FilePreprocessor:
    """
    Preprocess parallel files by tokenizing them.

    Creates .tok files alongside original files.
    """

    def __init__(
        self,
        tokenizer: Optional[Tokenizer] = None,
        tokenizer_choice: TokenizerChoice = TokenizerChoice.WHITESPACE,
    ) -> None:
        """
        Initialize file preprocessor.

        Args:
            tokenizer: Tokenizer instance (created if not provided)
            tokenizer_choice: Tokenizer choice if creating new instance
        """
        self.tokenizer = tokenizer or Tokenizer(tokenizer_choice)

    def tokenize_file(
        self,
        input_file: Path,
        output_file: Optional[Path] = None,
        lang_code: Optional[str] = None,
        verbose: bool = False,
    ) -> Path:
        """
        Tokenize a single file.

        Args:
            input_file: Input file path
            output_file: Output file path (default: input_file with .tok suffix)
            lang_code: Language code for language-specific tokenization
            verbose: Print progress messages

        Returns:
            Path to tokenized output file

        Raises:
            FileNotFoundError: If input file doesn't exist
        """
        if not input_file.exists():
            raise FileNotFoundError(f"Input file not found: {input_file}")

        if output_file is None:
            # Add .tok suffix before final extension
            if input_file.suffix:
                output_file = input_file.with_suffix(f".tok{input_file.suffix}")
            else:
                output_file = input_file.with_suffix(".tok")

        lines = input_file.read_text(encoding="utf-8").splitlines()
        tokenized_lines = [self.tokenizer.tokenize_line(line, lang_code) for line in lines]

        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text("\n".join(tokenized_lines) + "\n", encoding="utf-8")

        if verbose:
            print(f"[tokenize] {input_file} -> {output_file} ({len(lines)} lines)")

        return output_file

    def tokenize_file_pair(
        self,
        src_file: Path,
        tgt_file: Path,
        src_lang: Optional[str] = None,
        tgt_lang: Optional[str] = None,
        verbose: bool = False,
    ) -> Tuple[Path, Path]:
        """
        Tokenize a pair of parallel files.

        Args:
            src_file: Source file path
            tgt_file: Target file path
            src_lang: Source language code
            tgt_lang: Target language code
            verbose: Print progress messages

        Returns:
            Tuple of (tokenized_src_file, tokenized_tgt_file)

        Raises:
            FileNotFoundError: If either file doesn't exist
        """
        src_tok = self.tokenize_file(src_file, lang_code=src_lang, verbose=verbose)
        tgt_tok = self.tokenize_file(tgt_file, lang_code=tgt_lang, verbose=verbose)
        return src_tok, tgt_tok

    def tokenize_directory(
        self,
        src_root: Path,
        tgt_root: Path,
        src_lang: str,
        tgt_lang: str,
        src_suffix: Optional[str] = None,
        tgt_suffix: Optional[str] = None,
        verbose: bool = False,
        dry_run: bool = False,
    ) -> Tuple[int, int]:
        """
        Tokenize all parallel files in nested directory structure.

        Creates .tok files in the same directory structure.

        Args:
            src_root: Source directory root
            tgt_root: Target directory root
            src_lang: Source language code
            tgt_lang: Target language code
            src_suffix: Source file suffix pattern (e.g., '.eng' or '.eng.txt')
            tgt_suffix: Target file suffix pattern (e.g., '.fra' or '.fra.txt')
            verbose: Print progress messages
            dry_run: Don't write files, just report what would be done

        Returns:
            Tuple of (processed_count, skipped_count)

        Raises:
            ValueError: If roots don't exist or aren't directories
        """
        if not src_root.is_dir():
            raise ValueError(f"Source root is not a directory: {src_root}")
        if not tgt_root.is_dir():
            raise ValueError(f"Target root is not a directory: {tgt_root}")

        # Auto-detect suffixes if not provided
        if src_suffix is None:
            src_suffix = f".{src_lang}"
        if tgt_suffix is None:
            tgt_suffix = f".{tgt_lang}"

        processed = 0
        skipped = 0

        for src_file in src_root.rglob(f"*{src_suffix}*"):
            if not src_file.is_file():
                continue

            # Find corresponding target file
            rel_path = src_file.relative_to(src_root)
            tgt_file = tgt_root / rel_path

            if not tgt_file.exists():
                if verbose:
                    print(f"[skip] No target file for {rel_path}")
                skipped += 1
                continue

            if dry_run:
                if verbose:
                    print(f"[dry-run] Would tokenize: {src_file} and {tgt_file}")
                processed += 1
                continue

            # Tokenize the pair
            try:
                self.tokenize_file_pair(
                    src_file, tgt_file, src_lang=src_lang, tgt_lang=tgt_lang, verbose=verbose
                )
                processed += 1
            except Exception as exc:
                if verbose:
                    print(f"[error] Failed to tokenize {rel_path}: {exc}")
                skipped += 1

        if verbose or dry_run:
            print(f"[summary] tokenized={processed}, skipped={skipped}")

        return processed, skipped
