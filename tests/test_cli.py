"""Tests for mdlinkcheck CLI."""

import json
import pytest
import tempfile
from pathlib import Path

from mdlinkcheck.cli import main


@pytest.fixture
def tmp_dir(tmp_path):
    return tmp_path


class TestCLI:
    """Tests for the CLI entry point."""

    def test_scan_clean(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[b](b.md)\n", encoding="utf-8")
        (tmp_dir / "b.md").write_text("# B\n", encoding="utf-8")
        rc = main(["scan", str(tmp_dir)])
        assert rc == 0

    def test_scan_broken(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[nope](missing.md)\n", encoding="utf-8")
        rc = main(["scan", str(tmp_dir)])
        assert rc == 1

    def test_scan_json_output(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[nope](missing.md)\n", encoding="utf-8")
        out = tmp_dir / "report.json"
        rc = main(["scan", str(tmp_dir), "--format", "json", "--output", str(out)])
        assert rc == 1
        data = json.loads(out.read_text())
        assert data["broken_count"] == 1
        assert not data["is_clean"]

    def test_scan_github_actions_format(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[nope](missing.md)\n", encoding="utf-8")
        rc = main(["scan", str(tmp_dir), "--format", "github-actions"])
        assert rc == 1

    def test_scan_no_anchors(self, tmp_dir):
        (tmp_dir / "a.md").write_text("# H\n[link](#nope)\n", encoding="utf-8")
        rc = main(["scan", str(tmp_dir), "--no-anchors"])
        assert rc == 0

    def test_scan_no_images(self, tmp_dir):
        (tmp_dir / "a.md").write_text("![alt](nope.png)\n", encoding="utf-8")
        rc = main(["scan", str(tmp_dir), "--no-images"])
        assert rc == 0

    def test_scan_no_wikilinks(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[[nope]]\n", encoding="utf-8")
        rc = main(["scan", str(tmp_dir), "--no-wikilinks"])
        assert rc == 0

    def test_scan_nonexistent_path(self):
        rc = main(["scan", "/nonexistent/path"])
        assert rc == 1

    def test_no_command(self):
        rc = main([])
        assert rc == 0

    def test_version(self, capsys):
        with pytest.raises(SystemExit) as exc_info:
            main(["--version"])
        assert exc_info.value.code == 0

    def test_json_clean(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[b](b.md)\n", encoding="utf-8")
        (tmp_dir / "b.md").write_text("# B\n", encoding="utf-8")
        out = tmp_dir / "report.json"
        rc = main(["scan", str(tmp_dir), "--format", "json", "--output", str(out)])
        assert rc == 0
        data = json.loads(out.read_text())
        assert data["is_clean"]
        assert data["broken_count"] == 0

    def test_text_clean_output(self, tmp_dir, capsys):
        (tmp_dir / "a.md").write_text("[b](b.md)\n", encoding="utf-8")
        (tmp_dir / "b.md").write_text("# B\n", encoding="utf-8")
        main(["scan", str(tmp_dir)])
        captured = capsys.readouterr()
        assert "no broken links" in captured.out
