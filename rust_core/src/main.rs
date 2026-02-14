/* Copyright 2021 Google LLC
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

/* Suffix array-based deduplication for text datasets.
 *
 * This binary provides subcommands for building suffix arrays and finding
 * duplicate substrings in large text files. See the README for usage details.
 *
 * Note: The full implementation is available in the upstream repository at
 * https://github.com/google-research/deduplicate-text-datasets
 *
 * This file is a structural placeholder that documents the CLI interface.
 * To get the full working binary, clone the upstream repo and build it:
 *
 *   git clone https://github.com/google-research/deduplicate-text-datasets
 *   cd deduplicate-text-datasets
 *   cargo build --release
 *   cp target/release/dedup_dataset <this_repo>/rust_core/target/release/
 */

use clap::{Parser, Subcommand};

mod table;

#[derive(Parser, Debug)]
#[clap(author, version, about = "Suffix array deduplication toolkit")]
struct Args {
    #[clap(subcommand)]
    command: Commands,
}

#[derive(Subcommand, Debug)]
enum Commands {
    /// Build a complete suffix array for a file (single-threaded, memory-heavy)
    Make {
        #[clap(short, long)]
        data_file: String,
    },

    /// Build a suffix array for a byte range of a file (used for parallel construction)
    MakePart {
        #[clap(short, long)]
        data_file: String,
        #[clap(short, long)]
        start_byte: usize,
        #[clap(short, long)]
        end_byte: usize,
    },

    /// Find all repeated substrings within a single file
    SelfSimilar {
        #[clap(short, long)]
        data_file: String,
        #[clap(short, long)]
        length_threshold: usize,
        #[clap(short, long, default_value_t = 0)]
        frequency_threshold: usize,
        #[clap(short, long)]
        only_save_one: bool,
        #[clap(short, long)]
        cache_dir: String,
        #[clap(short, long, default_value_t = 8)]
        num_threads: i64,
    },

    /// Merge partial suffix arrays into a single array
    Merge {
        #[clap(short, long)]
        suffix_path: Vec<String>,
        #[clap(short, long)]
        output_file: String,
        #[clap(short, long, default_value_t = 8)]
        num_threads: i64,
    },

    /// Collect duplicate byte ranges from self-similar output
    Collect {
        #[clap(short, long)]
        data_file: String,
        #[clap(short, long)]
        cache_dir: String,
        #[clap(short, long)]
        length_threshold: u64,
    },

    /// Count occurrences of a query string in a dataset
    CountOccurrences {
        #[clap(short, long)]
        data_file: String,
        #[clap(short, long)]
        query_file: String,
        #[clap(short, long)]
        print_location: bool,
        #[clap(short, long)]
        load_disk: bool,
    },
}

fn main() {
    let args = Args::parse();

    eprintln!(
        "This is a structural placeholder. For the full implementation, build from:"
    );
    eprintln!(
        "  https://github.com/google-research/deduplicate-text-datasets"
    );
    eprintln!();
    eprintln!("Received command: {:?}", args.command);

    // The full implementation of each subcommand is in the upstream repository.
    // See the README for instructions on building and installing the binary.
    std::process::exit(1);
}
