"""
extract.py - Core manifest extraction library.

Provides generic, reusable functions to scan manifest files for any
user-defined regex patterns. Supports multiple directories, configurable
file extensions, and structured result output.
"""

import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Set, Union
import yaml


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

class PatternConfig:
    """Represents a single named search pattern."""

    def __init__(self, name: str, pattern: str, case_insensitive: bool = True):
        self.name = name
        self.raw_pattern = pattern
        flags = re.IGNORECASE if case_insensitive else 0
        self.regex = re.compile(pattern, flags)

    def __repr__(self) -> str:
        return f"PatternConfig(name={self.name!r}, pattern={self.raw_pattern!r})"


# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------

def load_config(config_path: Union[str, Path]) -> dict:
    """
    Load and return the YAML configuration from *config_path*.

    Args:
        config_path: Path to the config.yml file.

    Returns:
        Parsed configuration as a plain Python dict.

    Raises:
        FileNotFoundError: If *config_path* does not exist.
        yaml.YAMLError: If the file cannot be parsed as valid YAML.
    """
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def patterns_from_config(config: dict) -> List[PatternConfig]:
    """
    Build a list of :class:`PatternConfig` objects from a loaded config dict.

    Args:
        config: Dict as returned by :func:`load_config`.

    Returns:
        List of PatternConfig objects.
    """
    raw_patterns = config.get("patterns", [])
    result = []
    for entry in raw_patterns:
        result.append(
            PatternConfig(
                name=entry["name"],
                pattern=entry["pattern"],
                case_insensitive=entry.get("case_insensitive", True),
            )
        )
    return result


# ---------------------------------------------------------------------------
# Core scanning
# ---------------------------------------------------------------------------

def scan_files(
    directories: Union[str, List[str]],
    patterns: List[PatternConfig],
    file_extension: str = ".manifest",
    recursive: bool = False,
) -> Dict[str, Dict[str, Set[str]]]:
    """
    Scan manifest files in one or more directories for all provided patterns.

    Args:
        directories: A single directory path or a list of directory paths.
        patterns:    List of :class:`PatternConfig` objects to search for.
        file_extension: File extension to filter on (e.g. ``".manifest"``).
                        Pass ``""`` or ``None`` to scan all files.
        recursive:   When *True*, scan sub-directories recursively.

    Returns:
        Nested dict ``{filename: {pattern_name: {match, ...}, ...}, ...}``

    Example::

        results = scan_files(
            ["P:/deepstorage/20240423"],
            [PatternConfig("DON_ID", r"DON-?\\d+")],
        )
        for fname, hits in results.items():
            print(fname, hits["DON_ID"])
    """
    if isinstance(directories, (str, Path)):
        directories = [directories]

    extension = (file_extension or "").lower()
    # results[filename][pattern_name] = set of unique matches
    results: Dict[str, Dict[str, Set[str]]] = defaultdict(
        lambda: {p.name: set() for p in patterns}
    )

    for directory in directories:
        directory = Path(directory)
        if not directory.exists():
            print(f"Warning: directory does not exist and will be skipped: {directory}")
            continue

        file_iter = directory.rglob("*") if recursive else directory.iterdir()
        for file_path in file_iter:
            if not file_path.is_file():
                continue
            if extension and file_path.suffix.lower() != extension:
                continue

            _scan_single_file(file_path, patterns, results)

    return dict(results)


def _scan_single_file(
    file_path: Path,
    patterns: List[PatternConfig],
    results: dict,
) -> None:
    """Read *file_path* line-by-line and collect matches for every pattern."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                for pat in patterns:
                    for match in pat.regex.findall(line):
                        results[file_path.name][pat.name].add(match.upper())
    except Exception as exc:
        print(f"Error reading {file_path}: {exc}")


# ---------------------------------------------------------------------------
# Convenience helpers (backwards-compatible high-level API)
# ---------------------------------------------------------------------------

def extract_don_ids_by_file(directory: Union[str, List[str]]) -> Dict[str, Set[str]]:
    """
    Backwards-compatible helper: extract DON IDs from manifest files.

    Args:
        directory: Single directory path or list of directory paths.

    Returns:
        Dict mapping each manifest filename to a set of unique DON ID strings.
    """
    don_pattern = PatternConfig("DON_ID", r"DON-?\d+", case_insensitive=True)
    raw = scan_files(directory, [don_pattern])
    return {fname: hits["DON_ID"] for fname, hits in raw.items()}


def scan_from_config(config_path: Union[str, Path]) -> Dict[str, Dict[str, Set[str]]]:
    """
    Run a full scan using settings loaded from a YAML config file.

    Args:
        config_path: Path to the config.yml file.

    Returns:
        Same nested dict as :func:`scan_files`.
    """
    config = load_config(config_path)

    directories: List[str] = config.get("directories", [])
    if not directories:
        raise ValueError("Config must specify at least one directory under 'directories'.")

    patterns = patterns_from_config(config)
    if not patterns:
        raise ValueError("Config must specify at least one entry under 'patterns'.")

    file_extension: str = config.get("file_extension", ".manifest")
    recursive: bool = config.get("recursive", False)

    return scan_files(directories, patterns, file_extension, recursive)


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def print_results(
    results: Dict[str, Dict[str, Set[str]]],
    sort: bool = True,
) -> None:
    """
    Pretty-print scan results to stdout.

    Args:
        results: Nested dict as returned by :func:`scan_files`.
        sort:    Sort filenames and matches alphabetically.
    """
    file_names = sorted(results.keys()) if sort else list(results.keys())
    for fname in file_names:
        print(f"\nManifest file: {fname}")
        pattern_hits = results[fname]
        pattern_names = sorted(pattern_hits.keys()) if sort else list(pattern_hits.keys())
        for pname in pattern_names:
            matches = sorted(pattern_hits[pname]) if sort else list(pattern_hits[pname])
            if matches:
                print(f"  [{pname}]")
                for m in matches:
                    print(f"    {m}")
