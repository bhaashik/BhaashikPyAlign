from __future__ import annotations

import re
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[6]
_SAMPLE_INPUT = _REPO_ROOT / "input" / "hin-bho.A3.final"
_SAMPLE_OUTPUT = _REPO_ROOT / "output" / "hindi_bhojpuri.A3.final"
_README = _REPO_ROOT / "README.md"
_USAGE = _REPO_ROOT / "docs" / "legacy" / "USAGE.md"
_DJANGO_BRIDGE = _REPO_ROOT / "Django" / "web-host-bridge.toml"


def _core_import_status() -> tuple[bool, str]:
    try:
        from bhaashik.align import ALIGN_CLI_AVAILABLE, CORE_API_AVAILABLE, CORE_API_IMPORT_ERROR

        detail = f"bhaashik.align import ok (core_api_available={CORE_API_AVAILABLE}, cli_available={ALIGN_CLI_AVAILABLE})"
        if not CORE_API_AVAILABLE and CORE_API_IMPORT_ERROR:
            detail = f"{detail}; core_api_import_error={CORE_API_IMPORT_ERROR}"
        return True, detail
    except Exception as exc:  # pragma: no cover - exercised in Django env, not unit tests
        return False, f"{exc.__class__.__name__}: {exc}"


def _parse_a3_preview(path: Path, *, limit: int = 3) -> list[dict[str, object]]:
    if not path.exists():
        return []

    lines = path.read_text(encoding="utf-8").splitlines()
    previews: list[dict[str, object]] = []
    triplet: list[str] = []
    meta_pattern = re.compile(
        r"# Sentence pair \((?P<position>\d+)\) source length (?P<src>\d+) "
        r"target length (?P<tgt>\d+) alignment score : (?P<score>[eE0-9.+-]+)"
    )

    for line in lines:
        if not line.strip():
            continue
        triplet.append(line.rstrip())
        if len(triplet) != 3:
            continue
        meta_match = meta_pattern.match(triplet[0])
        if meta_match:
            previews.append(
                {
                    "sentence_pair_position": int(meta_match.group("position")),
                    "source_length": int(meta_match.group("src")),
                    "target_length": int(meta_match.group("tgt")),
                    "alignment_score": meta_match.group("score"),
                    "source_preview": triplet[1][:120],
                    "target_preview": triplet[2][:120],
                }
            )
        triplet = []
        if len(previews) >= limit:
            break

    return previews


def build_bridge_home_payload() -> dict[str, object]:
    core_api_ok, core_api_detail = _core_import_status()
    return {
        "bridge": "bhaashik.align.web.django",
        "web_host_role": "DjangoCoreExtensibleProject",
        "desktop_wrapper_owner": "BhaashikPyClient",
        "core_api_ok": core_api_ok,
        "core_api_detail": core_api_detail,
        "sample_assets": {
            "input_a3_final": str(_SAMPLE_INPUT),
            "output_a3_final": str(_SAMPLE_OUTPUT),
            "readme": str(_README),
            "usage": str(_USAGE),
            "bridge_manifest": str(_DJANGO_BRIDGE),
        },
    }


def build_sample_alignment_payload() -> dict[str, object]:
    return {
        "source_sentence": "the cat sat on mat",
        "target_sentence": "le chat assis sur le tapis",
        "alignment_pairs": [
            {"source_index": 0, "source_word": "the", "target_indices": [1], "target_words": ["le"]},
            {"source_index": 1, "source_word": "cat", "target_indices": [2], "target_words": ["chat"]},
            {"source_index": 2, "source_word": "sat", "target_indices": [3], "target_words": ["assis"]},
            {"source_index": 3, "source_word": "on", "target_indices": [4], "target_words": ["sur"]},
            {"source_index": 4, "source_word": "mat", "target_indices": [5, 6], "target_words": ["le", "tapis"]},
        ],
    }


def build_corpus_preview_payload() -> dict[str, object]:
    input_preview = _parse_a3_preview(_SAMPLE_INPUT)
    using_example = not input_preview
    if using_example:
        input_preview = _parse_a3_preview(Path(__file__).with_name("preview.a3"))
    output_preview = _parse_a3_preview(_SAMPLE_OUTPUT)
    fallback = not output_preview
    if fallback:
        output_preview = input_preview
    return {
        "using_example": using_example,
        "output_is_fallback": fallback,
        "input_a3_final_exists": _SAMPLE_INPUT.exists(),
        "output_a3_final_exists": _SAMPLE_OUTPUT.exists(),
        "input_sentence_pairs_preview": input_preview,
        "output_sentence_pairs_preview": output_preview,
        "input_preview_count": len(input_preview),
        "output_preview_count": len(output_preview),
    }


def build_bridge_page_context(
    *,
    max_input_pairs: int = 2,
    max_output_pairs: int = 2,
) -> dict[str, object]:
    overview = build_bridge_home_payload()
    sample_alignment = build_sample_alignment_payload()
    corpus_preview = build_corpus_preview_payload()
    return {
        "bridge": overview,
        "sample_alignment": sample_alignment,
        "corpus_preview": {
            **corpus_preview,
            "input_sentence_pairs_preview": list(corpus_preview["input_sentence_pairs_preview"])[:max_input_pairs],
            "output_sentence_pairs_preview": list(corpus_preview["output_sentence_pairs_preview"])[:max_output_pairs],
        },
        "routes": {
            "overview_json": "overview.json",
            "sample_alignment_json": "sample-alignment/",
            "corpus_preview_json": "corpus-preview/",
        },
    }
