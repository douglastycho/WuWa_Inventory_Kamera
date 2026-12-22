# Sprint 0 report — Project foundation

Branch `feature/project-foundation` was created from local `develop` at
`7b5ecf4eca355d3f4a06fb0d65e8419d1f984883`. No commits or pushes were made.
The application and game were never started or controlled. No administrator
rights were required.

## File inventory

| Path | Change |
| --- | --- |
| AGENTS.md | Created from the baseline proposal with active uv workflow, branch guidance and attribution. |
| pyproject.toml | Added GPL-3.0-only metadata, upstream and fork URLs, Python and platform constraints, groups and tool settings. |
| .python-version | Selected Python 3.12. |
| uv.lock | Generated the Windows AMD64 resolution from PyPI. |
| .gitignore | Extended exclusions for local environments, caches, private configuration, credentials, exports and screenshots. |
| tests/test_sources.py | Added syntax checks without executing application modules. |
| tests/test_screen_info.py | Added geometry, scaling and serialization tests. |
| docs/DEVELOPMENT.md | Added reproducible Windows setup and offline checks. |
| docs/reports/SPRINT_0_REPORT.md | Recorded scope, commands, findings and follow-up work. |

INITIAL_ANALYSIS.md was already untracked on develop. Its Git blob ID remained
`4095f847b4d16f9a09f7dd9090d8815430359108`. LICENSE, README.md, requirements.txt,
setup.py and all application sources remain unchanged. Original attribution to
Psycho-Marcus and the upstream credits are preserved.

## Dependencies

The workstation used uv 0.14.0 and CPython 3.12.16 AMD64. All 42 installed
distribution versions matched the lock. The 43rd entry is the virtual project
at 1.7.1. No package upgrades, removals or new installations were needed.

- Retained PySide6-Fluent-Widgets 1.8.7, mss 10.1.0, opencv-python 4.12.0.88,
  PyWinCtl 0.4.1, PyMonCtl 0.92 and Babel 2.17.0.
- Pinned previously unconstrained rapidocr-onnxruntime to installed 1.4.4.
- Declared direct imports NumPy 2.2.6, PySide6 6.12.1 and pywin32 312 explicitly.
- Isolated cx_Freeze 8.4.1 in build and pytest 9.2.0 and Ruff 0.17.8 in dev.
  Both groups are enabled by default to preserve the existing environment.
- Disabled project packaging in uv to avoid executing the cx_Freeze setup script.

## Commands and validation

Key commands executed from the repository root, grouped by purpose.
Repeated checks are listed once.

```powershell
git --no-optional-locks status -sb
git branch
git remote -v
git hash-object INITIAL_ANALYSIS.md
git switch -c feature/project-foundation develop
git rev-parse HEAD develop
uv --version
uv lock --offline
uv lock
uv lock --check
uv --offline sync --locked
uv --offline lock --check
uv --offline sync --locked --check
uv --offline pip check
uv --offline run --no-sync python --version
uv --offline run --no-sync pytest -q
uv --offline run --no-sync ruff check tests
uv --offline run --no-sync ruff check . --statistics
uv --offline run --no-sync ruff check . --select F821,F811 --output-format concise
git diff .gitignore
git check-ignore logs/fail/a.png .env.production screenshots/a.jpg export/a.json credentials.json config/config.json .venv/a .pytest_cache/a
git diff --check
git status --short --branch --untracked-files=all
```

Read-only inspection also used Get-Content, Select-String, git grep and
Get-Command. A Python metadata check compared each registry entry in uv.lock
with importlib.metadata.version. Get-FileHash and Join-String were unavailable
in this shell, so git hash-object and PowerShell -join were used instead.

The sandbox blocked the Git index lock and uv cache. Retrying with standard
user access succeeded. Offline lock generation lacked cached registry
metadata, so uv lock used the package index. The initial sync check requested
installer metadata only. After offline sync, the locked check reported no
pending changes. All 42 packages passed uv pip check.

| Check | Result |
| --- | --- |
| pytest | 34 passed twice, final run 0.12 s |
| Source compilation | 29 files compiled in memory |
| Geometry | 5 cases passed, including both reference ratios, 1440p scaling, reference stability and worker serialization |
| Ruff on tests | Passed |
| Ruff on repository | 98 existing findings, exit code 1 |
| Ignore rules | All eight representative private or generated paths ignored |

The existing environment was verified. A fresh machine installation, binary
packaging, Qt startup, OCR inference and live game compatibility were not tested.

## Remaining issues and Sprint 1 recommendations

1. Fix shared mutable catalog defaults and test missing or corrupt files.
   Initialize logging before expensive imports and defer OCR setup.
2. Make startup offline-capable. Move network work off the UI thread,
   honor update settings, add timeouts and retain the last valid cache.
   The baseline recorded a 404 for icons and game data at 3.1.0. Validate a
   4.0 provider before claiming compatibility. Neither endpoint was retested.
3. Add an isolated regression test for scraping/charactersScraper.py:147.
   It checks buttonHash but reads _cache[button] before button is guaranteed
   to exist and writes using the recognized text. Use consistent keys.
4. Track legacy Ruff findings separately. Counts were E701 29, I001 27,
   F401 22, E722 15, F841 2, F541 1, F811 1 and F821 1. The F811 duplicate
   Signal import is in ui/homeUI.py:15. No formatting or fixes were applied.
5. Plan sanitized English 1080p fixtures, DPI checks, worker cancellation
   tests and privilege review. Preserve export compatibility. Defer live
   validation until explicitly authorized.
