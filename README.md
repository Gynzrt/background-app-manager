# Background App Manager for Windows

**[Tiếng Việt](README.vi.md)**

A tiny local web page that lists **the apps you wrote yourself** running in the background — Python / Node scripts,
`.bat` files, bots, AI servers — instead of the hundreds of identical `python.exe` entries in Task Manager.
Stop, start, restart them, read their logs, and see how much **CPU, RAM and GPU** each one takes.

![Main page](anh/main-en.png)

## Why

When you run many bots, AI servers and automation scripts at once, it is easy to:

- forget what is running, or start the same program twice without noticing;
- see the machine slow down without knowing which app eats the CPU, RAM or video memory;
- close a black console window and forget the command to start it again.

## Features

- **Finds your apps automatically.** Processes run by Python, Node, cmd, PowerShell… whose files live on drives
  D:, E:… or inside your user folder (except AppData). No setup needed. Child processes are grouped under their app,
  and the app is named after its folder.
- **Duplicate warning** when two copies run from the same folder.
- **Stop / Start / Restart.** Stop kills the whole process tree. Stopped apps stay in the list; **Start** relaunches
  the exact command line, folder and environment (e.g. `PORT`). Variables named like KEY / TOKEN / SECRET / PASS are
  never saved.
- **Logs.** Apps started from the page run without a console window; their output goes to `log\` and can be read
  live with **⋯ → View log**. If an app crashes right away, the page shows the last log lines.
- **Auto-restart if it crashes** (per app). Max 5 restarts in 10 minutes, so a crash loop stops by itself.
  Stopping an app yourself never triggers it.
- **Per-app share of the machine:** `CPU 1.6% · RAM 2.1% · GPU 2.2%`, plus "busy x%" when the GPU is computing.
  Works with NVIDIA, AMD and Intel GPUs (Windows performance counters).
- **Overload alerts (read-only).** Set thresholds in Settings: machine RAM above 85 %, machine CPU above 90 % for
  60 s, one app above 90 % **of one core** for 5 minutes (a script stuck in a loop), one app above N GB of RAM.
  The app turns red and a banner lists what is over the limit. Alerts never stop or change anything — you decide.
  Per-app CPU is measured per core because a stuck single-threaded script shows only ~5 % of a 20-thread machine.
- **Open network ports per app:** `TCP 127.0.0.1:8000`, `UDP 0.0.0.0:5353`… Ports bound to `0.0.0.0` / `::` are
  marked ⚠ because other machines on your network can reach them — handy when a local bot or AI server was meant to
  be private. Read from `netstat -ano`; nothing is opened or closed.
- **Three thermometer gauges** for the whole machine. After Stop/Start, a dashed line and a ▲/▼ delta show what changed.
- **Settings in the page** — no JSON editing: rename an app, mark it *careful* (asks twice before stopping), hide it,
  choose which folders to scan, add an app that is not running yet, switch language (English / Tiếng Việt).
- **Light:** ~30 MB RAM, standard library only. The page exits after 10 idle minutes (unless auto-restart is on).

![Add app](anh/add-app-en.png)

## Install

**Option 1 — no Python needed:** download `QuanLyChayNgam.exe` from
[Releases](../../releases) and double-click it. Windows SmartScreen may warn about an unsigned app:
*More info → Run anyway*. Settings and data are saved next to the `.exe`.

**Option 2 — with Python 3.8+ (64-bit):** download the code (**Code → Download ZIP** or `git clone`) and
double-click **`chay.bat`**. Nothing to `pip install`.

The page opens at `http://127.0.0.1:3099`. Clicking again only reopens the browser.

| Command | |
|---|---|
| `python may_chu.py` | start and open the browser |
| `python may_chu.py --demo` | fake data, to try the UI |
| `python may_chu.py --quet` | print the list as JSON |
| `python may_chu.py --cong 3100` | use another port |
| `python kiem_tra.py` | self-test with dummy apps (does not touch your real apps) |
| `build_exe.bat` | build `dist\QuanLyChayNgam.exe` yourself |

## FAQ

**My app is not in the list.** It probably lives on drive C: outside your user folder. Open **⚙ Settings** and add
its folder. Apps started by VS Code / Cursor extensions are skipped on purpose; apps you start in their *terminal* are listed.

**Can it see apps started as Administrator?** Only their name. Run the manager as Administrator to read their
command line too.

**Where is my data?** `cau_hinh.json` (settings), `da_thay.json` (apps seen and how to restart them) and `log\`,
next to the program. They stay on your machine and are in `.gitignore`.

## Security

- Listens on `127.0.0.1` only; other machines on your network cannot reach it.
- Actions need a custom header (other websites cannot send it) and a valid `Host` (DNS-rebinding protection).
- Only processes shown in the list can be stopped. Folders opened in Explorer must be in the list.
- Reads command lines of your own processes with `ReadProcessMemory`; no admin rights needed.

## Limits

- Windows 10/11 only.
- Start/Restart replays the old command line. Programs that need a login or a click at startup still need you.
- Per-app CPU needs two scans (about 4 seconds after the page opens).
- Identifiers and code comments are Vietnamese without accents; the UI is English / Vietnamese.

## Contributing

Bug reports and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Run `python kiem_tra.py` before
sending a change.

## License

MIT — see [LICENSE](LICENSE).
