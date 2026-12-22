# AGENTS.md

## Project overview

WuWa Inventory Kamera is a Windows desktop application for
recognizing Wuthering Waves inventory data through screenshots,
OCR and user-authorized interface automation.

This repository is a fork of:

https://github.com/Psycho-Marcus/WuWa_Inventory_Kamera

The primary development goal is compatibility with
Wuthering Waves 4.0.

## Development environment

- Operating system: Windows 11 x64
- Python: CPython 3.12 x64
- Package manager: uv
- Virtual environment: .venv
- Development branch: develop
- Game language: English
- Reference resolution: 1920x1080
- Reference display mode: Fullscreen
- Reference display scaling: 100%
- UI framework: PySide6 and PySide6-Fluent-Widgets
- OCR: RapidOCR with ONNX Runtime
- Image processing: OpenCV and NumPy
- Screen capture: MSS
- Packaging: cx_Freeze

Use Brazilian Portuguese when communicating with the
repository owner.

Use English for source code, identifiers, technical comments
and application messages unless instructed otherwise.

## Working agreements

- Inspect the current repository state before editing.
- Preserve existing user changes.
- Prefer small, reviewable changes.
- Avoid unrelated refactoring.
- Explain significant architectural changes.
- Preserve existing JSON export compatibility.
- Do not assume that upstream game data is current.
- Distinguish verified behavior from assumptions.
- Report tests performed and remaining limitations.

## Environment management

Use uv for Python environment and dependency management.

Prefer the existing project virtual environment.

Do not install packages globally.

Do not upgrade dependencies without a demonstrated need.

Keep dependency declarations and lockfiles synchronized
when changing dependencies.

Use read-only environment checks when performing audits.

Example commands:

    uv --version
    .venv\Scripts\python.exe --version
    uv pip check --python .venv\Scripts\python.exe

Use uv sync --locked for the development environment.
See docs/DEVELOPMENT.md for the Windows setup.
Preserve GPL-3.0 licensing and original attribution.

## Repository structure

- main.py: application entry point and logging
- app.py: QApplication initialization
- properties/config.py: application configuration
- game/: window detection and screen geometry
- scraping/: inventory recognition and orchestration
- scraping/utils/: OCR, capture and input utilities
- updater/: game data and visual asset providers
- ui/: Qt interfaces and widgets
- assets/: bundled visual resources
- tests/: automated tests and fixtures

## Architecture guidelines

Keep the following responsibilities separate:

- Configuration
- Logging
- Network access
- Game data management
- Screen capture
- Image preprocessing
- OCR inference
- Text normalization
- Item identification
- Input automation
- Export serialization
- User interface

Avoid expensive initialization during module imports.

Avoid mutable default arguments.

Avoid unnecessary global mutable state.

Use pathlib for filesystem paths.

Use explicit UTF-8 encoding for JSON files.

Avoid depending on the current working directory.

Keep Qt UI operations on the main thread.

Run blocking operations outside the UI thread.

Propagate worker failures to the UI.

## Game interaction

Do not launch the game or interact with a running game
unless explicitly authorized for the current task.

Do not automatically launch the application during
repository analysis.

Prefer offline screenshot fixtures for OCR development.

Do not generate mouse clicks or keyboard events during
unit tests.

Preserve emergency cancellation and foreground checks.

Stop automation when the target window loses focus.

Keep game interaction limited to visible screen content
and documented operating system interfaces.

Do not implement process injection, game memory reading,
anti-cheat bypasses or protection evasion.

## OCR development

The primary target is English at 1920x1080.

Keep region coordinates centralized in game/gameROI.py
until a replacement configuration system is introduced.

Do not introduce scattered hardcoded screen coordinates.

Treat physical pixels and logical display coordinates
as distinct coordinate systems.

Preserve OCR confidence scores where available.

Distinguish empty recognition results from OCR failures.

Use deterministic preprocessing where practical.

Validate recognition against known screenshots and
expected outputs.

Avoid accepting uncertain item identities silently.

## Game data and updates

Treat remote providers as optional and fallible.

The application should support offline startup.

Validate downloaded data before replacing local files.

Use explicit network timeouts.

Preserve the last known valid dataset.

Track the game version and source revision.

Rebuild derived catalogs when source data changes.

Handle missing icons gracefully.

Keep application updates, game data updates and visual
asset updates independent.

Do not silently discard network or parsing errors.

Never execute downloaded game data as code.

## Privileges

Follow the principle of least privilege.

The user interface, OCR, configuration and data management
should work without administrator privileges where possible.

Do not automatically request elevation during tests.

Do not weaken existing safeguards without reviewing their
purpose and documenting the replacement.

## Testing

Use pytest for automated tests.

Use Ruff for linting.

Prefer offline tests with deterministic fixtures.

Mock network access and operating system interaction
where appropriate.

Test at least:

- Configuration loading
- Missing and invalid JSON files
- Independent catalog initialization
- Offline startup behavior
- Game data schema validation
- Resolution scaling
- OCR normalization
- Item matching
- Export serialization
- Worker error propagation
- Cancellation behavior

Suggested commands when the corresponding test
infrastructure is available:

    uv run --no-sync pytest -q
    uv run --no-sync ruff check .

Do not claim that game compatibility is verified without
appropriate evidence.

## Generated files

Avoid committing local or generated files, including:

- .venv/
- __pycache__/
- .pytest_cache/
- .ruff_cache/
- logs/
- build/
- dist/
- Local configuration
- Generated game data caches
- Personal inventory exports
- Screenshots containing account information

Keep intentional, sanitized test fixtures separate
from runtime-generated files.

## Git workflow

Base feature branches on develop. Keep work on the requested branch.

Inspect git status before and after changes.

Do not discard unrelated changes.

Do not commit, push, merge, rebase, reset or create
releases unless explicitly requested.

Do not modify Git remotes without authorization.

## Definition of done

Before reporting a task as complete:

1. Review the resulting changes.
2. Run relevant available tests.
3. Check for unintended file modifications.
4. Document behavioral changes.
5. Report any unverified assumptions.
6. Report remaining compatibility limitations.
