# Changelog

All notable changes to Vectile are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-12-02

### Added
- New logo, wordmark, favicon and social preview image.
- Pre-trace **Colors** panel: snap the image to N dominant colors, turn colors
  off (background auto-detected), merge similar shades, or recolor before tracing.
- B&W engine: **Even out lighting** and **Smooth texture** options, plus a
  **Logo / Sign from Photo** preset.
- Quick Edit tools work on the Side by Side tab; **Remove specks** is a
  reversible live slider.
- Traces run in a limited child process (90 s timeout, 8 GB memory cap on
  Linux) and a newer trace supersedes a stale one.
- Test suite (pytest), linting (ruff), CI on Linux, macOS and Windows,
  CodeQL scanning, Dependabot, and a tag-driven release workflow.
- Contributor docs: CONTRIBUTING, Code of Conduct, security policy, issue and
  pull request templates.

### Changed
- Controls that have no effect for the current engine or settings are hidden;
  presets are filtered by engine.
- The version is defined once, in `app/__init__.py`.
- Requires svglib 2.x, which no longer pulls in pycairo, so installing on
  Linux no longer needs the cairo development headers.

### Fixed
- Vectile failed to start on Windows (the trace runner used Unix-only
  `resource` and `forkserver`); on macOS a rejected memory limit could fail
  every trace.
- PNGs with `<svg` in their metadata were treated as SVG.
- Uploaded SVGs were re-traced from a blank placeholder.
- A stale cached `index.html` could break the UI after an update.
- Pillow `getdata()` deprecation (removed in Pillow 14).

### Removed
- Unused legacy print decoration helpers.

## [0.1.0] - 2026-06-16

### Added
- Local web app that vectorizes PNG, JPG, WebP, BMP and PDF to SVG with live
  preview (VTracer color engine and a B&W / line-art engine) and presets.
- Original, Vectorized, Side by Side and Print tabs with synced pan and zoom.
- SVG upload for an Inkscape edit-and-print round trip.
- Quick Edit: erase, paint, HSL color picker, speckle cleanup, undo and redo.
- Poster printing: tile across A4, Letter, Legal, Tabloid or custom paper,
  WYSIWYG placement, cut and glue guides, page labels and single-page export.
- One-command install with uv and double-click launchers for Windows, macOS
  and Linux.

[Unreleased]: https://github.com/whyzgeek/VecTile/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/whyzgeek/VecTile/releases/tag/v0.2.0
[0.1.0]: https://github.com/whyzgeek/VecTile/tree/42bbf9e
