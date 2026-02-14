#!/usr/bin/env bash
# Build the Rust dedup_dataset binary.
#
# Usage:
#   bash scripts/build_rust.sh          # release build
#   bash scripts/build_rust.sh debug     # debug build
#
# Prerequisites:
#   - Rust toolchain (install via: curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh)
#   - C compiler (e.g., gcc: sudo apt-get install gcc)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
RUST_DIR="$PROJECT_ROOT/rust_core"

BUILD_MODE="${1:-release}"

echo "Building dedup_dataset (${BUILD_MODE})..."

cd "$RUST_DIR"

if [ "$BUILD_MODE" = "debug" ]; then
    cargo build
    echo "Binary: $RUST_DIR/target/debug/dedup_dataset"
else
    cargo build --release
    echo "Binary: $RUST_DIR/target/release/dedup_dataset"
fi

echo "Build complete."
