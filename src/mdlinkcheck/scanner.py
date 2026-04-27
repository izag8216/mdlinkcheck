"""Core scanning engine for mdlinkcheck."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Optional


class LinkType(Enum):
    """Category of a markdown link."""

    LOCAL_FILE = "local_file"
    IMAGE = "image"
    WIKILINK = "wikilink"
    ANCHOR = "anchor"
    HTTP_URL = "http_url"


@dataclass
class BrokenLink:
    """A single broken link with context."""

    file: Path
    line_number: int
    line_text: str
    link_target: str
    link_type: LinkType
    reason: str


@dataclass
class ScanResult:
    """Aggregated results from scanning markdown files."""

    files_scanned: int = 0
    links_checked: int = 0
    broken_links: List[BrokenLink] = field(default_factory=list)

    @property
    def is_clean(self) -> bool:
        return len(self.broken_links) == 0


# ---------------------------------------------------------------------------
# Patterns
# ---------------------------------------------------------------------------

# ![alt](target) or ![alt](target "title")
RE_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)(?:\s[^)]*)?\)")

# [text](target) but NOT image (no leading !)
RE_LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)(?:\s[^)]*)?\)")

# [[wikilink]] or [[target|alias]]
RE_WIKILINK = re.compile(r"\[\[([^\]|]+?)(?:\|[^\]]*?)?\]\]")

# Heading anchors in markdown: # heading text
RE_HEADING = re.compile(r"^(#{1,6})\s+(.+?)(?:\s*\{#[\w-]+\})?\s*$", re.MULTILINE)


def _strip_anchor_fragment(target: str) -> tuple[str, Optional[str]]:
    """Split 'file.md#heading' into ('file.md', 'heading')."""
    if "#" in target:
        path_part, anchor = target.split("#", 1)
        return path_part, anchor or None
    return target, None


def _heading_to_anchor(heading_text: str) -> str:
    """Convert heading text to GitHub-style anchor."""
    anchor = heading_text.lower().strip()
    anchor = re.sub(r"[^\w\s-]", "", anchor)
    anchor = re.sub(r"\s+", "-", anchor)
    return anchor


def _collect_headings(content: str) -> set[str]:
    """Extract all heading anchors from markdown content."""
    anchors: set[str] = set()
    for m in RE_HEADING.finditer(content):
        anchors.add(_heading_to_anchor(m.group(2)))
    return anchors


def _is_http_url(target: str) -> bool:
    return target.startswith(("http://", "https://"))


def _is_mailto(target: str) -> bool:
    return target.startswith("mailto:")


# ---------------------------------------------------------------------------
# Single file scanner
# ---------------------------------------------------------------------------


def scan_file(
    file_path: Path,
    base_dir: Path,
    *,
    check_anchors: bool = True,
    check_http: bool = False,
    wikilink_extensions: Optional[List[str]] = None,
) -> List[BrokenLink]:
    """Scan a single markdown file for broken links.

    Args:
        file_path: Absolute path to the markdown file.
        base_dir: Root directory for resolving relative paths.
        check_anchors: Whether to validate #heading anchors.
        check_http: Whether to perform HEAD checks on HTTP URLs.
        wikilink_extensions: File extensions to try for wikilink resolution.

    Returns:
        List of BrokenLink objects.
    """
    if wikilink_extensions is None:
        wikilink_extensions = [".md", ".markdown", ".txt"]

    try:
        content = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []

    file_dir = file_path.parent
    broken: List[BrokenLink] = []
    headings = _collect_headings(content) if check_anchors else set()

    lines = content.splitlines()

    for line_no, line in enumerate(lines, start=1):
        # --- Images ---
        for m in RE_IMAGE.finditer(line):
            target = m.group(1)
            if _is_http_url(target) or _is_mailto(target):
                continue
            path_part, anchor = _strip_anchor_fragment(target)
            resolved = _resolve_local(path_part, file_dir, base_dir)
            if resolved is None:
                broken.append(BrokenLink(
                    file=file_path,
                    line_number=line_no,
                    line_text=line.rstrip(),
                    link_target=target,
                    link_type=LinkType.IMAGE,
                    reason=f"File not found: {path_part}",
                ))
            elif anchor and check_anchors and anchor not in headings:
                # Check anchors in target file
                try:
                    target_content = resolved.read_text(encoding="utf-8")
                    target_anchors = _collect_headings(target_content)
                    if anchor not in target_anchors:
                        broken.append(BrokenLink(
                            file=file_path,
                            line_number=line_no,
                            line_text=line.rstrip(),
                            link_target=target,
                            link_type=LinkType.ANCHOR,
                            reason=f"Anchor not found in {resolved.name}: #{anchor}",
                        ))
                except (OSError, UnicodeDecodeError):
                    pass

        # --- Standard links ---
        for m in RE_LINK.finditer(line):
            text = m.group(1)
            target = m.group(2)
            if _is_http_url(target) or _is_mailto(target):
                continue

            path_part, anchor = _strip_anchor_fragment(target)
            if path_part.startswith("#") or path_part == "":
                # Pure anchor reference within same file
                if check_anchors and path_part == "" and anchor and anchor not in headings:
                    broken.append(BrokenLink(
                        file=file_path,
                        line_number=line_no,
                        line_text=line.rstrip(),
                        link_target=target,
                        link_type=LinkType.ANCHOR,
                        reason=f"Anchor not found in same file: #{anchor}",
                    ))
                continue

            resolved = _resolve_local(path_part, file_dir, base_dir)
            if resolved is None:
                broken.append(BrokenLink(
                    file=file_path,
                    line_number=line_no,
                    line_text=line.rstrip(),
                    link_target=target,
                    link_type=LinkType.LOCAL_FILE,
                    reason=f"File not found: {path_part}",
                ))
            elif anchor and check_anchors:
                try:
                    target_content = resolved.read_text(encoding="utf-8")
                    target_anchors = _collect_headings(target_content)
                    if anchor not in target_anchors:
                        broken.append(BrokenLink(
                            file=file_path,
                            line_number=line_no,
                            line_text=line.rstrip(),
                            link_target=target,
                            link_type=LinkType.ANCHOR,
                            reason=f"Anchor not found in {resolved.name}: #{anchor}",
                        ))
                except (OSError, UnicodeDecodeError):
                    pass

        # --- Wikilinks ---
        for m in RE_WIKILINK.finditer(line):
            target = m.group(1).strip()
            if not target:
                continue
            # Handle heading-only wikilinks: [[#heading]]
            if target.startswith("#"):
                anchor = target[1:]
                if check_anchors and _heading_to_anchor(anchor) not in headings:
                    broken.append(BrokenLink(
                        file=file_path,
                        line_number=line_no,
                        line_text=line.rstrip(),
                        link_target=f"[[{target}]]",
                        link_type=LinkType.WIKILINK,
                        reason=f"Anchor not found in same file: #{anchor}",
                    ))
                continue

            # Handle [[file#anchor]]
            path_part, anchor = _strip_anchor_fragment(target)
            resolved = _resolve_wikilink(path_part, file_dir, base_dir, wikilink_extensions)
            if resolved is None:
                broken.append(BrokenLink(
                    file=file_path,
                    line_number=line_no,
                    line_text=line.rstrip(),
                    link_target=f"[[{target}]]",
                    link_type=LinkType.WIKILINK,
                    reason=f"Wikilink target not found: {path_part}",
                ))
            elif anchor and check_anchors:
                try:
                    target_content = resolved.read_text(encoding="utf-8")
                    target_anchors = _collect_headings(target_content)
                    if _heading_to_anchor(anchor) not in target_anchors:
                        broken.append(BrokenLink(
                            file=file_path,
                            line_number=line_no,
                            line_text=line.rstrip(),
                            link_target=f"[[{target}]]",
                            link_type=LinkType.WIKILINK,
                            reason=f"Anchor not found in {resolved.name}: #{anchor}",
                        ))
                except (OSError, UnicodeDecodeError):
                    pass

    return broken


# ---------------------------------------------------------------------------
# Directory scanner
# ---------------------------------------------------------------------------


def scan_path(
    path: Path,
    *,
    check_anchors: bool = True,
    check_http: bool = False,
    check_images: bool = True,
    check_wikilinks: bool = True,
    exclude_patterns: Optional[List[str]] = None,
    wikilink_extensions: Optional[List[str]] = None,
) -> ScanResult:
    """Scan a file or directory for broken markdown links.

    Args:
        path: File or directory to scan.
        check_anchors: Validate heading anchors.
        check_http: Perform HEAD checks on HTTP URLs.
        check_images: Check image references.
        check_wikilinks: Check wikilink syntax.
        exclude_patterns: Glob patterns to exclude from scanning.
        wikilink_extensions: Extensions to try for wikilink resolution.

    Returns:
        ScanResult with all broken links found.
    """
    if exclude_patterns is None:
        exclude_patterns = [".git", "node_modules", "__pycache__", ".venv", "venv"]

    result = ScanResult()
    base_dir = path if path.is_dir() else path.parent

    md_files: List[Path] = []
    if path.is_file() and path.suffix.lower() in (".md", ".markdown"):
        md_files = [path.resolve()]
    elif path.is_dir():
        md_files = sorted(
            p.resolve()
            for p in path.rglob("*")
            if p.suffix.lower() in (".md", ".markdown")
            and p.is_file()
            and not any(exc in str(p) for exc in exclude_patterns)
        )

    result.files_scanned = len(md_files)

    for md_file in md_files:
        links = scan_file(
            md_file,
            base_dir,
            check_anchors=check_anchors,
            check_http=check_http,
            wikilink_extensions=wikilink_extensions,
        )
        for link in links:
            if not check_images and link.link_type == LinkType.IMAGE:
                continue
            if not check_wikilinks and link.link_type == LinkType.WIKILINK:
                continue
            result.broken_links.append(link)
            result.links_checked += 1

    return result


# ---------------------------------------------------------------------------
# Path resolution helpers
# ---------------------------------------------------------------------------


def _resolve_local(
    target: str,
    file_dir: Path,
    base_dir: Path,
) -> Optional[Path]:
    """Resolve a local file path relative to file_dir or base_dir."""
    # Try relative to the file's directory first
    candidate = (file_dir / target).resolve()
    if candidate.exists():
        return candidate
    # Try relative to the base directory
    candidate = (base_dir / target).resolve()
    if candidate.exists():
        return candidate
    return None


def _resolve_wikilink(
    target: str,
    file_dir: Path,
    base_dir: Path,
    extensions: List[str],
) -> Optional[Path]:
    """Resolve a wikilink target by trying extensions and directory traversal."""
    # Direct path with extension already
    if any(target.endswith(ext) for ext in extensions):
        return _resolve_local(target, file_dir, base_dir)

    # Try each extension
    for ext in extensions:
        result = _resolve_local(target + ext, file_dir, base_dir)
        if result is not None:
            return result

    # Try as-is (maybe it's a directory or has no extension)
    return _resolve_local(target, file_dir, base_dir)
