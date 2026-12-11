# Changelog

## 1.2.0

- **Overload alerts** (read-only): thresholds for machine RAM, machine CPU (sustained), per-app CPU in % of one core
  (sustained, catches stuck scripts) and per-app RAM. Over-limit apps turn red and a banner lists every alert.
  Thresholds are edited in Settings and saved in `cau_hinh.json` (`canh_bao`). Nothing is ever stopped automatically.
- **Open ports per app**: TCP listening and UDP bound ports with address, e.g. `TCP 127.0.0.1:8000`. Ports reachable
  from the network (`0.0.0.0`, `::`, LAN IP) are flagged. Parsing no longer depends on the localized word
  "LISTENING", so it works on non-English Windows.
- Details panel shows CPU as % of one core as well.
- Self-test grows to 33 checks (netstat parser, real TCP/UDP ports, a CPU-stuck script raising an alert).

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
