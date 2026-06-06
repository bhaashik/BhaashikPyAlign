#!/usr/bin/env python3
"""
Batch word alignment for recursive ISO-3 or language-name pair directories.

Workflow:
1. Read <data-root>/<src>-<tgt>/ directories. Pair and language directories may
   use ISO-3 codes or configured language names.
2. Concatenate mirrored files with domain/file metadata lines. Concatenated
   files are written as <pair>.<lng>.
3. Tokenize concatenated files, preserving metadata lines. Tokenized files are
   written as <pair>.<lng>.tok.
4. Align tokenized files in both directions and write concatenated
   <src>-<tgt>.tok.A3.final and <tgt>-<src>.tok.A3.final files.
5. Reconstruct per-file .A3.final output trees for each direction.
6. Persist statistics and audit records for missing, partial, or suspicious data.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterator, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if SRC_DIR.exists() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

DOMAIN_MARKER_PREFIX = "<<<BHAASHIK_ALIGN_DOMAIN_BOUNDARY_6F7E9A2C::"
FILE_MARKER_PREFIX = "<<<BHAASHIK_ALIGN_FILE_BOUNDARY_91D4C0BA::"
MARKER_SUFFIX = "::BHAASHIK_ALIGN_BOUNDARY>>>"
ALIGNER_CHOICES = ("awesome", "fast", "transformer")
TOKENIZER_CHOICES = ("indicnlp", "whitespace", "none")
SSF_API_ENV_VAR = "BHAASHIK_SSF_API_PATH"

LANGUAGE_ALIASES: dict[str, tuple[str, ...]] = {
    "hin": ("hin", "hi", "hindi"),
    "awa": ("awa", "awadhi"),
    "bra": ("bra", "braj", "braj-bhasha", "brajbhasha"),
    "bho": ("bho", "bhojpuri"),
    "bns": ("bns", "bundeli", "bundelkhandi"),
    "mai": ("mai", "maithili"),
    "mag": ("mag", "magahi"),
    "nep": ("nep", "npi", "ne", "nepali"),
    "mwr": ("mwr", "marwari"),
    "ben": ("ben", "bn", "bengali", "bangla"),
    "mar": ("mar", "mr", "marathi"),
    "tel": ("tel", "te", "telugu"),
    "kan": ("kan", "kn", "kannada"),
    "mal": ("mal", "ml", "malayalam"),
    "urd": ("urd", "ur", "urdu"),
}
ALIAS_TO_ISO3 = {
    alias: iso3 for iso3, aliases in LANGUAGE_ALIASES.items() for alias in aliases
}
INDICNLP_LANG_CODES = {
    "hin": "hi",
    "awa": "hi",
    "bra": "hi",
    "bho": "bho",
    "bns": "hi",
    "mai": "mai",
    "mag": "hi",
    "nep": "ne",
    "mwr": "hi",
    "ben": "bn",
    "mar": "mr",
    "tel": "te",
    "kan": "kn",
    "mal": "ml",
    "urd": "ur",
}
LOW_RESOURCE_WITH_HINDI = (
    "awa",
    "bra",
    "bho",
    "bns",
    "mai",
    "mag",
    "nep",
    "mwr",
)
SCHEDULED_LANGUAGES = ("hin", "ben", "mar", "tel", "kan", "mal")


@dataclass(frozen=True)
class PairSpec:
    src: str
    tgt: str

    @property
    def name(self) -> str:
        return f"{self.src}-{self.tgt}"

    @property
    def reverse_name(self) -> str:
        return f"{self.tgt}-{self.src}"


@dataclass
class FilePair:
    src_rel_path: str
    tgt_rel_path: str
    output_rel_path: str
    domain: str
    src_lines: list[str]
    tgt_lines: list[str]
    src_tok_lines: list[str] = field(default_factory=list)
    tgt_tok_lines: list[str] = field(default_factory=list)
    concat_start_line: int = 0
    tokenized_start_line: int = 0

    @property
    def line_count(self) -> int:
        return len(self.src_lines)


@dataclass
class RunStats:
    pair: str
    files_seen: int = 0
    files_concatenated: int = 0
    source_lines: int = 0
    target_lines: int = 0
    tokenized_source_lines: int = 0
    tokenized_target_lines: int = 0
    aligned_sentence_pairs: int = 0
    reconstructed_forward_files: int = 0
    reconstructed_backward_files: int = 0
    errors: int = 0
    warnings: int = 0
    elapsed_seconds: float = 0.0


class AuditRecorder:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._records: list[dict[str, object]] = []

    def record(self, kind: str, message: str, **fields: object) -> None:
        record = {"kind": kind, "message": message, **fields}
        self._records.append(record)
        print(f"[{kind}] {message}", file=sys.stderr)

    @property
    def count(self) -> int:
        return len(self._records)

    def write(self) -> None:
        text = "\n".join(json.dumps(row, ensure_ascii=False) for row in self._records)
        self.path.write_text(text + ("\n" if text else ""), encoding="utf-8")


def iter_progress(iterable, *, total: Optional[int] = None, desc: str = ""):
    try:
        from tqdm import tqdm

        return tqdm(iterable, total=total, desc=desc)
    except Exception:
        return iterable


def normalize_lang(value: str) -> str:
    key = value.strip().lower().replace("_", "-")
    if key in ALIAS_TO_ISO3:
        return ALIAS_TO_ISO3[key]
    return key


def aliases_for(lang: str) -> tuple[str, ...]:
    return LANGUAGE_ALIASES.get(normalize_lang(lang), (normalize_lang(lang),))


def _marker(prefix: str, payload: str) -> str:
    return f"{prefix}{payload}{MARKER_SUFFIX}"


def is_metadata_line(line: str) -> bool:
    return (
        line.startswith(DOMAIN_MARKER_PREFIX) or line.startswith(FILE_MARKER_PREFIX)
    ) and line.endswith(MARKER_SUFFIX)


def domain_marker(domain: str) -> str:
    return _marker(DOMAIN_MARKER_PREFIX, domain or ".")


def file_marker(src_rel_path: str, tgt_rel_path: str) -> str:
    return _marker(FILE_MARKER_PREFIX, f"src={src_rel_path}||tgt={tgt_rel_path}")


def parse_pair(value: str) -> PairSpec:
    match = re.fullmatch(r"([A-Za-z0-9_-]+)-([A-Za-z0-9_-]+)", value.strip())
    if not match:
        raise argparse.ArgumentTypeError(f"Invalid pair '{value}', expected src-tgt")
    return PairSpec(normalize_lang(match.group(1)), normalize_lang(match.group(2)))


def expand_pair_presets(presets: Sequence[str]) -> list[PairSpec]:
    pairs: list[PairSpec] = []

    def add(src: str, tgt: str) -> None:
        if src != tgt:
            pairs.append(PairSpec(src, tgt))

    for preset in presets:
        if preset == "requested":
            pairs.extend(
                expand_pair_presets(
                    [
                        "hindi-low-resource",
                        "low-resource-to-hindi",
                        "scheduled-all",
                    ]
                )
            )
        elif preset == "hindi-low-resource":
            for lang in LOW_RESOURCE_WITH_HINDI:
                add("hin", lang)
        elif preset == "low-resource-to-hindi":
            for lang in LOW_RESOURCE_WITH_HINDI:
                add(lang, "hin")
        elif preset == "scheduled-all":
            for src in SCHEDULED_LANGUAGES:
                for tgt in SCHEDULED_LANGUAGES:
                    add(src, tgt)
        else:
            raise ValueError(f"Unknown preset: {preset}")

    unique: dict[str, PairSpec] = {}
    for pair in pairs:
        unique[pair.name] = pair
    return list(unique.values())


def candidate_pair_dir_names(pair: PairSpec) -> list[str]:
    names: list[str] = []
    for src_name in aliases_for(pair.src):
        for tgt_name in aliases_for(pair.tgt):
            names.append(f"{src_name}-{tgt_name}")
    return list(dict.fromkeys(names))


def find_pair_dir(data_root: Path, pair: PairSpec) -> Optional[Path]:
    for name in candidate_pair_dir_names(pair):
        candidate = data_root / name
        if candidate.is_dir():
            return candidate
    return None


def find_language_root(pair_dir: Path, lang: str) -> Optional[Path]:
    aliases = {alias.lower() for alias in aliases_for(lang)}
    for child in sorted(pair_dir.iterdir()):
        if child.is_dir() and child.name.lower() in aliases:
            return child
    return None


def output_base_relative_path(src_rel_path: str) -> Path:
    return Path(src_rel_path)


def candidate_target_relative_paths(src_rel_path: Path, pair: PairSpec) -> list[Path]:
    candidates = [src_rel_path]
    src_aliases = aliases_for(pair.src)
    tgt_aliases = aliases_for(pair.tgt)
    rel_text = src_rel_path.as_posix()
    rel_variants = [rel_text]

    for src_alias in src_aliases:
        for tgt_alias in tgt_aliases:
            if src_alias == tgt_alias:
                continue
            for pattern, replacement in (
                (f"-{src_alias}_", f"-{tgt_alias}_"),
                (f"_{src_alias}_", f"_{tgt_alias}_"),
                (f"-{src_alias}-", f"-{tgt_alias}-"),
                (f"_{src_alias}-", f"_{tgt_alias}-"),
                (f"-{src_alias}.", f"-{tgt_alias}."),
                (f"_{src_alias}.", f"_{tgt_alias}."),
            ):
                if pattern in rel_text:
                    rel_variants.append(rel_text.replace(pattern, replacement))

    for variant in rel_variants:
        variant_path = Path(variant)
        candidates.append(variant_path)
        if variant_path.suffix.lower() == ".conllu":
            candidates.append(variant_path.with_suffix(".txt"))
        elif variant_path.suffix.lower() == ".txt":
            candidates.append(variant_path.with_suffix(".conllu"))

    return list(dict.fromkeys(candidates))


def find_target_file(
    tgt_root: Path,
    src_rel_path: Path,
    pair: PairSpec,
) -> tuple[Optional[Path], Path]:
    candidate_rels = candidate_target_relative_paths(src_rel_path, pair)
    for tgt_rel_path in candidate_rels:
        tgt_path = tgt_root / tgt_rel_path
        if tgt_path.exists() and tgt_path.is_file():
            return tgt_path, tgt_rel_path
    return None, candidate_rels[-1]


def should_skip_source_file(src_path: Path) -> bool:
    return src_path.suffix.lower() == ".txt" and src_path.with_suffix(".conllu").exists()


def _read_plain_or_conllu_lines(path: Path, *, encoding: str) -> list[str]:
    if path.suffix.lower() != ".conllu":
        return [line.strip() for line in path.read_text(encoding=encoding).splitlines()]

    from bhaashik.align.formats.conllu import CoNLLUParser

    parser = CoNLLUParser()
    sentences = parser.parse_file(str(path))
    return [sentence.get_text().strip() for sentence in sentences]


def find_parallel_files(
    pair_dir: Path,
    pair: PairSpec,
    *,
    audit: Optional[AuditRecorder] = None,
) -> list[tuple[Path, Path, Path, Path]]:
    src_root = find_language_root(pair_dir, pair.src)
    tgt_root = find_language_root(pair_dir, pair.tgt)
    if src_root is None or tgt_root is None:
        if audit is not None:
            audit.record(
                "missing-language-root",
                f"Could not find source/target language roots in {pair_dir}",
                pair=pair.name,
                src_lang=pair.src,
                tgt_lang=pair.tgt,
            )
        return []

    candidates: list[tuple[Path, Path, Path, Path]] = []
    for src_path in sorted(src_root.rglob("*")):
        if not src_path.is_file():
            continue
        if should_skip_source_file(src_path):
            continue
        src_rel_path = src_path.relative_to(src_root)
        tgt_path, tgt_rel_path = find_target_file(tgt_root, src_rel_path, pair)
        if tgt_path is not None:
            candidates.append((src_path, tgt_path, src_rel_path, tgt_rel_path))
        elif audit is not None:
            audit.record(
                "missing-translation-file",
                f"Missing target file for {src_path}",
                pair=pair.name,
                source=str(src_path),
                expected_target=str(tgt_root / tgt_rel_path),
            )
    return candidates


def _read_parallel_lines(
    src_path: Path,
    tgt_path: Path,
    *,
    encoding: str,
    strict: bool,
    audit: AuditRecorder,
    pair: PairSpec,
) -> tuple[list[str], list[str]]:
    src_raw = _read_plain_or_conllu_lines(src_path, encoding=encoding)
    tgt_raw = _read_plain_or_conllu_lines(tgt_path, encoding=encoding)
    if len(src_raw) != len(tgt_raw):
        message = (
            f"Line count mismatch for {src_path} and {tgt_path}: "
            f"{len(src_raw)} != {len(tgt_raw)}"
        )
        audit.record(
            "line-count-mismatch",
            message,
            pair=pair.name,
            source=str(src_path),
            target=str(tgt_path),
            source_lines=len(src_raw),
            target_lines=len(tgt_raw),
        )
        if strict:
            raise ValueError(message)
        return [], []

    src_lines: list[str] = []
    tgt_lines: list[str] = []
    for line_no, (src, tgt) in enumerate(zip(src_raw, tgt_raw), 1):
        if not src and not tgt:
            continue
        if not src or not tgt:
            audit.record(
                "partial-translation-line",
                f"Blank/nonblank mismatch at line {line_no}",
                pair=pair.name,
                source=str(src_path),
                target=str(tgt_path),
                line=line_no,
            )
            if strict:
                raise ValueError(f"Blank/nonblank mismatch at {src_path}:{line_no}")
            continue
        src_lines.append(src)
        tgt_lines.append(tgt)
    return src_lines, tgt_lines


def concat_paths(concat_pair_dir: Path, pair: PairSpec) -> tuple[Path, Path, Path]:
    return (
        concat_pair_dir / f"{pair.name}.{pair.src}",
        concat_pair_dir / f"{pair.name}.{pair.tgt}",
        concat_pair_dir / f"{pair.name}.manifest.json",
    )


def tokenized_paths(concat_pair_dir: Path, pair: PairSpec) -> tuple[Path, Path]:
    return (
        concat_pair_dir / f"{pair.name}.{pair.src}.tok",
        concat_pair_dir / f"{pair.name}.{pair.tgt}.tok",
    )


def alignment_paths(concat_pair_dir: Path, pair: PairSpec) -> tuple[Path, Path]:
    return (
        concat_pair_dir / f"{pair.name}.tok.A3.final",
        concat_pair_dir / f"{pair.reverse_name}.tok.A3.final",
    )


def concatenate_pair_data(
    pair_dir: Path,
    pair: PairSpec,
    concat_pair_dir: Path,
    *,
    encoding: str,
    strict: bool,
    audit: AuditRecorder,
    stats: RunStats,
) -> list[FilePair]:
    concat_pair_dir.mkdir(parents=True, exist_ok=True)
    src_concat_path, tgt_concat_path, manifest_path = concat_paths(concat_pair_dir, pair)

    file_pairs: list[FilePair] = []
    src_concat_lines: list[str] = []
    tgt_concat_lines: list[str] = []
    concat_line_no = 1

    parallel_files = find_parallel_files(pair_dir, pair, audit=audit)
    stats.files_seen = len(parallel_files)

    for src_path, tgt_path, src_rel_path, tgt_rel_path in parallel_files:
        src_lines, tgt_lines = _read_parallel_lines(
            src_path,
            tgt_path,
            encoding=encoding,
            strict=strict,
            audit=audit,
            pair=pair,
        )
        if not src_lines and not tgt_lines:
            continue

        domain = str(src_rel_path.parent) if str(src_rel_path.parent) != "." else "."
        domain_line = domain_marker(domain)
        file_line = file_marker(str(src_rel_path), str(tgt_rel_path))

        src_concat_lines.extend([domain_line, file_line, *src_lines])
        tgt_concat_lines.extend([domain_line, file_line, *tgt_lines])

        file_pairs.append(
            FilePair(
                src_rel_path=str(src_rel_path),
                tgt_rel_path=str(tgt_rel_path),
                output_rel_path=str(output_base_relative_path(str(src_rel_path))),
                domain=domain,
                src_lines=src_lines,
                tgt_lines=tgt_lines,
                concat_start_line=concat_line_no + 2,
            )
        )
        concat_line_no += 2 + len(src_lines)
        stats.files_concatenated += 1
        stats.source_lines += len(src_lines)
        stats.target_lines += len(tgt_lines)

    src_concat_path.write_text("\n".join(src_concat_lines) + "\n", encoding=encoding)
    tgt_concat_path.write_text("\n".join(tgt_concat_lines) + "\n", encoding=encoding)
    manifest_path.write_text(
        json.dumps([asdict(file_pair) for file_pair in file_pairs], ensure_ascii=False, indent=2)
        + "\n",
        encoding=encoding,
    )
    return file_pairs


def _make_tokenizer(choice: str):
    if choice == "none":
        return None
    from bhaashik.align.preprocess.tokenizer import Tokenizer, TokenizerChoice

    return Tokenizer(TokenizerChoice(choice))


def tokenize_text(text: str, tokenizer, lang: str) -> str:
    if is_metadata_line(text) or tokenizer is None:
        return text
    return tokenizer.tokenize_line(text, INDICNLP_LANG_CODES.get(lang, lang))


def tokenize_pair_data(
    file_pairs: Sequence[FilePair],
    pair: PairSpec,
    concat_pair_dir: Path,
    *,
    tokenizer_choice: str,
    encoding: str,
    stats: RunStats,
) -> None:
    src_tok_path, tgt_tok_path = tokenized_paths(concat_pair_dir, pair)
    src_tokenizer = _make_tokenizer(tokenizer_choice)
    tgt_tokenizer = _make_tokenizer(tokenizer_choice)
    src_out: list[str] = []
    tgt_out: list[str] = []
    tok_line_no = 1

    for file_pair in iter_progress(file_pairs, total=len(file_pairs), desc=f"tokenize {pair.name}"):
        domain_line = domain_marker(file_pair.domain)
        file_line = file_marker(file_pair.src_rel_path, file_pair.tgt_rel_path)
        src_out.extend([domain_line, file_line])
        tgt_out.extend([domain_line, file_line])
        file_pair.tokenized_start_line = tok_line_no + 2
        tok_line_no += 2

        file_pair.src_tok_lines = [
            tokenize_text(line, src_tokenizer, pair.src) for line in file_pair.src_lines
        ]
        file_pair.tgt_tok_lines = [
            tokenize_text(line, tgt_tokenizer, pair.tgt) for line in file_pair.tgt_lines
        ]
        src_out.extend(file_pair.src_tok_lines)
        tgt_out.extend(file_pair.tgt_tok_lines)
        tok_line_no += file_pair.line_count
        stats.tokenized_source_lines += len(file_pair.src_tok_lines)
        stats.tokenized_target_lines += len(file_pair.tgt_tok_lines)

    src_tok_path.write_text("\n".join(src_out) + "\n", encoding=encoding)
    tgt_tok_path.write_text("\n".join(tgt_out) + "\n", encoding=encoding)


def _save_giza(path: Path, pairs: list[tuple[int, object]]) -> None:
    from bhaashik.align.formats.giza import GIZAPPA3FinalFile

    giza = GIZAPPA3FinalFile(str(path), "utf-8")
    for idx, pair in pairs:
        giza.add_sentence_pair(idx, pair)
    if giza.save_file_as(str(path), "utf-8") != 0:
        raise RuntimeError(f"Could not write {path}")


def _append_giza_pairs(writer, pairs: list[tuple[int, object]]) -> None:
    for _, pair in pairs:
        pair.write_sentence_pair(writer)


def _make_aligner(args: argparse.Namespace) -> object:
    from bhaashik.align.api.aligner import WordAligner
    from bhaashik.align.api.model import WordAlignmentModel

    return WordAligner(
        model=WordAlignmentModel(args.aligner),
        awesome_model=args.awesome_model,
        cache_dir=args.cache_dir,
        align_layer=args.align_layer,
        extraction=args.extraction,
        softmax_threshold=args.softmax_threshold,
        device=args.device,
        fast_align_bin=args.fast_align_bin,
        fast_align_args=args.fast_align_args.split() if args.fast_align_args else None,
        compute_scores=not args.no_compute_scores,
        scoring_method=args.scoring_method,
    )


def validate_alignment_pair(
    aligned_pair: object,
    expected_src: str,
    expected_tgt: str,
) -> list[str]:
    issues: list[str] = []
    if getattr(aligned_pair, "src_sentence_length", None) != len(expected_src.split()):
        issues.append("source-token-count-mismatch")
    if getattr(aligned_pair, "tgt_sentence_length", None) != len(expected_tgt.split()):
        issues.append("target-token-count-mismatch")
    if not aligned_pair.get_aligned_indices_for_sentence_pair():
        issues.append("empty-alignment")
    return issues


def reconstructed_output_path(root: Path, direction: str, rel_path: str, suffix: str) -> Path:
    rel = Path(rel_path)
    return root / direction / rel.parent / f"{rel.name}{suffix}"


def align_pair_files(
    pair: PairSpec,
    file_pairs: Sequence[FilePair],
    concat_pair_dir: Path,
    output_pair_dir: Path,
    aligner: object,
    *,
    refine_local_groups: bool,
    write_sym: bool,
    audit: AuditRecorder,
    stats: RunStats,
) -> None:
    forward_concat_path, backward_concat_path = alignment_paths(concat_pair_dir, pair)
    forward_concat_path.parent.mkdir(parents=True, exist_ok=True)
    sym_concat_path = concat_pair_dir / f"{pair.name}.sym.tok.A3.final"
    global_idx = 1
    refiner = None
    reverse_refiner = None
    symmetrize = None
    if refine_local_groups or write_sym:
        from bhaashik.align.utils.local_groups import (
            LocalGroupAlignmentRefiner,
            symmetrize_refined_pair,
        )

        symmetrize = symmetrize_refined_pair
        if refine_local_groups:
            refiner = LocalGroupAlignmentRefiner(pair.src, pair.tgt)
            reverse_refiner = LocalGroupAlignmentRefiner(pair.tgt, pair.src)

    total_lines = sum(file_pair.line_count for file_pair in file_pairs)
    start = time.monotonic()

    with (
        forward_concat_path.open("w", encoding="utf-8") as forward_concat,
        backward_concat_path.open("w", encoding="utf-8") as backward_concat,
    ):
        sym_concat = sym_concat_path.open("w", encoding="utf-8") if write_sym else None
        try:
            for file_pair in file_pairs:
                file_forward: list[tuple[int, object]] = []
                file_backward: list[tuple[int, object]] = []
                file_sym: list[tuple[int, object]] = []

                zipped = zip(file_pair.src_tok_lines, file_pair.tgt_tok_lines)
                for src_line, tgt_line in iter_progress(
                    zipped,
                    total=file_pair.line_count,
                    desc=f"align {pair.name}:{file_pair.output_rel_path}",
                ):
                    try:
                        forward, backward, sym = aligner.align_bidirectional(
                            src_line,
                            tgt_line,
                            position=global_idx,
                        )
                        if (
                            refiner is not None
                            and reverse_refiner is not None
                            and symmetrize is not None
                        ):
                            forward, _ = refiner.refine_pair(forward)
                            backward, _ = reverse_refiner.refine_pair(backward)
                            sym = symmetrize(forward, backward)

                        for issue in validate_alignment_pair(forward, src_line, tgt_line):
                            audit.record(
                                issue,
                                f"Suspicious forward alignment at sentence {global_idx}",
                                pair=pair.name,
                                file=file_pair.output_rel_path,
                                sentence=global_idx,
                            )
                            stats.warnings += 1

                        file_forward.append((global_idx, forward))
                        file_backward.append((global_idx, backward))
                        file_sym.append((global_idx, sym))
                        stats.aligned_sentence_pairs += 1
                    except Exception as exc:
                        stats.errors += 1
                        audit.record(
                            "alignment-error",
                            str(exc),
                            pair=pair.name,
                            file=file_pair.output_rel_path,
                            sentence=global_idx,
                        )
                    finally:
                        global_idx += 1

                fwd_out = reconstructed_output_path(
                    output_pair_dir,
                    pair.name,
                    file_pair.output_rel_path,
                    f".{pair.name}.tok.A3.final",
                )
                bwd_out = reconstructed_output_path(
                    output_pair_dir,
                    pair.reverse_name,
                    file_pair.output_rel_path,
                    f".{pair.reverse_name}.tok.A3.final",
                )
                _save_giza(fwd_out, file_forward)
                _save_giza(bwd_out, file_backward)
                _append_giza_pairs(forward_concat, file_forward)
                _append_giza_pairs(backward_concat, file_backward)
                stats.reconstructed_forward_files += 1
                stats.reconstructed_backward_files += 1

                if write_sym:
                    sym_out = reconstructed_output_path(
                        output_pair_dir,
                        f"{pair.name}.sym",
                        file_pair.output_rel_path,
                        f".{pair.name}.sym.tok.A3.final",
                    )
                    _save_giza(sym_out, file_sym)
                    assert sym_concat is not None
                    _append_giza_pairs(sym_concat, file_sym)

                elapsed = max(time.monotonic() - start, 0.001)
                if stats.aligned_sentence_pairs and total_lines:
                    rate = stats.aligned_sentence_pairs / elapsed
                    remaining = max(total_lines - stats.aligned_sentence_pairs, 0)
                    eta = remaining / rate if rate else 0
                    print(f"[eta] {pair.name}: about {eta / 60:.1f} min remaining")
        finally:
            if sym_concat is not None:
                sym_concat.close()


def iter_selected_pairs(args: argparse.Namespace) -> Iterator[PairSpec]:
    pairs: list[PairSpec] = []
    pairs.extend(expand_pair_presets(args.preset or ["requested"]))
    if args.pairs:
        pairs.extend(args.pairs)

    unique: dict[str, PairSpec] = {}
    for pair in pairs:
        unique[pair.name] = pair
    yield from unique.values()


def write_stats(stats_path: Path, stats: RunStats) -> None:
    stats_path.parent.mkdir(parents=True, exist_ok=True)
    stats_path.write_text(
        json.dumps(asdict(stats), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Create metadata-separated concatenated files, tokenize them, run "
            "bidirectional word alignment, and reconstruct per-file .A3.final trees."
        )
    )
    parser.add_argument(
        "--data-root",
        required=True,
        help="Root containing src-tgt directories",
    )
    parser.add_argument(
        "--concat-root",
        required=True,
        help="Base directory for concatenated input",
    )
    parser.add_argument(
        "--output-root",
        required=True,
        help="Base directory for word-aligned output",
    )
    parser.add_argument(
        "--preset",
        action="append",
        choices=[
            "requested",
            "hindi-low-resource",
            "low-resource-to-hindi",
            "scheduled-all",
        ],
        default=None,
        help=(
            "Pair preset to run. Default 'requested' means Hindi->low-resource, "
            "low-resource->Hindi, plus all ordered scheduled-language pairs."
        ),
    )
    parser.add_argument(
        "--pairs",
        nargs="*",
        type=parse_pair,
        help="Explicit src-tgt pairs, e.g. hin-bho hindi-bhojpuri ben-mar.",
    )
    parser.add_argument("--missing", choices=["skip", "error"], default="skip")
    parser.add_argument("--allow-length-mismatch", action="store_true")
    parser.add_argument("--encoding", default="utf-8")
    parser.add_argument(
        "--ssf-api-path",
        help=(
            "Path to BhaashikSSFPyAPI source/package root. Stored in "
            "BHAASHIK_SSF_API_PATH for SSF-aware refinement code."
        ),
    )
    parser.add_argument("--concat-only", action="store_true")
    parser.add_argument("--tokenize-only", action="store_true")
    parser.add_argument(
        "--tokenizer",
        choices=TOKENIZER_CHOICES,
        default="indicnlp",
        help="Tokenizer for concatenated files before alignment (default: indicnlp)",
    )
    parser.add_argument("--refine-local-groups", action="store_true")
    parser.add_argument("--write-sym", action="store_true")

    parser.add_argument("--aligner", choices=ALIGNER_CHOICES, default="awesome")
    parser.add_argument("--awesome-model", default="bert-base-multilingual-cased")
    parser.add_argument("--cache-dir")
    parser.add_argument("--align-layer", type=int, default=8)
    parser.add_argument("--extraction", choices=["softmax", "entmax15"], default="softmax")
    parser.add_argument("--softmax-threshold", type=float, default=0.001)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--fast-align-bin")
    parser.add_argument("--fast-align-args", default="")
    parser.add_argument("--no-compute-scores", action="store_true")
    parser.add_argument(
        "--scoring-method",
        choices=["normalized_product", "geometric_mean", "average", "log_prob"],
        default="normalized_product",
    )
    return parser


def run(args: argparse.Namespace) -> int:
    data_root = Path(args.data_root)
    concat_root = Path(args.concat_root)
    output_root = Path(args.output_root)
    strict = not args.allow_length_mismatch

    if args.ssf_api_path:
        ssf_api_path = Path(args.ssf_api_path).expanduser()
        os.environ[SSF_API_ENV_VAR] = str(ssf_api_path)
        if not ssf_api_path.exists():
            print(
                f"[warn] --ssf-api-path does not exist: {ssf_api_path}",
                file=sys.stderr,
            )

    selected_pairs = list(iter_selected_pairs(args))
    if not selected_pairs:
        print("No language pairs selected", file=sys.stderr)
        return 1

    aligner = None if args.concat_only or args.tokenize_only else _make_aligner(args)
    processed = 0
    skipped = 0
    run_start = time.monotonic()

    for pair in selected_pairs:
        pair_dir = find_pair_dir(data_root, pair)
        audit = AuditRecorder(output_root / pair.name / "_audit.jsonl")
        stats = RunStats(pair=pair.name)
        pair_start = time.monotonic()

        if pair_dir is None:
            message = f"Missing pair directory for {pair.name}"
            if args.missing == "error":
                audit.record("missing-pair-directory", message, pair=pair.name)
                audit.write()
                return 1
            print(f"[skip] {message}")
            skipped += 1
            audit.record("missing-pair-directory", message, pair=pair.name)
            audit.write()
            continue

        print(f"[pair] {pair.name}: {pair_dir}")
        concat_pair_dir = concat_root / pair.name
        try:
            file_pairs = concatenate_pair_data(
                pair_dir,
                pair,
                concat_pair_dir,
                encoding=args.encoding,
                strict=strict,
                audit=audit,
                stats=stats,
            )
            if not file_pairs:
                skipped += 1
                audit.record("no-parallel-files", f"No parallel files found for {pair.name}")
                continue

            print(f"[concat] {pair.name}: {stats.files_concatenated} files")
            if args.concat_only:
                processed += 1
                continue

            tokenize_pair_data(
                file_pairs,
                pair,
                concat_pair_dir,
                tokenizer_choice=args.tokenizer,
                encoding=args.encoding,
                stats=stats,
            )
            print(f"[tokenize] {pair.name}: {stats.tokenized_source_lines} sentence pairs")

            if not args.concat_only and not args.tokenize_only:
                assert aligner is not None
                align_pair_files(
                    pair,
                    file_pairs,
                    concat_pair_dir,
                    output_root / pair.name,
                    aligner,
                    refine_local_groups=args.refine_local_groups,
                    write_sym=args.write_sym,
                    audit=audit,
                    stats=stats,
                )
                print(f"[done] {pair.name}: {stats.aligned_sentence_pairs} aligned")

            processed += 1
        except Exception as exc:
            stats.errors += 1
            audit.record("pair-error", str(exc), pair=pair.name)
            if strict:
                raise
        finally:
            stats.warnings += audit.count
            stats.elapsed_seconds = time.monotonic() - pair_start
            write_stats(output_root / pair.name / "_stats.json", stats)
            audit.write()

        elapsed = max(time.monotonic() - run_start, 0.001)
        done = processed + skipped
        if done:
            avg = elapsed / done
            remaining = max(len(selected_pairs) - done, 0) * avg
            print(f"[run-eta] about {remaining / 60:.1f} min remaining")

    print(f"[summary] processed={processed}, skipped={skipped}")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()
