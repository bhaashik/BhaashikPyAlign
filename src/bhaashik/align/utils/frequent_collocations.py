"""Frequent word-group alignment extraction from GIZA++ A3.final files."""

from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator, Literal, Optional, Sequence

from bhaashik.align.core.align_pair import WordAlignedSentenceStringPair
from bhaashik.align.formats.giza import GIZAPPA3FinalFile

Direction = Literal["forward", "backward"]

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


@dataclass(frozen=True)
class AlignmentKey:
    pair: str
    source_text: str
    target_text: str
    relation_type: str


@dataclass
class FrequentAlignment:
    pair: str
    source_text: str
    target_text: str
    relation_type: str
    source_token_count: int
    target_token_count: int
    count_forward: int = 0
    count_backward: int = 0
    example_forward_files: set[str] = field(default_factory=set)
    example_backward_files: set[str] = field(default_factory=set)

    @property
    def total_count(self) -> int:
        return self.count_forward + self.count_backward

    @property
    def directions(self) -> str:
        values = []
        if self.count_forward:
            values.append("forward")
        if self.count_backward:
            values.append("backward")
        return "+".join(values)

    @property
    def bidirectional(self) -> bool:
        return self.count_forward > 0 and self.count_backward > 0


@dataclass
class PairFrequentAlignmentReport:
    pair: PairSpec
    threshold: int
    alignments: list[FrequentAlignment]
    files_read_forward: int = 0
    files_read_backward: int = 0
    sentence_pairs_forward: int = 0
    sentence_pairs_backward: int = 0

    @property
    def bidirectional_alignments(self) -> list[FrequentAlignment]:
        return [item for item in self.alignments if item.bidirectional]

    @property
    def direction_specific_alignments(self) -> list[FrequentAlignment]:
        return [item for item in self.alignments if not item.bidirectional]


def normalize_lang(value: str) -> str:
    key = value.strip().lower().replace("_", "-")
    return ALIAS_TO_ISO3.get(key, key)


def aliases_for(lang: str) -> tuple[str, ...]:
    return LANGUAGE_ALIASES.get(normalize_lang(lang), (normalize_lang(lang),))


def parse_pair(value: str) -> PairSpec:
    match = re.fullmatch(r"([A-Za-z0-9_-]+)-([A-Za-z0-9_-]+)", value.strip())
    if not match:
        raise ValueError(f"Invalid pair '{value}', expected src-tgt")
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


def relation_type(source_count: int, target_count: int) -> str:
    if source_count == 1 and target_count == 1:
        return "one-to-one"
    if source_count > 1 and target_count == 1:
        return "many-to-one"
    if source_count == 1 and target_count > 1:
        return "one-to-many"
    return "many-to-many"


def _token_texts(
    sentence_pair: WordAlignedSentenceStringPair,
    source_indices: Iterable[int],
    target_indices: Iterable[int],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    src_tokens = tuple(
        token
        for token in (sentence_pair.get_source_unit(index) for index in sorted(source_indices))
        if token
    )
    tgt_tokens = tuple(
        token
        for token in (sentence_pair.get_target_unit(index) for index in sorted(target_indices))
        if token
    )
    return src_tokens, tgt_tokens


def _component_indices(
    sentence_pair: WordAlignedSentenceStringPair,
) -> Iterator[tuple[set[int], set[int]]]:
    links = sentence_pair.get_aligned_indices_for_sentence_pair()
    src_to_tgt: dict[int, set[int]] = {}
    tgt_to_src: dict[int, set[int]] = {}
    for link in links:
        if sentence_pair.get_source_unit(link.first) is None:
            continue
        if sentence_pair.get_target_unit(link.second) is None:
            continue
        src_to_tgt.setdefault(link.first, set()).add(link.second)
        tgt_to_src.setdefault(link.second, set()).add(link.first)

    visited_src: set[int] = set()
    visited_tgt: set[int] = set()
    for start_src in sorted(src_to_tgt):
        if start_src in visited_src:
            continue

        src_component: set[int] = set()
        tgt_component: set[int] = set()
        src_stack = [start_src]
        tgt_stack: list[int] = []
        while src_stack or tgt_stack:
            while src_stack:
                src_index = src_stack.pop()
                if src_index in visited_src:
                    continue
                visited_src.add(src_index)
                src_component.add(src_index)
                for tgt_index in src_to_tgt.get(src_index, set()):
                    if tgt_index not in visited_tgt:
                        tgt_stack.append(tgt_index)

            while tgt_stack:
                tgt_index = tgt_stack.pop()
                if tgt_index in visited_tgt:
                    continue
                visited_tgt.add(tgt_index)
                tgt_component.add(tgt_index)
                for src_index in tgt_to_src.get(tgt_index, set()):
                    if src_index not in visited_src:
                        src_stack.append(src_index)

        if src_component and tgt_component:
            yield src_component, tgt_component


class FrequentCollocationExtractor:
    """Extract frequent aligned word or word-group translations from A3 files."""

    def __init__(self, threshold: int = 2) -> None:
        if threshold < 1:
            raise ValueError("threshold must be at least 1")
        self.threshold = threshold

    def extract_pair(
        self,
        pair: PairSpec,
        pair_output_dir: Path,
        *,
        direction: str = "both",
    ) -> PairFrequentAlignmentReport:
        if direction not in {"forward", "backward", "both"}:
            raise ValueError("direction must be one of: forward, backward, both")

        counter: Counter[AlignmentKey] = Counter()
        direction_counter: dict[Direction, Counter[AlignmentKey]] = {
            "forward": Counter(),
            "backward": Counter(),
        }
        examples: dict[tuple[AlignmentKey, Direction], set[str]] = {}
        files_read_forward = 0
        files_read_backward = 0
        sentence_pairs_forward = 0
        sentence_pairs_backward = 0

        if direction in {"forward", "both"}:
            forward_paths = list(self.iter_a3_paths(pair_output_dir / pair.name))
            files_read_forward = len(forward_paths)
            for path in forward_paths:
                for sentence_pair in self.iter_a3_sentence_pairs(path):
                    sentence_pairs_forward += 1
                    for key in self.extract_sentence_components(pair, sentence_pair, "forward"):
                        counter[key] += 1
                        direction_counter["forward"][key] += 1
                        examples.setdefault((key, "forward"), set()).add(str(path))

        if direction in {"backward", "both"}:
            backward_paths = list(self.iter_a3_paths(pair_output_dir / pair.reverse_name))
            files_read_backward = len(backward_paths)
            for path in backward_paths:
                for sentence_pair in self.iter_a3_sentence_pairs(path):
                    sentence_pairs_backward += 1
                    for key in self.extract_sentence_components(pair, sentence_pair, "backward"):
                        counter[key] += 1
                        direction_counter["backward"][key] += 1
                        examples.setdefault((key, "backward"), set()).add(str(path))

        merged: dict[AlignmentKey, FrequentAlignment] = {}
        for key, count in counter.items():
            if count < self.threshold:
                continue
            item = merged.setdefault(
                key,
                FrequentAlignment(
                    pair=key.pair,
                    source_text=key.source_text,
                    target_text=key.target_text,
                    relation_type=key.relation_type,
                    source_token_count=len(key.source_text.split()),
                    target_token_count=len(key.target_text.split()),
                ),
            )
            item.count_forward = direction_counter["forward"][key]
            item.count_backward = direction_counter["backward"][key]
            item.example_forward_files = examples.get((key, "forward"), set())
            item.example_backward_files = examples.get((key, "backward"), set())

        alignments = sorted(
            merged.values(),
            key=lambda item: (
                -item.total_count,
                item.relation_type,
                item.source_text,
                item.target_text,
            ),
        )
        return PairFrequentAlignmentReport(
            pair=pair,
            threshold=self.threshold,
            alignments=alignments,
            files_read_forward=files_read_forward,
            files_read_backward=files_read_backward,
            sentence_pairs_forward=sentence_pairs_forward,
            sentence_pairs_backward=sentence_pairs_backward,
        )

    def extract_all(
        self,
        output_root: Path,
        pairs: Sequence[PairSpec],
        *,
        direction: str = "both",
    ) -> list[PairFrequentAlignmentReport]:
        reports = []
        for pair in pairs:
            reports.append(
                self.extract_pair(pair, output_root / pair.name, direction=direction)
            )
        return reports

    def iter_direction_files(
        self,
        direction_dir: Path,
    ) -> Iterator[tuple[Path, WordAlignedSentenceStringPair]]:
        for path in self.iter_a3_paths(direction_dir):
            for sentence_pair in self.iter_a3_sentence_pairs(path):
                yield path, sentence_pair

    @staticmethod
    def iter_a3_paths(direction_dir: Path) -> Iterator[Path]:
        if not direction_dir.exists():
            return
        yield from sorted(direction_dir.rglob("*.A3.final"))

    @staticmethod
    def iter_a3_sentence_pairs(path: Path) -> Iterator[WordAlignedSentenceStringPair]:
        giza = GIZAPPA3FinalFile(str(path), "utf-8")
        if giza.read_file() != 0:
            return
        yield from giza.get_all_sentence_pairs().values()

    def extract_sentence_components(
        self,
        pair: PairSpec,
        sentence_pair: WordAlignedSentenceStringPair,
        direction: Direction,
    ) -> Iterator[AlignmentKey]:
        for src_indices, tgt_indices in _component_indices(sentence_pair):
            src_tokens, tgt_tokens = _token_texts(sentence_pair, src_indices, tgt_indices)
            if not src_tokens or not tgt_tokens:
                continue

            if direction == "backward":
                src_tokens, tgt_tokens = tgt_tokens, src_tokens

            source_text = " ".join(src_tokens)
            target_text = " ".join(tgt_tokens)
            yield AlignmentKey(
                pair=pair.name,
                source_text=source_text,
                target_text=target_text,
                relation_type=relation_type(len(src_tokens), len(tgt_tokens)),
            )

    def write_pair_outputs(
        self,
        report: PairFrequentAlignmentReport,
        output_dir: Path,
    ) -> None:
        pair_dir = output_dir / report.pair.name
        pair_dir.mkdir(parents=True, exist_ok=True)
        self.write_alignment_csv(pair_dir / "frequent_collocations.csv", report.alignments)
        self.write_alignment_csv(
            pair_dir / "bidirectional_collocations.csv",
            report.bidirectional_alignments,
        )
        self.write_alignment_csv(
            pair_dir / "direction_specific_collocations.csv",
            report.direction_specific_alignments,
        )
        self.write_report_markdown(pair_dir / "report.md", report)

    @staticmethod
    def write_alignment_csv(path: Path, alignments: Sequence[FrequentAlignment]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "pair",
                    "source_text",
                    "target_text",
                    "relation_type",
                    "source_token_count",
                    "target_token_count",
                    "count_forward",
                    "count_backward",
                    "total_count",
                    "directions",
                    "example_forward_files",
                    "example_backward_files",
                ],
            )
            writer.writeheader()
            for item in alignments:
                writer.writerow(
                    {
                        "pair": item.pair,
                        "source_text": item.source_text,
                        "target_text": item.target_text,
                        "relation_type": item.relation_type,
                        "source_token_count": item.source_token_count,
                        "target_token_count": item.target_token_count,
                        "count_forward": item.count_forward,
                        "count_backward": item.count_backward,
                        "total_count": item.total_count,
                        "directions": item.directions,
                        "example_forward_files": " | ".join(sorted(item.example_forward_files)[:5]),
                        "example_backward_files": " | ".join(sorted(item.example_backward_files)[:5]),
                    }
                )

    @staticmethod
    def write_report_markdown(path: Path, report: PairFrequentAlignmentReport) -> None:
        relation_counts = Counter(item.relation_type for item in report.alignments)
        lines = [
            f"# Frequent Collocations: {report.pair.name}",
            "",
            f"- Threshold: {report.threshold}",
            f"- Frequent alignments: {len(report.alignments)}",
            f"- Shared in both directions: {len(report.bidirectional_alignments)}",
            f"- Direction-specific: {len(report.direction_specific_alignments)}",
            f"- Forward A3 files parsed: {report.files_read_forward}",
            f"- Backward A3 files parsed: {report.files_read_backward}",
            f"- Forward sentence pairs parsed: {report.sentence_pairs_forward}",
            f"- Backward sentence pairs parsed: {report.sentence_pairs_backward}",
            "",
            "## Relation Types",
            "",
        ]
        for relation, count in sorted(relation_counts.items()):
            lines.append(f"- {relation}: {count}")
        lines.append("")
        path.write_text("\n".join(lines), encoding="utf-8")
