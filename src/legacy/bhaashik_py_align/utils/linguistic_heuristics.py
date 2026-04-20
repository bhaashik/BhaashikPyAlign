"""
Linguistic heuristics for alignment refinement.

Individual heuristic functions that use syntactic and morphological
information from UD treebanks to improve word alignments.
"""

import logging
from collections import Counter
from typing import Set, List, Optional, Dict

from ..dto.datastr.word_aligned_sentence_string_pair import WordAlignedSentenceStringPair
from ..dto.datastr.pair import Pair

from .treebank_loader import SSFNode
from .ssf_alignment_mapper import SSFAlignmentMapper

logger = logging.getLogger(__name__)


def chunk_boundary_heuristic(
    alignment: WordAlignedSentenceStringPair,
    ssf_root: SSFNode,
    mapper: SSFAlignmentMapper,
    is_source: bool,
) -> Set[Pair]:
    """
    Heuristic 1: Chunk boundary alignment.

    Logic:
    - For each chunk (phrase node) in SSF tree:
      - If ANY leaf in chunk is aligned:
        - Try to align ALL unaligned leaves in same chunk
        - Use majority voting: align to most common target of siblings

    Example:
    SSF: (( NP  1.1|राम|NNP  1.2|ने|PSP ))
    - If राम (1.1) aligned to Bhojpuri word X
    - Then align ने (1.2) to same word X (postposition attaches to noun)

    Args:
        alignment: Current alignment pair
        ssf_root: SSF root node with tree structure
        mapper: Maps SSF node IDs to alignment indices
        is_source: True if processing source side, False for target

    Returns:
        Set of new alignment Pairs to add
    """
    new_alignments: Set[Pair] = set()

    # Get all phrase nodes (chunks)
    phrases = _get_all_phrases(ssf_root)

    for phrase in phrases:
        # Get all leaves in this chunk
        leaves = phrase.get_all_leaves()
        if not leaves:
            continue

        # Find which leaves are aligned
        aligned_leaves = []
        unaligned_leaves = []

        for leaf in leaves:
            align_idx = mapper.get_alignment_index(leaf.id)
            if align_idx is None:
                continue

            if is_source:
                # Check if source word is aligned
                targets = alignment.get_aligned_targets(align_idx)
                if targets and len(targets) > 0:
                    aligned_leaves.append((leaf, align_idx, targets))
                else:
                    unaligned_leaves.append((leaf, align_idx))
            else:
                # Check if target word is aligned
                sources = alignment.get_aligned_sources(align_idx)
                if sources and len(sources) > 0:
                    aligned_leaves.append((leaf, align_idx, sources))
                else:
                    unaligned_leaves.append((leaf, align_idx))

        # If no aligned leaves, skip this chunk
        if not aligned_leaves:
            continue

        # If all leaves already aligned, skip
        if not unaligned_leaves:
            continue

        # Majority voting: find most common target/source among aligned siblings
        if is_source:
            # Count target indices
            target_counter = Counter()
            for _, _, targets in aligned_leaves:
                for tgt_idx in targets:
                    target_counter[tgt_idx] += 1

            # Most common target
            if target_counter:
                most_common_target, _ = target_counter.most_common(1)[0]

                # Align unaligned leaves to most common target
                for _, src_idx in unaligned_leaves:
                    pair = Pair(src_idx, most_common_target)
                    new_alignments.add(pair)
                    logger.debug(f"Chunk boundary (src): aligning {src_idx} -> {most_common_target}")
        else:
            # Count source indices
            source_counter = Counter()
            for _, _, sources in aligned_leaves:
                for src_idx in sources:
                    source_counter[src_idx] += 1

            # Most common source
            if source_counter:
                most_common_source, _ = source_counter.most_common(1)[0]

                # Align unaligned leaves to most common source
                for _, tgt_idx in unaligned_leaves:
                    pair = Pair(most_common_source, tgt_idx)
                    new_alignments.add(pair)
                    logger.debug(f"Chunk boundary (tgt): aligning {most_common_source} -> {tgt_idx}")

    logger.debug(f"Chunk boundary heuristic: added {len(new_alignments)} alignments")
    return new_alignments


def head_dependent_heuristic(
    alignment: WordAlignedSentenceStringPair,
    ssf_root: SSFNode,
    mapper: SSFAlignmentMapper,
    is_source: bool,
) -> Set[Pair]:
    """
    Heuristic 2: Head-dependent propagation.

    Logic:
    - Extract head-dependent relations from drel attribute
    - If head is aligned:
      - Propagate alignment to unaligned dependents in same chunk
      - Consider dependency type (e.g., k1, k2, r6, etc.)

    Uses SSF feature: <fs drel='k1:1.1' ...> means dependent of 1.1 with relation k1

    Args:
        alignment: Current alignment pair
        ssf_root: SSF root node with tree structure
        mapper: Maps SSF node IDs to alignment indices
        is_source: True if processing source side, False for target

    Returns:
        Set of new alignment Pairs to add
    """
    new_alignments: Set[Pair] = set()

    # Build dependency graph from drel attributes
    dep_graph = _build_dependency_graph(ssf_root)

    # For each head-dependent pair
    for head_id, dependents in dep_graph.items():
        head_align_idx = mapper.get_alignment_index(head_id)
        if head_align_idx is None:
            continue

        # Check if head is aligned
        if is_source:
            head_targets = alignment.get_aligned_targets(head_align_idx)
            if not head_targets or len(head_targets) == 0:
                continue

            # Propagate to unaligned dependents
            for dep_id, dep_rel in dependents:
                dep_align_idx = mapper.get_alignment_index(dep_id)
                if dep_align_idx is None:
                    continue

                # Check if dependent is unaligned
                dep_targets = alignment.get_aligned_targets(dep_align_idx)
                if dep_targets and len(dep_targets) > 0:
                    continue  # Already aligned

                # Propagate head's alignments to dependent
                for tgt_idx in head_targets:
                    pair = Pair(dep_align_idx, tgt_idx)
                    new_alignments.add(pair)
                    logger.debug(f"Head-dependent (src): {head_id}→{dep_id} ({dep_rel}), "
                               f"aligning {dep_align_idx} -> {tgt_idx}")
        else:
            head_sources = alignment.get_aligned_sources(head_align_idx)
            if not head_sources or len(head_sources) == 0:
                continue

            # Propagate to unaligned dependents
            for dep_id, dep_rel in dependents:
                dep_align_idx = mapper.get_alignment_index(dep_id)
                if dep_align_idx is None:
                    continue

                # Check if dependent is unaligned
                dep_sources = alignment.get_aligned_sources(dep_align_idx)
                if dep_sources and len(dep_sources) > 0:
                    continue  # Already aligned

                # Propagate head's alignments to dependent
                for src_idx in head_sources:
                    pair = Pair(src_idx, dep_align_idx)
                    new_alignments.add(pair)
                    logger.debug(f"Head-dependent (tgt): {head_id}→{dep_id} ({dep_rel}), "
                               f"aligning {src_idx} -> {dep_align_idx}")

    logger.debug(f"Head-dependent heuristic: added {len(new_alignments)} alignments")
    return new_alignments


def postposition_attachment_heuristic(
    alignment: WordAlignedSentenceStringPair,
    ssf_root: SSFNode,
    mapper: SSFAlignmentMapper,
    is_source: bool,
) -> Set[Pair]:
    """
    Heuristic 3: Postposition attachment.

    Logic:
    - Find PSP (postposition) tags in SSF
    - Find their head nouns/pronouns (usually preceding sibling or drel parent)
    - If head is aligned but PSP is not:
      - Align PSP to same target as head
    - If target language is more synthetic, may not need separate alignment

    Args:
        alignment: Current alignment pair
        ssf_root: SSF root node with tree structure
        mapper: Maps SSF node IDs to alignment indices
        is_source: True if processing source side, False for target

    Returns:
        Set of new alignment Pairs to add
    """
    new_alignments: Set[Pair] = set()

    # Find all postpositions (PSP tag)
    postpositions = _find_nodes_by_pos(ssf_root, "PSP")

    for psp_node in postpositions:
        psp_align_idx = mapper.get_alignment_index(psp_node.id)
        if psp_align_idx is None:
            continue

        # Check if PSP is already aligned
        if is_source:
            psp_targets = alignment.get_aligned_targets(psp_align_idx)
            if psp_targets and len(psp_targets) > 0:
                continue  # Already aligned
        else:
            psp_sources = alignment.get_aligned_sources(psp_align_idx)
            if psp_sources and len(psp_sources) > 0:
                continue  # Already aligned

        # Find head noun/pronoun (preceding sibling or drel parent)
        head_node = _find_postposition_head(psp_node, ssf_root)
        if head_node is None:
            continue

        head_align_idx = mapper.get_alignment_index(head_node.id)
        if head_align_idx is None:
            continue

        # Get head's alignments
        if is_source:
            head_targets = alignment.get_aligned_targets(head_align_idx)
            if not head_targets or len(head_targets) == 0:
                continue

            # Attach PSP to same targets as head
            for tgt_idx in head_targets:
                pair = Pair(psp_align_idx, tgt_idx)
                new_alignments.add(pair)
                logger.debug(f"Postposition (src): PSP {psp_node.id} attached to head {head_node.id}, "
                           f"aligning {psp_align_idx} -> {tgt_idx}")
        else:
            head_sources = alignment.get_aligned_sources(head_align_idx)
            if not head_sources or len(head_sources) == 0:
                continue

            # Attach PSP to same sources as head
            for src_idx in head_sources:
                pair = Pair(src_idx, psp_align_idx)
                new_alignments.add(pair)
                logger.debug(f"Postposition (tgt): PSP {psp_node.id} attached to head {head_node.id}, "
                           f"aligning {src_idx} -> {psp_align_idx}")

    logger.debug(f"Postposition heuristic: added {len(new_alignments)} alignments")
    return new_alignments


def compound_word_heuristic(
    alignment: WordAlignedSentenceStringPair,
    ssf_root: SSFNode,
    mapper: SSFAlignmentMapper,
    is_source: bool,
) -> Set[Pair]:
    """
    Heuristic 4: Compound word handling.

    Logic:
    - Identify compound words (NNC, NNPC, JJC, etc. POS tags)
    - If any part of compound is aligned:
      - Align all parts to same target (many-to-one)
    - For multi-word expressions in chunks marked with compound relations

    Args:
        alignment: Current alignment pair
        ssf_root: SSF root node with tree structure
        mapper: Maps SSF node IDs to alignment indices
        is_source: True if processing source side, False for target

    Returns:
        Set of new alignment Pairs to add
    """
    new_alignments: Set[Pair] = set()

    # Compound POS tags
    COMPOUND_TAGS = {"NNC", "NNPC", "JJC", "RBC", "CCD", "QCC", "QTC", "PRPC", "XC"}

    # Find all compound words
    compound_nodes = []
    for pos_tag in COMPOUND_TAGS:
        nodes = _find_nodes_by_pos(ssf_root, pos_tag)
        compound_nodes.extend(nodes)

    # Group compounds by parent (siblings in same chunk)
    compound_groups = _group_siblings(compound_nodes)

    for group in compound_groups:
        # Find which parts are aligned
        aligned_parts = []
        unaligned_parts = []

        for node in group:
            align_idx = mapper.get_alignment_index(node.id)
            if align_idx is None:
                continue

            if is_source:
                targets = alignment.get_aligned_targets(align_idx)
                if targets and len(targets) > 0:
                    aligned_parts.append((node, align_idx, targets))
                else:
                    unaligned_parts.append((node, align_idx))
            else:
                sources = alignment.get_aligned_sources(align_idx)
                if sources and len(sources) > 0:
                    aligned_parts.append((node, align_idx, sources))
                else:
                    unaligned_parts.append((node, align_idx))

        # If no aligned parts, skip
        if not aligned_parts:
            continue

        # Collect all targets/sources from aligned parts
        if is_source:
            all_targets = set()
            for _, _, targets in aligned_parts:
                all_targets.update(targets)

            # Align unaligned parts to all collected targets
            for _, src_idx in unaligned_parts:
                for tgt_idx in all_targets:
                    pair = Pair(src_idx, tgt_idx)
                    new_alignments.add(pair)
                    logger.debug(f"Compound (src): aligning {src_idx} -> {tgt_idx}")
        else:
            all_sources = set()
            for _, _, sources in aligned_parts:
                all_sources.update(sources)

            # Align unaligned parts to all collected sources
            for _, tgt_idx in unaligned_parts:
                for src_idx in all_sources:
                    pair = Pair(src_idx, tgt_idx)
                    new_alignments.add(pair)
                    logger.debug(f"Compound (tgt): aligning {src_idx} -> {tgt_idx}")

    logger.debug(f"Compound heuristic: added {len(new_alignments)} alignments")
    return new_alignments


# ============================================================================
# Helper Functions
# ============================================================================

def _get_all_phrases(root: SSFNode) -> List[SSFNode]:
    """Get all phrase nodes (non-leaf nodes) from tree."""
    phrases = []

    def traverse(node):
        if node.is_phrase():
            phrases.append(node)
            for child in node.children:
                traverse(child)

    traverse(root)
    return phrases


def _build_dependency_graph(root: SSFNode) -> Dict[str, List[tuple]]:
    """
    Build dependency graph from drel attributes.

    Returns:
        Dict mapping head_id -> [(dependent_id, relation), ...]
    """
    graph: Dict[str, List[tuple]] = {}

    def traverse(node):
        if node.is_leaf():
            # Check for drel attribute
            if node.feature_structures:
                for fs in node.feature_structures.feature_structures:
                    drel = fs.get_attribute_value("drel")
                    if drel:
                        # Parse drel: "k1:1.1" means this node depends on 1.1 with relation k1
                        parts = drel.split(":")
                        if len(parts) == 2:
                            relation, head_id = parts
                            if head_id not in graph:
                                graph[head_id] = []
                            graph[head_id].append((node.id, relation))
        else:
            for child in node.children:
                traverse(child)

    traverse(root)
    return graph


def _find_nodes_by_pos(root: SSFNode, pos_tag: str) -> List[SSFNode]:
    """Find all leaf nodes with given POS tag."""
    matching = []

    def traverse(node):
        if node.is_leaf():
            if node.name == pos_tag:
                matching.append(node)
        else:
            for child in node.children:
                traverse(child)

    traverse(root)
    return matching


def _find_postposition_head(psp_node: SSFNode, root: SSFNode) -> Optional[SSFNode]:
    """
    Find head noun/pronoun for postposition.

    Strategy:
    1. Check drel attribute (explicit head)
    2. Find preceding sibling in same chunk
    3. Look for NN, NNP, PRP tags
    """
    # Strategy 1: Check drel
    if psp_node.feature_structures:
        for fs in psp_node.feature_structures.feature_structures:
            drel = fs.get_attribute_value("drel")
            if drel:
                parts = drel.split(":")
                if len(parts) == 2:
                    _, head_id = parts
                    # Find node with this ID
                    head = _find_node_by_id(root, head_id)
                    if head:
                        return head

    # Strategy 2: Find preceding sibling
    parent = psp_node.get_parent()
    if parent:
        psp_idx = -1
        for idx, child in enumerate(parent.children):
            if child.id == psp_node.id:
                psp_idx = idx
                break

        if psp_idx > 0:
            # Check preceding sibling
            prev_sibling = parent.children[psp_idx - 1]
            if prev_sibling.is_leaf() and prev_sibling.name in {"NN", "NNP", "PRP", "NNPC"}:
                return prev_sibling

    return None


def _find_node_by_id(root: SSFNode, node_id: str) -> Optional[SSFNode]:
    """Find node with given ID in tree."""
    if root.id == node_id:
        return root

    for child in root.children:
        result = _find_node_by_id(child, node_id)
        if result:
            return result

    return None


def _group_siblings(nodes: List[SSFNode]) -> List[List[SSFNode]]:
    """Group nodes by parent (siblings in same chunk)."""
    groups: Dict[Optional[SSFNode], List[SSFNode]] = {}

    for node in nodes:
        parent = node.get_parent()
        if parent not in groups:
            groups[parent] = []
        groups[parent].append(node)

    # Return only groups with 2+ nodes (compounds)
    return [group for group in groups.values() if len(group) >= 2]
