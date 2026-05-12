# Release Process

## Versioning

imgx-process follows [Semantic Versioning](https://semver.org/):

- **Patch** (0.1.x): Bug fixes, documentation updates, minor algorithm tweaks
- **Minor** (0.x.0): New atomic abilities, non-breaking interface changes
- **Major** (x.0.0): Breaking CLI changes, pipeline contract changes

Current pre-release: 0.x.x series (initial development). First stable release will be 1.0.0.

## Release Steps

1. Update `pyproject.toml` version
2. Update `CHANGELOG.md` with release notes
3. Commit: `git commit -m "Release vX.Y.Z"`
4. Tag: `git tag vX.Y.Z`
5. Push: `git push origin main --tags`

## Changelog Format

```markdown
## [0.1.1] - 2026-05-12

### Added
- New abilities or features

### Fixed
- Bug fixes

### Changed
- Non-breaking behavioral changes
```
