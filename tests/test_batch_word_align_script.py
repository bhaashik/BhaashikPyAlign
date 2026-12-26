import importlib.util
import sys
from pathlib import Path


def _load_batch_script():
    script_path = Path(__file__).resolve().parents[1] / "scripts/current/batch_word_align.py"
    spec = importlib.util.spec_from_file_location("batch_word_align", script_path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_requested_preset_expands_expected_pair_count():
    module = _load_batch_script()

    pairs = module.expand_pair_presets(["requested"])
    names = {pair.name for pair in pairs}

    assert len(names) == 46
    assert "hin-bho" in names
    assert "bho-hin" in names
    assert "hin-mwr" in names
    assert "ben-mal" in names
    assert "mal-ben" in names


def test_hindi_low_resource_presets_are_directional():
    module = _load_batch_script()

    hindi_to_low = {pair.name for pair in module.expand_pair_presets(["hindi-low-resource"])}
    low_to_hindi = {
        pair.name for pair in module.expand_pair_presets(["low-resource-to-hindi"])
    }

    assert len(hindi_to_low) == 8
    assert len(low_to_hindi) == 8
    assert "hin-bho" in hindi_to_low
    assert "bho-hin" not in hindi_to_low
    assert "bho-hin" in low_to_hindi
    assert "hin-bho" not in low_to_hindi


def test_concat_walks_language_roots_and_writes_distinct_markers(tmp_path: Path):
    module = _load_batch_script()
    pair = module.PairSpec("hin", "bho")
    pair_dir = tmp_path / "data" / pair.name
    src_domain_dir = pair_dir / "Hindi" / "agriculture" / "set1"
    tgt_domain_dir = pair_dir / "Bhojpuri" / "agriculture" / "set1"
    src_domain_dir.mkdir(parents=True)
    tgt_domain_dir.mkdir(parents=True)
    (src_domain_dir / "sample").write_text(
        "राम ने खाया\nसीता गई\n",
        encoding="utf-8",
    )
    (tgt_domain_dir / "sample").write_text(
        "राम खइलन\nसीता गइल\n",
        encoding="utf-8",
    )
    audit = module.AuditRecorder(tmp_path / "audit.jsonl")
    stats = module.RunStats(pair=pair.name)

    file_pairs = module.concatenate_pair_data(
        pair_dir,
        pair,
        tmp_path / "concat" / pair.name,
        encoding="utf-8",
        strict=True,
        audit=audit,
        stats=stats,
    )

    assert len(file_pairs) == 1
    assert file_pairs[0].domain == "agriculture/set1"
    src_concat = (tmp_path / "concat" / pair.name / "hin-bho.hin").read_text(
        encoding="utf-8"
    )
    manifest = tmp_path / "concat" / pair.name / "hin-bho.manifest.json"

    assert module.DOMAIN_MARKER_PREFIX in src_concat
    assert module.FILE_MARKER_PREFIX in src_concat
    assert "राम ने खाया" in src_concat
    assert manifest.exists()
    assert stats.files_concatenated == 1
    assert stats.source_lines == 2


def test_parallel_file_matching_rewrites_language_code_in_filename(tmp_path: Path):
    module = _load_batch_script()
    pair = module.PairSpec("hin", "ben")
    pair_dir = tmp_path / "hin-ben"
    src_domain_dir = pair_dir / "hin" / "AGRICULTURE"
    tgt_domain_dir = pair_dir / "ben" / "AGRICULTURE"
    src_domain_dir.mkdir(parents=True)
    tgt_domain_dir.mkdir(parents=True)
    src_file = src_domain_dir / "mor-hin_agriculture_set6-pos-chunk-1-50-posn-name.conllu"
    tgt_file = tgt_domain_dir / "mor-ben_agriculture_set6-pos-chunk-1-50-posn-name.conllu"
    src_file.write_text("राम\n", encoding="utf-8")
    tgt_file.write_text("রাম\n", encoding="utf-8")
    audit = module.AuditRecorder(tmp_path / "audit.jsonl")

    files = module.find_parallel_files(pair_dir, pair, audit=audit)

    assert files == [
        (
            src_file,
            tgt_file,
            Path("AGRICULTURE/mor-hin_agriculture_set6-pos-chunk-1-50-posn-name.conllu"),
            Path("AGRICULTURE/mor-ben_agriculture_set6-pos-chunk-1-50-posn-name.conllu"),
        )
    ]
    assert audit.count == 0


def test_parallel_file_matching_allows_conllu_to_text_target(tmp_path: Path):
    module = _load_batch_script()
    pair = module.PairSpec("hin", "ben")
    pair_dir = tmp_path / "hin-ben"
    src_domain_dir = pair_dir / "hin" / "AGRICULTURE"
    tgt_domain_dir = pair_dir / "ben" / "AGRICULTURE"
    src_domain_dir.mkdir(parents=True)
    tgt_domain_dir.mkdir(parents=True)
    src_file = src_domain_dir / "mor-hin_agriculture_set6-pos-chunk-1-50-posn-name.conllu"
    tgt_file = tgt_domain_dir / "mor-hin_agriculture_set6-pos-chunk-1-50-posn-name.txt"
    src_file.write_text(
        "# sent_id = 1\n"
        "# text = राम आया\n"
        "1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_\n"
        "2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_\n",
        encoding="utf-8",
    )
    tgt_file.write_text("রাম এসেছে\n", encoding="utf-8")
    audit = module.AuditRecorder(tmp_path / "audit.jsonl")

    files = module.find_parallel_files(pair_dir, pair, audit=audit)

    assert files[0][0] == src_file
    assert files[0][1] == tgt_file
    assert audit.count == 0


def test_parallel_file_matching_prefers_source_conllu_over_sibling_text(tmp_path: Path):
    module = _load_batch_script()
    pair = module.PairSpec("hin", "ben")
    pair_dir = tmp_path / "hin-ben"
    src_domain_dir = pair_dir / "hin" / "AGRICULTURE"
    tgt_domain_dir = pair_dir / "ben" / "AGRICULTURE"
    src_domain_dir.mkdir(parents=True)
    tgt_domain_dir.mkdir(parents=True)
    src_conllu = src_domain_dir / "sample.conllu"
    src_txt = src_domain_dir / "sample.txt"
    tgt_txt = tgt_domain_dir / "sample.txt"
    src_conllu.write_text(
        "# text = राम आया\n"
        "1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_\n"
        "2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_\n",
        encoding="utf-8",
    )
    src_txt.write_text("राम आया\n", encoding="utf-8")
    tgt_txt.write_text("রাম এসেছে\n", encoding="utf-8")

    files = module.find_parallel_files(pair_dir, pair)

    assert files == [
        (
            src_conllu,
            tgt_txt,
            Path("AGRICULTURE/sample.conllu"),
            Path("AGRICULTURE/sample.txt"),
        )
    ]


def test_read_parallel_lines_converts_conllu_to_plain_text(tmp_path: Path):
    module = _load_batch_script()
    pair = module.PairSpec("hin", "ben")
    src_file = tmp_path / "src.conllu"
    tgt_file = tmp_path / "tgt.txt"
    src_file.write_text(
        "# sent_id = 1\n"
        "# text = राम आया\n"
        "1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_\n"
        "2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_\n\n"
        "# sent_id = 2\n"
        "1\tसीता\tसीता\tPROPN\tNNP\t_\t2\tnsubj\t_\t_\n"
        "2\tगई\tजा\tVERB\tVM\t_\t0\troot\t_\t_\n",
        encoding="utf-8",
    )
    tgt_file.write_text("রাম এসেছে\nসীতা গেছে\n", encoding="utf-8")
    audit = module.AuditRecorder(tmp_path / "audit.jsonl")

    src_lines, tgt_lines = module._read_parallel_lines(
        src_file,
        tgt_file,
        encoding="utf-8",
        strict=True,
        audit=audit,
        pair=pair,
    )

    assert src_lines == ["राम आया", "सीता गई"]
    assert tgt_lines == ["রাম এসেছে", "সীতা গেছে"]
    assert audit.count == 0


def test_tokenize_preserves_metadata_and_writes_lng_tok_files(tmp_path: Path):
    module = _load_batch_script()
    pair = module.PairSpec("hin", "bho")
    file_pair = module.FilePair(
        src_rel_path="domain/sample",
        tgt_rel_path="domain/sample",
        output_rel_path="domain/sample",
        domain="domain",
        src_lines=["राम ने खाया"],
        tgt_lines=["राम खइलन"],
    )
    stats = module.RunStats(pair=pair.name)

    module.tokenize_pair_data(
        [file_pair],
        pair,
        tmp_path,
        tokenizer_choice="whitespace",
        encoding="utf-8",
        stats=stats,
    )

    src_tok = (tmp_path / "hin-bho.hin.tok").read_text(encoding="utf-8")

    assert module.DOMAIN_MARKER_PREFIX in src_tok
    assert module.FILE_MARKER_PREFIX in src_tok
    assert "राम ने खाया" in src_tok
    assert file_pair.src_tok_lines == ["राम ने खाया"]
    assert stats.tokenized_source_lines == 1


def test_language_name_pair_normalizes_to_iso3():
    module = _load_batch_script()

    pair = module.parse_pair("Hindi-Bhojpuri")

    assert pair.src == "hin"
    assert pair.tgt == "bho"
    assert "hindi-bhojpuri" in module.candidate_pair_dir_names(pair)


def test_batch_parser_accepts_ssf_api_path(tmp_path: Path):
    module = _load_batch_script()
    parser = module.build_parser()

    args = parser.parse_args(
        [
            "--data-root",
            str(tmp_path / "data"),
            "--concat-root",
            str(tmp_path / "concat"),
            "--output-root",
            str(tmp_path / "out"),
            "--ssf-api-path",
            str(tmp_path / "BhaashikSSFPyAPI"),
            "--pairs",
            "hin-bho",
        ]
    )

    assert args.ssf_api_path == str(tmp_path / "BhaashikSSFPyAPI")
    assert args.aligner == "awesome"
    assert args.awesome_model == "bert-base-multilingual-cased"


def test_align_pair_files_streams_concatenated_outputs(tmp_path: Path, monkeypatch):
    module = _load_batch_script()
    pair = module.PairSpec("hin", "bho")

    class _FakeAlignedPair:
        src_sentence_length = 1
        tgt_sentence_length = 1

        def __init__(self, label: str) -> None:
            self.label = label

        def get_aligned_indices_for_sentence_pair(self):
            return {self.label}

        def write_sentence_pair(self, writer) -> None:
            writer.write(f"{self.label}\n")

    class _FakeAligner:
        def align_bidirectional(self, src_line, tgt_line, position):
            return (
                _FakeAlignedPair(f"fwd-{position}"),
                _FakeAlignedPair(f"bwd-{position}"),
                _FakeAlignedPair(f"sym-{position}"),
            )

    def fake_save_giza(path, pairs):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as writer:
            module._append_giza_pairs(writer, pairs)

    monkeypatch.setattr(module, "_save_giza", fake_save_giza)
    file_pairs = [
        module.FilePair(
            src_rel_path="domain/a.txt",
            tgt_rel_path="domain/a.txt",
            output_rel_path="domain/a.txt",
            domain="domain",
            src_lines=["a"],
            tgt_lines=["x"],
            src_tok_lines=["a"],
            tgt_tok_lines=["x"],
        ),
        module.FilePair(
            src_rel_path="domain/b.txt",
            tgt_rel_path="domain/b.txt",
            output_rel_path="domain/b.txt",
            domain="domain",
            src_lines=["b"],
            tgt_lines=["y"],
            src_tok_lines=["b"],
            tgt_tok_lines=["y"],
        ),
    ]
    stats = module.RunStats(pair=pair.name)
    audit = module.AuditRecorder(tmp_path / "audit.jsonl")

    module.align_pair_files(
        pair,
        file_pairs,
        tmp_path / "concat" / pair.name,
        tmp_path / "out" / pair.name,
        _FakeAligner(),
        refine_local_groups=False,
        write_sym=True,
        audit=audit,
        stats=stats,
    )

    assert (tmp_path / "concat" / pair.name / "hin-bho.tok.A3.final").read_text(
        encoding="utf-8"
    ) == "fwd-1\nfwd-2\n"
    assert (tmp_path / "concat" / pair.name / "bho-hin.tok.A3.final").read_text(
        encoding="utf-8"
    ) == "bwd-1\nbwd-2\n"
    assert (tmp_path / "concat" / pair.name / "hin-bho.sym.tok.A3.final").read_text(
        encoding="utf-8"
    ) == "sym-1\nsym-2\n"
    assert stats.aligned_sentence_pairs == 2
    assert stats.reconstructed_forward_files == 2
    assert stats.reconstructed_backward_files == 2
