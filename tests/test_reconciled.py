"""Cross-branch checks. The standalone tests do not need a neural environment."""
from importlib import import_module
import pytest

from bhaashik.align.formats.links import from_pharaoh, to_pharaoh
from bhaashik.align.core.align_pair import WordAlignedSentenceStringPair


def test_old_paths_share_the_same_types():
    import bhaashik
    import bhaashik.align as align
    from bhaashik.dto.datastr.sent_pair import WordAlignedSentenceStringPair as old
    from bhaashik.align.word.aligner import WordAligner
    from bhaashik.utils.gizapp_utils import GIZAPPUtils
    assert old is WordAlignedSentenceStringPair is bhaashik.WordAlignedSentenceStringPair
    assert WordAligner is align.WordAligner
    assert GIZAPPUtils is align.GIZAPPUtils
    for name in bhaashik.__all__:
        assert getattr(bhaashik, name) is getattr(align, name)


@pytest.mark.parametrize("links", [[], [(0, 0)], [(1, 2), (1, 0), (0, 2)], [(0, 2), (1, 1)]])
def test_a3_coordinates(links):
    pair = from_pharaoh(["हम", "घरे"], ["घर", "मैं", "घर"], links, 7)
    lines = str(pair).splitlines()
    assert lines[1] == "घर मैं घर"
    assert lines[2].startswith("NULL ({")
    reloaded = WordAlignedSentenceStringPair(*lines)
    assert reloaded.sentence_pair_position == 7
    assert to_pharaoh(reloaded) == sorted(links)
    assert set(reloaded.get_aligned_sources(1)) == {1, 2, 3} - {j+1 for _, j in links}


def test_invalid_links_are_not_silently_dropped():
    with pytest.raises(ValueError):
        from_pharaoh(["a"], ["b"], [(0, -1)])


def test_embedalign_round_trip():
    pytest.importorskip("bilingual_embeddings")
    null = import_module("bilingual_embeddings.alignment.null_align")
    assert null.BHAASHIK_ALIGN_AVAILABLE
    links = [(0, 2), (1, 0), (1, 2)]
    src, tgt = ["हम", "घरे"], ["घर", "मैं", "घर"]
    pair = from_pharaoh(src, tgt, links)
    actual, n, m = null._a3_pair_to_pharaoh_pairs(pair)
    assert (sorted(actual), n, m) == (links, 2, 3)
    other = null.pharaoh_to_a3_sentence(src, tgt, links, sent_idx=1)
    assert to_pharaoh(other) == links


def test_local_embedalign_checkpoint(tmp_path):
    """Random tiny BERT weights exercise actual model I/O and inference offline."""
    pytest.importorskip("bilingual_embeddings")
    import torch
    from transformers import BertConfig, BertTokenizerFast, EncoderDecoderConfig, EncoderDecoderModel
    from bilingual_embeddings.alignment.dedicated_layer import AlignmentLayer
    from bhaashik.align.api import WordAligner, WordAlignmentModel

    vocab = tmp_path / "vocab.txt"
    vocab.write_text("[PAD]\n[UNK]\n[CLS]\n[SEP]\n[MASK]\na\nb\nc\n", encoding="utf8")
    tokenizer = BertTokenizerFast(vocab_file=str(vocab))
    tokenizer.save_pretrained(tmp_path)
    options = dict(vocab_size=len(tokenizer), hidden_size=8, num_hidden_layers=1,
                   num_attention_heads=2, intermediate_size=16)
    config = EncoderDecoderConfig.from_encoder_decoder_configs(BertConfig(**options), BertConfig(**options))
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(12)
        EncoderDecoderModel(config=config).save_pretrained(tmp_path)
        torch.save(AlignmentLayer(8, len(tokenizer)).state_dict(), tmp_path / "alignment_layer.pt")

    aligner = WordAligner(model=WordAlignmentModel.TRANSFORMER_ALIGN,
                          nmt_checkpoint=str(tmp_path), method="argmax", device="cpu")
    fwd, rev, sym = aligner.align_bidirectional("a b", "c b a", 3)
    assert to_pharaoh(fwd) == aligner._aligner.align_sentences_raw("a b", "c b a")
    assert len(to_pharaoh(fwd)) == 3
    assert len(to_pharaoh(rev)) == 2
    assert to_pharaoh(sym)


def test_legacy_symmetry_preserves_final_token_and_reverses_once():
    from bhaashik.align.api.aligner import _create_symmetrized_pair
    fwd = WordAlignedSentenceStringPair(
        "# Sentence pair (1) source length 2 target length 3 alignment score : 1",
        "a b", "x ({ }) y ({ 1 }) z ({ 0 })")
    rev = WordAlignedSentenceStringPair(
        "# Sentence pair (1) source length 3 target length 2 alignment score : 1",
        "x y z", "a ({ 2 }) b ({ 1 })")
    result = _create_symmetrized_pair(fwd, rev)
    assert result.get_target_unit(3) == "z"
    assert result.get_aligned_indices_for_sentence_pair() == fwd.get_aligned_indices_for_sentence_pair()


def test_editor_a3_exchange():
    import shutil
    import subprocess
    from pathlib import Path

    if not shutil.which("node"):
        pytest.skip("Node required for browser model check")
    null = pytest.importorskip("bilingual_embeddings.alignment.null_align")
    source, target = ["go", "go"], ["घर", "मैं", "घर"]
    links = [(0, 2), (1, 0)]
    for pair in (from_pharaoh(source, target, links),
                 null.pharaoh_to_a3_sentence(source, target, links, sent_idx=2)):
        result = subprocess.run(
            ["node", "--input-type=module", "-e", """
            import {parse,change,approvedA3} from "./src/bhaashik/align/review/model.mjs"
            import {readFileSync} from "node:fs"
            const p=parse(readFileSync(0,"utf8"))
            change(p,0,"Link","reviewer",{link:[1,2]})
            change(p,0,"Approve words","reviewer")
            process.stdout.write(approvedA3(parse(JSON.stringify(p))))
            """], cwd=Path(__file__).resolve().parents[1], input=str(pair),
            text=True, capture_output=True, check=True,
        )
        reloaded = WordAlignedSentenceStringPair(*result.stdout.splitlines())
        expected = links + [(1, 2)]
        assert to_pharaoh(reloaded) == expected
        actual, n, m = null._a3_pair_to_pharaoh_pairs(reloaded)
        assert (sorted(actual), n, m) == (expected, 2, 3)
        assert set(reloaded.get_aligned_sources(1)) == {2}
