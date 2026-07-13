from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parent / "scripts" / "render_wydcode_package.py"
SPEC = importlib.util.spec_from_file_location("render_wydcode_package", SCRIPT)
assert SPEC and SPEC.loader
RENDERER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RENDERER)


class ReleasePackagingTests(unittest.TestCase):
    def test_renderer_replaces_arbitrary_prior_project_version(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            pyproject = Path(temp_dir) / "pyproject.toml"
            pyproject.write_text(
                '[project]\nname = "socra-harness"\nversion = "7.8.9"\n',
                encoding="utf-8",
            )

            RENDERER.render_pyproject(pyproject, "0.4.0")

            rendered = pyproject.read_text(encoding="utf-8")
            self.assertIn('name = "wydcode"', rendered)
            self.assertIn('version = "0.4.0"', rendered)
            self.assertNotIn('version = "7.8.9"', rendered)


if __name__ == "__main__":
    unittest.main()
