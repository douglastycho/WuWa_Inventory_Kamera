# Windows development

This GPL-3.0 fork builds on [Psycho-Marcus/WuWa_Inventory_Kamera](https://github.com/Psycho-Marcus/WuWa_Inventory_Kamera).
Keep the original LICENSE and README credits. Read AGENTS.md before making
changes. Base feature branches on develop.

## Set up Windows 11 x64

Use a standard user PowerShell session, Git and a writable checkout containing
pyproject.toml and uv.lock. The reference environment uses uv 0.14.0 and
CPython 3.12.16 AMD64. The project accepts the 3.12 series only. The lock
targets Windows AMD64. No game installation or administrator access is needed
for these checks.

If uv is missing, install it for your user and reopen PowerShell.

```powershell
winget install --id astral-sh.uv --exact --scope user
```

From the repository root, run the following commands. The first setup needs
network access for Python and packages. Stop if a command fails.

```powershell
git status -sb
uv --version
uv python install 3.12.16
uv sync --locked --python 3.12.16
uv run --no-sync python -c "import sys, platform; print(sys.version, platform.machine())"
uv lock --check
uv sync --locked --check
uv pip check
```

Use a dedicated .venv. Exact sync can remove extra packages from that
environment. No activation is necessary. The default groups include dev
(pytest and Ruff) and build (cx_Freeze) to reproduce the original workstation.
The project is virtual so uv skips the legacy setup.py packaging entry point.
Use pyproject.toml and uv.lock together. requirements.txt remains for legacy
users and does not reproduce every transitive version.

## Offline checks

After setup, run these commands from the root.

```powershell
uv --offline run --no-sync pytest -q
uv --offline run --no-sync ruff check tests
uv --offline run --no-sync ruff check . --statistics
```

The tests compile Python sources in memory and import only the geometry
modules from the application. They cover the reference menu and currency
regions, scaling, and worker serialization. They do not open windows,
capture the desktop, send input, access the network, or load OCR models.

The repository-wide Ruff check currently exits with findings. See
[the Sprint 0 report](reports/SPRINT_0_REPORT.md) for the baseline. Check
changed files separately and avoid repository-wide auto-fixes.

## Maintenance

- Change dependencies deliberately in pyproject.toml, run `uv lock`, review
  the lock diff, then repeat locked sync and the checks above.
- Keep .python-version and uv.lock under version control. Keep private
  exports, credentials, logs, and captured images out of Git.
- The target is English, fullscreen 1920x1080 at 100% scaling. Validate
  future OCR changes with sanitized fixtures before any approved live test.
- Do not launch the application or interact with the game as part of setup.
