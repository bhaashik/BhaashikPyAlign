"""Comprehensive HDTB treebank bidirectional conversion verification.

Verifies CPG-SSF ↔ UD-CoNLL-U conversion on the complete Hindi HDTB treebank.

Command-line Usage:
    # Basic usage with default paths
    python -m bhaashik.ssf.scripts.verify_hdtb_conversion

    # With custom paths
    python -m bhaashik.ssf.scripts.verify_hdtb_conversion \
        --cpg-dir input/custom/Data \
        --ud-dir output/custom/UD \
        --output-dir output/custom/verification

    # Process more sentences for validation
    python -m bhaashik.ssf.scripts.verify_hdtb_conversion --max-sentences 500

    # Adjust fuzzy matching threshold
    python -m bhaashik.ssf.scripts.verify_hdtb_conversion --min-similarity 0.9

Programmatic Usage:
    from bhaashik.ssf.scripts.verify_hdtb_conversion import verify_complete_hdtb_treebank
    from pathlib import Path

    # Use default paths
    results = verify_complete_hdtb_treebank()

    # Custom paths
    results = verify_complete_hdtb_treebank(
        cpg_data_dir=Path("input/original/Data"),
        ud_data_dir=Path("output/original/UD_Hindi-HDTB"),
        max_sentences=500,
        verbose=True
    )

    # Access results
    print(f"Alignment rate: {results['alignment']['alignment_rate']:.2%}")
    print(f"CPG→UD accuracy: {results['cpg_to_ud']['accuracy']:.2%}")
    print(f"Output files: {results['output_files']}")

This script will:
1. Load all CPG-SSF files from input/original/Data (all domains)
2. Load UD-CoNLL-U files from output/original/UD_Hindi-HDTB
3. Align sentences based on text, transliteration, and ID
4. Perform bidirectional conversion verification
5. Report mismatches organized by domain and type
6. Save results to output directory including path mappings
"""

from pathlib import Path
import json
from collections import defaultdict
from datetime import datetime

from bhaashik.ssf.io import (
    SSFParser, SSFReader, SSFWriter, CoNLLUConverter,
    TreebankValidator, ContextAnalyzer, convert_and_validate
)
from bhaashik.ssf.io.sentence_aligner import SentenceAligner, AlignedSentencePair
from bhaashik.ssf.paths import get_project_root


class HDTBVerifier:
    """Verifies HDTB treebank bidirectional conversion."""

    def __init__(self, cpg_data_dir: Path, ud_data_dir: Path, output_dir: Path):
        """Initialize verifier.

        Args:
            cpg_data_dir: Directory containing CPG-SSF files (input/original/Data)
            ud_data_dir: Directory containing UD-CoNLL-U files (output/original/UD_Hindi-HDTB)
            output_dir: Directory for output reports and mismatches
        """
        self.cpg_data_dir = cpg_data_dir
        self.ud_data_dir = ud_data_dir
        self.output_dir = output_dir

        self.aligner = SentenceAligner()
        self.parser = SSFParser()
        self.converter = CoNLLUConverter()
        self.validator = TreebankValidator()

        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Configurable parameters
        self.max_sentences = 100  # Maximum sentences to process for validation
        self.min_similarity = 0.8  # Minimum similarity for fuzzy matching

        # Statistics
        self.stats = {
            'domains': {},
            'alignment': {},
            'cpg_to_ud': {},
            'ud_to_cpg': {},
            'overall': {}
        }

    def run_verification(self):
        """Run complete verification workflow."""
        print("=" * 80)
        print("HDTB TREEBANK BIDIRECTIONAL CONVERSION VERIFICATION")
        print("=" * 80)
        print()

        # Step 1: Load treebanks
        print("Step 1: Loading treebanks...")
        print("-" * 80)
        self._load_treebanks()

        # Step 2: Align sentences
        print("\nStep 2: Aligning sentences...")
        print("-" * 80)
        aligned_pairs = self._align_sentences()

        # Step 3: Verify CPG → UD conversion
        print("\nStep 3: Verifying CPG-SSF → UD-CoNLL-U conversion...")
        print("-" * 80)
        cpg_to_ud_mismatches = self._verify_cpg_to_ud(aligned_pairs)

        # Step 4: Verify UD → CPG conversion
        print("\nStep 4: Verifying UD-CoNLL-U → CPG-SSF conversion (lossy)...")
        print("-" * 80)
        ud_to_cpg_mismatches = self._verify_ud_to_cpg(aligned_pairs)

        # Step 5: Generate reports
        print("\nStep 5: Generating reports...")
        print("-" * 80)
        self._generate_reports(aligned_pairs, cpg_to_ud_mismatches, ud_to_cpg_mismatches)

        print("\n" + "=" * 80)
        print("VERIFICATION COMPLETE")
        print("=" * 80)
        self._print_summary()

    def _load_treebanks(self):
        """Load CPG-SSF and UD-CoNLL-U treebanks."""
        # Load CPG-SSF
        cpg_count = self.aligner.load_cpg_treebank(self.cpg_data_dir)
        print(f"  Loaded {cpg_count} CPG-SSF sentences from {self.cpg_data_dir}")

        # Get domain statistics
        domains = defaultdict(int)
        for metadata, _ in self.aligner.cpg_sentences.values():
            # Extract domain from file path
            parts = Path(metadata.source).parts
            if 'Data' in parts:
                domain_idx = parts.index('Data') + 1
                if domain_idx < len(parts):
                    domain = parts[domain_idx]
                    domains[domain] += 1

        self.stats['domains'] = dict(domains)
        print(f"  Found {len(domains)} domains: {', '.join(sorted(domains.keys()))}")

        # Load UD-CoNLL-U
        ud_files = list(self.ud_data_dir.glob('*.conllu'))
        ud_count = self.aligner.load_ud_treebank(ud_files)
        print(f"  Loaded {ud_count} UD-CoNLL-U sentences from {len(ud_files)} files")

    def _align_sentences(self) -> list:
        """Align sentences between CPG and UD."""
        aligned = self.aligner.align_sentences(min_similarity=self.min_similarity)

        alignment_stats = self.aligner.get_alignment_statistics(aligned)
        self.stats['alignment'] = alignment_stats

        print(f"  Total CPG sentences: {alignment_stats['total_cpg_sentences']}")
        print(f"  Total UD sentences: {alignment_stats['total_ud_sentences']}")
        print(f"  Aligned sentences: {alignment_stats['aligned_sentences']}")
        print(f"  Exact matches: {alignment_stats['exact_matches']}")
        print(f"  Fuzzy matches: {alignment_stats['fuzzy_matches']}")
        print(f"  Alignment rate: {100*alignment_stats['alignment_rate']:.2f}%")

        return aligned

    def _verify_cpg_to_ud(self, aligned_pairs: list) -> dict:
        """Verify CPG-SSF → UD-CoNLL-U conversion."""
        print("  Converting CPG-SSF to CoNLL-U and comparing with reference UD...")

        mismatches_by_domain = defaultdict(list)
        total_tokens = 0
        total_mismatches = 0

        # Process up to max_sentences for validation
        process_count = min(self.max_sentences, len(aligned_pairs))
        for pair in aligned_pairs[:process_count]:
            try:
                # Parse CPG-SSF
                cpg_tree = self.parser.parse_sentence(pair.cpg_content)

                # Convert to CoNLL-U
                converted_conllu = self.converter.to_conllu(cpg_tree, include_sentence_boundary=False)

                # Parse reference UD and converted
                ref_sentences = self.validator.load_conllu_file(self._write_temp(pair.ud_content))
                conv_sentences = self.validator.load_conllu_file(self._write_temp(converted_conllu))

                # Validate
                if ref_sentences and conv_sentences:
                    report = self.validator.validate(ref_sentences, conv_sentences)

                    total_tokens += report.total_tokens
                    total_mismatches += len(report.mismatches)

                    if report.mismatches:
                        # Extract domain
                        domain = self._extract_domain(pair.cpg_metadata.source)
                        mismatches_by_domain[domain].extend(report.mismatches)

            except Exception as e:
                print(f"  Warning: Failed to process sentence {pair.cpg_metadata.sent_id}: {e}")

        accuracy = 1.0 - (total_mismatches / total_tokens) if total_tokens > 0 else 1.0
        self.stats['cpg_to_ud'] = {
            'total_tokens': total_tokens,
            'total_mismatches': total_mismatches,
            'accuracy': accuracy,
            'sentences_processed': process_count
        }

        print(f"  Processed {process_count} aligned sentences")
        print(f"  Total tokens: {total_tokens}")
        print(f"  Total mismatches: {total_mismatches}")
        print(f"  Accuracy: {100*accuracy:.2f}%")

        return dict(mismatches_by_domain)

    def _verify_ud_to_cpg(self, aligned_pairs: list) -> dict:
        """Verify UD-CoNLL-U → CPG-SSF conversion (with expected information loss)."""
        print("  Converting UD-CoNLL-U to SSF and comparing with original CPG...")
        print("  Note: Some information loss is expected (CPG is more fine-grained)")

        # This is trickier because CPG → UD is lossy
        # We'll convert UD → SSF and then back to UD to check round-trip stability

        mismatches_by_domain = defaultdict(list)
        round_trip_errors = 0

        # Process up to max_sentences for validation
        process_count = min(self.max_sentences, len(aligned_pairs))
        for pair in aligned_pairs[:process_count]:
            try:
                # Parse UD
                ud_sentences = self.validator.load_conllu_file(self._write_temp(pair.ud_content))

                if ud_sentences:
                    ud_sent = ud_sentences[0]

                    # Convert UD → SSF → UD (round-trip test)
                    ssf_tree = self.converter.from_conllu(pair.ud_content)
                    reconverted_conllu = self.converter.to_conllu(ssf_tree, include_sentence_boundary=False)

                    reconverted_sentences = self.validator.load_conllu_file(self._write_temp(reconverted_conllu))

                    if reconverted_sentences:
                        # Check if round-trip is stable
                        report = self.validator.validate([ud_sent], reconverted_sentences)

                        if report.mismatches:
                            round_trip_errors += 1
                            domain = self._extract_domain(pair.cpg_metadata.source)
                            mismatches_by_domain[domain].extend(report.mismatches)

            except Exception as e:
                print(f"  Warning: Failed round-trip test for {pair.ud_metadata.sent_id}: {e}")

        self.stats['ud_to_cpg'] = {
            'round_trip_errors': round_trip_errors,
            'tested_sentences': process_count
        }

        print(f"  Round-trip errors: {round_trip_errors}/{process_count}")

        return dict(mismatches_by_domain)

    def _extract_domain(self, file_path: str) -> str:
        """Extract domain name from file path."""
        parts = Path(file_path).parts
        if 'Data' in parts:
            domain_idx = parts.index('Data') + 1
            if domain_idx < len(parts):
                return parts[domain_idx]
        return "unknown"

    def _write_temp(self, content: str) -> str:
        """Write content to temporary file and return path."""
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.conllu', encoding='utf-8') as f:
            f.write(content)
            return f.name

    def _write_path_mappings(self, aligned_pairs, json_file, csv_file):
        """Write path mappings for aligned sentences.

        Saves mappings showing correspondence between CPG and UD files:
        - CPG: directory, filename, sentence id
        - UD: filename, sentence id
        - Similarity score and alignment method
        """
        import csv

        # Prepare mapping data
        mappings = []
        for pair in aligned_pairs:
            cpg_path = Path(pair.cpg_metadata.source)
            ud_path = Path(pair.ud_metadata.source)

            # Extract CPG directory (domain)
            domain = self._extract_domain(str(cpg_path))

            mapping = {
                'cpg_domain': domain,
                'cpg_directory': str(cpg_path.parent),
                'cpg_filename': cpg_path.name,
                'cpg_sentence_id': pair.cpg_metadata.sent_id,
                'ud_filename': ud_path.name,
                'ud_sentence_id': pair.ud_metadata.sent_id,
                'similarity_score': pair.similarity,
                'aligned_by': pair.aligned_by,
                'cpg_text': pair.cpg_metadata.text[:100],  # First 100 chars
                'ud_text': pair.ud_metadata.text[:100]
            }
            mappings.append(mapping)

        # Write JSON
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(mappings, f, indent=2, ensure_ascii=False)

        # Write CSV
        if mappings:
            fieldnames = [
                'cpg_domain', 'cpg_directory', 'cpg_filename', 'cpg_sentence_id',
                'ud_filename', 'ud_sentence_id',
                'similarity_score', 'aligned_by',
                'cpg_text', 'ud_text'
            ]
            with open(csv_file, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(mappings)

    def _generate_reports(self, aligned_pairs, cpg_to_ud_mismatches, ud_to_cpg_mismatches):
        """Generate comprehensive reports."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # 1. Path mappings (JSON and CSV)
        path_mapping_json = self.output_dir / f"path_mappings_{timestamp}.json"
        path_mapping_csv = self.output_dir / f"path_mappings_{timestamp}.csv"
        self._write_path_mappings(aligned_pairs, path_mapping_json, path_mapping_csv)
        print(f"  ✓ Path mappings (JSON): {path_mapping_json}")
        print(f"  ✓ Path mappings (CSV): {path_mapping_csv}")

        # 2. Alignment report
        alignment_file = self.output_dir / f"alignment_report_{timestamp}.txt"
        self._write_alignment_report(aligned_pairs, alignment_file)
        print(f"  ✓ Alignment report: {alignment_file}")

        # 3. CPG → UD mismatches
        cpg_ud_file = self.output_dir / f"cpg_to_ud_mismatches_{timestamp}.json"
        self._write_mismatch_json(cpg_to_ud_mismatches, cpg_ud_file)
        print(f"  ✓ CPG→UD mismatches: {cpg_ud_file}")

        # 4. UD → CPG mismatches
        ud_cpg_file = self.output_dir / f"ud_to_cpg_mismatches_{timestamp}.json"
        self._write_mismatch_json(ud_to_cpg_mismatches, ud_cpg_file)
        print(f"  ✓ UD→CPG mismatches: {ud_cpg_file}")

        # 5. Summary statistics
        stats_file = self.output_dir / f"verification_stats_{timestamp}.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(self.stats, f, indent=2, ensure_ascii=False)
        print(f"  ✓ Statistics: {stats_file}")

    def _write_alignment_report(self, aligned_pairs, output_file):
        """Write alignment report."""
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("SENTENCE ALIGNMENT REPORT\n")
            f.write("=" * 80 + "\n\n")

            f.write(f"Total aligned pairs: {len(aligned_pairs)}\n\n")

            for i, pair in enumerate(aligned_pairs[:20], 1):  # Show first 20
                f.write(f"{i}. Sentence ID: {pair.cpg_metadata.sent_id}\n")
                f.write(f"   CPG text: {pair.cpg_metadata.text}\n")
                f.write(f"   UD text:  {pair.ud_metadata.text}\n")
                f.write(f"   Similarity: {pair.similarity:.3f}\n")
                f.write(f"   Aligned by: {pair.aligned_by}\n\n")

    def _write_mismatch_json(self, mismatches_by_domain, output_file):
        """Write mismatches as JSON."""
        # Convert to serializable format
        data = {}
        for domain, mismatches in mismatches_by_domain.items():
            data[domain] = [
                {
                    'sentence_id': m.sentence_id,
                    'token_id': m.token_id,
                    'form': m.form,
                    'type': m.mismatch_type.value,
                    'expected': m.expected_value,
                    'actual': m.actual_value
                }
                for m in mismatches
            ]

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _print_summary(self):
        """Print verification summary."""
        print(f"\nResults saved to: {self.output_dir}")
        print(f"\nOverall Statistics:")
        print(f"  Domains processed: {len(self.stats['domains'])}")
        print(f"  Total aligned sentences: {self.stats['alignment']['aligned_sentences']}")
        print(f"  CPG→UD accuracy: {100*self.stats['cpg_to_ud']['accuracy']:.2f}%")
        print(f"  UD→CPG round-trip errors: {self.stats['ud_to_cpg']['round_trip_errors']}")


def verify_complete_hdtb_treebank(
    cpg_data_dir: Path = None,
    ud_data_dir: Path = None,
    output_dir: Path = None,
    project_root: Path = None,
    max_sentences: int = None,
    min_similarity: float = 0.8,
    verbose: bool = True
) -> dict:
    """Verify complete HDTB treebank bidirectional conversion.

    This is the main high-level function that processes the entire HDTB dataset:
    1. Loads all CPG-SSF files from domain subdirectories
    2. Loads all UD-CoNLL-U files (.conllu)
    3. Aligns sentences based on text, transliteration, and ID
    4. Performs CPG→UD conversion and validates against reference
    5. Tests round-trip stability (UD→SSF→UD)
    6. Generates comprehensive reports and statistics

    Args:
        cpg_data_dir: Directory containing CPG-SSF files (default: input/original/Data)
        ud_data_dir: Directory containing UD-CoNLL-U files (default: output/original/UD_Hindi-HDTB)
        output_dir: Directory for output reports (default: output/verification)
        project_root: Project root directory (default: script's parent directory)
        max_sentences: Maximum sentences to process for validation (default: 100)
        min_similarity: Minimum similarity for fuzzy matching (default: 0.8)
        verbose: Print progress messages (default: True)

    Returns:
        dict: Statistics and results with keys:
            - 'domains': Sentence counts by domain
            - 'alignment': Alignment statistics
            - 'cpg_to_ud': CPG→UD conversion accuracy
            - 'ud_to_cpg': Round-trip validation results
            - 'overall': Overall summary
            - 'output_files': Paths to generated files

    Example:
        >>> # Use default paths
        >>> results = verify_complete_hdtb_treebank()
        >>> print(f"Alignment rate: {results['alignment']['alignment_rate']:.2%}")
        >>> print(f"CPG→UD accuracy: {results['cpg_to_ud']['accuracy']:.2%}")

        >>> # Custom paths
        >>> results = verify_complete_hdtb_treebank(
        ...     cpg_data_dir=Path("my_cpg_data"),
        ...     ud_data_dir=Path("my_ud_data"),
        ...     max_sentences=500
        ... )

        >>> # Process specific domains
        >>> from pathlib import Path
        >>> results = verify_complete_hdtb_treebank(
        ...     cpg_data_dir=Path("input/original/Data/AGRICULTURE"),
        ...     verbose=True
        ... )
    """
    # Set default paths if not provided
    if project_root is None:
        project_root = get_project_root()

    if cpg_data_dir is None:
        cpg_data_dir = project_root / "input" / "original" / "Data"
    else:
        cpg_data_dir = Path(cpg_data_dir)

    if ud_data_dir is None:
        ud_data_dir = project_root / "output" / "original" / "UD_Hindi-HDTB"
    else:
        ud_data_dir = Path(ud_data_dir)

    if output_dir is None:
        output_dir = project_root / "output" / "verification"
    else:
        output_dir = Path(output_dir)

    # Verify paths exist
    if not cpg_data_dir.exists():
        raise FileNotFoundError(f"CPG data directory not found: {cpg_data_dir}")

    if not ud_data_dir.exists():
        raise FileNotFoundError(f"UD data directory not found: {ud_data_dir}")

    # Create and run verifier
    verifier = HDTBVerifier(cpg_data_dir, ud_data_dir, output_dir)

    # Store max_sentences for verification steps
    if max_sentences:
        verifier.max_sentences = max_sentences
    else:
        verifier.max_sentences = 100  # Default

    # Store min_similarity
    verifier.min_similarity = min_similarity

    # Run verification
    verifier.run_verification()

    # Return results with output file paths
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results = verifier.stats.copy()
    results['output_files'] = {
        'path_mappings_json': str(output_dir / f"path_mappings_{timestamp}.json"),
        'path_mappings_csv': str(output_dir / f"path_mappings_{timestamp}.csv"),
        'alignment_report': str(output_dir / f"alignment_report_{timestamp}.txt"),
        'cpg_to_ud_mismatches': str(output_dir / f"cpg_to_ud_mismatches_{timestamp}.json"),
        'ud_to_cpg_mismatches': str(output_dir / f"ud_to_cpg_mismatches_{timestamp}.json"),
        'statistics': str(output_dir / f"verification_stats_{timestamp}.json")
    }

    return results


def _select_files_with_exclusion(
    data_dir: Path,
    exclude_extensions: set = None,
    verbose: bool = True
) -> list:
    """Select files using exclusion-based filtering.

    Args:
        data_dir: Directory to search
        exclude_extensions: Extensions to exclude (default: backup/temp files)
        verbose: Print information about excluded files

    Returns:
        list: List of selected file paths
    """
    if exclude_extensions is None:
        # Common backup and temporary file extensions
        exclude_extensions = {
            '.swp', '.bak', '.tmp', '.temp', '.old', '.orig',
            '~', '.backup', '.save', '.autosave', '.lock',
            '.pyc', '.pyo', '.class', '.o', '.so', '.dll',
            '.log', '.cache', '.DS_Store', 'Thumbs.db'
        }

    # Find all files recursively
    all_files = [f for f in data_dir.rglob("*") if f.is_file()]

    # Group files by their base name (without final extension)
    from collections import defaultdict
    file_groups = defaultdict(list)

    for file_path in all_files:
        # Get the full name and check if it should be excluded
        file_name = file_path.name
        file_ext = file_path.suffix.lower()

        # Skip if extension is in exclude list
        if file_ext in exclude_extensions:
            if verbose:
                print(f"  Skipping (excluded extension): {file_path.relative_to(data_dir)}")
            continue

        # Check for editor backup files (ending with ~)
        if file_name.endswith('~'):
            if verbose:
                print(f"  Skipping (backup file): {file_path.relative_to(data_dir)}")
            continue

        # Group by base name to detect duplicates
        base_name = file_path.stem
        file_groups[base_name].append(file_path)

    # Select best file from each group
    selected_files = []
    duplicates_found = []

    for base_name, files in file_groups.items():
        if len(files) == 1:
            selected_files.append(files[0])
        else:
            # Multiple files with same base name - prefer primary over backup
            # Priority: no extension > .dat > .txt > others
            priority_order = ['', '.dat', '.txt', '.chnk', '.po']

            sorted_files = sorted(files, key=lambda f: (
                priority_order.index(f.suffix) if f.suffix in priority_order else len(priority_order),
                f.name
            ))

            selected_files.append(sorted_files[0])
            duplicates_found.append({
                'base_name': base_name,
                'selected': sorted_files[0].name,
                'alternatives': [f.name for f in sorted_files[1:]]
            })

    if duplicates_found and verbose:
        print("\n" + "=" * 80)
        print("DUPLICATE FILES DETECTED")
        print("=" * 80)
        print(f"Found {len(duplicates_found)} sets of files with the same base name.")
        print("Selected primary files based on priority order.\n")
        for dup in duplicates_found[:10]:  # Show first 10
            print(f"  Base: {dup['base_name']}")
            print(f"    Selected: {dup['selected']}")
            print(f"    Skipped: {', '.join(dup['alternatives'])}")
        if len(duplicates_found) > 10:
            print(f"  ... and {len(duplicates_found) - 10} more")
        print("=" * 80 + "\n")

    return selected_files


def convert_cpg_to_ud(
    cpg_data_dir: Path = None,
    output_dir: Path = None,
    project_root: Path = None,
    exclude_extensions: set = None,
    verbose: bool = True
) -> dict:
    """Convert ALL CPG-SSF files to UD-CoNLL-U format (pure conversion, no validation).

    This function performs ONLY conversion without any validation filtering.
    It processes ALL CPG-SSF files in all domains regardless of whether they
    exist in the UD reference data.

    Args:
        cpg_data_dir: CPG-SSF data directory (default: input/original/Data)
        output_dir: Output directory (default: output/cpg_to_ud_conversion)
        project_root: Project root directory
        verbose: Print progress messages (default: True)

    Returns:
        dict: Results with keys:
            - 'total_files': Number of files processed
            - 'total_sentences': Number of sentences converted
            - 'failed_files': List of files that failed
            - 'failed_sentences': List of sentences that failed
            - 'domains': Domain statistics
            - 'files_generated': List of output file paths

    Examples:
        >>> # Convert all CPG-SSF files to CoNLL-U
        >>> results = convert_cpg_to_ud()
        >>> print(f"Converted {results['total_sentences']} sentences")
        >>> print(f"Domains: {list(results['domains'].keys())}")

        >>> # With custom paths
        >>> results = convert_cpg_to_ud(
        ...     cpg_data_dir=Path("input/original/Data"),
        ...     output_dir=Path("output/my_conversion")
        ... )
    """
    # Set default paths
    if project_root is None:
        project_root = get_project_root()

    if cpg_data_dir is None:
        cpg_data_dir = project_root / "input" / "original" / "Data"
    else:
        cpg_data_dir = Path(cpg_data_dir)

    if output_dir is None:
        output_dir = project_root / "output" / "cpg_to_ud_conversion"
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Initialize components
    reader = SSFReader()
    converter = CoNLLUConverter()

    results = {
        'total_files': 0,
        'total_sentences': 0,
        'failed_files': [],
        'failed_sentences': [],
        'domains': {},
        'files_generated': []
    }

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if verbose:
        print("=" * 80)
        print("CPG-SSF → UD-CoNLL-U CONVERSION (ALL DATA)")
        print("=" * 80)
        print()
        print("Step 1: Selecting files with exclusion-based filtering...")
        print("-" * 80)

    # Find all CPG-SSF files using exclusion-based selection
    cpg_files = _select_files_with_exclusion(
        cpg_data_dir,
        exclude_extensions=exclude_extensions,
        verbose=verbose
    )

    if verbose:
        print()
        print("Step 2: Converting CPG-SSF files to CoNLL-U...")
        print("-" * 80)
        print(f"Found {len(cpg_files)} CPG-SSF files to convert")
        print()

    # Process each file
    for cpg_file in cpg_files:
        results['total_files'] += 1
        try:
            # Determine domain from path
            rel_path = cpg_file.relative_to(cpg_data_dir)
            domain = rel_path.parts[0] if len(rel_path.parts) > 1 else "root"

            # Read CPG-SSF file
            sentences = reader.read_multiple_sentences(str(cpg_file))

            if sentences:
                # Create domain output directory
                domain_dir = output_dir / domain
                domain_dir.mkdir(parents=True, exist_ok=True)

                # Convert to CoNLL-U (try each sentence individually to track failures)
                successfully_converted = []
                for idx, sentence in enumerate(sentences):
                    try:
                        # Test conversion by calling to_conllu
                        converter.to_conllu(sentence, include_sentence_boundary=True)
                        successfully_converted.append(sentence)
                    except Exception as conv_error:
                        results['failed_sentences'].append({
                            'file': str(cpg_file),
                            'sentence_index': idx,
                            'error': str(conv_error)
                        })
                        if verbose and len(results['failed_sentences']) <= 10:  # Show first 10 errors
                            print(f"  Warning: Failed to convert sentence {idx} in {cpg_file.name}: {conv_error}")

                # Write converted sentences to file
                if successfully_converted:
                    output_file = domain_dir / f"{cpg_file.stem}.conllu"
                    converter.write_conllu_file(successfully_converted, str(output_file))
                    results['files_generated'].append(str(output_file))

                    results['total_sentences'] += len(successfully_converted)

                    # Update domain statistics
                    if domain not in results['domains']:
                        results['domains'][domain] = {'files': 0, 'sentences': 0, 'failed_sentences': 0}
                    results['domains'][domain]['files'] += 1
                    results['domains'][domain]['sentences'] += len(successfully_converted)
                    results['domains'][domain]['failed_sentences'] += (len(sentences) - len(successfully_converted))

        except Exception as e:
            results['failed_files'].append({
                'file': str(cpg_file),
                'error': str(e)
            })
            if verbose:
                print(f"  Error: Failed to process {cpg_file.name}: {e}")

    # Print summary
    if verbose:
        print()
        print("=" * 80)
        print("CONVERSION SUMMARY")
        print("=" * 80)
        print(f"Files processed: {results['total_files']}")
        print(f"Sentences converted: {results['total_sentences']}")
        print(f"Failed files: {len(results['failed_files'])}")
        print(f"Failed sentences: {len(results['failed_sentences'])}")
        print()
        print("Domains:")
        for domain, stats in sorted(results['domains'].items()):
            print(f"  {domain}: {stats['sentences']} sentences in {stats['files']} files")
        print()

    # Save error log
    if results['failed_sentences'] or results['failed_files']:
        error_log_file = output_dir / f"conversion_errors_{timestamp}.json"
        error_log = {
            'summary': {
                'total_files': results['total_files'],
                'total_sentences': results['total_sentences'],
                'failed_files': len(results['failed_files']),
                'failed_sentences': len(results['failed_sentences'])
            },
            'failed_files': results['failed_files'],
            'failed_sentences': results['failed_sentences'][:100]  # Save first 100 failed sentences
        }
        with open(error_log_file, 'w', encoding='utf-8') as f:
            json.dump(error_log, f, indent=2, ensure_ascii=False)

        if verbose:
            print(f"Error log saved to: {error_log_file}")
            print()

    return results


def convert_ud_to_cpg(
    ud_data_dir: Path = None,
    output_dir: Path = None,
    project_root: Path = None,
    verbose: bool = True
) -> dict:
    """Convert ALL UD-CoNLL-U files to CPG-SSF format (pure conversion, no validation).

    This function performs ONLY conversion without any validation filtering.
    It processes ALL UD-CoNLL-U files.

    Args:
        ud_data_dir: UD-CoNLL-U data directory (default: output/original/UD_Hindi-HDTB)
        output_dir: Output directory (default: output/ud_to_cpg_conversion)
        project_root: Project root directory
        verbose: Print progress messages (default: True)

    Returns:
        dict: Results with keys:
            - 'total_files': Number of files processed
            - 'total_sentences': Number of sentences converted
            - 'failed_files': List of files that failed
            - 'failed_sentences': List of sentences that failed
            - 'files_generated': List of output file paths

    Examples:
        >>> # Convert all UD-CoNLL-U files to CPG-SSF
        >>> results = convert_ud_to_cpg()
        >>> print(f"Converted {results['total_sentences']} sentences")

        >>> # With custom paths
        >>> results = convert_ud_to_cpg(
        ...     ud_data_dir=Path("output/original/UD_Hindi-HDTB"),
        ...     output_dir=Path("output/my_cpg_conversion")
        ... )
    """
    # Set default paths
    if project_root is None:
        project_root = get_project_root()

    if ud_data_dir is None:
        ud_data_dir = project_root / "output" / "original" / "UD_Hindi-HDTB"
    else:
        ud_data_dir = Path(ud_data_dir)

    if output_dir is None:
        output_dir = project_root / "output" / "ud_to_cpg_conversion"
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Initialize components
    writer = SSFWriter()
    converter = CoNLLUConverter()

    results = {
        'total_files': 0,
        'total_sentences': 0,
        'failed_files': [],
        'failed_sentences': [],
        'files_generated': []
    }

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if verbose:
        print("=" * 80)
        print("UD-CoNLL-U → CPG-SSF CONVERSION (ALL DATA)")
        print("=" * 80)
        print()
        print("Converting ALL UD-CoNLL-U files to CPG-SSF...")
        print("-" * 80)

    # Find all UD-CoNLL-U files
    ud_files = list(ud_data_dir.rglob("*.conllu"))

    if verbose:
        print(f"Found {len(ud_files)} UD-CoNLL-U files in {ud_data_dir}")
        print()

    # Process each file
    for ud_file in ud_files:
        results['total_files'] += 1
        try:
            # Read UD-CoNLL-U file
            sentences = converter.read_conllu_file(str(ud_file))

            if sentences:
                # Convert to CPG-SSF (try each sentence individually to track failures)
                successfully_converted = []
                for idx, sentence in enumerate(sentences):
                    try:
                        # Test conversion by verifying sentence is valid
                        if sentence:
                            successfully_converted.append(sentence)
                    except Exception as conv_error:
                        results['failed_sentences'].append({
                            'file': str(ud_file),
                            'sentence_index': idx,
                            'error': str(conv_error)
                        })
                        if verbose and len(results['failed_sentences']) <= 10:
                            print(f"  Warning: Failed to convert sentence {idx} in {ud_file.name}: {conv_error}")

                # Write converted sentences to file
                if successfully_converted:
                    output_file = output_dir / f"{ud_file.stem}.txt"
                    writer.write_multiple_to_file(successfully_converted, str(output_file))
                    results['files_generated'].append(str(output_file))

                    results['total_sentences'] += len(successfully_converted)

        except Exception as e:
            results['failed_files'].append({
                'file': str(ud_file),
                'error': str(e)
            })
            if verbose:
                print(f"  Error: Failed to process {ud_file.name}: {e}")

    # Print summary
    if verbose:
        print()
        print("=" * 80)
        print("CONVERSION SUMMARY")
        print("=" * 80)
        print(f"Files processed: {results['total_files']}")
        print(f"Sentences converted: {results['total_sentences']}")
        print(f"Failed files: {len(results['failed_files'])}")
        print(f"Failed sentences: {len(results['failed_sentences'])}")
        print()

    # Save error log
    if results['failed_sentences'] or results['failed_files']:
        error_log_file = output_dir / f"conversion_errors_{timestamp}.json"
        error_log = {
            'summary': {
                'total_files': results['total_files'],
                'total_sentences': results['total_sentences'],
                'failed_files': len(results['failed_files']),
                'failed_sentences': len(results['failed_sentences'])
            },
            'failed_files': results['failed_files'],
            'failed_sentences': results['failed_sentences'][:100]
        }
        with open(error_log_file, 'w', encoding='utf-8') as f:
            json.dump(error_log, f, indent=2, ensure_ascii=False)

        if verbose:
            print(f"Error log saved to: {error_log_file}")
            print()

    return results


def convert_complete_hdtb(
    direction: str = "cpg_to_ud",
    cpg_data_dir: Path = None,
    ud_data_dir: Path = None,
    output_dir: Path = None,
    project_root: Path = None,
    exclude_extensions: set = None,
    verbose: bool = True
) -> dict:
    """Convert complete HDTB treebank in one or both directions (pure conversion, no validation).

    This function performs ONLY conversion without validation.

    Args:
        direction: Conversion direction:
            - "cpg_to_ud": CPG-SSF → UD-CoNLL-U only
            - "ud_to_cpg": UD-CoNLL-U → CPG-SSF only
            - "both": Both directions
        cpg_data_dir: CPG-SSF data directory (default: input/original/Data)
        ud_data_dir: UD-CoNLL-U directory (default: output/original/UD_Hindi-HDTB)
        output_dir: Output directory (default: output/conversion)
        project_root: Project root directory
        verbose: Print progress messages (default: True)

    Returns:
        dict: Results with keys 'cpg_to_ud' and/or 'ud_to_cpg'

    Examples:
        >>> # Convert CPG-SSF to UD-CoNLL-U only
        >>> results = convert_complete_hdtb(direction="cpg_to_ud")
        >>> print(f"Converted {results['cpg_to_ud']['total_sentences']} sentences")

        >>> # Convert in both directions
        >>> results = convert_complete_hdtb(direction="both")
        >>> print(f"CPG→UD: {results['cpg_to_ud']['total_sentences']} sentences")
        >>> print(f"UD→CPG: {results['ud_to_cpg']['total_sentences']} sentences")
    """
    # Set default paths
    if project_root is None:
        project_root = get_project_root()

    if output_dir is None:
        output_dir = project_root / "output" / "conversion"
    else:
        output_dir = Path(output_dir)

    results = {}

    # CPG → UD Conversion
    if direction in ["cpg_to_ud", "both"]:
        cpg_to_ud_dir = output_dir / "cpg_to_ud"
        results['cpg_to_ud'] = convert_cpg_to_ud(
            cpg_data_dir=cpg_data_dir,
            output_dir=cpg_to_ud_dir,
            project_root=project_root,
            exclude_extensions=exclude_extensions,
            verbose=verbose
        )

    # UD → CPG Conversion
    if direction in ["ud_to_cpg", "both"]:
        ud_to_cpg_dir = output_dir / "ud_to_cpg"
        results['ud_to_cpg'] = convert_ud_to_cpg(
            ud_data_dir=ud_data_dir,
            output_dir=ud_to_cpg_dir,
            project_root=project_root,
            verbose=verbose
        )

    return results


def validate_converted_data(
    converted_dir: Path = None,
    reference_dir: Path = None,
    output_dir: Path = None,
    project_root: Path = None,
    min_similarity: float = 0.8,
    verbose: bool = True
) -> dict:
    """Validate converted CoNLL-U files against reference UD data with detailed reporting.

    This function performs alignment-based validation using text and transliteration matching
    (no sentence ID). Generates comprehensive reports for manual review of conversion errors.
    Critical for verifying conversion heuristics.

    Args:
        converted_dir: Directory with converted CoNLL-U files (default: output/conversion/cpg_to_ud)
        reference_dir: Reference UD directory (default: output/original/UD_Hindi-HDTB)
        output_dir: Output directory for reports (default: output/validation_reports)
        project_root: Project root directory
        min_similarity: Minimum similarity threshold for alignment (default: 0.8)
        verbose: Print progress messages (default: True)

    Returns:
        dict: Validation results with detailed statistics and mismatches

    Examples:
        >>> # Validate converted data against reference
        >>> results = validate_converted_data()
        >>> print(f"Aligned: {results['alignment']['total_aligned']}")
        >>> print(f"Exact matches: {results['validation']['exact_matches']}")

        >>> # With custom paths
        >>> results = validate_converted_data(
        ...     converted_dir=Path("output/conversion/cpg_to_ud"),
        ...     reference_dir=Path("output/original/UD_Hindi-HDTB")
        ... )
    """
    # Set default paths
    if project_root is None:
        project_root = get_project_root()

    if converted_dir is None:
        converted_dir = project_root / "output" / "conversion" / "cpg_to_ud"
    else:
        converted_dir = Path(converted_dir)

    if reference_dir is None:
        reference_dir = project_root / "output" / "original" / "UD_Hindi-HDTB"
    else:
        reference_dir = Path(reference_dir)

    if output_dir is None:
        output_dir = project_root / "output" / "validation_reports"
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if verbose:
        print("=" * 80)
        print("VALIDATION OF CONVERTED DATA AGAINST UD REFERENCE")
        print("=" * 80)
        print()
        print(f"Converted data: {converted_dir}")
        print(f"Reference data: {reference_dir}")
        print()

    # Initialize components
    validator = TreebankValidator()
    aligner = SentenceAligner()
    converter = CoNLLUConverter()

    # Step 1: Load reference UD treebank (keep as RAW CoNLL-U text)
    if verbose:
        print("Step 1: Loading reference UD treebank...")
        print("-" * 80)

    reference_files = list(reference_dir.rglob("*.conllu"))
    reference_sentences = {}  # text -> (metadata, raw_conllu_text)

    for ref_file in reference_files:
        try:
            with open(ref_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # Split by blank lines to get individual sentences
            current_sent = []
            for line in content.split('\n'):
                line_stripped = line.strip()
                if not line_stripped:
                    if current_sent:
                        # Extract sent_id and text from comments
                        sent_id = ""
                        text = ""
                        for comment_line in current_sent:
                            if comment_line.startswith('# sent_id'):
                                sent_id = comment_line.split('=', 1)[1].strip()
                            elif comment_line.startswith('# text'):
                                text = comment_line.split('=', 1)[1].strip()

                        if text:
                            from bhaashik.ssf.io.sentence_aligner import SentenceMetadata
                            metadata = SentenceMetadata(sent_id=sent_id, text=text, translit=text, source=str(ref_file))
                            # Store raw CoNLL-U text
                            reference_sentences[text] = (metadata, '\n'.join(current_sent))
                        current_sent = []
                else:
                    current_sent.append(line)

            # Handle last sentence
            if current_sent:
                sent_id = ""
                text = ""
                for comment_line in current_sent:
                    if comment_line.startswith('# sent_id'):
                        sent_id = comment_line.split('=', 1)[1].strip()
                    elif comment_line.startswith('# text'):
                        text = comment_line.split('=', 1)[1].strip()

                if text:
                    from bhaashik.ssf.io.sentence_aligner import SentenceMetadata
                    metadata = SentenceMetadata(sent_id=sent_id, text=text, translit=text, source=str(ref_file))
                    reference_sentences[text] = (metadata, '\n'.join(current_sent))

        except Exception as e:
            if verbose:
                print(f"  Warning: Failed to load {ref_file.name}: {e}")

    ud_count = len(reference_sentences)
    if verbose:
        print(f"✓ Loaded {ud_count} reference UD sentences from {len(reference_files)} files")
        print()

    # Step 2: Load converted treebank (keep as RAW CoNLL-U text)
    if verbose:
        print("Step 2: Loading converted treebank...")
        print("-" * 80)

    converted_files = list(converted_dir.rglob("*.conllu"))
    converted_sentences = {}  # text -> (metadata, raw_conllu_text)

    for conv_file in converted_files:
        try:
            with open(conv_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # Split by blank lines to get individual sentences
            current_sent = []
            for line in content.split('\n'):
                line_stripped = line.strip()
                if not line_stripped:
                    if current_sent:
                        # Extract sent_id and text from comments
                        sent_id = ""
                        text = ""
                        for comment_line in current_sent:
                            if comment_line.startswith('# sent_id'):
                                sent_id = comment_line.split('=', 1)[1].strip()
                            elif comment_line.startswith('# text'):
                                text = comment_line.split('=', 1)[1].strip()

                        if text:
                            from bhaashik.ssf.io.sentence_aligner import SentenceMetadata
                            metadata = SentenceMetadata(sent_id=sent_id, text=text, translit=text, source=str(conv_file))
                            # Store raw CoNLL-U text
                            converted_sentences[text] = (metadata, '\n'.join(current_sent))
                        current_sent = []
                else:
                    current_sent.append(line)

            # Handle last sentence
            if current_sent:
                sent_id = ""
                text = ""
                for comment_line in current_sent:
                    if comment_line.startswith('# sent_id'):
                        sent_id = comment_line.split('=', 1)[1].strip()
                    elif comment_line.startswith('# text'):
                        text = comment_line.split('=', 1)[1].strip()

                if text:
                    from bhaashik.ssf.io.sentence_aligner import SentenceMetadata
                    metadata = SentenceMetadata(sent_id=sent_id, text=text, translit=text, source=str(conv_file))
                    converted_sentences[text] = (metadata, '\n'.join(current_sent))

        except Exception as e:
            if verbose:
                print(f"  Warning: Failed to load {conv_file.name}: {e}")

    converted_count = len(converted_sentences)
    if verbose:
        print(f"✓ Loaded {converted_count} converted sentences from {len(converted_files)} files")
        print()

    # Step 3: Align sentences using efficient text-based indexing
    # (Since all UD sentences exist in converted CPG, we can use exact text matching)
    if verbose:
        print("Step 3: Aligning sentences using efficient text indexing...")
        print("-" * 80)

    # Find exact matches between reference and converted
    aligned_pairs = []
    from bhaashik.ssf.io.sentence_aligner import AlignedSentencePair

    for ref_text, (ref_meta, ref_conllu) in reference_sentences.items():
        if ref_text in converted_sentences:
            conv_meta, conv_conllu = converted_sentences[ref_text]
            # Create aligned pair with RAW CoNLL-U text
            pair = AlignedSentencePair(
                cpg_metadata=conv_meta,
                ud_metadata=ref_meta,
                cpg_content=conv_conllu,  # Raw CoNLL-U text
                ud_content=ref_conllu,     # Raw CoNLL-U text
                similarity=1.0,  # Exact text match
                aligned_by='exact_text_match'
            )
            aligned_pairs.append(pair)

    if verbose:
        print(f"✓ Aligned {len(aligned_pairs)} sentence pairs by exact text match")
        if ud_count > 0:
            print(f"  Alignment rate: {len(aligned_pairs)/ud_count*100:.1f}% of reference UD sentences")
        print()

    # Step 4: Validate aligned pairs
    if verbose:
        print("Step 4: Validating aligned sentence pairs...")
        print("-" * 80)

    validation_results = {
        'exact_matches': 0,
        'partial_matches': 0,
        'mismatches': 0,
        'total_aligned': len(aligned_pairs),
        'errors_by_type': defaultdict(int),
        'errors_by_domain': defaultdict(int),
        'detailed_mismatches': []
    }

    for pair in aligned_pairs:
        # Get RAW CoNLL-U text
        converted_conllu = pair.cpg_content  # Converted CoNLL-U text
        reference_conllu = pair.ud_content   # Reference CoNLL-U text

        # Extract domain
        domain = _extract_domain_from_path(str(pair.ud_metadata.source))

        # Compare sentences token by token
        mismatch_details = _compare_conllu_sentences(converted_conllu, reference_conllu, pair)

        if not mismatch_details:
            validation_results['exact_matches'] += 1
        elif len(mismatch_details) < 5:  # Few errors
            validation_results['partial_matches'] += 1
            for error in mismatch_details:
                validation_results['errors_by_type'][error['type']] += 1
                validation_results['errors_by_domain'][domain] += 1
        else:
            validation_results['mismatches'] += 1
            for error in mismatch_details:
                validation_results['errors_by_type'][error['type']] += 1
                validation_results['errors_by_domain'][domain] += 1

        # Store detailed mismatches for report
        if mismatch_details:
            validation_results['detailed_mismatches'].append({
                'sent_id': pair.cpg_metadata.sent_id,
                'domain': domain,
                'text': pair.cpg_metadata.text[:100],
                'num_errors': len(mismatch_details),
                'errors': mismatch_details[:10]  # First 10 errors
            })

    if verbose:
        print(f"✓ Validation complete")
        if len(aligned_pairs) > 0:
            print(f"  Exact matches: {validation_results['exact_matches']} ({validation_results['exact_matches']/len(aligned_pairs)*100:.1f}%)")
            print(f"  Partial matches: {validation_results['partial_matches']} ({validation_results['partial_matches']/len(aligned_pairs)*100:.1f}%)")
            print(f"  Mismatches: {validation_results['mismatches']} ({validation_results['mismatches']/len(aligned_pairs)*100:.1f}%)")
        else:
            print(f"  No aligned pairs found - cannot validate")
        print()

    # Step 5: Generate reports
    if verbose:
        print("Step 5: Generating detailed reports...")
        print("-" * 80)

    results = {
        'timestamp': timestamp,
        'alignment': {
            'total_reference': ud_count,
            'total_converted': converted_count,
            'total_aligned': len(aligned_pairs),
            'alignment_rate': len(aligned_pairs) / ud_count if ud_count > 0 else 0
        },
        'validation': validation_results,
        'summary': {
            'accuracy': validation_results['exact_matches'] / len(aligned_pairs) if len(aligned_pairs) > 0 else 0,
            'partial_accuracy': (validation_results['exact_matches'] + validation_results['partial_matches']) / len(aligned_pairs) if len(aligned_pairs) > 0 else 0
        }
    }

    # Save detailed JSON report
    json_report_file = output_dir / f"validation_detailed_{timestamp}.json"
    with open(json_report_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # Save alignment mapping (for future reference)
    alignment_file = output_dir / f"alignment_mapping_{timestamp}.json"
    alignment_data = []
    for pair in aligned_pairs:
        alignment_data.append({
            'converted_id': pair.cpg_metadata.sent_id,
            'reference_id': pair.ud_metadata.sent_id,
            'converted_source': str(pair.cpg_metadata.source),
            'reference_source': str(pair.ud_metadata.source),
            'similarity': pair.similarity,
            'aligned_by': pair.aligned_by,
            'text': pair.cpg_metadata.text[:100]
        })
    with open(alignment_file, 'w', encoding='utf-8') as f:
        json.dump(alignment_data, f, indent=2, ensure_ascii=False)

    # Save human-readable report
    text_report_file = output_dir / f"validation_report_{timestamp}.txt"
    _generate_text_report(results, aligned_pairs, text_report_file, verbose)

    # Save mismatch details for manual review (CSV format)
    csv_report_file = output_dir / f"validation_errors_{timestamp}.csv"
    _save_errors_csv(validation_results['detailed_mismatches'], csv_report_file)

    if verbose:
        print(f"✓ Reports saved:")
        print(f"  - Detailed JSON: {json_report_file}")
        print(f"  - Alignment mapping: {alignment_file}")
        print(f"  - Human-readable: {text_report_file}")
        print(f"  - Error CSV: {csv_report_file}")
        print()
        print("=" * 80)
        print("VALIDATION SUMMARY")
        print("=" * 80)
        print(f"Total reference sentences: {ud_count}")
        print(f"Total converted sentences: {converted_count}")
        print(f"Aligned sentence pairs: {len(aligned_pairs)} ({len(aligned_pairs)/ud_count*100:.1f}%)")
        print()
        print(f"Exact matches: {validation_results['exact_matches']} ({validation_results['exact_matches']/len(aligned_pairs)*100:.1f}%)")
        print(f"Partial matches: {validation_results['partial_matches']} ({validation_results['partial_matches']/len(aligned_pairs)*100:.1f}%)")
        print(f"Mismatches: {validation_results['mismatches']} ({validation_results['mismatches']/len(aligned_pairs)*100:.1f}%)")
        print()
        print("Top error types:")
        for error_type, count in sorted(validation_results['errors_by_type'].items(), key=lambda x: x[1], reverse=True)[:5]:
            print(f"  {error_type}: {count}")
        print()

    return results


def _extract_domain_from_path(file_path: str) -> str:
    """Extract domain name from file path."""
    parts = Path(file_path).parts
    for part in parts:
        if part.isupper() or '-' in part:
            return part
    return "UNKNOWN"


def _compare_conllu_sentences(converted_conllu: str, reference_conllu: str, pair) -> list:
    """Compare two CoNLL-U sentences and return list of annotation mismatches.

    Compares RAW CoNLL-U format to detect conversion errors:
    - Column 3: LEMMA
    - Column 4: UPOS (Universal POS tag)
    - Column 5: XPOS (Language-specific POS tag)
    - Column 6: FEATS (Morphological features)
    - Column 7: HEAD (Dependency head)
    - Column 8: DEPREL (Dependency relation)

    Args:
        converted_conllu: Converted CoNLL-U text (raw format)
        reference_conllu: Reference UD CoNLL-U text (raw format)
        pair: AlignedSentencePair object

    Returns:
        list: List of mismatch dictionaries with details
    """
    mismatches = []

    # Parse both sentences into token lists
    def parse_conllu(conllu_text):
        """Parse CoNLL-U text into list of token dictionaries."""
        tokens = []
        for line in conllu_text.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            parts = line.split('\t')
            if len(parts) != 10:
                continue  # Skip malformed lines

            tokens.append({
                'id': parts[0],
                'form': parts[1],
                'lemma': parts[2],
                'upos': parts[3],
                'xpos': parts[4],
                'feats': parts[5],
                'head': parts[6],
                'deprel': parts[7],
                'deps': parts[8],
                'misc': parts[9]
            })
        return tokens

    conv_tokens = parse_conllu(converted_conllu)
    ref_tokens = parse_conllu(reference_conllu)

    # Check if token counts match
    if len(conv_tokens) != len(ref_tokens):
        mismatches.append({
            'type': 'token_count_mismatch',
            'position': 'sentence',
            'converted': len(conv_tokens),
            'reference': len(ref_tokens),
            'severity': 'high'
        })
        return mismatches  # Can't do token-by-token comparison

    # Compare each token
    for idx, (conv_tok, ref_tok) in enumerate(zip(conv_tokens, ref_tokens)):
        token_pos = idx + 1
        word = conv_tok['form']

        # 1. Compare word forms
        if conv_tok['form'] != ref_tok['form']:
            mismatches.append({
                'type': 'form_mismatch',
                'position': token_pos,
                'converted': conv_tok['form'],
                'reference': ref_tok['form'],
                'severity': 'high'
            })

        # 2. Compare LEMMA
        if conv_tok['lemma'] != ref_tok['lemma']:
            mismatches.append({
                'type': 'lemma_mismatch',
                'position': token_pos,
                'word': word,
                'converted': conv_tok['lemma'],
                'reference': ref_tok['lemma'],
                'severity': 'medium'
            })

        # 3. Compare UPOS (Universal POS tag)
        if conv_tok['upos'] != ref_tok['upos']:
            mismatches.append({
                'type': 'upos_mismatch',
                'position': token_pos,
                'word': word,
                'converted': conv_tok['upos'],
                'reference': ref_tok['upos'],
                'severity': 'high'
            })

        # 4. Compare XPOS (Language-specific POS tag)
        if conv_tok['xpos'] != ref_tok['xpos']:
            mismatches.append({
                'type': 'xpos_mismatch',
                'position': token_pos,
                'word': word,
                'converted': conv_tok['xpos'],
                'reference': ref_tok['xpos'],
                'severity': 'medium'
            })

        # 5. Compare FEATS (Morphological features)
        # Parse feature strings into comparable format
        def parse_feats(feats_str):
            if feats_str == '_':
                return {}
            feat_dict = {}
            for feat_pair in feats_str.split('|'):
                if '=' in feat_pair:
                    key, val = feat_pair.split('=', 1)
                    feat_dict[key] = val
            return feat_dict

        conv_feats = parse_feats(conv_tok['feats'])
        ref_feats = parse_feats(ref_tok['feats'])

        # Compare features
        all_feat_keys = set(conv_feats.keys()) | set(ref_feats.keys())
        for feat_name in all_feat_keys:
            conv_val = conv_feats.get(feat_name, '_')
            ref_val = ref_feats.get(feat_name, '_')
            if conv_val != ref_val:
                mismatches.append({
                    'type': 'feature_mismatch',
                    'position': token_pos,
                    'word': word,
                    'feature': feat_name,
                    'converted': conv_val,
                    'reference': ref_val,
                    'severity': 'medium'
                })

        # 6. Compare HEAD
        if conv_tok['head'] != ref_tok['head']:
            mismatches.append({
                'type': 'head_mismatch',
                'position': token_pos,
                'word': word,
                'converted': conv_tok['head'],
                'reference': ref_tok['head'],
                'severity': 'high'
            })

        # 7. Compare DEPREL
        if conv_tok['deprel'] != ref_tok['deprel']:
            mismatches.append({
                'type': 'deprel_mismatch',
                'position': token_pos,
                'word': word,
                'converted': conv_tok['deprel'],
                'reference': ref_tok['deprel'],
                'severity': 'high'
            })

    return mismatches


def _compare_sentences(converted_sent, reference_sent, pair) -> list:
    """Compare two sentences token-by-token and return list of annotation mismatches.

    Compares:
    - POS tags (UPOS)
    - Morphological features (FEATS)
    - Dependency relations (DEPREL)
    - Dependency heads (HEAD)
    - Lemmas (LEMMA)

    Args:
        converted_sent: Converted sentence object
        reference_sent: Reference UD sentence object
        pair: AlignedSentencePair object

    Returns:
        list: List of mismatch dictionaries with details
    """
    mismatches = []

    # Get leaf nodes (tokens) from both sentences
    conv_tokens = converted_sent.get_all_leaves()
    ref_tokens = reference_sent.get_all_leaves()

    # Check if token counts match
    if len(conv_tokens) != len(ref_tokens):
        mismatches.append({
            'type': 'token_count_mismatch',
            'position': 'sentence',
            'converted': len(conv_tokens),
            'reference': len(ref_tokens),
            'severity': 'high'
        })
        return mismatches  # Can't do token-by-token comparison

    # Compare each token
    for idx, (conv_token, ref_token) in enumerate(zip(conv_tokens, ref_tokens)):
        token_pos = idx + 1

        # Get token text
        conv_text = getattr(conv_token, 'lex_data', '')
        ref_text = getattr(ref_token, 'lex_data', '')

        # 1. Compare word forms
        if conv_text != ref_text:
            mismatches.append({
                'type': 'form_mismatch',
                'position': token_pos,
                'converted': conv_text,
                'reference': ref_text,
                'severity': 'high'
            })

        # 2. Compare POS tags (UPOS)
        conv_pos = getattr(conv_token, 'pos_tag', '')
        ref_pos = getattr(ref_token, 'pos_tag', '')
        if conv_pos != ref_pos:
            mismatches.append({
                'type': 'pos_tag_mismatch',
                'position': token_pos,
                'word': conv_text,
                'converted': conv_pos,
                'reference': ref_pos,
                'severity': 'medium'
            })

        # 3. Compare morphological features
        conv_features = _extract_features(conv_token)
        ref_features = _extract_features(ref_token)

        # Find feature differences
        all_feature_names = set(conv_features.keys()) | set(ref_features.keys())
        for feat_name in all_feature_names:
            conv_val = conv_features.get(feat_name, None)
            ref_val = ref_features.get(feat_name, None)

            if conv_val != ref_val:
                mismatches.append({
                    'type': 'feature_mismatch',
                    'position': token_pos,
                    'word': conv_text,
                    'feature': feat_name,
                    'converted': conv_val,
                    'reference': ref_val,
                    'severity': 'low' if feat_name in ['SpaceAfter'] else 'medium'
                })

        # 4. Compare dependency relations
        conv_deprel = getattr(conv_token, 'drel', None) or getattr(conv_token, 'dependency_relation', '')
        ref_deprel = getattr(ref_token, 'drel', None) or getattr(ref_token, 'dependency_relation', '')
        if conv_deprel != ref_deprel:
            mismatches.append({
                'type': 'deprel_mismatch',
                'position': token_pos,
                'word': conv_text,
                'converted': conv_deprel,
                'reference': ref_deprel,
                'severity': 'medium'
            })

        # 5. Compare dependency heads
        conv_head = getattr(conv_token, 'parent_id', None) or getattr(conv_token, 'head', 0)
        ref_head = getattr(ref_token, 'parent_id', None) or getattr(ref_token, 'head', 0)
        if conv_head != ref_head:
            mismatches.append({
                'type': 'head_mismatch',
                'position': token_pos,
                'word': conv_text,
                'converted': conv_head,
                'reference': ref_head,
                'severity': 'medium'
            })

    return mismatches


def _extract_features(token) -> dict:
    """Extract morphological features from a token.

    Args:
        token: Token object (SSFNode)

    Returns:
        dict: Feature name -> value mapping
    """
    features = {}

    # Try to get features from feature structures
    if hasattr(token, 'fs') and token.fs:
        # SSF format: feature structures
        for fs in token.fs.get_all_feature_structures():
            for attr in fs.get_all_attributes():
                features[attr.name] = attr.value
    elif hasattr(token, 'feats') and token.feats:
        # CoNLL-U format: FEATS column
        if isinstance(token.feats, str) and token.feats != '_':
            # Parse FEATS string: "Case=Nom|Gender=Masc"
            for feat_pair in token.feats.split('|'):
                if '=' in feat_pair:
                    name, value = feat_pair.split('=', 1)
                    features[name] = value
        elif isinstance(token.feats, dict):
            features = token.feats.copy()

    return features


def _generate_text_report(results: dict, aligned_pairs: list, output_file: Path, verbose: bool):
    """Generate human-readable text report."""
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("CPG-SSF → UD-CoNLL-U CONVERSION VALIDATION REPORT\n")
        f.write("=" * 80 + "\n\n")

        f.write(f"Report generated: {results['timestamp']}\n\n")

        f.write("ALIGNMENT STATISTICS\n")
        f.write("-" * 80 + "\n")
        f.write(f"Reference UD sentences: {results['alignment']['total_reference']}\n")
        f.write(f"Converted sentences: {results['alignment']['total_converted']}\n")
        f.write(f"Aligned pairs: {results['alignment']['total_aligned']}\n")
        f.write(f"Alignment rate: {results['alignment']['alignment_rate']*100:.1f}%\n\n")

        f.write("VALIDATION STATISTICS\n")
        f.write("-" * 80 + "\n")
        val = results['validation']
        f.write(f"Exact matches: {val['exact_matches']} ({val['exact_matches']/val['total_aligned']*100:.1f}%)\n")
        f.write(f"Partial matches: {val['partial_matches']} ({val['partial_matches']/val['total_aligned']*100:.1f}%)\n")
        f.write(f"Mismatches: {val['mismatches']} ({val['mismatches']/val['total_aligned']*100:.1f}%)\n\n")

        f.write("ERROR TYPES\n")
        f.write("-" * 80 + "\n")
        for error_type, count in sorted(val['errors_by_type'].items(), key=lambda x: x[1], reverse=True):
            f.write(f"{error_type}: {count}\n")
        f.write("\n")

        f.write("ERRORS BY DOMAIN\n")
        f.write("-" * 80 + "\n")
        for domain, count in sorted(val['errors_by_domain'].items(), key=lambda x: x[1], reverse=True):
            f.write(f"{domain}: {count}\n")


def _save_errors_csv(mismatches: list, output_file: Path):
    """Save detailed error list as CSV for manual review.

    Creates sentence-wise error report with detailed annotation mismatches.
    """
    import csv

    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Sentence ID', 'Domain', 'Text', 'Num Errors',
            'Error Type', 'Position', 'Word', 'Aspect',
            'Converted Value', 'Reference Value', 'Severity'
        ])

        for mismatch in mismatches:
            sent_id = mismatch['sent_id']
            domain = mismatch['domain']
            text = mismatch['text']
            num_errors = mismatch['num_errors']

            # Write one row per error for detailed analysis
            for error in mismatch['errors']:
                writer.writerow([
                    sent_id,
                    domain,
                    text,
                    num_errors,
                    error['type'],
                    error.get('position', ''),
                    error.get('word', ''),
                    error.get('feature', ''),  # For feature mismatches
                    error.get('converted', ''),
                    error.get('reference', ''),
                    error.get('severity', 'medium')
                ])


def optimize_similarity_threshold(
    converted_dir: Path = None,
    reference_dir: Path = None,
    project_root: Path = None,
    sample_size: int = 1000,
    min_threshold: float = 0.5,
    max_threshold: float = 1.0,
    precision: float = 0.05,
    verbose: bool = True
) -> dict:
    """Find optimal similarity threshold using binary search on a random sample.

    Uses a binary search-like algorithm to find the highest similarity threshold
    that still produces good alignment rate with minimal errors.

    Args:
        converted_dir: Directory with converted CoNLL-U files
        reference_dir: Reference UD directory
        project_root: Project root directory
        sample_size: Number of sentences to sample for optimization (default: 1000)
        min_threshold: Minimum threshold to test (default: 0.5)
        max_threshold: Maximum threshold to test (default: 1.0)
        precision: Stop when range is smaller than this (default: 0.05)
        verbose: Print progress messages

    Returns:
        dict: Results with optimal threshold and statistics

    Examples:
        >>> # Find optimal threshold
        >>> result = optimize_similarity_threshold()
        >>> print(f"Optimal threshold: {result['optimal_threshold']}")
        >>> print(f"Alignment rate: {result['alignment_rate']:.1f}%")
    """
    import random

    if project_root is None:
        project_root = get_project_root()

    if converted_dir is None:
        converted_dir = project_root / "output" / "conversion" / "cpg_to_ud"
    else:
        converted_dir = Path(converted_dir)

    if reference_dir is None:
        reference_dir = project_root / "output" / "original" / "UD_Hindi-HDTB"
    else:
        reference_dir = Path(reference_dir)

    if verbose:
        print("=" * 80)
        print("OPTIMIZING SIMILARITY THRESHOLD")
        print("=" * 80)
        print()
        print(f"Sample size: {sample_size}")
        print(f"Search range: [{min_threshold}, {max_threshold}]")
        print(f"Precision: {precision}")
        print()

    # Load a random sample of sentences
    aligner = SentenceAligner()
    converter = CoNLLUConverter()

    if verbose:
        print("Loading random sample of sentences...")
        print("-" * 80)

    # Load reference UD
    reference_files = list(reference_dir.rglob("*.conllu"))
    ref_sentences_all = []
    for ref_file in reference_files:
        sentences = converter.read_conllu_file(str(ref_file))
        for sent in sentences:
            ref_sentences_all.append((ref_file, sent))

    # Sample reference sentences
    sample_count = min(sample_size, len(ref_sentences_all))
    sampled_ref = random.sample(ref_sentences_all, sample_count)

    # Load to aligner (sent_id only for identification, matching uses text+translit)
    from bhaashik.ssf.io.sentence_aligner import SentenceMetadata
    for ref_file, sent in sampled_ref:
        sent_id = getattr(sent, 'sent_id', f'sent_{id(sent)}')
        text = ' '.join([node.lex_data for node in sent.get_all_leaves() if hasattr(node, 'lex_data')])
        # Note: Using text as translit placeholder - actual transliteration would be better
        # Matching uses ONLY text and translit, NOT sent_id
        metadata = SentenceMetadata(sent_id=sent_id, text=text, translit=text, source=str(ref_file))
        aligner.ud_sentences[sent_id] = (metadata, sent)

    # Build text index of all converted sentences for fast lookup
    # (Since all UD sentences exist in CPG, we can find exact matches)
    if verbose:
        print("Building index of converted sentences...")

    converted_files = list(converted_dir.rglob("*.conllu"))
    converted_by_text = {}  # text -> (file, sentence)

    for conv_file in converted_files:
        sentences = converter.read_conllu_file(str(conv_file))
        for sent in sentences:
            text = ' '.join([node.lex_data for node in sent.get_all_leaves() if hasattr(node, 'lex_data')])
            converted_by_text[text] = (conv_file, sent)

    if verbose:
        print(f"✓ Indexed {len(converted_by_text)} unique converted sentences")

    # Find matching converted sentences for sampled reference sentences
    matched_count = 0
    for sent_id, (ref_meta, ref_sent) in list(aligner.ud_sentences.items()):
        ref_text = ref_meta.text

        if ref_text in converted_by_text:
            conv_file, conv_sent = converted_by_text[ref_text]
            conv_sent_id = getattr(conv_sent, 'sent_id', f'conv_{id(conv_sent)}')
            # Add to aligner as "CPG" sentence
            metadata = SentenceMetadata(sent_id=conv_sent_id, text=ref_text, translit=ref_text, source=str(conv_file))
            aligner.cpg_sentences[conv_sent_id] = (metadata, conv_sent)
            matched_count += 1
        else:
            # Remove from reference if no match found
            del aligner.ud_sentences[sent_id]

    if verbose:
        print(f"✓ Found {matched_count} matching pairs")
        print(f"  Reference sentences: {len(aligner.ud_sentences)}")
        print(f"  Converted sentences: {len(aligner.cpg_sentences)}")
        print()

    # Binary search for optimal threshold
    if verbose:
        print("Running binary search for optimal threshold...")
        print("-" * 80)

    results = []
    low, high = min_threshold, max_threshold

    while (high - low) > precision:
        mid = (low + high) / 2

        # Test this threshold
        aligned_pairs = aligner.align_sentences(min_similarity=mid)
        alignment_rate = len(aligned_pairs) / len(aligner.ud_sentences) if len(aligner.ud_sentences) > 0 else 0

        results.append({
            'threshold': mid,
            'aligned_pairs': len(aligned_pairs),
            'alignment_rate': alignment_rate
        })

        if verbose:
            print(f"  Threshold {mid:.3f}: {len(aligned_pairs)} pairs ({alignment_rate*100:.1f}%)")

        # Decide direction based on alignment rate
        # We want high alignment rate, so if it's too low, reduce threshold
        if alignment_rate < 0.7:  # Target at least 70% alignment
            high = mid
        else:
            low = mid

    # Find the best threshold from tested values
    best_result = max(results, key=lambda x: (x['alignment_rate'], -x['threshold']))
    optimal_threshold = best_result['threshold']

    if verbose:
        print()
        print("=" * 80)
        print("OPTIMIZATION COMPLETE")
        print("=" * 80)
        print(f"Optimal threshold: {optimal_threshold:.3f}")
        print(f"Alignment rate: {best_result['alignment_rate']*100:.1f}%")
        print(f"Aligned pairs: {best_result['aligned_pairs']}/{len(aligner.ud_sentences)}")
        print()

    return {
        'optimal_threshold': optimal_threshold,
        'alignment_rate': best_result['alignment_rate'],
        'aligned_pairs': best_result['aligned_pairs'],
        'total_reference': len(aligner.ud_sentences),
        'all_results': results
    }


def convert_and_validate_complete_hdtb(
    direction: str = "both",
    cpg_data_dir: Path = None,
    ud_data_dir: Path = None,
    output_dir: Path = None,
    project_root: Path = None,
    generate_converted_files: bool = True,
#    validate_conversion: bool = True,
    validate_conversion: bool = False,
    verbose: bool = True
) -> dict:
    """Convert and/or validate complete HDTB treebank in one or both directions.

    This function can perform:
    1. ONLY conversion (validate_conversion=False) - converts ALL data
    2. ONLY validation (generate_converted_files=False) - validates existing conversions
    3. BOTH conversion AND validation (both True)

    Args:
        direction: Conversion direction:
            - "cpg_to_ud": CPG-SSF → UD-CoNLL-U only
            - "ud_to_cpg": UD-CoNLL-U → CPG-SSF only
            - "both": Both directions (default)
        cpg_data_dir: CPG-SSF data directory (default: input/original/Data)
        ud_data_dir: UD-CoNLL-U directory (default: output/original/UD_Hindi-HDTB)
        output_dir: Output directory (default: output/conversion_validation)
        project_root: Project root directory
        generate_converted_files: Generate converted output files (default: True)
        validate_conversion: Validate converted files (default: True)
        verbose: Print progress messages (default: True)

    Returns:
        dict: Results with keys:
            - 'cpg_to_ud': CPG→UD conversion and validation results
            - 'ud_to_cpg': UD→CPG conversion and validation results
            - 'files_generated': List of output file paths
            - 'overall_stats': Combined statistics

    Examples:
        >>> # Convert and validate in both directions
        >>> results = convert_and_validate_complete_hdtb(direction="both")
        >>> print(f"CPG→UD accuracy: {results['cpg_to_ud']['accuracy']:.2%}")
        >>> print(f"Files generated: {results['files_generated']}")

        >>> # CPG→UD conversion only
        >>> results = convert_and_validate_complete_hdtb(
        ...     direction="cpg_to_ud",
        ...     output_dir=Path("output/cpg_to_ud_conversion")
        ... )

        >>> # UD→CPG with custom paths
        >>> results = convert_and_validate_complete_hdtb(
        ...     direction="ud_to_cpg",
        ...     ud_data_dir=Path("custom/ud/path"),
        ...     output_dir=Path("output/ud_to_cpg")
        ... )
    """
    # Set default paths
    if project_root is None:
        project_root = get_project_root()

    if cpg_data_dir is None:
        cpg_data_dir = project_root / "input" / "original" / "Data"
    else:
        cpg_data_dir = Path(cpg_data_dir)

    if ud_data_dir is None:
        ud_data_dir = project_root / "output" / "original" / "UD_Hindi-HDTB"
    else:
        ud_data_dir = Path(ud_data_dir)

    if output_dir is None:
        output_dir = project_root / "output" / "conversion_validation"
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Initialize components
    reader = SSFReader()
    writer = SSFWriter()
    converter = CoNLLUConverter()
    validator = TreebankValidator()

    results = {
        'cpg_to_ud': {},
        'ud_to_cpg': {},
        'files_generated': [],
        'overall_stats': {}
    }

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # CPG → UD Conversion
    if direction in ["cpg_to_ud", "both"]:
        if verbose:
            print("=" * 80)
            print("CPG-SSF → UD-CoNLL-U CONVERSION AND VALIDATION")
            print("=" * 80)
            print()

        cpg_to_ud_dir = output_dir / "cpg_to_ud"
        cpg_to_ud_dir.mkdir(parents=True, exist_ok=True)

        # Process all domains
        domain_results = {}
        all_converted_sentences = []

        # Error tracking
        failed_files = []
        failed_sentences = []
        total_files_processed = 0
        total_sentences_read = 0

        if verbose:
            print("Step 1: Converting CPG-SSF files to CoNLL-U...")
            print("-" * 80)

        # Find all CPG-SSF files
        cpg_files = list(cpg_data_dir.rglob("*.txt")) + list(cpg_data_dir.rglob("*.dat"))

        if verbose:
            print(f"Found {len(cpg_files)} CPG-SSF files")

        total_sentences = 0
        for cpg_file in cpg_files:
            total_files_processed += 1
            try:
                # Determine domain from path
                rel_path = cpg_file.relative_to(cpg_data_dir)
                domain = rel_path.parts[0] if len(rel_path.parts) > 1 else "root"

                # Read CPG-SSF file
                sentences = reader.read_multiple_sentences(str(cpg_file))
                total_sentences_read += len(sentences)

                if generate_converted_files and sentences:
                    # Create domain output directory
                    domain_dir = cpg_to_ud_dir / domain
                    domain_dir.mkdir(parents=True, exist_ok=True)

                    # Convert to CoNLL-U (try each sentence individually to track failures)
                    successfully_converted = []
                    for idx, sentence in enumerate(sentences):
                        try:
                            # Test conversion by calling to_conllu
                            converter.to_conllu(sentence, include_sentence_boundary=True)
                            successfully_converted.append(sentence)
                        except Exception as conv_error:
                            failed_sentences.append({
                                'file': str(cpg_file),
                                'sentence_index': idx,
                                'error': str(conv_error)
                            })
                            if verbose and len(failed_sentences) <= 10:  # Show first 10 errors
                                print(f"  Warning: Failed to convert sentence {idx} in {cpg_file.name}: {conv_error}")

                    if successfully_converted:
                        output_file = domain_dir / f"{cpg_file.stem}.conllu"
                        converter.write_conllu_file(successfully_converted, str(output_file))
                        results['files_generated'].append(str(output_file))

                        all_converted_sentences.extend(successfully_converted)
                        total_sentences += len(successfully_converted)

                        if domain not in domain_results:
                            domain_results[domain] = {'files': 0, 'sentences': 0, 'failed_sentences': 0}
                        domain_results[domain]['files'] += 1
                        domain_results[domain]['sentences'] += len(successfully_converted)
                        domain_results[domain]['failed_sentences'] += (len(sentences) - len(successfully_converted))

            except Exception as e:
                failed_files.append({
                    'file': str(cpg_file),
                    'error': str(e)
                })
                if verbose:
                    print(f"  Warning: Failed to process {cpg_file.name}: {e}")

        if verbose:
            print(f"✓ Converted {total_sentences} sentences from {total_files_processed} files")
            print(f"  Total sentences read: {total_sentences_read}")
            print(f"  Successfully converted: {total_sentences}")
            print(f"  Failed to convert: {len(failed_sentences)} sentences in {len(failed_files)} files")
            print(f"  Success rate: {100*total_sentences/total_sentences_read:.2f}%" if total_sentences_read > 0 else "  Success rate: N/A")
            print(f"  Domains: {', '.join(domain_results.keys())}")

        # Save error log
        if failed_sentences or failed_files:
            error_log_file = cpg_to_ud_dir / f"conversion_errors_{timestamp}.json"
            error_log = {
                'summary': {
                    'total_files_processed': total_files_processed,
                    'total_sentences_read': total_sentences_read,
                    'successfully_converted': total_sentences,
                    'failed_sentences': len(failed_sentences),
                    'failed_files': len(failed_files),
                    'success_rate': total_sentences/total_sentences_read if total_sentences_read > 0 else 0
                },
                'failed_files': failed_files,
                'failed_sentences': failed_sentences[:100]  # Save first 100 failed sentences
            }
            with open(error_log_file, 'w', encoding='utf-8') as f:
                json.dump(error_log, f, indent=2, ensure_ascii=False)

            if verbose:
                print(f"  Error log saved to: {error_log_file}")

        # Validation against reference UD
        if validate_conversion and ud_data_dir.exists():
            if verbose:
                print("\nStep 2: Validating against reference UD treebank...")
                print("-" * 80)

            # Combine all converted CoNLL-U files
            combined_converted = cpg_to_ud_dir / f"all_converted_{timestamp}.conllu"
            all_conllu_files = list(cpg_to_ud_dir.rglob("*.conllu"))

            with open(combined_converted, 'w', encoding='utf-8') as out_f:
                for conllu_file in all_conllu_files:
                    with open(conllu_file, 'r', encoding='utf-8') as in_f:
                        out_f.write(in_f.read())
                        out_f.write("\n\n")

            results['files_generated'].append(str(combined_converted))

            # Load reference UD files
            reference_files = list(ud_data_dir.glob("*.conllu"))
            if reference_files:
                # Use first reference file for validation sample
                ref_file = reference_files[0]

                validation_result = convert_and_validate(
                    ssf_file=None,  # Already converted
                    conllu_file=str(combined_converted),
                    reference_conllu=str(ref_file),
                    output_conllu=None,
                    direction="to_conllu",
                    bidirectional=False,
                    report_file=str(output_dir / f"cpg_to_ud_validation_{timestamp}.txt"),
                    verbose=False
                )

                if validation_result.forward_report:
                    results['cpg_to_ud'] = {
                        'total_files': len(cpg_files),
                        'total_sentences': total_sentences,
                        'domains': domain_results,
                        'validation': {
                            'total_tokens': validation_result.forward_report.total_tokens,
                            'mismatches': len(validation_result.forward_report.mismatches),
                            'accuracy': validation_result.forward_report.statistics['overall_accuracy']
                        }
                    }

                    if verbose:
                        print(f"✓ Validation complete")
                        print(f"  Accuracy: {100*results['cpg_to_ud']['validation']['accuracy']:.2f}%")
        else:
            results['cpg_to_ud'] = {
                'total_files': total_files_processed,
                'total_sentences': total_sentences,
                'domains': domain_results
            }

        # Add error statistics to results
        results['cpg_to_ud']['error_stats'] = {
            'total_sentences_read': total_sentences_read,
            'successfully_converted': total_sentences,
            'failed_sentences': len(failed_sentences),
            'failed_files': len(failed_files),
            'success_rate': total_sentences/total_sentences_read if total_sentences_read > 0 else 0
        }

    # UD → CPG Conversion
    if direction in ["ud_to_cpg", "both"]:
        if verbose:
            print("\n" + "=" * 80)
            print("UD-CoNLL-U → CPG-SSF CONVERSION AND VALIDATION")
            print("=" * 80)
            print()

        ud_to_cpg_dir = output_dir / "ud_to_cpg"
        ud_to_cpg_dir.mkdir(parents=True, exist_ok=True)

        if verbose:
            print("Step 1: Converting UD-CoNLL-U files to CPG-SSF...")
            print("-" * 80)

        # Find all UD files
        ud_files = list(ud_data_dir.glob("*.conllu"))

        if verbose:
            print(f"Found {len(ud_files)} UD-CoNLL-U files")

        total_sentences = 0
        for ud_file in ud_files:
            try:
                if generate_converted_files:
                    # Convert to SSF
                    output_file = ud_to_cpg_dir / f"{ud_file.stem}.txt"
                    sentences = converter.read_conllu_file(str(ud_file))
                    writer.write_multiple_to_file(sentences, str(output_file))
                    results['files_generated'].append(str(output_file))
                    total_sentences += len(sentences)

            except Exception as e:
                if verbose:
                    print(f"  Warning: Failed to process {ud_file}: {e}")

        if verbose:
            print(f"✓ Converted {total_sentences} sentences from {len(ud_files)} files")

        # Round-trip validation
        if validate_conversion:
            if verbose:
                print("\nStep 2: Validating round-trip (UD→SSF→UD)...")
                print("-" * 80)

            roundtrip_errors = 0
            roundtrip_tested = 0

            for ud_file in ud_files[:1]:  # Test first file
                try:
                    validation_result = convert_and_validate(
                        conllu_file=str(ud_file),
                        output_ssf=str(ud_to_cpg_dir / f"{ud_file.stem}_temp.txt"),
                        direction="to_ssf",
                        bidirectional=True,
                        report_file=str(output_dir / f"ud_to_cpg_validation_{timestamp}.txt"),
                        verbose=False
                    )

                    if validation_result.roundtrip_report:
                        roundtrip_errors += len(validation_result.roundtrip_report.mismatches)
                        roundtrip_tested += validation_result.roundtrip_report.total_sentences

                except Exception as e:
                    if verbose:
                        print(f"  Warning: Validation failed for {ud_file}: {e}")

            results['ud_to_cpg'] = {
                'total_files': len(ud_files),
                'total_sentences': total_sentences,
                'validation': {
                    'tested_sentences': roundtrip_tested,
                    'roundtrip_errors': roundtrip_errors
                }
            }

            if verbose:
                print(f"✓ Round-trip validation complete")
                print(f"  Tested: {roundtrip_tested} sentences")
                print(f"  Errors: {roundtrip_errors}")
        else:
            results['ud_to_cpg'] = {
                'total_files': len(ud_files),
                'total_sentences': total_sentences
            }

    # Overall statistics
    results['overall_stats'] = {
        'direction': direction,
        'output_directory': str(output_dir),
        'total_files_generated': len(results['files_generated']),
        'timestamp': timestamp
    }

    if verbose:
        print("\n" + "=" * 80)
        print("CONVERSION AND VALIDATION COMPLETE")
        print("=" * 80)
        print(f"\nOutput directory: {output_dir}")
        print(f"Files generated: {len(results['files_generated'])}")

        if 'cpg_to_ud' in results and results['cpg_to_ud']:
            print(f"\nCPG→UD Conversion:")
            print(f"  Sentences read: {results['cpg_to_ud'].get('error_stats', {}).get('total_sentences_read', 0)}")
            print(f"  Successfully converted: {results['cpg_to_ud'].get('total_sentences', 0)}")
            if 'error_stats' in results['cpg_to_ud']:
                error_stats = results['cpg_to_ud']['error_stats']
                print(f"  Failed: {error_stats.get('failed_sentences', 0)} sentences")
                print(f"  Success rate: {100*error_stats.get('success_rate', 0):.2f}%")
        if 'ud_to_cpg' in results and results['ud_to_cpg']:
            print(f"\nUD→CPG Conversion:")
            print(f"  Sentences converted: {results['ud_to_cpg'].get('total_sentences', 0)}")

    return results


def main():
    """Main entry point for command-line usage."""
    # Define paths relative to project root
    project_root = get_project_root()

    # Parse command-line arguments
    import argparse
    parser = argparse.ArgumentParser(
        description="HDTB Treebank: Conversion and Validation Tools",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # 1. CONVERSION ONLY - Convert ALL CPG-SSF to UD-CoNLL-U (all domains, ~33K sentences)
  python -m bhaashik.ssf.scripts.verify_hdtb_conversion --mode convert --operation conversion --direction cpg_to_ud

  # 2. VALIDATION ONLY - Validate converted data against UD reference (alignment-based)
  python -m bhaashik.ssf.scripts.verify_hdtb_conversion --mode convert --operation validation

  # 3. CONVERSION + VALIDATION - Convert and validate in one command
  python -m bhaashik.ssf.scripts.verify_hdtb_conversion --mode convert --operation both --direction cpg_to_ud

  # 4. BIDIRECTIONAL CONVERSION - Convert in both directions
  python -m bhaashik.ssf.scripts.verify_hdtb_conversion --mode convert --operation conversion --direction both

  # 5. LEGACY VERIFICATION MODE - Alignment-based verification
  python -m bhaashik.ssf.scripts.verify_hdtb_conversion --mode verify --max-sentences 500

  # With custom paths
  python -m bhaashik.ssf.scripts.verify_hdtb_conversion --mode convert --operation validation \\
      --output-dir output/my_validation \\
      --ud-dir output/original/UD_Hindi-HDTB
        """
    )
    parser.add_argument(
        '--mode',
        choices=['verify', 'convert'],
        default='convert',
        help='Operation mode: verify (alignment-based) or convert (file conversion)'
    )
    parser.add_argument(
        '--operation',
        choices=['conversion', 'validation', 'both'],
        default='conversion',
        help='Operation type for convert mode: conversion (only), validation (only), or both'
    )
    parser.add_argument(
        '--direction',
        choices=['cpg_to_ud', 'ud_to_cpg', 'both'],
        default='cpg_to_ud',
        help='Conversion direction (for convert mode only)'
    )
    parser.add_argument(
        '--cpg-dir',
        type=Path,
        help='CPG-SSF data directory (default: input/original/Data)'
    )
    parser.add_argument(
        '--ud-dir',
        type=Path,
        help='UD-CoNLL-U data directory (default: output/original/UD_Hindi-HDTB)'
    )
    parser.add_argument(
        '--output-dir',
        type=Path,
        help='Output directory (default: output/verification or output/conversion_validation)'
    )
    parser.add_argument(
        '--max-sentences',
        type=int,
        help='Maximum sentences to process for validation (default: 100, verify mode only)'
    )
    parser.add_argument(
        '--min-similarity',
        type=float,
        default=0.8,
        help='Minimum similarity for text/transliteration matching (default: 0.8)'
    )

    args = parser.parse_args()

    try:
        if args.mode == 'verify':
            # Alignment-based verification
            results = verify_complete_hdtb_treebank(
                cpg_data_dir=args.cpg_dir,
                ud_data_dir=args.ud_dir,
                output_dir=args.output_dir,
                project_root=project_root,
                max_sentences=args.max_sentences,
                min_similarity=args.min_similarity,
                verbose=True
            )
        else:  # convert mode
            if args.operation == 'conversion':
                # Conversion only (no validation)
                results = convert_complete_hdtb(
                    direction=args.direction,
                    cpg_data_dir=args.cpg_dir,
                    ud_data_dir=args.ud_dir,
                    output_dir=args.output_dir,
                    project_root=project_root,
                    verbose=True
                )
            elif args.operation == 'validation':
                # Validation only (no conversion)
                results = validate_converted_data(
                    converted_dir=args.output_dir,
                    reference_dir=args.ud_dir,
                    project_root=project_root,
                    min_similarity=args.min_similarity,
                    verbose=True
                )
            else:  # both
                # Conversion + validation
                results = convert_and_validate_complete_hdtb(
                    direction=args.direction,
                    cpg_data_dir=args.cpg_dir,
                    ud_data_dir=args.ud_dir,
                    output_dir=args.output_dir,
                    project_root=project_root,
                    generate_converted_files=True,
                    validate_conversion=True,
                    verbose=True
                )
        return 0
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
