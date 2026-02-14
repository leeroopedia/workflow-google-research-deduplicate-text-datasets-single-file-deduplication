# Single-File Text Deduplication Pipeline

> Remove exact substring duplicates from a flat binary file using suffix arrays and parallel duplicate detection.

## Overview

### What is this?

This pipeline takes a single binary file containing text data (e.g., a training corpus for a language model) and removes all repeated substrings above a configurable length. It uses suffix arrays -- a data structure that efficiently indexes every position in a file -- to find and eliminate exact duplicate content.

### Why use this?

Large text datasets scraped from the internet frequently contain duplicated passages. A single 50-word sequence can appear tens of thousands of times in a dataset like C4. Training on duplicated data wastes compute, can degrade model quality, and increases the likelihood of memorization. This pipeline identifies and removes those duplicates so you get a cleaner, smaller dataset that produces comparable or better model performance.

### When to use this?

Use this pipeline when you have a single flat binary file (raw text or pre-tokenized) and want to remove all exact substring duplicates above a given byte length. This is the right choice when:

- You already have your data serialized to a single file
- You do not need dataset-specific loading or output formatting (e.g., TensorFlow Datasets)
- You want a straightforward deduplication pass before training

**Example use cases:**
- Cleaning a pre-tokenized training corpus (e.g., GPT-2 BPE tokens stored as bytes)
- Deduplicating a raw text dump concatenated into a single file
- Running iterative deduplication passes to progressively eliminate duplicates

---

## Quick Start

### Prerequisites

- Python 3.10+
- [Rust toolchain](https://rustup.rs/) (for building the core deduplication binary)
- A C compiler (e.g., `gcc`)
- ~16 GB RAM for datasets under 10 GB; proportionally more for larger datasets

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-google-research-deduplicate-text-datasets-single-file-deduplication.git
cd workflow-google-research-deduplicate-text-datasets-single-file-deduplication
pip install -r requirements.txt
```

### Build the Rust binary

The core deduplication logic (suffix array construction, self-similar search, range collection) runs as a compiled Rust binary. You have two options:

**Option A: Build from upstream (recommended)**

```bash
git clone https://github.com/google-research/deduplicate-text-datasets /tmp/dedup-upstream
cd /tmp/dedup-upstream
cargo build --release
cp target/release/dedup_dataset <this-repo>/rust_core/target/release/dedup_dataset
```

**Option B: Build the included scaffold**

```bash
bash scripts/build_rust.sh
```

> **Note:** The included Rust source (`rust_core/`) is a structural scaffold documenting the CLI interface. The full implementation lives in the [upstream repository](https://github.com/google-research/deduplicate-text-datasets). Option A gives you the working binary.

### Basic Usage

```bash
# Deduplicate a file (length threshold = 100 bytes, 8 threads)
python scripts/run_pipeline.py \
    --data-file data/my_corpus.bin \
    --output-file data/my_corpus_deduped.bin

# Or use the shell wrapper
bash scripts/deduplicate.sh data/my_corpus.bin data/my_corpus_deduped.bin 100 8
```

---

## Project Structure

```
workflow-google-research-deduplicate-text-datasets-single-file-deduplication/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Default pipeline parameters
├── src/
│   ├── __init__.py
│   ├── suffix_array/
│   │   ├── __init__.py
│   │   └── builder.py            # Parallel suffix array construction
│   ├── dedup/
│   │   ├── __init__.py
│   │   ├── self_similar.py       # Find repeated substrings
│   │   ├── collect.py            # Merge duplicates into byte ranges
│   │   └── remover.py            # Excise duplicate ranges from file
│   └── utils/
│       ├── __init__.py
│       ├── config.py             # YAML config loader
│       └── process.py            # Subprocess utilities
├── scripts/
│   ├── run_pipeline.py           # Main entry point (Python)
│   ├── deduplicate.sh            # Shell wrapper
│   └── build_rust.sh             # Rust build script
├── rust_core/
│   ├── Cargo.toml
│   └── src/
│       ├── main.rs               # CLI interface scaffold
│       └── table.rs              # SA-IS algorithm scaffold
└── tests/
    ├── __init__.py
    ├── test_remover.py           # Tests for byte-range removal
    └── test_config.py            # Tests for config loading
```

**Why this structure?** This is a data processing pipeline with a clear four-step flow. The `src/` package separates the three distinct concerns (suffix array construction, duplicate detection, duplicate removal) into their own modules, while `scripts/` provides user-facing entry points. The Rust binary lives in `rust_core/` to keep the compiled dependency self-contained. Configuration is isolated in `config/` for easy tuning without touching code.

---

## Configuration

The pipeline can be configured via CLI arguments or a YAML config file.

### Config file

```bash
python scripts/run_pipeline.py --config config/default.yaml
```

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `data_file` | Path to the input flat binary file | *(required)* |
| `output_file` | Path for the deduplicated output | *(required)* |
| `length_threshold` | Minimum duplicate substring length in bytes | `100` |
| `num_threads` | Thread count for parallel operations | `8` |
| `cache_dir` | Directory for intermediate dups/sizes files | `/tmp/dedup_cache` |
| `rust_binary` | Path to compiled `dedup_dataset` binary | `./rust_core/target/release/dedup_dataset` |
| `suffix_array.chunk_overlap` | Overlap between chunks (must match Rust HACKSIZE) | `100000` |

### Length threshold guidance

The paper uses 50 tokens as the deduplication threshold. For untokenized (raw byte) text, this corresponds to **100 bytes**. If your data is tokenized to uint16 token IDs, use **50** (since each token is 2 bytes).

---

## Detailed Usage

### Step-by-Step Guide

The pipeline runs four sequential steps:

#### Step 1: Build Suffix Array

Constructs a suffix array for the input file. Large files are split into overlapping chunks, processed in parallel, and merged.

```bash
# This step is included in the pipeline, but can be run separately:
python -c "
from src.suffix_array.builder import build_suffix_array
build_suffix_array('data/my_corpus.bin', './rust_core/target/release/dedup_dataset')
"
```

- Output: `<data_file>.table.bin`
- Parallelism scales with file size (1 job for <10 MB, up to 100 jobs for >10 GB)
- If you get "too many open files" errors, run `ulimit -Sn 100000`

#### Step 2: Find Self-Similar Duplicates

Scans the suffix array to find all substrings at or above the length threshold that appear more than once.

```bash
# Included in pipeline; uses the Rust binary's self-similar subcommand
```

- Output: `dups_*` and `sizes_*` files in the cache directory
- Execution is embarrassingly parallel across suffix array ranges

#### Step 3: Collect Duplicate Ranges

Merges individual duplicate pointers into consolidated byte ranges `[a, b)` for removal.

```bash
# Included in pipeline; uses the Rust binary's collect subcommand
```

- Output: A text file with `out` header followed by `start end` byte pairs

#### Step 4: Remove Duplicate Byte Ranges

Reads the original file and writes a new file with duplicate ranges excised.

```bash
# Included in pipeline; uses pure Python
```

- Output: The deduplicated file

### Advanced Options

```bash
# Skip suffix array construction (if already built)
python scripts/run_pipeline.py \
    --data-file data/corpus.bin \
    --output-file data/corpus_deduped.bin \
    --skip-suffix-array

# Use more threads on a large machine
python scripts/run_pipeline.py \
    --data-file data/corpus.bin \
    --output-file data/corpus_deduped.bin \
    --num-threads 96

# Enable debug logging
python scripts/run_pipeline.py \
    --data-file data/corpus.bin \
    --output-file data/corpus_deduped.bin \
    -v
```

### Iterative Deduplication

Running the pipeline once may create new duplicates at excision boundaries. Running it a second time typically reduces remaining duplicates by over 100,000x:

```bash
# First pass
python scripts/run_pipeline.py --data-file data/corpus.bin --output-file data/corpus_pass1.bin

# Second pass on the output of the first
python scripts/run_pipeline.py --data-file data/corpus_pass1.bin --output-file data/corpus_pass2.bin
```

---

## Development

### Running Tests

```bash
pip install pytest
pytest tests/ -v
```

### Code Style

This project follows standard Python conventions. Type hints are used on all function signatures.

```bash
# Optional: check types
pip install mypy
mypy src/
```

---

## References

- [google-research/deduplicate-text-datasets](https://github.com/google-research/deduplicate-text-datasets) -- Original implementation
- [Deduplicating Training Data Makes Language Models Better](https://arxiv.org/abs/2107.06499) -- Lee et al., ACL 2022
- [SA-IS Algorithm](https://local.ugene.unipro.ru/tracker/secure/attachment/12144/Linear%20Suffix%20Array%20Construction%20by%20Almost%20Pure%20Induced-Sorting.pdf) -- Nong et al., 2009

---

## License

This project is based on code licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) by Google LLC.
