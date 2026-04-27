"""CLI entry point for mdlinkcheck."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from mdlinkcheck import __version__
from mdlinkcheck.scanner import LinkType, ScanResult, scan_path


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mdlinkcheck",
        description="Markdown link checker: local files, images, anchors, wikilinks.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )

    sub = parser.add_subparsers(dest="command")

    # --- scan ---
    scan_p = sub.add_parser("scan", help="Scan markdown files for broken links")
    scan_p.add_argument(
        "path",
        type=Path,
        help="File or directory to scan",
    )
    scan_p.add_argument(
        "--check-anchors",
        action="store_true",
        default=True,
        help="Validate heading anchors (default: on)",
    )
    scan_p.add_argument(
        "--no-anchors",
        action="store_true",
        help="Skip heading anchor validation",
    )
    scan_p.add_argument(
        "--check-http",
        action="store_true",
        help="Perform HEAD checks on HTTP URLs (slow)",
    )
    scan_p.add_argument(
        "--no-images",
        action="store_true",
        help="Skip image reference checking",
    )
    scan_p.add_argument(
        "--no-wikilinks",
        action="store_true",
        help="Skip wikilink checking",
    )
    scan_p.add_argument(
        "--format",
        choices=["text", "json", "github-actions"],
        default="text",
        help="Output format (default: text)",
    )
    scan_p.add_argument(
        "--exclude",
        nargs="*",
        default=None,
        help="Glob patterns to exclude",
    )
    scan_p.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Write output to file instead of stdout",
    )

    return parser


def _format_text(result: ScanResult) -> str:
    if result.is_clean:
        return (
            f"Checked {result.files_scanned} files -- "
            f"no broken links found."
        )

    lines = [
        f"Found {len(result.broken_links)} broken link(s) "
        f"in {result.files_scanned} file(s):\n"
    ]
    for bl in result.broken_links:
        rel = bl.file
        lines.append(f"  {rel}:{bl.line_number}")
        lines.append(f"    type:   {bl.link_type.value}")
        lines.append(f"    target: {bl.link_target}")
        lines.append(f"    reason: {bl.reason}")
        lines.append(f"    line:   {bl.line_text.strip()}")
        lines.append("")
    return "\n".join(lines)


def _format_json(result: ScanResult) -> str:
    data = {
        "files_scanned": result.files_scanned,
        "links_checked": result.links_checked,
        "broken_count": len(result.broken_links),
        "is_clean": result.is_clean,
        "broken_links": [
            {
                "file": str(bl.file),
                "line": bl.line_number,
                "target": bl.link_target,
                "type": bl.link_type.value,
                "reason": bl.reason,
                "line_text": bl.line_text.strip(),
            }
            for bl in result.broken_links
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def _format_github_actions(result: ScanResult) -> str:
    lines = []
    for bl in result.broken_links:
        lines.append(
            f"::warning file={bl.file},line={bl.line_number}::"
            f"[{bl.link_type.value}] {bl.reason} -- {bl.link_target}"
        )
    if result.is_clean:
        lines.append("::notice::No broken links found.")
    return "\n".join(lines)


FORMATTERS = {
    "text": _format_text,
    "json": _format_json,
    "github-actions": _format_github_actions,
}


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    if args.command == "scan":
        target = args.path.resolve()
        if not target.exists():
            print(f"Error: path does not exist: {target}", file=sys.stderr)
            return 1

        check_anchors = args.check_anchors and not args.no_anchors

        result = scan_path(
            target,
            check_anchors=check_anchors,
            check_http=args.check_http,
            check_images=not args.no_images,
            check_wikilinks=not args.no_wikilinks,
            exclude_patterns=args.exclude,
        )

        output = FORMATTERS[args.format](result)

        if args.output:
            args.output.write_text(output, encoding="utf-8")
        else:
            print(output)

        return 0 if result.is_clean else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
