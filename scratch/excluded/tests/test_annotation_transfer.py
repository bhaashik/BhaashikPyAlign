"""
Tests for annotation transfer functionality.

Tests TransferConfig, AlignmentStrategy, and HeuristicTransfer.
"""

import pytest
from bhaashik_py_align import (
    TransferConfig,
    AlignmentStrategy,
    HeuristicTransfer,
    CoNLLUToken,
    CoNLLUSentence,
    WordAlignedSentenceStringPair,
)


class TestTransferConfig:
    """Tests for TransferConfig."""

    def test_default_config(self):
        """Test default configuration."""
        config = TransferConfig()

        assert config.transfer_lemma is True
        assert config.transfer_upos is True
        assert config.transfer_xpos is True
        assert config.transfer_feats is True
        assert config.transfer_deprel is True
        assert config.transfer_deps is False
        assert config.one_to_many_head_strategy == "distribute"
        assert config.many_to_one_priority == "content"
        assert config.default_upos == "X"
        assert config.default_deprel == "dep"

    def test_custom_config(self):
        """Test custom configuration."""
        config = TransferConfig(
            transfer_lemma=False,
            transfer_feats=False,
            many_to_one_priority="first"
        )

        assert config.transfer_lemma is False
        assert config.transfer_feats is False
        assert config.many_to_one_priority == "first"

    def test_invalid_strategy(self):
        """Test invalid strategy raises error."""
        with pytest.raises(ValueError):
            TransferConfig(one_to_many_head_strategy="invalid")

        with pytest.raises(ValueError):
            TransferConfig(many_to_one_priority="invalid")

    def test_config_copy(self):
        """Test creating config copy with changes."""
        config1 = TransferConfig()
        config2 = config1.copy(transfer_lemma=False, default_upos="NOUN")

        # Original unchanged
        assert config1.transfer_lemma is True
        assert config1.default_upos == "X"

        # Copy has changes
        assert config2.transfer_lemma is False
        assert config2.default_upos == "NOUN"
        # Other fields copied
        assert config2.transfer_upos is True


class TestAlignmentStrategy:
    """Tests for AlignmentStrategy enum."""

    def test_enum_values(self):
        """Test enum values."""
        assert AlignmentStrategy.DIRECT.value == "direct"
        assert AlignmentStrategy.ONE_TO_MANY.value == "one_to_many"
        assert AlignmentStrategy.MANY_TO_ONE.value == "many_to_one"
        assert AlignmentStrategy.UNALIGNED.value == "unaligned"

    def test_string_representation(self):
        """Test string representation."""
        assert str(AlignmentStrategy.DIRECT) == "direct"
        assert str(AlignmentStrategy.ONE_TO_MANY) == "one_to_many"

    def test_comparison(self):
        """Test strategy comparison."""
        strategy = AlignmentStrategy.DIRECT
        assert strategy == AlignmentStrategy.DIRECT
        assert strategy != AlignmentStrategy.ONE_TO_MANY


class TestHeuristicTransfer:
    """Tests for HeuristicTransfer engine."""

    @pytest.fixture
    def source_sentence(self):
        """Create sample source sentence with annotations."""
        sentence = CoNLLUSentence()
        sentence.add_metadata('sent_id', '1')
        sentence.add_metadata('text', 'राम आया')

        # राम (Ram) - PROPN, nsubj
        token1 = CoNLLUToken(
            id="1",
            form="राम",
            lemma="राम",
            upos="PROPN",
            xpos="NNP",
            feats="Case=Nom|Gender=Masc|Number=Sing",
            head="2",
            deprel="nsubj",
            deps="_",
            misc="_"
        )

        # आया (came) - VERB, root
        token2 = CoNLLUToken(
            id="2",
            form="आया",
            lemma="आ",
            upos="VERB",
            xpos="VM",
            feats="Aspect=Perf|Gender=Masc|Number=Sing",
            head="0",
            deprel="root",
            deps="_",
            misc="_"
        )

        sentence.add_token(token1)
        sentence.add_token(token2)
        return sentence

    @pytest.fixture
    def target_sentence_simple(self):
        """Create simple target sentence (unannotated)."""
        sentence = CoNLLUSentence()
        sentence.add_metadata('sent_id', '1')
        sentence.add_metadata('text', 'राम आइल')

        token1 = CoNLLUToken(
            id="1", form="राम", lemma="_", upos="_", xpos="_",
            feats="_", head="_", deprel="_", deps="_", misc="_"
        )
        token2 = CoNLLUToken(
            id="2", form="आइल", lemma="_", upos="_", xpos="_",
            feats="_", head="_", deprel="_", deps="_", misc="_"
        )

        sentence.add_token(token1)
        sentence.add_token(token2)
        return sentence

    @pytest.fixture
    def alignment_direct(self):
        """Create 1-to-1 alignment (राम→राम, आया→आइल)."""
        # Create alignment with GIZA++ format (0-based indices)
        metadata = "# Sentence pair (0) source length 2 target length 2 alignment score : 1.0"
        src_sentence = "राम आया"
        tgt_sentence = "राम ({ 0 }) आइल ({ 1 })"

        alignment = WordAlignedSentenceStringPair(
            metadata, src_sentence, tgt_sentence
        )
        return alignment

    def test_transfer_direct_alignment(self, source_sentence, target_sentence_simple, alignment_direct):
        """Test transfer with direct 1-to-1 alignment."""
        config = TransferConfig()
        transfer = HeuristicTransfer(config)

        transferred = transfer.transfer_sentence(
            source_sentence,
            target_sentence_simple,
            alignment_direct
        )

        # Check transferred annotations
        tokens = transferred.get_regular_tokens()
        assert len(tokens) == 2

        # First token (राम)
        assert tokens[0].form == "राम"
        assert tokens[0].upos == "PROPN"
        assert tokens[0].lemma == "राम"
        assert tokens[0].deprel == "nsubj"
        assert "Gender=Masc" in tokens[0].feats

        # Second token (आइल)
        assert tokens[1].form == "आइल"
        assert tokens[1].upos == "VERB"
        assert tokens[1].lemma == "आ"
        assert tokens[1].deprel == "root"

        # Check statistics
        stats = transfer.get_statistics()
        assert stats['total_sentences'] == 1
        assert stats['total_tokens'] == 2
        assert stats['direct_transfers'] == 2

    def test_transfer_with_unaligned_token(self):
        """Test transfer with unaligned token."""
        # Source: राम आया
        source = CoNLLUSentence()
        source.add_metadata('text', 'राम आया')
        source.add_token(CoNLLUToken(
            "1", "राम", "राम", "PROPN", "NNP", "_", "2", "nsubj", "_", "_"
        ))
        source.add_token(CoNLLUToken(
            "2", "आया", "आ", "VERB", "VM", "_", "0", "root", "_", "_"
        ))

        # Target: राम भी आइल (with "भी" also unaligned)
        target = CoNLLUSentence()
        target.add_metadata('text', 'राम भी आइल')
        target.add_token(CoNLLUToken(
            "1", "राम", "_", "_", "_", "_", "_", "_", "_", "_"
        ))
        target.add_token(CoNLLUToken(
            "2", "भी", "_", "_", "_", "_", "_", "_", "_", "_"
        ))
        target.add_token(CoNLLUToken(
            "3", "आइल", "_", "_", "_", "_", "_", "_", "_", "_"
        ))

        # Alignment: राम→राम, आया→आइल (भी unaligned)
        metadata = "# Sentence pair (0) source length 2 target length 3 alignment score : 1.0"
        src_sentence = "राम आया"
        tgt_sentence = "राम ({ 0 }) भी ({ }) आइल ({ 1 })"
        alignment = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

        config = TransferConfig(default_upos="PART")
        transfer = HeuristicTransfer(config)

        transferred = transfer.transfer_sentence(source, target, alignment)

        tokens = transferred.get_regular_tokens()
        assert len(tokens) == 3

        # राम - aligned
        assert tokens[0].upos == "PROPN"

        # भी - unaligned, should get default
        assert tokens[1].upos == "PART"
        assert tokens[1].deprel == "dep"

        # आइल - aligned
        assert tokens[2].upos == "VERB"

        # Check statistics
        stats = transfer.get_statistics()
        assert stats['unaligned'] == 1
        assert stats['direct_transfers'] == 2

    def test_transfer_one_to_many(self):
        """Test one-to-many transfer (1 source → 2 targets)."""
        # Source: राम खाया (Ram ate)
        source = CoNLLUSentence()
        source.add_metadata('text', 'राम खाया')
        source.add_token(CoNLLUToken(
            "1", "राम", "राम", "PROPN", "NNP", "_", "2", "nsubj", "_", "_"
        ))
        source.add_token(CoNLLUToken(
            "2", "खाया", "खा", "VERB", "VM", "Aspect=Perf", "0", "root", "_", "_"
        ))

        # Target: राम खा इस (Ram eat PAST) - खाया splits into खा + इस
        target = CoNLLUSentence()
        target.add_metadata('text', 'राम खा इस')
        target.add_token(CoNLLUToken("1", "राम", "_", "_", "_", "_", "_", "_", "_", "_"))
        target.add_token(CoNLLUToken("2", "खा", "_", "_", "_", "_", "_", "_", "_", "_"))
        target.add_token(CoNLLUToken("3", "इस", "_", "_", "_", "_", "_", "_", "_", "_"))

        # Alignment: राम→राम, खाया→{खा, इस}
        metadata = "# Sentence pair (0) source length 2 target length 3 alignment score : 1.0"
        src_sentence = "राम खाया"
        tgt_sentence = "राम ({ 0 }) खा ({ 1 }) इस ({ 1 })"
        alignment = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

        config = TransferConfig(one_to_many_head_strategy="first")
        transfer = HeuristicTransfer(config)

        transferred = transfer.transfer_sentence(source, target, alignment)

        tokens = transferred.get_regular_tokens()
        assert len(tokens) == 3

        # राम - direct transfer
        assert tokens[0].upos == "PROPN"

        # खा - first in one-to-many, gets main annotation
        assert tokens[1].upos == "VERB"
        assert tokens[1].lemma == "खा"

        # इस - second in one-to-many, might get modified deprel
        assert tokens[2].upos == "VERB"  # Copies from source

        # Check statistics
        stats = transfer.get_statistics()
        assert stats['one_to_many'] == 2
        assert stats['direct_transfers'] == 1

    def test_transfer_many_to_one(self):
        """Test many-to-one transfer (2 sources → 1 target)."""
        # Source: राम ने आया (Ram ERG came)
        source = CoNLLUSentence()
        source.add_metadata('text', 'राम ने आया')
        source.add_token(CoNLLUToken(
            "1", "राम", "राम", "PROPN", "NNP", "_", "3", "nsubj", "_", "_"
        ))
        source.add_token(CoNLLUToken(
            "2", "ने", "ने", "ADP", "PSP", "_", "1", "case", "_", "_"
        ))
        source.add_token(CoNLLUToken(
            "3", "आया", "आ", "VERB", "VM", "_", "0", "root", "_", "_"
        ))

        # Target: रामने आइल (Ramne came) - राम+ने contract to रामने
        target = CoNLLUSentence()
        target.add_metadata('text', 'रामने आइल')
        target.add_token(CoNLLUToken("1", "रामने", "_", "_", "_", "_", "_", "_", "_", "_"))
        target.add_token(CoNLLUToken("2", "आइल", "_", "_", "_", "_", "_", "_", "_", "_"))

        # Alignment: {राम, ने}→रामने, आया→आइल
        metadata = "# Sentence pair (0) source length 3 target length 2 alignment score : 1.0"
        src_sentence = "राम ने आया"
        tgt_sentence = "रामने ({ 0 1 }) आइल ({ 2 })"
        alignment = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

        config = TransferConfig(many_to_one_priority="content")
        transfer = HeuristicTransfer(config)

        transferred = transfer.transfer_sentence(source, target, alignment)

        tokens = transferred.get_regular_tokens()
        assert len(tokens) == 2

        # रामने - should get PROPN (content word priority)
        assert tokens[0].upos == "PROPN"
        assert tokens[0].lemma == "राम"

        # आइल - direct transfer
        assert tokens[1].upos == "VERB"

        # Check statistics
        stats = transfer.get_statistics()
        assert stats['many_to_one'] == 1
        assert stats['direct_transfers'] == 1

    def test_transfer_selective_annotations(self):
        """Test selective annotation transfer."""
        source = CoNLLUSentence()
        source.add_metadata('text', 'राम')
        source.add_token(CoNLLUToken(
            "1", "राम", "राम", "PROPN", "NNP",
            "Case=Nom|Gender=Masc", "0", "root", "_", "_"
        ))

        target = CoNLLUSentence()
        target.add_metadata('text', 'राम')
        target.add_token(CoNLLUToken(
            "1", "राम", "_", "_", "_", "_", "_", "_", "_", "_"
        ))

        metadata = "# Sentence pair (0) source length 1 target length 1 alignment score : 1.0"
        src_sentence = "राम"
        tgt_sentence = "राम ({ 0 })"
        alignment = WordAlignedSentenceStringPair(metadata, src_sentence, tgt_sentence)

        # Transfer only UPOS, not features
        config = TransferConfig(
            transfer_lemma=False,
            transfer_feats=False,
            transfer_xpos=False
        )
        transfer = HeuristicTransfer(config)

        transferred = transfer.transfer_sentence(source, target, alignment)

        token = transferred.get_regular_tokens()[0]

        # UPOS transferred
        assert token.upos == "PROPN"
        # Features NOT transferred
        assert token.feats == "_"
        # XPOS NOT transferred
        assert token.xpos == "_"
        # Lemma NOT transferred (kept original)
        assert token.lemma == "_"

    def test_statistics_tracking(self):
        """Test statistics tracking across multiple sentences."""
        source = CoNLLUSentence()
        source.add_metadata('text', 'राम')
        source.add_token(CoNLLUToken(
            "1", "राम", "राम", "PROPN", "NNP", "_", "0", "root", "_", "_"
        ))

        target = CoNLLUSentence()
        target.add_metadata('text', 'राम')
        target.add_token(CoNLLUToken(
            "1", "राम", "_", "_", "_", "_", "_", "_", "_", "_"
        ))

        metadata = "# Sentence pair (0) source length 1 target length 1 alignment score : 1.0"
        alignment = WordAlignedSentenceStringPair(
            metadata, "राम", "राम ({ 0 })"
        )

        transfer = HeuristicTransfer()

        # Transfer twice
        transfer.transfer_sentence(source, target, alignment)
        transfer.transfer_sentence(source, target, alignment)

        stats = transfer.get_statistics()
        assert stats['total_sentences'] == 2
        assert stats['total_tokens'] == 2
        assert stats['direct_transfers'] == 2

        # Reset statistics
        transfer.reset_statistics()
        stats = transfer.get_statistics()
        assert stats['total_sentences'] == 0
        assert stats['total_tokens'] == 0

    def test_dependency_head_transfer(self, source_sentence, target_sentence_simple, alignment_direct):
        """Test dependency head transfer and reattachment."""
        transfer = HeuristicTransfer()

        transferred = transfer.transfer_sentence(
            source_sentence,
            target_sentence_simple,
            alignment_direct
        )

        tokens = transferred.get_regular_tokens()

        # राम should depend on आइल (token 2)
        assert tokens[0].head == "2"
        assert tokens[0].deprel == "nsubj"

        # आइल should be root
        assert tokens[1].head == "0"
        assert tokens[1].deprel == "root"
