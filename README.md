<div align="center">
  <img src="source/app_icon.png" alt="Portable PHP Toolbox logo" width="112">
  <h1>Portable PHP + SQL Live Toolbox</h1>
  <p><strong>A clean, portable Windows workspace for running and managing PHP projects locally.</strong></p>
  <p>
    <a href="https://sultansingh.in/support/">☕ Buy me a Chai</a>
    ·
    <a href="https://sultansingh.in/report/">🐛 Report a bug or suggest an improvement</a>
  </p>
  <p>Built by <a href="https://bhashya.in/ad">Ashapura Digitals</a></p>
</div>

---

## See it in action

![Portable PHP Toolbox dashboard screenshot](docs/screenshot.png)

## What it does

Run local PHP projects without a heavyweight server stack. Connect a project folder, launch it on an available `127.0.0.1` port, and manage it from one desktop dashboard.

### Features

- **Launch and manage multiple projects** — add, rename, change a project's folder, stop it, or remove it from the dashboard without deleting its files.
- **Port controls** — automatically find an available port or reassign a running project's port when needed. The toolbox does not terminate unrelated processes using other ports.
- **PHP runtime options** — use the bundled PHP runtime or download supported official PHP versions on demand.
- **Project-aware document roots** — recognizes common folders such as `public_html/`, `public/`, and `www/`.
- **Built-in workspace tools** — browse and edit project files, view server output, and open the local Adminer inspector.
- **Local-first by default** — project servers bind to `127.0.0.1`; PHP downloads contact `windows.php.net` only when requested.
- **Modern desktop interface** — a glass-style dashboard built with pywebview.

## Quick start

1. Download or clone this repository.
2. Install Python 3.10+ and the listed dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Start the toolbox:

   ```powershell
   .\RUN_TOOLBOX.bat
   ```

   Or run `python source/main.py`.
4. Choose **Connect New Project**, select a PHP project folder, then launch it. The site opens in your browser.

The project server is local to your computer. A separate database server is not bundled; Adminer is provided as a local database inspection interface.

## Requirements

- Windows 10 or 11 (64-bit)
- Python 3.10+
- PHP is bundled; no separate PHP installation is required

## Repository layout

```text
├── README.md
├── RUN_TOOLBOX.bat
├── requirements.txt
├── docs/
│   └── screenshot.png
└── source/
    ├── app_icon.png
    ├── backend.py
    ├── main.py
    ├── router.php
    ├── ui/
    │   └── index.html
    └── runtime/
        ├── php/
        └── adminer/
```

## 💖 Support the Developer & Keep It Free

If this toolbox saved your time and improved your workflow, consider supporting development and future maintenance.

* **Developer:** Ashapura Digitals ([https://bhashya.in/ad](https://bhashya.in/ad))
* **Support the project:** [Buy me a Chai](https://sultansingh.in/support/)
* **Bug reports and ideas:** [Report a bug or suggest an improvement](https://sultansingh.in/report/)

## License

This project is licensed under the MIT License; see [`LICENSE`](LICENSE). The bundled PHP runtime and other bundled components may have separate license terms. PHP redistribution notices are available in [`source/runtime/php/license.txt`](source/runtime/php/license.txt) and [`source/runtime/php/readme-redist-bins.txt`](source/runtime/php/readme-redist-bins.txt).
