# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

BhaashikPyAlign is a Python API library for alignment of linguistic units based on parallel data, such as word alignment, using libraries such as awesome-align. This is a faithful Python port of the Java API BhaashikAlignmentAPI (located at `../BhaashikAlignmentAPI`).

**Primary Goals**:
1. Completely reproduce the structure and functionality of BhaashikAlignmentAPI in Python
2. Use object-oriented design, while maintaining Pythonic code
3. Extend with Python awesome-align library for performing word alignment
4. Serve as basis for Deep Learning models and React-based web frontends for manual alignment

**Target Use Cases**:
- Word alignment from parallel corpora
- Manual alignment correction tools (desktop or web-based)
- Automated alignment symmetrization pipelines
- Treebank development for Bhojpuri, Maithili, and Magahi languages

## Development Commands

### Setup (to be defined as project develops)
```bash
# Create conda environment
conda create -n bhaashik_py_align python=3.12
conda activate bhaashik_py_align

# Install dependencies (once requirements.txt is created)
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

### Testing (to be defined)
```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_alignment_data_structure.py

# Run with coverage
pytest --cov=bhaashik_py_align
```

### Code Quality (to be defined)
```bash
# Format code
black .

# Lint
pylint bhaashik_py_align/

# Type checking
mypy bhaashik_py_align/
```

## Architecture to Port from Java

The Python port should faithfully reproduce this Java architecture:

```
bhaashik/
├── dto/datastr/              # Core data structures
│   ├── AlignmentDataStructure       # Generic alignment container
│   ├── AlignmentBlock                # Simple alignment block extension
│   ├── WordAlignedSentenceStringPair # GIZA++ sentence pair implementation
│   ├── GIZAPPA3FinalFile            # GIZA++ file container
│   ├── ConcurrentLinkedHashMap      # Thread-safe ordered map
│   ├── Pair                          # Generic pair container
│   ├── AlignmentDSMetaData          # Metadata storage
│   ├── WrdAlignSenPairStrMetaData   # Sentence pair metadata
│   ├── SentencePairFactory          # Factory for creating sentence pairs
│   └── utils/                        # Function abstractions and utilities
│       ├── functions/                # Custom functional interfaces
│       │   ├── UnaryFunction
│       │   ├── BinaryFunction
│       │   └── TernaryFunction
│       └── AlignBlock*               # Alignment block utilities (parsing, writing, etc.)
└── utils/                    # Utility classes
    ├── GIZAPPUtils                  # GIZA++ symmetrization utilities
    ├── FileUtils                     # File I/O utilities
    └── JBhaashikMiscUtilsMain       # Miscellaneous utilities
```

### Core Data Structure: AlignmentDataStructure

The foundational generic thread-safe data structure representing alignments between two linguistic units. Uses four type parameters (in Java):
- `S`: Source linguistic unit type (e.g., String for words)
- `T`: Target linguistic unit type
- `U`: Source units container type (e.g., sentence string)
- `V`: Target units container type

**Key Features to Port**:
- Bidirectional alignment tracking (srcToTgt and tgtToSrc dictionaries)
- Thread-safe operations with locks/synchronization
- Support for merge, split, add, and remove operations on aligned units
- Property change events for GUI integration (consider using Observer pattern or callbacks)
- Automatic reindexing to maintain contiguous indices after modifications

**Python Implementation Notes**:
- Use `threading.Lock` or `threading.RLock` for thread safety
- Consider using `typing.Generic` for type parameters
- For property change events, consider using signals/slots or callback registration

### WordAlignedSentenceStringPair

Specialized AlignmentDataStructure for word-aligned sentence pairs. Must parse GIZA++ A3.final format:

**Format (3-line triplet)**:
```
# Sentence pair (N) source length X target length Y alignment score : Z
source word1 word2 word3 ...
target1 ({ src_idx1 src_idx2 }) target2 ({ src_idx3 }) ...
```

**Important Details**:
- Target indices are 1-based (1 is reserved for NULL alignments)
- Source indices are 0-based
- Must handle UTF-8 encoding for Indic languages

### GIZAPPA3FinalFile

Container for multiple WordAlignedSentenceStringPair objects. Reads/writes GIZA++ A3.final files with UTF-8 support.

**Python Implementation**:
- Use `collections.OrderedDict` or maintain insertion order (Python 3.7+ dicts are ordered)
- Consider `threading.Lock` for thread-safe operations if needed
- Ensure UTF-8 encoding for all file I/O

### GIZAPPUtils - Symmetrization

Main utility class providing GDFA (Grow-Diag-Final-And) symmetrization:

**Key Methods to Port**:
- `loadBiDirGIZAPPOutput()`: Load bidirectional GIZA++ alignment files
- `symmetrizeBiDirGIZAPPOutput()`: Perform bidirectional symmetrization
- `symmetrizeAlignmentIndicesGDFA()`: Implement GDFA heuristic:
  1. Start with intersection of source→target and target→source alignments
  2. Iteratively grow by adding neighbors (8 directions) from the union
  3. Final pass adds all remaining alignments from both directions
  4. Ensure consistent bidirectional alignments
- `saveData()`: Save symmetrized output to files

## Key Design Patterns to Maintain

1. **Bidirectional Alignment**: All alignments stored in both directions and kept synchronized
2. **Thread Safety**: Use locks/concurrent data structures (consider `threading` module)
3. **Property Change Observers**: Implement callback/observer pattern for GUI integration
4. **Factory Pattern**: Factory for creating sentence pairs
5. **Generic Type Parameters**: Use `typing.Generic` for flexible linguistic unit types
6. **Immutability Where Appropriate**: Symmetrization creates new objects rather than modifying originals

## GIZA++ File Format Details

The library expects GIZA++ A3.final format triplets:
```
# Sentence pair (N) source length X target length Y alignment score : Z
source word1 word2 word3 ...
target1 ({ src_idx1 src_idx2 }) target2 ({ src_idx3 }) ...
```

**Parsing Requirements**:
- Line 1: Metadata (sentence pair position, lengths, alignment score)
- Line 2: Space-separated source words
- Line 3: Target words with alignment indices in format `word ({ idx1 idx2 })`
- Handle NULL alignments (target index 1 is reserved)
- Support empty alignment sets: `word ({ })`

## Porting Guidelines

### Code Style
- Use object-oriented design matching the Java structure
- Write Pythonic code (use Python idioms where appropriate)
- Keep the port as faithful to the original as possible
- Use type hints (`typing` module) for clarity
- Follow PEP 8 style guide

### Package Structure
Replicate the Java package structure:
```
bhaashik_py_align/
├── __init__.py
├── dto/
│   ├── __init__.py
│   └── datastr/
│       ├── __init__.py
│       ├── alignment_data_structure.py
│       ├── alignment_block.py
│       ├── word_aligned_sentence_string_pair.py
│       ├── gizappa3_final_file.py
│       ├── concurrent_linked_hash_map.py
│       ├── pair.py
│       └── utils/
│           ├── __init__.py
│           └── functions/
│               ├── __init__.py
│               ├── unary_function.py
│               ├── binary_function.py
│               └── ternary_function.py
└── utils/
    ├── __init__.py
    ├── gizapp_utils.py
    └── file_utils.py
```

### Naming Conventions
- Convert Java camelCase to Python snake_case for functions/methods
- Keep class names in PascalCase
- Example: `getAlignedTargets()` → `get_aligned_targets()`
- Example: `WordAlignedSentenceStringPair` → `WordAlignedSentenceStringPair` (class name stays same)

### Java → Python Equivalents
- `ArrayList<T>` → `list[T]`
- `LinkedHashSet<T>` → `collections.OrderedDict` keys or maintain order in set
- `ConcurrentHashMap<K,V>` → `dict` with `threading.Lock`
- `ConcurrentSkipListSet<T>` → `sortedcontainers.SortedSet` with locks
- `PropertyChangeSupport` → Custom callback system or signals
- Lombok `@Getter/@Setter` → Python `@property` decorators

### Thread Safety
- Java's `synchronized` → Python's `threading.Lock` or `threading.RLock`
- Java's concurrent collections → Python collections + locks
- Consider using `threading.local()` for thread-local storage if needed

## Important Implementation Notes

- **NULL alignments**: GIZA++ format handles NULL alignments specially (target index 1 is reserved)
- **Index management**: The `reindex_alignments()` method must maintain contiguous indices after modifications
- **Immutability**: Symmetrization should create new sentence pair objects rather than modifying originals
- **UTF-8 encoding**: CRITICAL for Indic languages (Devanagari, etc.) - use `encoding='utf-8'` for all file I/O
- **0-based vs 1-based indexing**: Be careful with GIZA++ format conventions

## Future Extensions

Once the core port is complete, extend with:
1. **awesome-align integration**: Add Python-based word alignment using awesome-align library
2. **Deep Learning models**: Use as basis for DL models at various linguistic granularities
3. **React frontend**: Web-based manual alignment tool using this API as backend
4. **API endpoints**: REST API for alignment services

## Environment Notes

**JDK Preference**: Can use JDK from Windows 11 host instead of WSL2 Ubuntu 24.04 JDK when needed.

**WSL2 Considerations**:
- Running in WSL2 Ubuntu on Windows 11
- File paths use `/mnt/d/projects/Bhaashik/` format
- Ensure cross-platform path handling if code needs to run on both Windows and Linux

## Testing Strategy

When implementing tests:
1. Port the Java test cases from `AlignmentDataStructureTest.java`
2. Test GIZA++ file parsing with actual format examples
3. Test symmetrization algorithm with known inputs/outputs
4. Test thread safety with concurrent operations
5. Test UTF-8 handling with Indic language text
6. Test edge cases (empty alignments, NULL alignments, single-word sentences)

## Related Projects

- **BhaashikAlignmentAPI**: The Java source located at `../BhaashikAlignmentAPI`
- Refer to `../BhaashikAlignmentAPI/CLAUDE.md` for detailed Java architecture
- Refer to `../BhaashikAlignmentAPI/USAGE.md` for usage examples to replicate
