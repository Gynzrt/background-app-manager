# Changelog

## 1.1.0

- Settings inside the page: scanned folders, rename, mark as careful, hide/unhide, language. No JSON editing needed.
- **+ Add app**: register a program that is not running yet and start it from the page.
- **⋯ menu** on every app: view log, open folder, restart, auto-restart, rename, hide.
- Apps started from the page run without a console window; output goes to `log\` and is readable live.
  Crash on start is reported with the last log lines.
- **Auto-restart if it crashes**, max 5 times in 10 minutes; manual Stop never triggers it.
- English / Vietnamese UI (follows the browser language, switch in Settings).
- Default scan now also covers project folders inside the user folder (not AppData).
- Apps run from a VS Code / Cursor terminal are listed; processes spawned directly by editor extensions are still skipped.
- Whole-machine GPU gauge works on AMD and Intel (Windows performance counters) when NVIDIA NVML is absent.
- Scripts are grouped by their own folder even when they use another project's virtualenv.
- `--cong` option, 64-bit check, single-file `.exe` build (`build_exe.bat`), self-test `kiem_tra.py`, CI.

## 1.0.0

- First public version: auto-detected background apps, Stop / Start, per-app CPU / RAM / GPU, thermometer gauges,
  demo mode, Host-header check.
