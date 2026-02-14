"""Tests for the byte-range removal module."""

import os
import tempfile

import pytest

from src.dedup.remover import remove_duplicates, _parse_removal_file


class TestParseRemovalFile:
    """Tests for parsing byte-range removal files."""

    def test_basic_parsing(self, tmp_path):
        removal_file = tmp_path / "remove.txt"
        removal_file.write_text("preamble\nout\n10 20\n30 50\n")

        ranges = _parse_removal_file(str(removal_file))
        assert ranges == [(10, 20), (30, 50)]

    def test_missing_header(self, tmp_path):
        removal_file = tmp_path / "remove.txt"
        removal_file.write_text("10 20\n30 50\n")

        with pytest.raises(ValueError, match="No 'out' header"):
            _parse_removal_file(str(removal_file))

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            _parse_removal_file("/nonexistent/path")

    def test_empty_ranges(self, tmp_path):
        removal_file = tmp_path / "remove.txt"
        removal_file.write_text("out\n")

        ranges = _parse_removal_file(str(removal_file))
        assert ranges == []


class TestRemoveDuplicates:
    """Tests for the duplicate removal function."""

    def test_basic_removal(self, tmp_path):
        # Create a test file: "Hello, World! Hello, World!"
        original = tmp_path / "original.bin"
        original.write_bytes(b"Hello, World! Hello, World!")

        # Create removal file to remove the second "Hello, World!"
        removal = tmp_path / "remove.txt"
        removal.write_text("out\n14 27\n")

        output = tmp_path / "output.bin"
        remove_duplicates(
            str(original), str(removal), str(output)
        )

        result = output.read_bytes()
        assert result == b"Hello, World! "

    def test_no_ranges(self, tmp_path):
        original = tmp_path / "original.bin"
        original.write_bytes(b"No duplicates here.")

        removal = tmp_path / "remove.txt"
        removal.write_text("out\n")

        output = tmp_path / "output.bin"
        remove_duplicates(
            str(original), str(removal), str(output)
        )

        result = output.read_bytes()
        assert result == b"No duplicates here."

    def test_multiple_ranges(self, tmp_path):
        original = tmp_path / "original.bin"
        original.write_bytes(b"ABCDEFGHIJ")

        # Remove ranges [2,4) and [6,8): removes "CD" and "GH"
        removal = tmp_path / "remove.txt"
        removal.write_text("out\n2 4\n6 8\n")

        output = tmp_path / "output.bin"
        remove_duplicates(
            str(original), str(removal), str(output)
        )

        result = output.read_bytes()
        assert result == b"ABEFIJ"
