from __future__ import annotations


def main() -> None:
    """Canonical top-level CLI entrypoint for Bhaashik Align."""
    from bhaashik.align.align.word.cli import main as word_align_main

    word_align_main()
