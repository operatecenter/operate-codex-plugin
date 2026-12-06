"""Shared corpus loader for Level 3 Codex product-harness runs."""

from pathlib import Path
import yaml

CONFIG_PATH = Path(__file__).with_name("promptfooconfig.yaml")


def generate_tests(_config: dict | None = None) -> list[dict]:
    """Reuse the exact shared corpus from promptfooconfig.yaml for the Codex provider."""
    return yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))["tests"]
