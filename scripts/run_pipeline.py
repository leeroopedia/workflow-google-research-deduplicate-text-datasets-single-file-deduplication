#!/usr/bin/env python3
"""
Run the full single-file deduplication pipeline.

This script orchestrates all four steps of the deduplication process:
  1. Build suffix array
  2. Find self-similar duplicates
  3. Collect duplicate byte ranges
  4. Remove duplicate byte ranges

Usage:
    python scripts/run_pipeline.py --data-file <path> --output-file <path>
    python scripts/run_pipeline.py --config config/default.yaml
    python scripts/run_pipeline.py --help

Examples:
    # Deduplicate a file with default settings
    python scripts/run_pipeline.py \\
        --data-file data/my_corpus.bin \\
        --output-file data/my_corpus_deduped.bin

    # Use a config file
    python scripts/run_pipeline.py --config config/default.yaml

    # Specify all options
    python scripts/run_pipeline.py \\
        --data-file data/wiki40b.test \\
        --output-file data/wiki40b.test.deduped \\
        --length-threshold 100 \\
        --num-threads 16 \\
        --cache-dir /tmp/dedup_cache \\
        --rust-binary ./rust_core/target/release/dedup_dataset
"""

import argparse
import logging
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.suffix_array.builder import build_suffix_array
from src.dedup.self_similar import find_self_similar
from src.dedup.collect import collect_duplicates
from src.dedup.remover import remove_duplicates
from src.utils.config import load_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Single-file deduplication pipeline. "
            "Removes exact substring duplicates from a flat binary file "
            "using suffix array construction and parallel duplicate detection."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to YAML config file (overrides other arguments).",
    )
    parser.add_argument(
        "--data-file",
        type=str,
        default=None,
        help="Path to the input flat binary file to deduplicate.",
    )
    parser.add_argument(
        "--output-file",
        type=str,
        default=None,
        help="Path for the deduplicated output file.",
    )
    parser.add_argument(
        "--length-threshold",
        type=int,
        default=100,
        help=(
            "Minimum duplicate substring length in bytes (default: 100). "
            "The paper uses 50 tokens = 100 bytes for untokenized text."
        ),
    )
    parser.add_argument(
        "--num-threads",
        type=int,
        default=8,
        help="Number of threads for parallel operations (default: 8).",
    )
    parser.add_argument(
        "--cache-dir",
        type=str,
        default="/tmp/dedup_cache",
        help="Directory for intermediate cache files (default: /tmp/dedup_cache).",
    )
    parser.add_argument(
        "--rust-binary",
        type=str,
        default="./rust_core/target/release/dedup_dataset",
        help="Path to compiled dedup_dataset Rust binary.",
    )
    parser.add_argument(
        "--merge-tmp-dir",
        type=str,
        default="tmp",
        help="Temporary directory for suffix array merge (default: tmp).",
    )
    parser.add_argument(
        "--skip-suffix-array",
        action="store_true",
        help="Skip suffix array construction (if already built).",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load config if provided, then override with CLI args
    if args.config:
        config = load_config(args.config)
        data_file = args.data_file or config.get("data_file")
        output_file = args.output_file or config.get("output_file")
        length_threshold = (
            args.length_threshold
            if args.length_threshold != 100
            else config.get("length_threshold", 100)
        )
        num_threads = (
            args.num_threads
            if args.num_threads != 8
            else config.get("num_threads", 8)
        )
        cache_dir = (
            args.cache_dir
            if args.cache_dir != "/tmp/dedup_cache"
            else config.get("cache_dir", "/tmp/dedup_cache")
        )
        rust_binary = (
            args.rust_binary
            if args.rust_binary != "./rust_core/target/release/dedup_dataset"
            else config.get("rust_binary", "./rust_core/target/release/dedup_dataset")
        )
        merge_tmp_dir = config.get("suffix_array", {}).get(
            "merge_tmp_dir", args.merge_tmp_dir
        )
    else:
        data_file = args.data_file
        output_file = args.output_file
        length_threshold = args.length_threshold
        num_threads = args.num_threads
        cache_dir = args.cache_dir
        rust_binary = args.rust_binary
        merge_tmp_dir = args.merge_tmp_dir

    # Validate required arguments
    if not data_file:
        parser.error(
            "--data-file is required (or provide it via --config)"
        )
    if not output_file:
        parser.error(
            "--output-file is required (or provide it via --config)"
        )

    data_file = os.path.abspath(data_file)
    output_file = os.path.abspath(output_file)

    if not os.path.exists(data_file):
        logger.error("Input file not found: %s", data_file)
        sys.exit(1)

    # Intermediate file for byte ranges to remove
    remove_file = os.path.join(
        cache_dir,
        os.path.basename(data_file) + ".remove.byterange",
    )

    logger.info("=" * 60)
    logger.info("Single-File Deduplication Pipeline")
    logger.info("=" * 60)
    logger.info("Input:            %s", data_file)
    logger.info("Output:           %s", output_file)
    logger.info("Length threshold:  %d bytes", length_threshold)
    logger.info("Threads:          %d", num_threads)
    logger.info("Cache dir:        %s", cache_dir)
    logger.info("Rust binary:      %s", rust_binary)
    logger.info("=" * 60)

    # Step 1: Build suffix array
    if not args.skip_suffix_array:
        logger.info("[Step 1/4] Building suffix array...")
        build_suffix_array(
            data_path=data_file,
            rust_binary=rust_binary,
            merge_tmp_dir=merge_tmp_dir,
        )
    else:
        logger.info("[Step 1/4] Skipping suffix array (--skip-suffix-array)")

    # Step 2: Find self-similar duplicates
    logger.info("[Step 2/4] Finding self-similar duplicates...")
    find_self_similar(
        data_file=data_file,
        length_threshold=length_threshold,
        cache_dir=cache_dir,
        rust_binary=rust_binary,
        num_threads=num_threads,
    )

    # Step 3: Collect duplicate ranges
    logger.info("[Step 3/4] Collecting duplicate ranges...")
    collect_duplicates(
        data_file=data_file,
        cache_dir=cache_dir,
        length_threshold=length_threshold,
        rust_binary=rust_binary,
        output_path=remove_file,
    )

    # Step 4: Remove duplicates
    logger.info("[Step 4/4] Removing duplicate byte ranges...")
    remove_duplicates(
        original_file=data_file,
        remove_file=remove_file,
        output_file=output_file,
    )

    logger.info("=" * 60)
    logger.info("Pipeline complete!")
    logger.info("Deduplicated file: %s", output_file)

    original_size = os.path.getsize(data_file)
    deduped_size = os.path.getsize(output_file)
    logger.info(
        "Size reduction: %.2f MB -> %.2f MB (%.1f%% removed)",
        original_size / 1e6,
        deduped_size / 1e6,
        (1 - deduped_size / original_size) * 100 if original_size > 0 else 0,
    )
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
