"""Collect and merge duplicate byte ranges.

Takes the individual duplicate pointers found by the self-similar step and
consolidates them into contiguous byte ranges [a, b) that should be removed.
Overlapping and adjacent regions are merged.

Based on: https://github.com/google-research/deduplicate-text-datasets
License: Apache 2.0
"""

import logging
import os
from pathlib import Path

from src.utils.process import run_command

logger = logging.getLogger(__name__)


def collect_duplicates(
    data_file: str,
    cache_dir: str,
    length_threshold: int,
    rust_binary: str,
    output_path: str,
) -> str:
    """Collect duplicate byte ranges and write them to a file.

    Merges individual length-threshold duplicate pointers into consolidated
    byte ranges [a, b) suitable for removal. The output file format is:
        out
        <start_byte> <end_byte>
        <start_byte> <end_byte>
        ...

    Args:
        data_file: Path to the data file.
        cache_dir: Directory containing dups/sizes files from self-similar.
        length_threshold: Minimum duplicate substring length in bytes.
        rust_binary: Path to the compiled `dedup_dataset` binary.
        output_path: Path to write the collected byte ranges.

    Returns:
        Path to the output byte-range removal file.

    Raises:
        FileNotFoundError: If data_file or cache_dir does not exist.
        RuntimeError: If the Rust command fails.
    """
    if not os.path.exists(data_file):
        raise FileNotFoundError(f"Data file not found: {data_file}")
    if not os.path.isdir(cache_dir):
        raise FileNotFoundError(f"Cache directory not found: {cache_dir}")

    cmd = (
        f"{rust_binary} collect "
        f"--data-file {data_file} "
        f"--cache-dir {cache_dir} "
        f"--length-threshold {length_threshold}"
    )

    logger.info("Collecting duplicate ranges...")
    output = run_command(cmd)

    # Write the output to the specified file
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w") as f:
        f.write(output)

    # Count the number of ranges
    lines = [
        line
        for line in output.strip().split("\n")
        if line.strip() and "out" not in line
    ]
    logger.info(
        "Collected %d byte ranges to remove -> %s", len(lines), output_path
    )

    return output_path
