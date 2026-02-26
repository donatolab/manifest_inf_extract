# Manifest Information Extractor

A generic, configurable tool for scanning `.manifest` files (or any text-based files) and extracting structured information using regular expressions.

Originally created to extract **DON IDs** from deep-storage manifest archives, the tool is fully parameterised and can match any pattern you define in the configuration file.

> If you want to **quickly find DON IDs** in your manifests simply open configure the environment and run the `Quick_use.ipynb` notebook in the `examples` folder. For a detailed walkthrough of all features and configuration options, see `Usage_explanation.ipynb`. 

> Ensure that you mounted the relevant storage paths before running the notebooks as [explained in the Wiki](https://wiki.biozentrum.unibas.ch/spaces/BZRGFD02/pages/603605459/Deep+Storage+Donato+Lab): 
> - `\\puma.scicore.p.unibas.ch\biopz-a-scicore-rg-fd02-data01$`

---

## Table of Contents

- [Repository Structure](#repository-structure)
- [Environment Setup](#environment-setup)
- [Configuration File](#configuration-file)
- [Command-Line Interface](#command-line-interface)
- [Using the Python API](#using-the-python-api)
- [Running the Example Notebook](#running-the-example-notebook)

---

## Repository Structure

```
manifest-extract/
├── src/
│   ├── extract.py      # Core library (scanning, pattern matching, config loading)
│   └── cli.py          # Command-line entry point
├── examples/
│   ├── Quick_use.ipynb   # Quick demonstration of Search of DON IDs in manifests
│   └── Usage_explanation.ipynb   # Walkthrough notebook
├── config.yml          # Default configuration file (edit this first)
├── environment.yml     # Conda environment definition
└── README.md
```

---

## Environment Setup

The project requires **Python 3.11** and **PyYAML**. The recommended way to manage the environment is via [conda](https://www.anaconda.com/download/success).

### 1 – Create the conda environment

```bash
conda env create -f environment.yml
```

### 2 – Activate the environment

```bash
conda activate manifest-extract
```

---

## Configuration File

`config.yml` is the central control file. Open it in any text editor — every field is documented inline with comments.

### Key sections

| Section | Purpose |
|---|---|
| `directories` | List of paths to scan. Accepts absolute or relative paths. |
| `file_extension` | Only files with this extension are read (e.g. `.manifest`). Use `""` for all files. |
| `recursive` | `false` (default) scans only the top-level folder; `true` walks sub-directories. |
| `patterns` | One or more named regex rules. Each entry has `name`, `pattern`, and `case_insensitive`. |
| `output.sort` | Sort filenames and matches alphabetically in the output. |

### Adding a custom pattern

Open `config.yml` and append a new entry under `patterns`:

```yaml
patterns:
  - name: DON_ID
    pattern: "DON-?\\d+"
    case_insensitive: true

  - name: TICKET
    pattern: "TICKET-\\d{4,8}"
    case_insensitive: false
```

All defined patterns are evaluated against every matching file in a single pass, so there is no performance cost for adding more patterns.

---

## Command-Line Interface

The CLI is in `src/cli.py`. Activate the conda environment first, then run:

### Default run (uses `config.yml` automatically)

```bash
python src/cli.py
```

The tool searches for `config.yml` in the repository root, then in the current working directory. No argument is required when the file exists at either location.

### Explicit config path

```bash
python src/cli.py --config path/to/my_config.yml
# short form:
python src/cli.py -c path/to/my_config.yml
```

### Override directories at runtime

Provide one or more paths with `--path` (or `-p`). Patterns and all other settings are still read from the config file. The `directories` key in the config is ignored when `--path` is given.

```bash
# Single path
python src/cli.py --path "P:/deepstorage/20240423"

# Multiple paths
python src/cli.py --path "P:/deepstorage/20240423" "P:/deepstorage/20240424"

# Combine explicit config + path override
python src/cli.py --config my_config.yml --path "D:/data/archive"
```

### Override file extension

```bash
python src/cli.py --extension ".txt"
```

### Recursive scan

```bash
python src/cli.py --recursive
# short form:
python src/cli.py -r
```

### Full option reference

```
usage: manifest-extract [-h] [--config CONFIG_FILE] [--path DIR [DIR ...]]
                        [--extension EXT] [--recursive]

optional arguments:
  -h, --help                  show this help message and exit
  --config, -c CONFIG_FILE    Path to YAML config file
  --path,   -p DIR [DIR ...]  One or more directories to scan (overrides config)
  --extension, -e EXT         File extension to filter on (overrides config)
  --recursive, -r             Scan directories recursively (overrides config)
```

---

## Using the Python API

Import functions directly from `src/extract.py` in your own scripts or notebooks.

```python
import sys
sys.path.insert(0, "src")   # or adjust to your project layout

from extract import (
    PatternConfig,
    scan_files,
    scan_from_config,
    load_config,
    patterns_from_config,
    print_results,
    extract_don_ids_by_file,  # backwards-compatible helper
)
```

### Scan with inline patterns

```python
patterns = [
    PatternConfig("DON_ID", r"DON-?\d+"),
    PatternConfig("DATE",   r"\b\d{4}-\d{2}-\d{2}\b", case_insensitive=False),
]

results = scan_files(
    directories=["P:/deepstorage/20240423", "P:/deepstorage/20240424"],
    patterns=patterns,
    file_extension=".manifest",
    recursive=False,
)

print_results(results)
```

### Scan using a config file

```python
results = scan_from_config("config.yml")
print_results(results)
```

### Work with results programmatically

`scan_files` returns a nested dict:

```
{
    "archive_001.manifest": {
        "DON_ID": {"DON12345", "DON-98765"},
        "DATE":   {"2024-04-23"},
    },
    ...
}
```

```python
for filename, hits in results.items():
    print(filename)
    for pattern_name, matches in hits.items():
        print(f"  {pattern_name}: {sorted(matches)}")
```

### Backwards-compatible DON ID helper

```python
# Returns {filename: set_of_don_ids} — identical to the original API
don_ids = extract_don_ids_by_file("P:/deepstorage/20240423")
```

---

## Running the Example Notebook

```bash
conda activate manifest-extract
jupyter notebook examples/Extract_DON_ID_Manifest.ipynb
```

The notebook walks through:
1. Loading the config and inspecting its contents
2. Running a scan with the API
3. Working with results in a pandas DataFrame (optional)
4. Customising patterns on the fly