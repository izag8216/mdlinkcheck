"""mdlinkcheck -- Markdown Link Checker (Local File References, Images, Wikilinks)."""

__version__ = "0.1.0"

from mdlinkcheck.scanner import BrokenLink, LinkType, ScanResult, scan_path, scan_file

__all__ = [
    "BrokenLink",
    "LinkType",
    "ScanResult",
    "scan_file",
    "scan_path",
]
