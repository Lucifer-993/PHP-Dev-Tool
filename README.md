# ⚡ Portable PHP + SQL Universal Live Toolbox

> **Engineered by Ashapura Digitals** ([https://bhashya.in/ad](https://bhashya.in/ad))  
> A portable Windows desktop toolbox for serving PHP projects with auto-assigned `127.0.0.1` ports, on-demand PHP runtime switching, and a modern Liquid Glass UI.

---

## 🌟 Why This Project Exists

Setting up local development environments (XAMPP, WAMP, Docker) often involves heavy installations, Windows service locks, path conflicts, and port collisions (e.g. `Port 80/3306 in use`). 

**Portable PHP + SQL Live Toolbox** solves this problem permanently:
* **Quick Setup**: Install the Python dependencies once; PHP itself is bundled.
* **Auto-Port Allocation**: Never worry about port conflicts again. Each site gets its own isolated loopback port (`:8000`, `:8001`, `:8080`, etc.).
* **Multi-Project Hub**: Run and monitor multiple PHP projects simultaneously.
* **Local-first and private**: Project servers bind to `127.0.0.1`. PHP downloads access `windows.php.net` only when requested.

---

## ✨ Key Features

* 🚀 **Universal Project Launcher**: Point to any folder (e.g., Laravel, Symfony, WordPress, APIs, or plain PHP) and it automatically discovers document roots (`public_html/`, `public/`) and custom routers.
* 📦 **On-Demand Zero-Bloat PHP**: Comes pre-configured with portable PHP 8.3. Supports 1-click official downloads from `windows.php.net` (PHP 7.4 through 8.4) with zero disk bloat.
* 🎨 **Liquid Glassmorphism UI**: Beautiful, hardware-accelerated Windows WebView2 interface with subtle frosted glass blurs and vertical tabs.
* 📡 **Live HTTP Traffic Inspector**: Real-time HTTP requests stream with status badges (`200 OK`, `404`, `500`), method, and path telemetry.
* 🧰 **Local Runtime Inspector**: The app includes a small local PHP page. A database server is not bundled and must be provided separately.
* 🛡️ **Process Cleanup**: Managed child-process cleanup when projects stop or the app exits.

---

## 🚀 Quick Start (For Windows)

1. Clone or download this repository.
2. Install dependencies with `python -m pip install -r requirements.txt`.
3. Run **`RUN_TOOLBOX.bat`** (or execute `python source/main.py`).
4. On the **Home Dashboard**, click **`+ Connect New Project Folder`** and select a PHP project folder.
5. Click **`▶ Launch`** — your default browser will open automatically with the live site.

---

## 📁 Repository Structure

```text
PortablePHPToolbox_GitHub/
├── RUN_TOOLBOX.bat          # 1-Click Desktop Launcher
├── README.md                # Project documentation & GitHub guide
├── LICENSE                  # MIT License
├── requirements.txt         # Lightweight Python dependencies
└── source/                  # Core application source code
    ├── main.py              # Desktop UI entry point & Webview bridge
    ├── backend.py           # RuntimeSupervisor (PHP, ports, process manager)
    ├── router.php           # Front-controller router for PHP built-in server
    ├── app_icon.ico         # Liquid Glass dynamic app icon
    ├── ui/                  # Liquid Glassmorphism Webview frontend
    │   ├── index.html       # Single-page modern reactive dashboard
    │   └── upi_qr.png       # Scannable UPI QR code (pay5678@airtel)
    └── runtime/             # Bundled portable runtime files
        ├── php/             # Standalone PHP 8.3 & ext/ DLLs
        └── adminer/         # Local runtime inspector page
```

---

## ⚙️ Requirements

* **Windows 10 / 11** (64-bit)
* **Python 3.10+** (`pip install -r requirements.txt`)
* *Note: PHP does NOT need to be installed on your system — it is already bundled!*

---

## 📜 License

This project is licensed under the MIT License. You may use, copy, modify,
distribute, sublicense, and sell copies, provided the copyright and permission
notice is included with copies or substantial portions of the software.

See [`LICENSE`](LICENSE) for the full license text. The bundled PHP runtime is
distributed under its own license, included at
[`source/runtime/php/license.txt`](source/runtime/php/license.txt), and is not
relicensed under this project's MIT license. This product includes PHP
software, freely available from <http://www.php.net/software/>. See the PHP
runtime's [`readme-redist-bins.txt`](source/runtime/php/readme-redist-bins.txt)
for redistribution notices. Other bundled components may also have separate
license terms.

---

## 💖 Support the Developer & Keep It Free

If this toolbox saved your billable hours and improved your workflow, consider supporting development and future maintenance:

* **Developer:** Ashapura Digitals ([https://bhashya.in/ad](https://bhashya.in/ad))
* **UPI / Support ID:** `sb8045@kotak` (or scan the QR directly inside the app!)
