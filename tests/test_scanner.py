"""Tests for mdlinkcheck scanner."""

import pytest
import tempfile
from pathlib import Path

from mdlinkcheck.scanner import BrokenLink, LinkType, ScanResult, scan_file, scan_path


@pytest.fixture
def tmp_dir(tmp_path):
    """Provide a temp directory with test markdown files."""
    return tmp_path


class TestScanFile:
    """Tests for single-file scanning."""

    def test_valid_local_file(self, tmp_dir):
        target = tmp_dir / "other.md"
        target.write_text("# Other\n", encoding="utf-8")
        md = tmp_dir / "test.md"
        md.write_text("[link](other.md)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert broken == []

    def test_broken_local_file(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("[link](missing.md)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert len(broken) == 1
        assert broken[0].link_type == LinkType.LOCAL_FILE
        assert "missing.md" in broken[0].link_target

    def test_valid_image(self, tmp_dir):
        img = tmp_dir / "photo.png"
        img.write_bytes(b"\x89PNG\r\n")
        md = tmp_dir / "test.md"
        md.write_text("![alt](photo.png)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert broken == []

    def test_broken_image(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("![alt](missing.png)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert len(broken) == 1
        assert broken[0].link_type == LinkType.IMAGE

    def test_http_url_skipped(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("[link](https://example.com)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert broken == []

    def test_mailto_skipped(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("[email](mailto:test@example.com)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert broken == []

    def test_valid_anchor(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("# Heading\n[link](#heading)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir, check_anchors=True)
        assert broken == []

    def test_broken_anchor(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("# Heading\n[link](#nonexistent)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir, check_anchors=True)
        assert len(broken) == 1
        assert broken[0].link_type == LinkType.ANCHOR

    def test_valid_wikilink(self, tmp_dir):
        target = tmp_dir / "other.md"
        target.write_text("# Other\n", encoding="utf-8")
        md = tmp_dir / "test.md"
        md.write_text("See [[other]]\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert broken == []

    def test_valid_wikilink_with_alias(self, tmp_dir):
        target = tmp_dir / "other.md"
        target.write_text("# Other\n", encoding="utf-8")
        md = tmp_dir / "test.md"
        md.write_text("See [[other|Other Page]]\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert broken == []

    def test_broken_wikilink(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("See [[nonexistent]]\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert len(broken) == 1
        assert broken[0].link_type == LinkType.WIKILINK
        assert "[[nonexistent]]" in broken[0].link_target

    def test_wikilink_heading_only(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("# My Heading\nSee [[#My Heading]]\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir, check_anchors=True)
        assert broken == []

    def test_wikilink_broken_heading(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("# My Heading\nSee [[#Nope]]\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir, check_anchors=True)
        assert len(broken) == 1
        assert broken[0].link_type == LinkType.WIKILINK

    def test_anchor_in_target_file(self, tmp_dir):
        target = tmp_dir / "other.md"
        target.write_text("# Section One\nContent\n", encoding="utf-8")
        md = tmp_dir / "test.md"
        md.write_text("[link](other.md#section-one)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir, check_anchors=True)
        assert broken == []

    def test_broken_anchor_in_target_file(self, tmp_dir):
        target = tmp_dir / "other.md"
        target.write_text("# Section One\nContent\n", encoding="utf-8")
        md = tmp_dir / "test.md"
        md.write_text("[link](other.md#nonexistent)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir, check_anchors=True)
        assert len(broken) == 1
        assert broken[0].link_type == LinkType.ANCHOR

    def test_multiple_links_on_one_line(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("[a](exists.md) [b](missing.md)\n", encoding="utf-8")
        exists = tmp_dir / "exists.md"
        exists.write_text("# OK\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert len(broken) == 1
        assert "missing.md" in broken[0].link_target

    def test_image_anchor_not_checked(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("![alt](https://example.com/img.png)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir, check_anchors=True)
        assert broken == []

    def test_relative_subdirectory(self, tmp_dir):
        sub = tmp_dir / "sub"
        sub.mkdir()
        target = sub / "other.md"
        target.write_text("# Other\n", encoding="utf-8")
        md = tmp_dir / "test.md"
        md.write_text("[link](sub/other.md)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert broken == []

    def test_broken_relative_subdirectory(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("[link](sub/missing.md)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir)
        assert len(broken) == 1

    def test_nonexistent_file_returns_empty(self, tmp_dir):
        md = tmp_dir / "nonexistent.md"
        broken = scan_file(md, tmp_dir)
        assert broken == []

    def test_line_numbers_correct(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text(
            "# Title\n\nSome text\n[bad](nope.md)\nMore text\n",
            encoding="utf-8",
        )
        broken = scan_file(md, tmp_dir)
        assert len(broken) == 1
        assert broken[0].line_number == 4

    def test_wikilink_extensions(self, tmp_dir):
        target = tmp_dir / "other.markdown"
        target.write_text("# Other\n", encoding="utf-8")
        md = tmp_dir / "test.md"
        md.write_text("See [[other]]\n", encoding="utf-8")
        broken = scan_file(
            md, tmp_dir, wikilink_extensions=[".md", ".markdown", ".txt"]
        )
        assert broken == []

    def test_image_anchor_in_target(self, tmp_dir):
        target = tmp_dir / "other.md"
        target.write_text("# Section\nText\n", encoding="utf-8")
        md = tmp_dir / "test.md"
        md.write_text("![img](other.md#section)\n", encoding="utf-8")
        broken = scan_file(md, tmp_dir, check_anchors=True)
        assert broken == []


class TestScanPath:
    """Tests for directory scanning."""

    def test_scan_directory(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[b](b.md)\n", encoding="utf-8")
        (tmp_dir / "b.md").write_text("[a](a.md)\n", encoding="utf-8")
        result = scan_path(tmp_dir)
        assert result.is_clean
        assert result.files_scanned == 2

    def test_scan_directory_with_broken(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[b](b.md)\n", encoding="utf-8")
        (tmp_dir / "b.md").write_text("# B\n", encoding="utf-8")
        (tmp_dir / "c.md").write_text("[missing](nope.md)\n", encoding="utf-8")
        result = scan_path(tmp_dir)
        assert not result.is_clean
        assert len(result.broken_links) == 1

    def test_scan_single_file(self, tmp_dir):
        md = tmp_dir / "test.md"
        md.write_text("[ok](other.md)\n", encoding="utf-8")
        (tmp_dir / "other.md").write_text("# OK\n", encoding="utf-8")
        result = scan_path(md)
        assert result.is_clean
        assert result.files_scanned == 1

    def test_exclude_patterns(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[b](b.md)\n", encoding="utf-8")
        (tmp_dir / "b.md").write_text("# B\n", encoding="utf-8")
        git_dir = tmp_dir / ".git"
        git_dir.mkdir()
        (git_dir / "broken.md").write_text("[nope](x.md)\n", encoding="utf-8")
        result = scan_path(tmp_dir, exclude_patterns=[".git"])
        assert result.is_clean

    def test_no_images_skipped(self, tmp_dir):
        (tmp_dir / "a.md").write_text("![img](missing.png)\n", encoding="utf-8")
        result = scan_path(tmp_dir, check_images=False)
        assert result.is_clean

    def test_no_wikilinks_skipped(self, tmp_dir):
        (tmp_dir / "a.md").write_text("[[missing]]\n", encoding="utf-8")
        result = scan_path(tmp_dir, check_wikilinks=False)
        assert result.is_clean

    def test_no_anchors(self, tmp_dir):
        (tmp_dir / "a.md").write_text("# H\n[link](#nope)\n", encoding="utf-8")
        result = scan_path(tmp_dir, check_anchors=False)
        assert result.is_clean

    def test_empty_directory(self, tmp_dir):
        result = scan_path(tmp_dir)
        assert result.is_clean
        assert result.files_scanned == 0

    def test_non_md_files_ignored(self, tmp_dir):
        (tmp_dir / "script.py").write_text("# not markdown\n", encoding="utf-8")
        result = scan_path(tmp_dir)
        assert result.files_scanned == 0

    def test_markdown_extension(self, tmp_dir):
        (tmp_dir / "a.markdown").write_text("[b](b.markdown)\n", encoding="utf-8")
        (tmp_dir / "b.markdown").write_text("# B\n", encoding="utf-8")
        result = scan_path(tmp_dir)
        assert result.is_clean
        assert result.files_scanned == 2


class TestScanResult:
    """Tests for ScanResult dataclass."""

    def test_is_clean_empty(self):
        result = ScanResult()
        assert result.is_clean

    def test_is_clean_with_broken(self):
        result = ScanResult(
            broken_links=[
                BrokenLink(
                    file=Path("test.md"),
                    line_number=1,
                    line_text="",
                    link_target="nope.md",
                    link_type=LinkType.LOCAL_FILE,
                    reason="not found",
                )
            ]
        )
        assert not result.is_clean
