from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from config_norm import normalize_config


class ConfigNormTests(unittest.TestCase):
    def test_normalizes_flat_configuration(self) -> None:
        raw = {
            " Host ": " api.internal.example ",
            "Port": 8443,
            "TLS": True,
            "Tags": [" edge ", "prod"],
        }
        self.assertEqual(
            normalize_config(raw),
            {
                "host": "api.internal.example",
                "port": 8443,
                "tls": True,
                "tags": ["edge", "prod"],
            },
        )

    def test_rejects_non_mapping_top_level(self) -> None:
        with self.assertRaises(ValueError):
            normalize_config(["not", "a", "dict"])  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
