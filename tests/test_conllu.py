"""
Tests for CoNLL-U format support.

Tests CoNLLUToken, CoNLLUSentence, CoNLLUParser, and CoNLLUWriter.
"""

import pytest
from pathlib import Path
from bhaashik_py_align import (
    CoNLLUToken,
    CoNLLUSentence,
    CoNLLUParser,
    CoNLLUWriter,
)


class TestCoNLLUToken:
    """Tests for CoNLLUToken."""

    def test_create_token(self):
        """Test creating a basic token."""
        token = CoNLLUToken(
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

        assert token.id == "1"
        assert token.form == "राम"
        assert token.upos == "PROPN"
        assert token.get_numeric_id() == 1

    def test_to_conllu_line(self):
        """Test converting token to CoNLL-U line."""
        token = CoNLLUToken(
            id="1",
            form="राम",
            lemma="राम",
            upos="PROPN",
            xpos="NNP",
            feats="_",
            head="2",
            deprel="nsubj",
            deps="_",
            misc="_"
        )

        expected = "1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_"
        assert token.to_conllu_line() == expected

    def test_from_conllu_line(self):
        """Test parsing token from CoNLL-U line."""
        line = "1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_"
        token = CoNLLUToken.from_conllu_line(line)

        assert token.id == "1"
        assert token.form == "राम"
        assert token.lemma == "राम"
        assert token.upos == "PROPN"
        assert token.xpos == "NNP"
        assert token.head == "2"
        assert token.deprel == "nsubj"

    def test_from_conllu_line_invalid(self):
        """Test parsing invalid line raises error."""
        line = "1\tराम\tराम\tPROPN"  # Only 4 fields, not 10
        with pytest.raises(ValueError):
            CoNLLUToken.from_conllu_line(line)

    def test_multiword_token(self):
        """Test multiword token detection."""
        token = CoNLLUToken("1-2", "राम", "_", "_", "_", "_", "_", "_", "_", "_")
        assert token.is_multiword()
        assert not token.is_empty_node()
        assert token.get_numeric_id() is None

    def test_empty_node(self):
        """Test empty node detection."""
        token = CoNLLUToken("2.1", "राम", "_", "_", "_", "_", "_", "_", "_", "_")
        assert not token.is_multiword()
        assert token.is_empty_node()
        assert token.get_numeric_id() is None

    def test_regular_token(self):
        """Test regular token (not multiword or empty)."""
        token = CoNLLUToken("1", "राम", "_", "_", "_", "_", "_", "_", "_", "_")
        assert not token.is_multiword()
        assert not token.is_empty_node()
        assert token.get_numeric_id() == 1


class TestCoNLLUSentence:
    """Tests for CoNLLUSentence."""

    def test_create_empty_sentence(self):
        """Test creating an empty sentence."""
        sentence = CoNLLUSentence()
        assert len(sentence.tokens) == 0
        assert len(sentence.metadata) == 0

    def test_add_token(self):
        """Test adding tokens to sentence."""
        sentence = CoNLLUSentence()
        token1 = CoNLLUToken("1", "राम", "राम", "PROPN", "NNP", "_", "2", "nsubj", "_", "_")
        token2 = CoNLLUToken("2", "आया", "आ", "VERB", "VM", "_", "0", "root", "_", "_")

        sentence.add_token(token1)
        sentence.add_token(token2)

        assert len(sentence.tokens) == 2
        assert sentence.tokens[0].form == "राम"
        assert sentence.tokens[1].form == "आया"

    def test_add_metadata(self):
        """Test adding metadata to sentence."""
        sentence = CoNLLUSentence()
        sentence.add_metadata('sent_id', '1')
        sentence.add_metadata('text', 'राम आया')

        assert sentence.get_metadata('sent_id') == '1'
        assert sentence.get_metadata('text') == 'राम आया'
        assert sentence.get_metadata('nonexistent', 'default') == 'default'

    def test_get_token_by_id(self):
        """Test getting token by ID."""
        sentence = CoNLLUSentence()
        token1 = CoNLLUToken("1", "राम", "राम", "PROPN", "NNP", "_", "2", "nsubj", "_", "_")
        token2 = CoNLLUToken("2", "आया", "आ", "VERB", "VM", "_", "0", "root", "_", "_")
        sentence.add_token(token1)
        sentence.add_token(token2)

        found = sentence.get_token_by_id("1")
        assert found is not None
        assert found.form == "राम"

        found = sentence.get_token_by_numeric_id(2)
        assert found is not None
        assert found.form == "आया"

    def test_get_regular_tokens(self):
        """Test getting only regular tokens."""
        sentence = CoNLLUSentence()
        token1 = CoNLLUToken("1-2", "राम", "_", "_", "_", "_", "_", "_", "_", "_")  # Multiword
        token2 = CoNLLUToken("1", "रा", "_", "_", "_", "_", "_", "_", "_", "_")
        token3 = CoNLLUToken("2", "म", "_", "_", "_", "_", "_", "_", "_", "_")
        sentence.add_token(token1)
        sentence.add_token(token2)
        sentence.add_token(token3)

        regular = sentence.get_regular_tokens()
        assert len(regular) == 2
        assert regular[0].form == "रा"
        assert regular[1].form == "म"

    def test_get_text(self):
        """Test getting sentence text."""
        sentence = CoNLLUSentence()
        sentence.add_metadata('text', 'राम आया')

        # Should get from metadata
        assert sentence.get_text() == 'राम आया'

        # Test reconstruction from tokens
        sentence2 = CoNLLUSentence()
        token1 = CoNLLUToken("1", "राम", "राम", "PROPN", "NNP", "_", "2", "nsubj", "_", "_")
        token2 = CoNLLUToken("2", "आया", "आ", "VERB", "VM", "_", "0", "root", "_", "_")
        sentence2.add_token(token1)
        sentence2.add_token(token2)

        assert sentence2.get_text() == "राम आया"

    def test_to_conllu_string(self):
        """Test converting sentence to CoNLL-U string."""
        sentence = CoNLLUSentence()
        sentence.add_metadata('sent_id', '1')
        sentence.add_metadata('text', 'राम आया')

        token1 = CoNLLUToken("1", "राम", "राम", "PROPN", "NNP", "_", "2", "nsubj", "_", "_")
        token2 = CoNLLUToken("2", "आया", "आ", "VERB", "VM", "_", "0", "root", "_", "_")
        sentence.add_token(token1)
        sentence.add_token(token2)

        result = sentence.to_conllu_string()

        assert "# sent_id = 1" in result
        assert "# text = राम आया" in result
        assert "1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_" in result
        assert "2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_" in result

    def test_len(self):
        """Test __len__ returns number of regular tokens."""
        sentence = CoNLLUSentence()
        token1 = CoNLLUToken("1-2", "राम", "_", "_", "_", "_", "_", "_", "_", "_")  # Multiword
        token2 = CoNLLUToken("1", "रा", "_", "_", "_", "_", "_", "_", "_", "_")
        token3 = CoNLLUToken("2", "म", "_", "_", "_", "_", "_", "_", "_", "_")
        sentence.add_token(token1)
        sentence.add_token(token2)
        sentence.add_token(token3)

        assert len(sentence) == 2  # Only regular tokens


class TestCoNLLUParser:
    """Tests for CoNLLUParser."""

    def test_parse_simple_string(self):
        """Test parsing simple CoNLL-U string."""
        conllu_text = """# sent_id = 1
# text = राम आया
1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_
2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_

"""
        parser = CoNLLUParser()
        sentences = parser.parse_string(conllu_text)

        assert len(sentences) == 1
        sentence = sentences[0]
        assert sentence.get_metadata('sent_id') == '1'
        assert sentence.get_metadata('text') == 'राम आया'
        assert len(sentence.get_regular_tokens()) == 2
        assert sentence.tokens[0].form == "राम"
        assert sentence.tokens[1].form == "आया"

    def test_parse_multiple_sentences(self):
        """Test parsing multiple sentences."""
        conllu_text = """# sent_id = 1
# text = राम आया
1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_
2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_

# sent_id = 2
# text = सीता गई
1\tसीता\tसीता\tPROPN\tNNP\t_\t2\tnsubj\t_\t_
2\tगई\tजा\tVERB\tVM\t_\t0\troot\t_\t_

"""
        parser = CoNLLUParser()
        sentences = parser.parse_string(conllu_text)

        assert len(sentences) == 2
        assert sentences[0].get_metadata('sent_id') == '1'
        assert sentences[1].get_metadata('sent_id') == '2'
        assert sentences[0].tokens[0].form == "राम"
        assert sentences[1].tokens[0].form == "सीता"

    def test_parse_file(self, tmp_path):
        """Test parsing CoNLL-U file."""
        # Create test file
        test_file = tmp_path / "test.conllu"
        conllu_text = """# sent_id = 1
# text = राम आया
1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_
2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_

"""
        test_file.write_text(conllu_text, encoding='utf-8')

        parser = CoNLLUParser()
        sentences = parser.parse_file(str(test_file))

        assert len(sentences) == 1
        assert sentences[0].get_metadata('sent_id') == '1'

    def test_parse_file_not_found(self):
        """Test parsing non-existent file raises error."""
        parser = CoNLLUParser()
        with pytest.raises(FileNotFoundError):
            parser.parse_file("nonexistent.conllu")

    def test_parse_with_multiword_tokens(self):
        """Test parsing with multiword tokens."""
        conllu_text = """# text = राम
1-2\tराम\t_\t_\t_\t_\t_\t_\t_\t_
1\tरा\tरा\tX\t_\t_\t2\tcompound\t_\t_
2\tम\tम\tX\t_\t_\t0\troot\t_\t_

"""
        parser = CoNLLUParser()
        sentences = parser.parse_string(conllu_text)

        assert len(sentences) == 1
        sentence = sentences[0]
        assert len(sentence.tokens) == 3  # Multiword + 2 regular
        assert sentence.tokens[0].is_multiword()
        assert len(sentence.get_regular_tokens()) == 2

    def test_get_sentence(self):
        """Test getting sentence by index."""
        conllu_text = """# sent_id = 1
1\tराम\tराम\tPROPN\tNNP\t_\t0\troot\t_\t_

# sent_id = 2
1\tसीता\tसीता\tPROPN\tNNP\t_\t0\troot\t_\t_

"""
        parser = CoNLLUParser()
        parser.parse_string(conllu_text)

        sentence = parser.get_sentence(0)
        assert sentence is not None
        assert sentence.get_metadata('sent_id') == '1'

        sentence = parser.get_sentence(1)
        assert sentence is not None
        assert sentence.get_metadata('sent_id') == '2'

        sentence = parser.get_sentence(99)
        assert sentence is None


class TestCoNLLUWriter:
    """Tests for CoNLLUWriter."""

    def test_write_file(self, tmp_path):
        """Test writing sentences to file."""
        # Create sentences
        sentence1 = CoNLLUSentence()
        sentence1.add_metadata('sent_id', '1')
        sentence1.add_metadata('text', 'राम आया')
        token1 = CoNLLUToken("1", "राम", "राम", "PROPN", "NNP", "_", "2", "nsubj", "_", "_")
        token2 = CoNLLUToken("2", "आया", "आ", "VERB", "VM", "_", "0", "root", "_", "_")
        sentence1.add_token(token1)
        sentence1.add_token(token2)

        sentence2 = CoNLLUSentence()
        sentence2.add_metadata('sent_id', '2')
        sentence2.add_metadata('text', 'सीता गई')
        token3 = CoNLLUToken("1", "सीता", "सीता", "PROPN", "NNP", "_", "2", "nsubj", "_", "_")
        token4 = CoNLLUToken("2", "गई", "जा", "VERB", "VM", "_", "0", "root", "_", "_")
        sentence2.add_token(token3)
        sentence2.add_token(token4)

        # Write to file
        output_file = tmp_path / "output.conllu"
        CoNLLUWriter.write_file([sentence1, sentence2], str(output_file))

        # Verify file exists and has content
        assert output_file.exists()
        content = output_file.read_text(encoding='utf-8')
        assert "# sent_id = 1" in content
        assert "# sent_id = 2" in content
        assert "राम" in content
        assert "सीता" in content

    def test_round_trip(self, tmp_path):
        """Test parse → write → parse produces same result."""
        # Create original sentences
        sentence1 = CoNLLUSentence()
        sentence1.add_metadata('sent_id', '1')
        sentence1.add_metadata('text', 'राम आया')
        token1 = CoNLLUToken("1", "राम", "राम", "PROPN", "NNP", "_", "2", "nsubj", "_", "_")
        token2 = CoNLLUToken("2", "आया", "आ", "VERB", "VM", "_", "0", "root", "_", "_")
        sentence1.add_token(token1)
        sentence1.add_token(token2)

        # Write
        output_file = tmp_path / "test.conllu"
        CoNLLUWriter.write_file([sentence1], str(output_file))

        # Parse back
        parser = CoNLLUParser()
        sentences = parser.parse_file(str(output_file))

        # Verify
        assert len(sentences) == 1
        sentence = sentences[0]
        assert sentence.get_metadata('sent_id') == '1'
        assert sentence.get_metadata('text') == 'राम आया'
        assert len(sentence.tokens) == 2
        assert sentence.tokens[0].form == "राम"
        assert sentence.tokens[0].upos == "PROPN"
        assert sentence.tokens[1].form == "आया"
        assert sentence.tokens[1].deprel == "root"

    def test_sentences_to_string(self):
        """Test converting sentences to string."""
        sentence = CoNLLUSentence()
        sentence.add_metadata('sent_id', '1')
        token = CoNLLUToken("1", "राम", "राम", "PROPN", "NNP", "_", "0", "root", "_", "_")
        sentence.add_token(token)

        result = CoNLLUWriter.sentences_to_string([sentence])

        assert "# sent_id = 1" in result
        assert "1\tराम\tराम\tPROPN\tNNP\t_\t0\troot\t_\t_" in result

    def test_write_sentence(self, tmp_path):
        """Test writing single sentence."""
        sentence = CoNLLUSentence()
        sentence.add_metadata('sent_id', '1')
        token = CoNLLUToken("1", "राम", "राम", "PROPN", "NNP", "_", "0", "root", "_", "_")
        sentence.add_token(token)

        output_file = tmp_path / "single.conllu"
        CoNLLUWriter.write_sentence(sentence, str(output_file))

        assert output_file.exists()
        parser = CoNLLUParser()
        sentences = parser.parse_file(str(output_file))
        assert len(sentences) == 1


class TestCoNLLUIntegration:
    """Integration tests for CoNLL-U functionality."""

    def test_complete_workflow(self, tmp_path):
        """Test complete parse → modify → write workflow."""
        # Create initial file
        input_file = tmp_path / "input.conllu"
        conllu_text = """# sent_id = 1
# text = राम आया
1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_
2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_

"""
        input_file.write_text(conllu_text, encoding='utf-8')

        # Parse
        parser = CoNLLUParser()
        sentences = parser.parse_file(str(input_file))

        # Modify
        sentences[0].add_metadata('modified', 'true')
        sentences[0].tokens[0].misc = 'Modified=Yes'

        # Write
        output_file = tmp_path / "output.conllu"
        CoNLLUWriter.write_file(sentences, str(output_file))

        # Verify modifications
        parser2 = CoNLLUParser()
        result_sentences = parser2.parse_file(str(output_file))

        assert len(result_sentences) == 1
        assert result_sentences[0].get_metadata('modified') == 'true'
        assert result_sentences[0].tokens[0].misc == 'Modified=Yes'
