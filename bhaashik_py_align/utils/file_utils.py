"""
File utility helpers mirroring the Java FileUtils class.

Provides helpers to extract sections from files, join them, and write
path/line-number mappings. Designed to stay close to the original API while
using Pythonic I/O.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional

from bhaashik_py_align.dto.datastr.concurrent_linked_hash_map import (
    ConcurrentLinkedHashMap,
)


class FileUtils:
    """Utility functions for file extraction and writing."""

    @staticmethod
    def extract_and_create_numbered_files(
        source_dir_path: str,
        encoding: str,
        destination_dir: Optional[str],
        file_extension_string: Optional[str],
        beginning_file_name_marker: str,
        ending_file_name_marker: str,
        from_name_suffix: Optional[str],
        to_file_name_suffix: Optional[str],
        concatenated_file_path: str,
        path_to_line_num_map_path: str,
    ) -> None:
        """
        Extract sections from files, then write concatenated output plus a path→line map.
        """
        joined = FileUtils.join_files_and_map_names_to_line_num(
            source_dir_path,
            encoding,
            destination_dir,
            file_extension_string,
            beginning_file_name_marker,
            ending_file_name_marker,
            from_name_suffix,
            to_file_name_suffix,
        )

        FileUtils.write_files_paths_lines_map_to_file(
            joined, encoding, concatenated_file_path, path_to_line_num_map_path
        )

    @staticmethod
    def join_files_and_map_names_to_line_num(
        source_dir_path: str,
        encoding: str,
        destination_file_path: Optional[str],
        file_extension_string: Optional[str],
        beginning_file_name_marker: str,
        ending_file_name_marker: str,
        from_name_suffix: Optional[str],
        to_file_name_suffix: Optional[str],
    ) -> ConcurrentLinkedHashMap[str, List[str]]:
        """
        Read all files in a directory, extract marked sections, and return a path→lines map.
        """
        joined_map: ConcurrentLinkedHashMap[str, List[str]] = ConcurrentLinkedHashMap()
        src_dir = Path(source_dir_path)

        if not src_dir.exists():
            return joined_map

        for file_path in sorted(src_dir.iterdir()):
            if not file_path.is_file():
                continue

            if file_extension_string and not file_path.name.endswith(file_extension_string):
                continue

            if from_name_suffix and not file_path.name.endswith(from_name_suffix):
                continue

            file_map = FileUtils.read_and_extract_lines(
                file_path,
                encoding,
                beginning_file_name_marker,
                ending_file_name_marker,
            )

            for key, value in file_map.items():
                joined_map.put(key, value)

        return joined_map

    @staticmethod
    def read_and_extract_lines(
        src_file: str | Path,
        encoding: str,
        beginning_file_name_marker: str,
        ending_file_name_marker: str,
    ) -> ConcurrentLinkedHashMap[str, List[str]]:
        """
        Extract blocks of text between file name markers into a path→lines map.
        """
        file_name_lines_map: ConcurrentLinkedHashMap[str, List[str]] = (
            ConcurrentLinkedHashMap()
        )

        src_path = Path(src_file)

        with src_path.open(encoding=encoding) as reader:
            lines: List[str] = []
            dest_file: Optional[Path] = None

            for raw_line in reader:
                line = raw_line.rstrip("\n")

                if line.startswith(beginning_file_name_marker) and line.endswith(
                    ending_file_name_marker
                ):
                    # Flush previous block before starting a new one
                    if lines and dest_file is not None:
                        file_name_lines_map.put(str(dest_file), lines)
                        lines = []

                    begin_index = line.find(beginning_file_name_marker)
                    end_index = line.find(ending_file_name_marker)
                    file_name = line[
                        begin_index : end_index + len(ending_file_name_marker)
                    ]

                    # Use the source file's parent directory for extracted paths
                    dest_file = src_path.parent / file_name
                elif line.strip():
                    lines.append(line)

            if lines and dest_file is not None:
                file_name_lines_map.put(str(dest_file), lines)

        return file_name_lines_map

    @staticmethod
    def write_lines_to_files_from_map(
        file_name_lines_map: ConcurrentLinkedHashMap[str, List[str]],
        encoding: str,
        replace_file_name_suffix: Optional[str],
        with_file_name_suffix: Optional[str],
        destination_path: Optional[str],
    ) -> None:
        """
        Write extracted lines back to files, optionally replacing suffixes.
        """
        for file_path, lines in file_name_lines_map.items():
            src_path = Path(file_path)
            parent = src_path.parent
            file_name = src_path.name

            if replace_file_name_suffix and replace_file_name_suffix in file_name:
                suffix_begin_index = file_name.rfind(replace_file_name_suffix)
                file_name = file_name[:suffix_begin_index]

            if with_file_name_suffix is not None:
                target_path = parent / f"{file_name}{with_file_name_suffix}"
            else:
                target_path = parent / file_name

            FileUtils.write_lines_to_file(
                str(target_path), encoding, destination_path, lines
            )

    @staticmethod
    def write_files_paths_lines_map_to_file(
        joined_files_path_lines_map: ConcurrentLinkedHashMap[str, List[str]],
        encoding: str,
        concatenated_file_path: str,
        path_to_line_num_map_path: str,
    ) -> None:
        """
        Write concatenated lines and a path→line-number mapping to disk.
        """
        path_to_line_num_map: ConcurrentLinkedHashMap[str, str] = (
            ConcurrentLinkedHashMap()
        )

        concatenated_lines: List[str] = []
        line_num = 1

        for file_path, lines in joined_files_path_lines_map.items():
            path_to_line_num_map.put(file_path, str(line_num))
            line_num += len(lines)
            concatenated_lines.extend(lines)

        FileUtils.write_path_to_line_num_map(
            path_to_line_num_map, encoding, path_to_line_num_map_path
        )
        FileUtils.write_lines_to_file(concatenated_file_path, encoding, None, concatenated_lines)

    @staticmethod
    def write_path_to_line_num_map(
        path_to_line_num_map: ConcurrentLinkedHashMap[str, str],
        encoding: str,
        concatenated_file_path: str,
    ) -> None:
        """Persist a path→line-number mapping to disk."""
        target = Path(concatenated_file_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        lines = [
            f"{path}\t<<::==::>>\t{int(line_num)}"
            for path, line_num in path_to_line_num_map.items()
        ]

        target.write_text("\n".join(lines) + ("\n" if lines else ""), encoding=encoding)

    @staticmethod
    def write_lines_to_file(
        file_name: str,
        encoding: str,
        destination_path: Optional[str],
        lines: Iterable[str],
    ) -> None:
        """
        Write a sequence of lines to a file.
        """
        if destination_path is None or not Path(destination_path).exists():
            target = Path(file_name)
        else:
            target = Path(destination_path) / Path(file_name)

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "\n".join(lines) + ("\n" if lines else ""),
            encoding=encoding,
        )
