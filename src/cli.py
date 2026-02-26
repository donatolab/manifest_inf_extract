"""
cli.py - Command-line interface for manifest extraction.

Usage examples
--------------
# Use the default config.yml in the current working directory:
    python src/cli.py

# Provide an explicit config file:
    python src/cli.py --config path/to/config.yml

# Override / provide directories directly (uses patterns from config):
    python src/cli.py --path "P:/deepstorage/20240423"

# Multiple paths at once:
    python src/cli.py --path "P:/storage/2024" "P:/storage/2025"

# Combine: use config for patterns but override the directories:
    python src/cli.py --config myconfig.yml --path "D:/data"
"""

import argparse
import sys
from pathlib import Path

# Allow running from the repo root without installing as a package.
sys.path.insert(0, str(Path(__file__).parent))

from extract import (
    load_config,
    patterns_from_config,
    scan_files,
    print_results,
)

# ---------------------------------------------------------------------------
# Default locations
# ---------------------------------------------------------------------------

# Looks for config.yml next to this script first, then in the working directory.
_DEFAULT_CONFIG_CANDIDATES = [
    Path(__file__).parent.parent / "config.yml",  # repo root
    Path.cwd() / "config.yml",                    # current working directory
]


def _find_default_config() -> Path:
    for candidate in _DEFAULT_CONFIG_CANDIDATES:
        if candidate.exists():
            return candidate
    # Return the repo-root path even if it doesn't exist yet (error later).
    return _DEFAULT_CONFIG_CANDIDATES[0]


# ---------------------------------------------------------------------------
# CLI argument parsing
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="manifest-extract",
        description=(
            "Scan manifest files for configurable regex patterns.\n\n"
            "If no arguments are given, the tool looks for a 'config.yml' "
            "in the repository root and the current working directory."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--config", "-c",
        metavar="CONFIG_FILE",
        default=None,
        help=(
            "Path to the YAML configuration file. "
            "Defaults to 'config.yml' in the repository root or current directory."
        ),
    )

    parser.add_argument(
        "--path", "-p",
        metavar="DIR",
        nargs="+",
        default=None,
        help=(
            "One or more directory paths to scan. "
            "When provided, these override the 'directories' list in the config file. "
            "Patterns and other settings are still taken from the config file."
        ),
    )

    parser.add_argument(
        "--extension", "-e",
        metavar="EXT",
        default=None,
        help=(
            "File extension to filter on (e.g. '.manifest'). "
            "Overrides 'file_extension' in the config file when provided."
        ),
    )

    parser.add_argument(
        "--recursive", "-r",
        action="store_true",
        default=None,
        help="Scan directories recursively. Overrides 'recursive' in the config file.",
    )

    return parser


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main(argv=None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    # ------------------------------------------------------------------
    # Resolve config file
    # ------------------------------------------------------------------
    config_path = Path(args.config) if args.config else _find_default_config()

    try:
        config = load_config(config_path)
        print(f"Using config: {config_path}")
    except FileNotFoundError:
        if args.config:
            # User explicitly requested a config that doesn't exist → hard error.
            parser.error(f"Config file not found: {config_path}")
        else:
            # No explicit config and no default found → use empty config.
            print(
                "Warning: no config.yml found. "
                "Using built-in defaults (DON IDs, .manifest extension)."
            )
            config = {}

    # ------------------------------------------------------------------
    # Resolve directories: CLI --path overrides config 'directories'
    # ------------------------------------------------------------------
    directories = args.path or config.get("directories", [])
    if not directories:
        parser.error(
            "No directories to scan. "
            "Provide --path on the command line or set 'directories' in the config file."
        )

    # ------------------------------------------------------------------
    # Resolve patterns
    # ------------------------------------------------------------------
    patterns = patterns_from_config(config)
    if not patterns:
        # Fallback: extract DON IDs
        from extract import PatternConfig
        print("Warning: no patterns defined in config. Falling back to DON ID extraction.")
        patterns = [PatternConfig("DON_ID", r"DON-?\d+", case_insensitive=True)]

    # ------------------------------------------------------------------
    # Resolve other settings (CLI flags override config)
    # ------------------------------------------------------------------
    file_extension = args.extension if args.extension is not None else config.get("file_extension", ".manifest")
    recursive = args.recursive if args.recursive else config.get("recursive", False)

    # ------------------------------------------------------------------
    # Run scan & display results
    # ------------------------------------------------------------------
    print(f"Scanning {len(directories)} director(y/ies) for {len(patterns)} pattern(s)...")
    results = scan_files(directories, patterns, file_extension, recursive)

    if not results:
        print("No matches found.")
        return

    sort_output = config.get("output", {}).get("sort", True)
    print_results(results, sort=sort_output)


if __name__ == "__main__":
    main()
