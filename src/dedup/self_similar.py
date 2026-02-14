"""Find self-similar (repeated) substrings within a single file.

Scans the suffix array to identify all substrings of at least a given length
threshold that appear more than once. Results are written as dups/sizes files
to a cache directory.

Based on: https://github.com/google-research/deduplicate-text-datasets
License: Apache 2.0
"""

import logging
import os
from typing import Optional

from src.utils.process import run_command

logger = logging.getLogger(__name__)


def find_self_similar(
    data_file: str,
    length_threshold: int,
    cache_dir: str,
    rust_binary: str,
    num_threads: int = 8,
    frequency_threshold: int = 0,
    only_save_one: bool = False,
) -> str:
    """Find all repeated substrings in a file using its suffix array.

    This step scans through the suffix array in parallel, comparing adjacent
    entries to locate clusters of identical substrings at or above the
    length threshold.

    Args:
        data_file: Path to the data file (must have <data_file>.table.bin alongside).
        length_threshold: Minimum duplicate substring length in bytes.
        cache_dir: Directory for output dups/sizes files.
        rust_binary: Path to the compiled `dedup_dataset` binary.
        num_threads: Number of parallel threads (default 8).
        frequency_threshold: Minimum frequency for a duplicate to be reported
            (default 0, meaning all duplicates).
        only_save_one: If True, save only one copy of each duplicate.

    Returns:
        Path to the cache directory containing dups/sizes files.

    Raises:
        FileNotFoundError: If data_file or its suffix array does not exist.
        RuntimeError: If the Rust command fails.
    """
    table_file = f"{data_file}.table.bin"
    if not os.path.exists(data_file):
        raise FileNotFoundError(f"Data file not found: {data_file}")
    if not os.path.exists(table_file):
        raise FileNotFoundError(
            f"Suffix array not found: {table_file}. "
            "Run the suffix array builder first."
        )

    os.makedirs(cache_dir, exist_ok=True)

    cmd = (
        f"{rust_binary} self-similar "
        f"--data-file {data_file} "
        f"--length-threshold {length_threshold} "
        f"--cache-dir {cache_dir} "
        f"--num-threads {num_threads}"
    )
    if frequency_threshold > 0:
        cmd += f" --frequency-threshold {frequency_threshold}"
    if only_save_one:
        cmd += " --only-save-one"

    logger.info(
        "Finding self-similar duplicates (threshold=%d bytes, threads=%d)...",
        length_threshold,
        num_threads,
    )
    output = run_command(cmd)
    logger.info("Self-similar search complete. Output: %s", output.strip())

    return cache_dir
