# Sprint 1 report — Offline startup

Branch `feature/offline-startup` started at `ed042b5`. The technical baseline
was AGENTS.md, docs/DEVELOPMENT.md, the Sprint 0 report and the local historical
analysis. No new provider, dependency, recognition heuristic or export filename
was introduced. No live application, game, input automation or privileged
session was used for validation.

## Root causes

- main.py imported the UI before setting up log handlers. Importing configuration
  created a RapidOCR instance even when only editing an existing inventory.
- Relative paths depended on the launch directory. Missing catalogs could
  share one mutable dictionary. Unexpected JSON structures could reach UI code.
- Language discovery made a network request in a constructor on the GUI thread.
  Startup always ran both updaters regardless of the saved switch. Network reads
  had no explicit timeout. Missing completion signals could strand the splash.
- Downloads wrote directly to final paths. Size-only comparisons missed changes
  and existing items.json prevented rebuilding items and weapons.
- The inventory editor looked up display names in a normalized name map when
  saving. A missing catalog, an unknown ID or a failed load could cause silent
  data loss. The scan coordinator could reuse prior state, join before draining
  its queue, or report success after a child failure.

## Design and file inventory

| File | Change |
| --- | --- |
| main.py | Modified. Configure console and rotating file logs before importing app. Log startup exceptions with tracebacks and tolerate unavailable log files. |
| app.py | Modified. Load local catalogs, build the main window and schedule optional updates without a blocking splash. Separate construction from the live event loop. |
| properties/config.py | Modified. Resolve settings, language and export paths from the application root. Keep English as a fallback and expose a lazy OCR callable. |
| properties/storage.py | New. Resolve source or frozen roots, read UTF-8 JSON into independent containers and replace files from an adjacent temporary file. |
| properties/catalogs.py | New. Validate derived catalogs, preserve shared scanner references and express per-scanner requirements. |
| properties/ocr.py | New. Import and construct RapidOCR on first use under a lock. Reuse the engine per process and allow retries after a logged failure. |
| updater/network.py | New. Bound response sizes, set five-second socket timeouts and check GitHub blob metadata, download host, size and object ID. |
| updater/databaseUpdater.py | Modified. Build all derived tables in memory from the existing provider, validate before publishing and keep language discovery optional. |
| updater/assetsUpdater.py | Modified. Validate simple filenames, PNG signatures and decoding before adding missing icons. Retain existing files. |
| ui/loadingUI.py | Modified. Replace chained QThreads and the splash with a GUI-owned controller, plain background thread, event queue and timers. |
| ui/mainUI.py | Modified. Keep offline editing available without an unrelated startup privilege warning when no scanner is ready. |
| ui/homeUI.py | Modified. Show update, catalog and icon status. Enable only supported scanners and avoid saving transient availability as preferences. |
| ui/inventoryUI.py | Modified. Retain original IDs, show fallback labels, reject invalid files and quantities, and save atomically only after a successful load. |
| ui/settingsUI.py | Modified. Describe the actual update scope and use the configured folder in the picker. |
| scraping/scraperExectuter.py | Modified. Guard selected scanners and OCR initialization before loading the scan manager. |
| scraping/scraperManager.py | Modified. Pass the session catalog snapshot to the Windows child. Read one completed result through a pipe before joining. Only the parent publishes successful results. |
| scraping/utils/common.py | Modified. Use stable catalog references, defer image imports, distinguish empty OCR from exceptions and validate inventory exports before writing. |
| tests/test_local_data.py | New. Storage, logging order, missing or invalid data, catalog independence and lazy OCR. |
| tests/test_updates.py | New. In-memory GitHub responses, transport failures, preservation, regeneration, language discovery and invalid icons. |
| tests/test_offline_ui.py | New. Offscreen startup, persisted preferences, worker lifecycle, partial recovery, editor round trips and scan guards. |
| docs/DEVELOPMENT.md | Modified. Document the isolated tests and offline startup behavior. |
| docs/reports/SPRINT_1_REPORT.md | New. Record implementation, validation and remaining risks. |

### Lifecycle and data boundaries

The main window does not wait for network results. The worker receives a language
code, a cancellation event and a queue. It does not own Qt objects. A GUI timer
drains results every 100 ms. Only the GUI thread installs refreshed catalogs
and changes controls. Failures are logged per provider. A single guarded finish
path stops both timers and ignores late messages on completion, timeout or quit.
A two-minute deadline bounds the update session, not the time to open the UI.

Every scanner needs the Terminal label. Characters also need character and
weapon tables and Activated. Weapons need weapons and items. Resource and
development item scans need items. Echoes need names, stats and Sonata names.
Achievements need their table and Claim. Icons are optional. An inventory can
be edited by numeric ID even with no local game data.

The previous file formats and scanner recognition code remain in place.
Temporary files are created next to their destinations. The updater checks
the entire candidate dataset before replacing any source or derived file.
Publication is atomic per file, not a transaction across the directory.

## Validation and Sprint 0 comparison

| Check | Sprint 0 | Sprint 1 |
| --- | ---: | ---: |
| Complete pytest suite | 34 passed | 75 passed in 2.52 s |
| Source compilation cases | 29 | 33 |
| Geometry cases | 5 | 5 |
| New targeted regression cases | 0 | 37 |
| Repository Ruff findings | 98 | 66 |
| Installed packages | 42 | 42 |

Commands run from the repository root in PowerShell:

```powershell
uv lock --check
uv pip check
uv run --no-sync pytest -q --tb=short
$files = @(git diff --name-only -- '*.py') + @(git ls-files --others --exclude-standard -- '*.py')
uv run --no-sync ruff check $files
uv run --no-sync ruff check . --statistics
git diff --check
git status --short --branch --untracked-files=all
```

Lock validation resolved 43 entries including the virtual project. All 42
installed packages were compatible. All changed and new Python files passed
Ruff. Targeted import cleanup was limited to files touched by this sprint.
The repository-wide check still exits 1. The remaining findings are in unchanged
files. No repository-wide formatting or automatic cleanup was performed.

| Ruff code | Sprint 0 | Sprint 1 |
| --- | ---: | ---: |
| E701 | 29 | 22 |
| I001 | 27 | 14 |
| F401 | 22 | 20 |
| E722 | 15 | 7 |
| F841 | 2 | 2 |
| F541 | 1 | 0 |
| F811 | 1 | 0 |
| F821 | 1 | 1 |

The Qt tests construct hidden widgets using the offscreen platform and temporary
paths. Provider failures, delays, startup exceptions, settings, dialogs and
privilege checks are simulated. Tests cover cancellation, late completion,
thread creation failure, a first launch without settings or data, disabled
updates, and editing unknown IDs without icons. No live providers were queried.
The logging test blocks the application import before the entry point can run.

## Remaining risks and limitations

- A valid structure cannot establish WuWa 4.0 coverage. Sprint 0 reported a
  3.1 data source and an unavailable icon repository. Neither was revalidated.
  Missing translations or unsupported schemas reject a candidate update.
- The current language uses cached settings. Newly discovered language choices
  become available on restart. Catalogs are not yet partitioned by locale or
  game version. A stale but structurally valid cache may still be inaccurate.
- Cancellation is cooperative. DNS or an active socket read can outlive the
  GUI deadline. The daemon cannot block application exit. Forced process exit
  may leave a temporary file. A crash between replacements can mix generations.
- Reading local derived files is synchronous. Large or slow local folders and
  first-use OCR initialization can still add latency. Source and executable
  directories must be writable to persist caches, settings and file logs.
- Real OCR, frozen packaging, physical display scaling, Windows child process
  execution and end-to-end scan cancellation were not exercised. Existing
  scanner privilege checks and the legacy character cache F821 remain.
- The editor validates an inventory of positive numeric IDs and integer
  quantities from 0 through 999999999. It does not edit other export types.

## Manual Windows 11 checklist — pending separate authorization

Use a disposable checkout, a standard account and sanitized copies of data.
Keep the game closed and do not start a scan.

- [ ] From a different working directory, open the application without internet,
      settings, data or downloaded icons. Confirm Home, Inventory and Settings
      respond, affected scanners are disabled and the export folder is accessible.
- [ ] Disable startup updates, restart and confirm no provider requests occur.
- [ ] Restore known-good English catalogs without icons. Check per-scanner
      availability and missing-icon fallbacks. Confirm selected preferences survive.
- [ ] Open a copy of an inventory containing unknown IDs. Edit one quantity,
      save and compare all IDs. Try invalid JSON and an empty quantity and
      verify that the original files remain unchanged.
- [ ] With a controlled delayed or failing endpoint, close the window during
      an update. Check for a prompt exit, no Qt thread warnings, useful logs
      and intact previously valid files.
- [ ] Repeat from a packaged build in a writable directory and check log paths.

## Sprint 2 recommendations

1. Validate a licensed 4.0 dataset and schema with versioned English fixtures
   before changing providers. Track locale, revision and supported game version.
2. Introduce generation-level cache publication and rollback, then test disk
   failures and interruption between replacements.
3. Exercise Windows process handoff and cancellation with mocked controllers,
   test the frozen build and isolate the outstanding character cache defect.
4. Collect sanitized 1920x1080 fixtures for later OCR and DPI validation.
