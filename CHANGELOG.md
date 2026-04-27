# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/).

## [0.1.0] - 2026-04-27

### Added
- Initial release
- `scan` command for markdown link checking
- Local file reference validation
- Image embed validation
- Heading anchor validation (same-file and cross-file)
- Wikilink resolution with extension fallback
- Wikilink alias support (`[[target|display]]`)
- Wikilink heading-only links (`[[#heading]]`)
- Output formats: text, JSON, GitHub Actions annotations
- Directory scanning with exclude patterns
- `.gitignore`-aware traversal
- Zero external dependencies (stdlib only)
