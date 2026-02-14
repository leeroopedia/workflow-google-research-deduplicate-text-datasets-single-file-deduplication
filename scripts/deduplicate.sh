#!/usr/bin/env bash
# End-to-end single-file deduplication wrapper script.
#
# Usage:
#   bash scripts/deduplicate.sh <input_file> <output_file> [length_threshold] [num_threads]
#
# Arguments:
#   input_file        Path to the flat binary file to deduplicate
#   output_file       Path for the deduplicated output
#   length_threshold  Minimum duplicate length in bytes (default: 100)
#   num_threads       Number of parallel threads (default: 8)
#
# Example:
#   bash scripts/deduplicate.sh data/wiki40b.test data/wiki40b.test.deduped 100 8

set -euo pipefail

if [ "$#" -lt 2 ]; then
    echo "Usage: $0 <input_file> <output_file> [length_threshold] [num_threads]"
    exit 1
fi

INPUT_FILE="$1"
OUTPUT_FILE="$2"
LENGTH_THRESHOLD="${3:-100}"
NUM_THREADS="${4:-8}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

python3 "$SCRIPT_DIR/run_pipeline.py" \
    --data-file "$INPUT_FILE" \
    --output-file "$OUTPUT_FILE" \
    --length-threshold "$LENGTH_THRESHOLD" \
    --num-threads "$NUM_THREADS" \
    --rust-binary "$PROJECT_ROOT/rust_core/target/release/dedup_dataset"
