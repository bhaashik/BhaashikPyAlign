"""
Example: CoNLL-U Format Support

Demonstrates reading, modifying, and writing CoNLL-U format files.
CoNLL-U is the standard format for Universal Dependencies treebanks.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from bhaashik_py_align import (
    CoNLLUToken,
    CoNLLUSentence,
    CoNLLUParser,
    CoNLLUWriter,
)


def example_create_sentence():
    """Example 1: Create a sentence from scratch."""
    print("=" * 70)
    print("Example 1: Create CoNLL-U Sentence from Scratch")
    print("=" * 70)

    # Create a sentence
    sentence = CoNLLUSentence()

    # Add metadata
    sentence.add_metadata('sent_id', '1')
    sentence.add_metadata('text', 'राम ने खाना खाया')

    # Add tokens
    tokens = [
        CoNLLUToken(
            id="1",
            form="राम",
            lemma="राम",
            upos="PROPN",
            xpos="NNP",
            feats="Case=Nom|Gender=Masc|Number=Sing",
            head="4",
            deprel="nsubj",
            deps="_",
            misc="_"
        ),
        CoNLLUToken(
            id="2",
            form="ने",
            lemma="ने",
            upos="ADP",
            xpos="PSP",
            feats="AdpType=Post",
            head="1",
            deprel="case",
            deps="_",
            misc="_"
        ),
        CoNLLUToken(
            id="3",
            form="खाना",
            lemma="खाना",
            upos="NOUN",
            xpos="NN",
            feats="Case=Nom|Gender=Masc|Number=Sing",
            head="4",
            deprel="obj",
            deps="_",
            misc="_"
        ),
        CoNLLUToken(
            id="4",
            form="खाया",
            lemma="खा",
            upos="VERB",
            xpos="VM",
            feats="Aspect=Perf|Gender=Masc|Number=Sing|VerbForm=Fin",
            head="0",
            deprel="root",
            deps="_",
            misc="_"
        ),
    ]

    for token in tokens:
        sentence.add_token(token)

    print(f"\nCreated sentence: {sentence.get_text()}")
    print(f"Number of tokens: {len(sentence)}")
    print("\nCoNLL-U format:")
    print(sentence.to_conllu_string())


def example_parse_file():
    """Example 2: Parse a CoNLL-U file."""
    print("\n" + "=" * 70)
    print("Example 2: Parse CoNLL-U File")
    print("=" * 70)

    # Create a sample CoNLL-U file
    sample_data = """# sent_id = 1
# text = राम आया
1\tराम\tराम\tPROPN\tNNP\tCase=Nom|Gender=Masc|Number=Sing\t2\tnsubj\t_\t_
2\tआया\tआ\tVERB\tVM\tAspect=Perf|Gender=Masc|Number=Sing|VerbForm=Fin\t0\troot\t_\t_

# sent_id = 2
# text = सीता गई
1\tसीता\tसीता\tPROPN\tNNP\tCase=Nom|Gender=Fem|Number=Sing\t2\tnsubj\t_\t_
2\tगई\tजा\tVERB\tVM\tAspect=Perf|Gender=Fem|Number=Sing|VerbForm=Fin\t0\troot\t_\t_

"""

    # Write to temporary file
    sample_file = Path("temp_example.conllu")
    sample_file.write_text(sample_data, encoding='utf-8')

    try:
        # Parse the file
        parser = CoNLLUParser()
        sentences = parser.parse_file(str(sample_file))

        print(f"\nParsed {len(sentences)} sentences from file")

        for i, sent in enumerate(sentences, 1):
            print(f"\nSentence {i}:")
            print(f"  ID: {sent.get_metadata('sent_id')}")
            print(f"  Text: {sent.get_text()}")
            print(f"  Tokens: {len(sent)}")

            # Show token details
            for token in sent.get_regular_tokens():
                print(f"    {token.id}. {token.form} ({token.upos})")

    finally:
        # Clean up
        if sample_file.exists():
            sample_file.unlink()


def example_modify_and_write():
    """Example 3: Parse, modify, and write back."""
    print("\n" + "=" * 70)
    print("Example 3: Modify and Write CoNLL-U")
    print("=" * 70)

    # Create sample data
    sample_data = """# sent_id = 1
# text = राम आया
1\tराम\tराम\tPROPN\tNNP\t_\t2\tnsubj\t_\t_
2\tआया\tआ\tVERB\tVM\t_\t0\troot\t_\t_

"""

    # Parse
    parser = CoNLLUParser()
    sentences = parser.parse_string(sample_data)

    print("Original sentence:")
    print(sentences[0].to_conllu_string())

    # Modify: Add morphological features
    sentences[0].tokens[0].feats = "Case=Nom|Gender=Masc|Number=Sing"
    sentences[0].tokens[1].feats = "Aspect=Perf|Gender=Masc|Number=Sing|VerbForm=Fin"

    # Add metadata
    sentences[0].add_metadata('lang', 'hi')
    sentences[0].add_metadata('source', 'example')

    print("\nModified sentence:")
    print(sentences[0].to_conllu_string())

    # Write to file
    output_file = Path("modified_example.conllu")
    CoNLLUWriter.write_file(sentences, str(output_file))
    print(f"\nWritten to: {output_file}")

    # Clean up
    if output_file.exists():
        output_file.unlink()


def example_multiword_tokens():
    """Example 4: Working with multiword tokens."""
    print("\n" + "=" * 70)
    print("Example 4: Multiword Tokens")
    print("=" * 70)

    # Create sentence with multiword token
    sentence = CoNLLUSentence()
    sentence.add_metadata('sent_id', '1')
    sentence.add_metadata('text', 'del')

    # Multiword token entry (Spanish: "del" = "de" + "el")
    multiword = CoNLLUToken(
        id="1-2",
        form="del",
        lemma="_",
        upos="_",
        xpos="_",
        feats="_",
        head="_",
        deprel="_",
        deps="_",
        misc="_"
    )

    # Individual tokens
    token1 = CoNLLUToken(
        id="1",
        form="de",
        lemma="de",
        upos="ADP",
        xpos="_",
        feats="_",
        head="3",
        deprel="case",
        deps="_",
        misc="_"
    )

    token2 = CoNLLUToken(
        id="2",
        form="el",
        lemma="el",
        upos="DET",
        xpos="_",
        feats="Gender=Masc|Number=Sing",
        head="3",
        deprel="det",
        deps="_",
        misc="_"
    )

    token3 = CoNLLUToken(
        id="3",
        form="libro",
        lemma="libro",
        upos="NOUN",
        xpos="_",
        feats="Gender=Masc|Number=Sing",
        head="0",
        deprel="root",
        deps="_",
        misc="_"
    )

    sentence.add_token(multiword)
    sentence.add_token(token1)
    sentence.add_token(token2)
    sentence.add_token(token3)

    print("\nSentence with multiword token:")
    print(sentence.to_conllu_string())

    print(f"\nTotal tokens in list: {len(sentence.tokens)}")
    print(f"Regular tokens only: {len(sentence.get_regular_tokens())}")

    # Check token types
    for token in sentence.tokens:
        if token.is_multiword():
            print(f"  {token.id}: {token.form} (multiword)")
        else:
            print(f"  {token.id}: {token.form} (regular)")


def example_query_tokens():
    """Example 5: Query and analyze tokens."""
    print("\n" + "=" * 70)
    print("Example 5: Query and Analyze Tokens")
    print("=" * 70)

    # Create sample sentence
    sample_data = """# sent_id = 1
# text = राम ने खाना खाया
1\tराम\tराम\tPROPN\tNNP\tCase=Nom|Gender=Masc|Number=Sing\t4\tnsubj\t_\t_
2\tने\tने\tADP\tPSP\tAdpType=Post\t1\tcase\t_\t_
3\tखाना\tखाना\tNOUN\tNN\tCase=Nom|Gender=Masc|Number=Sing\t4\tobj\t_\t_
4\tखाया\tखा\tVERB\tVM\tAspect=Perf|Gender=Masc|Number=Sing\t0\troot\t_\t_

"""

    parser = CoNLLUParser()
    sentences = parser.parse_string(sample_data)
    sentence = sentences[0]

    print(f"Sentence: {sentence.get_text()}\n")

    # Find root
    root_token = None
    for token in sentence.get_regular_tokens():
        if token.head == "0":
            root_token = token
            break

    if root_token:
        print(f"Root token: {root_token.form} ({root_token.upos})")

    # Find nouns
    print("\nNouns in sentence:")
    for token in sentence.get_regular_tokens():
        if token.upos == "NOUN" or token.upos == "PROPN":
            print(f"  {token.form} ({token.lemma}) - {token.deprel}")

    # Find verbs
    print("\nVerbs in sentence:")
    for token in sentence.get_regular_tokens():
        if token.upos == "VERB":
            print(f"  {token.form} ({token.lemma}) - {token.feats}")

    # Get token by ID
    print("\nGet token by ID:")
    token = sentence.get_token_by_numeric_id(1)
    if token:
        print(f"  Token 1: {token.form}")

    token = sentence.get_token_by_id("3")
    if token:
        print(f"  Token 3: {token.form}")


def main():
    """Run all examples."""
    print("BhaashikPyAlign - CoNLL-U Format Examples")
    print("=" * 70)

    example_create_sentence()
    example_parse_file()
    example_modify_and_write()
    example_multiword_tokens()
    example_query_tokens()

    print("\n" + "=" * 70)
    print("Examples complete!")
    print("=" * 70)
    print("\nFor more information:")
    print("  - CoNLL-U format: https://universaldependencies.org/format.html")
    print("  - Universal Dependencies: https://universaldependencies.org/")


if __name__ == "__main__":
    main()
