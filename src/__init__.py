"""Single-file deduplication pipeline using suffix arrays.

This package implements the ExactSubstr deduplication technique from
"Deduplicating Training Data Makes Language Models Better" (Lee et al., 2022).
It removes exact substring duplicates from a single flat binary file using
suffix array construction and parallel duplicate detection.
"""
