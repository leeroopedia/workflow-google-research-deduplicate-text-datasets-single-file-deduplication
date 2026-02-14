"""Tests for configuration loading."""

import pytest

from src.utils.config import load_config


class TestLoadConfig:
    """Tests for YAML config loading."""

    def test_load_valid_config(self, tmp_path):
        config_file = tmp_path / "test.yaml"
        config_file.write_text(
            "data_file: test.bin\n"
            "length_threshold: 200\n"
            "num_threads: 4\n"
        )

        config = load_config(str(config_file))
        assert config["data_file"] == "test.bin"
        assert config["length_threshold"] == 200
        assert config["num_threads"] == 4

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            load_config("/nonexistent/config.yaml")
