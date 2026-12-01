import os
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest
from unittest.mock import patch


class EnvironmentConfigTests(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.root = Path(temporary_directory.name)
        source = self.root / "src"
        source.mkdir()
        self.config_path = source / "everlast_config.py"
        shutil.copyfile(
            Path(__file__).resolve().parents[1] / "src" / "everlast_config.py",
            self.config_path,
        )

    def test_loads_only_root_env(self):
        (self.root / ".env").write_text("TEST_SETTING=root\n", encoding="utf-8")
        worker = self.root / "src" / "worker"
        worker.mkdir()
        (worker / ".env").write_text(
            "TEST_SETTING=legacy\nLEGACY_ONLY_SETTING=legacy\n", encoding="utf-8"
        )
        (self.root / ".env.example").write_text(
            "EXAMPLE_ONLY_SETTING=example\n", encoding="utf-8"
        )

        with patch.dict(os.environ, {}, clear=True):
            config = runpy.run_path(str(self.config_path))

            self.assertEqual(config["require_env"]("TEST_SETTING"), "root")
            self.assertNotIn("LEGACY_ONLY_SETTING", os.environ)
            self.assertNotIn("EXAMPLE_ONLY_SETTING", os.environ)

    def test_process_environment_takes_precedence(self):
        (self.root / ".env").write_text("TEST_SETTING=root\n", encoding="utf-8")

        with patch.dict(os.environ, {"TEST_SETTING": "process"}, clear=True):
            config = runpy.run_path(str(self.config_path))

            self.assertEqual(config["require_env"]("TEST_SETTING"), "process")

    def test_missing_or_empty_required_value_raises(self):
        for contents in ("", "TEST_SETTING=\n"):
            with self.subTest(contents=contents):
                (self.root / ".env").write_text(contents, encoding="utf-8")
                with patch.dict(os.environ, {}, clear=True):
                    config = runpy.run_path(str(self.config_path))

                    with self.assertRaisesRegex(
                        RuntimeError, "Missing required environment variable: TEST_SETTING"
                    ):
                        config["require_env"]("TEST_SETTING")
