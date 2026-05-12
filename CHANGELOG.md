# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] - 2026-05-12

### Added
- Initial release with three atomic abilities:
  - `find-regions`: connected-component region detection via flood-fill
  - `fill-regions`: fill specified regions with sampled surrounding color
  - `split`: detect regions and crop each via imgx crop-rect
- Python CLI with argparse, pip-installable
