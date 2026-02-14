"""Parallel suffix array construction orchestrator.

Splits a large file into overlapping chunks, builds suffix arrays for each
chunk in parallel using the Rust `dedup_dataset make-part` command, then
merges the partial suffix arrays into a single complete suffix array using
`dedup_dataset merge`.

Based on: https://github.com/google-research/deduplicate-text-datasets
License: Apache 2.0
"""

import logging
import math
import multiprocessing as mp
import os
import time
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np

from src.utils.process import run_command

logger = logging.getLogger(__name__)

# Overlap between adjacent chunks in bytes. Must match HACKSIZE in main.rs.
CHUNK_OVERLAP = 100000


def _determine_parallelism(data_size: int) -> Tuple[int, int]:
    """Determine the number of total jobs and concurrent jobs based on file size.

    Args:
        data_size: Size of the input file in bytes.

    Returns:
        Tuple of (total_jobs, jobs_at_once).
    """
    if data_size > 10e9:
        return 100, 20
    elif data_size > 1e9:
        return 96, 96
    elif data_size > 10e6:
        return 4, 4
    else:
        return 1, 1


def _compute_chunk_boundaries(
    data_size: int, total_jobs: int
) -> List[Tuple[int, int]]:
    """Compute byte boundaries for each chunk, including overlap.

    Args:
        data_size: Total file size in bytes.
        total_jobs: Number of chunks to split into.

    Returns:
        List of (start_byte, end_byte) tuples.
    """
    chunk_size = data_size // total_jobs
    chunks = []
    for i in range(total_jobs):
        start = i * chunk_size
        end = min((i + 1) * chunk_size + CHUNK_OVERLAP, data_size)
        chunks.append((start, end))
        if end == data_size:
            break
    return chunks


def _validate_part_file(
    data_path: str, start: int, end: int
) -> bool:
    """Check whether a suffix array part file was created correctly.

    Args:
        data_path: Path to the original data file.
        start: Start byte of this chunk.
        end: End byte of this chunk.

    Returns:
        True if the part file exists and has the expected size.
    """
    part_file = f"{data_path}.part.{start}-{end}"
    table_file = f"{part_file}.table.bin"

    if not os.path.exists(part_file) or not os.path.exists(table_file):
        return False

    part_size = os.path.getsize(part_file)
    table_size = os.path.getsize(table_file)

    if table_size == 0:
        return False

    # The pointer width is ceil(log2(part_size) / 8) bytes.
    expected_width = int(math.ceil(math.log2(max(part_size, 2)) / 8))
    expected_table_size = part_size * expected_width

    return table_size == expected_table_size


def build_suffix_array(
    data_path: str,
    rust_binary: str,
    merge_tmp_dir: str = "tmp",
) -> str:
    """Build a complete suffix array for a data file.

    Splits the file into chunks, builds partial suffix arrays in parallel,
    and merges them into one final suffix array.

    Args:
        data_path: Path to the flat binary input file.
        rust_binary: Path to the compiled `dedup_dataset` Rust binary.
        merge_tmp_dir: Temporary directory for merge intermediate files.

    Returns:
        Path to the resulting suffix array file (<data_path>.table.bin).

    Raises:
        RuntimeError: If suffix array construction or merging fails.
    """
    data_size = os.path.getsize(data_path)
    logger.info(
        "Building suffix array for %s (%.2f MB)",
        data_path,
        data_size / 1e6,
    )

    total_jobs, jobs_at_once = _determine_parallelism(data_size)
    chunks = _compute_chunk_boundaries(data_size, total_jobs)
    logger.info(
        "Parallelism: %d total jobs, %d concurrent, %d chunks",
        total_jobs,
        jobs_at_once,
        len(chunks),
    )

    # Step 1: Build suffix array parts in parallel batches
    for batch_start in range(0, len(chunks), jobs_at_once):
        batch = chunks[batch_start : batch_start + jobs_at_once]
        processes = []
        for start, end in batch:
            cmd = (
                f"{rust_binary} make-part "
                f"--data-file {data_path} "
                f"--start-byte {start} --end-byte {end}"
            )
            logger.debug("Launching: %s", cmd)
            processes.append((start, end, os.popen(cmd)))

        logger.info(
            "Waiting for batch %d-%d to complete...",
            batch_start,
            batch_start + len(batch) - 1,
        )
        for _, _, proc in processes:
            proc.read()

    # Step 2: Verify all parts and retry failures
    _retry_failed_parts(data_path, rust_binary, chunks, jobs_at_once)

    # Step 3: Merge partial suffix arrays
    output_table = _merge_suffix_arrays(
        data_path, rust_binary, chunks, merge_tmp_dir
    )

    # Validate final output
    if not os.path.exists(output_table):
        raise RuntimeError(f"Failed to create suffix array at {output_table}")

    table_size = os.path.getsize(output_table)
    if table_size % data_size != 0:
        raise RuntimeError(
            f"Suffix array size ({table_size}) is not a multiple of "
            f"data size ({data_size})"
        )

    pointer_width = table_size // data_size
    logger.info(
        "Suffix array built: %s (pointer width: %d bytes)",
        output_table,
        pointer_width,
    )
    return output_table


def _retry_failed_parts(
    data_path: str,
    rust_binary: str,
    chunks: List[Tuple[int, int]],
    jobs_at_once: int,
) -> None:
    """Retry building any suffix array parts that failed validation.

    Args:
        data_path: Path to the original data file.
        rust_binary: Path to the Rust binary.
        chunks: List of (start, end) chunk boundaries.
        jobs_at_once: Maximum concurrent jobs.
    """
    while True:
        failed = [
            (s, e)
            for s, e in chunks
            if not _validate_part_file(data_path, s, e)
        ]
        if not failed:
            break

        logger.warning("Retrying %d failed parts...", len(failed))
        processes = []
        for start, end in failed[:jobs_at_once]:
            cmd = (
                f"{rust_binary} make-part "
                f"--data-file {data_path} "
                f"--start-byte {start} --end-byte {end}"
            )
            processes.append(os.popen(cmd))

        for proc in processes:
            proc.read()
        time.sleep(1)


def _merge_suffix_arrays(
    data_path: str,
    rust_binary: str,
    chunks: List[Tuple[int, int]],
    merge_tmp_dir: str,
) -> str:
    """Merge partial suffix arrays into a single suffix array.

    Args:
        data_path: Path to the original data file.
        rust_binary: Path to the Rust binary.
        chunks: List of (start, end) chunk boundaries.
        merge_tmp_dir: Temporary directory for merge output.

    Returns:
        Path to the final suffix array file.

    Raises:
        RuntimeError: If merging fails.
    """
    os.makedirs(merge_tmp_dir, exist_ok=True)

    part_files = [f"{data_path}.part.{s}-{e}" for s, e in chunks]
    output_file = os.path.join(merge_tmp_dir, "out.table.bin")

    # Clean up any previous merge artifacts
    for f in Path(merge_tmp_dir).glob("out.table.bin.*"):
        f.unlink()

    suffix_args = " --suffix-path ".join(part_files)
    num_threads = mp.cpu_count()
    cmd = (
        f"{rust_binary} merge "
        f"--output-file {output_file} "
        f"--suffix-path {suffix_args} "
        f"--num-threads {num_threads}"
    )
    logger.info("Merging %d suffix array parts...", len(part_files))
    pipe = os.popen(cmd)
    output = pipe.read()
    if pipe.close() is not None:
        raise RuntimeError(
            "Suffix array merge failed. "
            "Try running: ulimit -Sn 100000"
        )

    # Concatenate merge output files
    logger.info("Concatenating merge output files...")
    final_table = f"{data_path}.table.bin"
    os.popen(
        f"cat {merge_tmp_dir}/out.table.bin.* > {merge_tmp_dir}/out.table.bin"
    ).read()
    os.popen(
        f"mv {merge_tmp_dir}/out.table.bin {final_table}"
    ).read()

    return final_table
