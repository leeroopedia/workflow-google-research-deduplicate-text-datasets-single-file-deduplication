"""Remove duplicate byte ranges from a flat binary file.

Reads the original file and produces a new output file with all identified
duplicate byte ranges excised. Non-duplicate regions are copied verbatim;
duplicate regions are skipped.

Based on: https://github.com/google-research/deduplicate-text-datasets
License: Apache 2.0
"""

import logging
import os
from typing import List, Tuple

logger = logging.getLogger(__name__)


def _parse_removal_file(remove_file: str) -> List[Tuple[int, int]]:
    """Parse a byte-range removal file produced by the collect step.

    The file format is:
        ... (optional preamble)
        out
        <start_byte> <end_byte>
        <start_byte> <end_byte>
        ...

    Args:
        remove_file: Path to the removal file.

    Returns:
        List of (start, end) byte ranges sorted by start position.

    Raises:
        FileNotFoundError: If remove_file does not exist.
        ValueError: If the file format is invalid.
    """
    if not os.path.exists(remove_file):
        raise FileNotFoundError(f"Removal file not found: {remove_file}")

    ranges: List[Tuple[int, int]] = []
    found_header = False

    with open(remove_file, "r") as f:
        for line in f:
            line = line.strip()
            if "out" in line:
                found_header = True
                continue
            if found_header and line:
                parts = line.split()
                if len(parts) != 2:
                    raise ValueError(
                        f"Invalid range line: '{line}'. "
                        "Expected '<start> <end>'."
                    )
                start, end = int(parts[0]), int(parts[1])
                ranges.append((start, end))

    if not found_header:
        raise ValueError(
            f"No 'out' header found in {remove_file}. "
            "Is this a valid byte-range removal file?"
        )

    # Sort by start position (should already be sorted, but ensure it)
    ranges.sort(key=lambda r: r[0])
    return ranges


def remove_duplicates(
    original_file: str,
    remove_file: str,
    output_file: str,
) -> str:
    """Remove duplicate byte ranges from a file.

    Iterates through the removal list, copying non-duplicate regions from
    the original file and skipping over duplicate ranges.

    Args:
        original_file: Path to the original flat binary file.
        remove_file: Path to the byte-range removal file (from collect step).
        output_file: Path for the deduplicated output file.

    Returns:
        Path to the deduplicated output file.

    Raises:
        FileNotFoundError: If original_file or remove_file does not exist.
    """
    if not os.path.exists(original_file):
        raise FileNotFoundError(
            f"Original file not found: {original_file}"
        )

    ranges = _parse_removal_file(remove_file)
    logger.info(
        "Removing %d duplicate byte ranges from %s",
        len(ranges),
        original_file,
    )

    # Reverse so we can pop from the end (ascending order)
    ranges_stack = ranges[::-1]

    original_size = os.path.getsize(original_file)
    os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)

    bytes_removed = 0
    with open(original_file, "rb") as src, open(output_file, "wb") as dst:
        current_pos = 0
        while ranges_stack:
            start, end = ranges_stack.pop()
            # Copy bytes before this range
            if start > current_pos:
                dst.write(src.read(start - current_pos))
            # Skip the duplicate range
            src.seek(end)
            bytes_removed += end - start
            current_pos = end
        # Copy any remaining bytes after the last range
        dst.write(src.read())

    output_size = os.path.getsize(output_file)
    logger.info(
        "Deduplication complete: %s -> %s (removed %d bytes, %.2f%%)",
        original_file,
        output_file,
        bytes_removed,
        (bytes_removed / original_size * 100) if original_size > 0 else 0,
    )

    return output_file
