from bhaashik_py_align.django_bridge.payloads import (
    build_bridge_home_payload,
    build_bridge_page_context,
    build_corpus_preview_payload,
    build_sample_alignment_payload,
)


def test_align_django_bridge_home_payload_exposes_bridge_metadata() -> None:
    payload = build_bridge_home_payload()

    assert payload["bridge"] == "bhaashik_py_align.django_bridge"
    assert payload["web_host_role"] == "DjangoCoreExtensibleProject"
    assert payload["desktop_wrapper_owner"] == "BhaashikPyClient"
    assert "sample_assets" in payload


def test_align_django_bridge_sample_alignment_payload_is_structured() -> None:
    payload = build_sample_alignment_payload()

    assert payload["source_sentence"] == "the cat sat on mat"
    assert len(payload["alignment_pairs"]) == 5


def test_align_django_bridge_corpus_preview_payload_is_structured() -> None:
    payload = build_corpus_preview_payload()

    assert "input_sentence_pairs_preview" in payload
    assert "output_sentence_pairs_preview" in payload
    assert payload["output_preview_count"] >= 1


def test_align_django_bridge_page_context_is_structured() -> None:
    context = build_bridge_page_context()

    assert context["bridge"]["bridge"] == "bhaashik_py_align.django_bridge"
    assert "sample_alignment" in context
    assert "corpus_preview" in context
    assert "routes" in context

