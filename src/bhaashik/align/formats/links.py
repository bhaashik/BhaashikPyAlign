"""Convert zero-based (source, target) Pharaoh links to EmbedAlign A3 coordinates."""

from ..core.align_pair import WordAlignedSentenceStringPair


def from_pharaoh(source, target, links, position=1, score=1.0):
    """A3 line 2 is the target. Line 3 starts with NULL then source tokens."""
    groups = [set() for _ in source]
    missing = set(range(1, len(target) + 1))
    for i, j in links:
        if not (0 <= i < len(source) and 0 <= j < len(target)):
            raise ValueError(f"Link {(i, j)} outside {len(source)} x {len(target)}")
        groups[i].add(j + 1)
        missing.discard(j + 1)

    header = (f"# Sentence pair ({position}) source length {len(source)} "
              f"target length {len(target)} alignment score : {score:.6f}")
    entries = []
    for token, indices in zip(["NULL", *source], [missing, *groups]):
        positions = " ".join(map(str, sorted(indices)))
        entries.append(f"{token} ({{ {positions} }})")
    return WordAlignedSentenceStringPair(header, " ".join(target), " ".join(entries))


def to_pharaoh(pair):
    """Decode an explicit-NULL A3 record, rejecting incompatible legacy layouts."""
    if pair.get_target_unit(1) != "NULL":
        raise ValueError("Expected an explicit NULL token in A3 line 3")
    links = set()
    for link in pair.get_aligned_indices_for_sentence_pair():
        i, j = link.second - 2, link.first - 1
        if not (-1 <= i < pair.src_sentence_length and 0 <= j < pair.tgt_sentence_length):
            raise ValueError(f"Invalid A3 coordinates {link}")
        if i >= 0:
            links.add((i, j))
    return sorted(links)
