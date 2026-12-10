import os
import re
import sys
import time
import socket
import shutil
import zipfile
import urllib.request
import subprocess
import threading
from pathlib import Path


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


class ProjectInstance:
    """Represents a running project server with stats and clean lifecycle."""
    def __init__(self, name: str, root_path: Path, doc_root: Path, port: int, proc: subprocess.Popen, router: Path | None):
        self.name = name
        self.root_path = root_path
        self.doc_root = doc_root
        self.port = port
        self.proc = proc
        self.router = router
        self.url = f"http://127.0.0.1:{port}"
        self.started_at = time.strftime("%H:%M:%S")

    def is_alive(self) -> bool:
        return self.proc and self.proc.poll() is None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            if os.name == "nt":
                try:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(self.proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=subprocess.CREATE_NO_WINDOW
                    )
                except Exception:
                    pass
            try:
                self.proc.terminate()
                self.proc.wait(timeout=1)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass


class RuntimeSupervisor:
    """
    Lean, Fast & Robust Runtime Supervisor:
    - Zero Lag: Prioritizes bundled runtime immediately (0.01ms lookup, no scanning freeze).
    - Optional On-Demand Download from official windows.php.net ONLY when user explicitly asks.
    - Clean ephemeral port allocator and process lifecycle.
    """

    OFFICIAL_PHP_CATALOG = {
        "PHP 8.4 (Latest Release)": "https://windows.php.net/downloads/releases/php-8.4.1-Win32-vs17-x64.zip",
        "PHP 8.3 (Recommended Stable)": "https://windows.php.net/downloads/releases/archives/php-8.3.14-Win32-vs16-x64.zip",
        "PHP 8.2 (LTS Production)": "https://windows.php.net/downloads/releases/archives/php-8.2.26-Win32-vs16-x64.zip",
        "PHP 7.4 (Legacy Projects)": "https://windows.php.net/downloads/releases/archives/php-7.4.33-Win32-vc15-x64.zip"
    }

    def __init__(self, log_callback, req_callback=None):
        self.base_dir = get_base_dir()
        self.runtime_dir = self.base_dir / "runtime"
        self.log = log_callback
        self.on_request = req_callback

        self.custom_php_path: str | None = None
        self.active_projects: dict[str, ProjectInstance] = {}
        self.selected_project_key: str | None = None

        self.db_proc = None
        self.db_port = None
        self.adminer_proc = None
        self.adminer_port = None

    @staticmethod
    def find_free_port(start_port: int = 8000) -> int:
        port = start_port
        while port < 65535:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(("127.0.0.1", port))
                    return port
                except OSError:
                    port += 1
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]

    def resolve_php(self) -> str | None:
        """Instant resolution: Bundled first, then custom, then PATH. No drive scans."""
        if self.custom_php_path and Path(self.custom_php_path).exists():
            return self.custom_php_path

        # 1. Bundled runtime/php/php.exe (Fastest path - 0ms)
        bundled = self.runtime_dir / "php" / "php.exe"
        if bundled.exists():
            return str(bundled)

        # 2. Check downloaded versions inside runtime/versions
        versions_dir = self.runtime_dir / "versions"
        if versions_dir.exists():
            for vdir in versions_dir.iterdir():
                cand = vdir / "php.exe"
                if cand.exists():
                    return str(cand)

        # 3. Fast PATH check
        which_php = shutil.which("php")
        if which_php:
            return which_php

        return None

    def get_installed_versions_fast(self) -> list[dict]:
        """Returns only local bundled / downloaded versions without scanning disks."""
        versions = []
        seen = set()

        # Bundled default
        bundled = self.runtime_dir / "php" / "php.exe"
        if bundled.exists():
            seen.add(str(bundled.resolve()))
            versions.append({
                "name": "PHP 8.3 (Bundled Runtime)",
                "path": str(bundled.resolve())
            })

        # Installed in runtime/versions
        vdir = self.runtime_dir / "versions"
        if vdir.exists():
            for d in vdir.iterdir():
                exe = d / "php.exe"
                if exe.exists() and str(exe.resolve()) not in seen:
                    seen.add(str(exe.resolve()))
                    versions.append({
                        "name": f"PHP ({d.name.upper()})",
                        "path": str(exe.resolve())
                    })

        # If system php exists in PATH
        which_php = shutil.which("php")
        if which_php and str(Path(which_php).resolve()) not in seen:
            versions.append({
                "name": "System PHP (PATH)",
                "path": str(Path(which_php).resolve())
            })

        return versions

    def download_and_install_php(self, label: str, progress_callback=None) -> str:
        """On-demand download of official Windows PHP binary."""
        url = self.OFFICIAL_PHP_CATALOG.get(label)
        if not url:
            raise ValueError(f"Unknown version: {label}")

        slug = re.sub(r"[^a-zA-Z0-9_\.-]", "_", label.split("(")[0].strip()).lower()
        target_dir = self.runtime_dir / "versions" / slug
        target_dir.mkdir(parents=True, exist_ok=True)

        zip_dest = self.runtime_dir / f"download_{slug}.zip"
        self.log(f"[INSTALLER] Fetching official binary for {label}...")

        def _reporthook(blocknum, blocksize, totalsize):
            if totalsize > 0 and progress_callback:
                percent = min(int((blocknum * blocksize / totalsize) * 100), 100)
                progress_callback(percent)

        urllib.request.urlretrieve(url, zip_dest, _reporthook)

        self.log("[INSTALLER] Extracting...")
        with zipfile.ZipFile(zip_dest, "r") as zf:
            zf.extractall(target_dir)

        try:
            zip_dest.unlink(missing_ok=True)
        except Exception:
            pass

        ini_file = target_dir / "php.ini"
        if not ini_file.exists():
            dev_ini = target_dir / "php.ini-development"
            if dev_ini.exists():
                shutil.copy(dev_ini, ini_file)

        installed_exe = target_dir / "php.exe"
        if installed_exe.exists():
            self.custom_php_path = str(installed_exe)
            self.log(f"[INSTALLER] Ready and switched to {label}!")
            return str(installed_exe)
        else:
            raise RuntimeError("Extraction failed: php.exe not found.")

    def get_php_ini_path(self) -> Path | None:
        php_bin = self.resolve_php()
        if php_bin:
            cand = Path(php_bin).parent / "php.ini"
            if cand.exists():
                return cand
        return None

    def get_available_extensions(self) -> dict[str, bool]:
        ini_file = self.get_php_ini_path()
        popular = [
            "curl", "fileinfo", "gd", "mbstring", "mysqli",
            "openssl", "pdo_mysql", "pdo_sqlite", "sqlite3", "zip"
        ]
        status = {ext: False for ext in popular}
        if not ini_file or not ini_file.exists():
            return status

        try:
            content = ini_file.read_text(encoding="utf-8", errors="replace")
            for ext in popular:
                pattern = rf"^\s*extension\s*=\s*(?:php_)?{ext}(?:\.dll)?"
                if re.search(pattern, content, re.MULTILINE | re.IGNORECASE):
                    status[ext] = True
        except Exception:
            pass
        return status

    def toggle_extension(self, ext_name: str, enable: bool):
        ini_file = self.get_php_ini_path()
        if not ini_file or not ini_file.exists():
            return

        try:
            content = ini_file.read_text(encoding="utf-8", errors="replace")
            lines = content.splitlines()
            found = False
            new_lines = []

            for line in lines:
                stripped = line.strip()
                if re.match(rf"^;?\s*extension\s*=\s*(?:php_)?{ext_name}(?:\.dll)?$", stripped, re.IGNORECASE):
                    found = True
                    new_lines.append(f"extension={ext_name}" if enable else f";extension={ext_name}")
                else:
                    new_lines.append(line)

            if not found and enable:
                new_lines.append(f"extension={ext_name}")

            ini_file.write_text("\n".join(new_lines), encoding="utf-8")
            self.log(f"[PHP-CONFIG] Extension '{ext_name}' {'ENABLED' if enable else 'DISABLED'}")
        except Exception as e:
            self.log(f"[PHP-CONFIG-ERR] {e}")

    def resolve_mariadb(self) -> tuple[str | None, str | None]:
        bin_dir = self.runtime_dir / "mariadb" / "bin"
        mysqld = bin_dir / "mariadbd.exe"
        if not mysqld.exists():
            mysqld = bin_dir / "mysqld.exe"
        installer = bin_dir / "mariadb-install-db.exe"
        if not installer.exists():
            installer = bin_dir / "mysql_install_db.exe"
        return (
            str(mysqld) if mysqld.exists() else shutil.which("mariadbd") or shutil.which("mysqld"),
            str(installer) if installer.exists() else None,
        )

    def _parse_http_traffic(self, line: str, project_name: str):
        match = re.search(r"\[(\d{3})\]:\s+([A-Z]+)\s+(.+)", line)
        if match and self.on_request:
            code = int(match.group(1))
            method = match.group(2)
            path = match.group(3).strip()
            self.on_request({
                "time": time.strftime("%H:%M:%S"),
                "project": project_name,
                "code": code,
                "method": method,
                "path": path,
            })

    def _stream_output(self, proc: subprocess.Popen, prefix: str):
        if not proc.stdout:
            return
        for line in iter(proc.stdout.readline, ""):
            if line:
                cleaned = line.rstrip()
                self._parse_http_traffic(cleaned, prefix)
                self.log(f"[{prefix}] {cleaned}")

    def start_database(self) -> int | None:
        if self.db_proc and self.db_proc.poll() is None:
            return self.db_port

        mysqld, installer = self.resolve_mariadb()
        if not mysqld:
            return None

        data_dir = self.runtime_dir / "mariadb" / "data"
        data_dir.mkdir(parents=True, exist_ok=True)

        if not any(data_dir.iterdir()) and installer:
            subprocess.run(
                [installer, f"--datadir={data_dir}"],
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                check=False,
            )

        self.db_port = self.find_free_port(3307)
        cmd = [
            mysqld,
            f"--datadir={data_dir}",
            f"--port={self.db_port}",
            "--bind-address=127.0.0.1",
            "--console",
        ]
        self.db_proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        threading.Thread(target=self._stream_output, args=(self.db_proc, "SQL"), daemon=True).start()
        self.log(f"[SQL] MariaDB engine listening on 127.0.0.1:{self.db_port} (user: root)")
        return self.db_port

    def start_adminer(self, php_bin: str) -> int | None:
        adminer_dir = self.runtime_dir / "adminer"
        if not (adminer_dir / "adminer.php").exists():
            return None

        if self.adminer_proc and self.adminer_proc.poll() is None:
            return self.adminer_port

        self.adminer_port = self.find_free_port(8090)
        cmd = [php_bin, "-S", f"127.0.0.1:{self.adminer_port}", "-t", str(adminer_dir)]
        self.adminer_proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        return self.adminer_port

    def load_project_env(self, target_dir: Path) -> dict[str, str]:
        custom_env = {}
        env_file = target_dir / ".env"
        if env_file.is_file():
            try:
                for line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        custom_env[k.strip()] = v.strip().strip("\"'")
            except Exception:
                pass
        return custom_env

    def detect_project_structure(self, target_dir: Path) -> tuple[Path, Path | None]:
        doc_root = target_dir
        if (target_dir / "public_html").is_dir():
            doc_root = target_dir / "public_html"
        elif (target_dir / "public").is_dir():
            doc_root = target_dir / "public"
        elif (target_dir / "www").is_dir():
            doc_root = target_dir / "www"

        router_script = None
        if (doc_root / "router.php").is_file():
            router_script = doc_root / "router.php"
        elif (target_dir / "router.php").is_file():
            router_script = target_dir / "router.php"
        else:
            builtin_router = self.base_dir / "router.php"
            if builtin_router.is_file():
                router_script = builtin_router

        return doc_root, router_script

    def start_project(self, folder_path: str) -> ProjectInstance:
        php_bin = self.resolve_php()
        if not php_bin:
            raise RuntimeError("PHP executable missing in runtime/php/. Download one in settings.")

        target = Path(folder_path).resolve()
        if not target.is_dir():
            raise FileNotFoundError(f"Folder not found: {target}")

        key = str(target)
        if key in self.active_projects:
            self.active_projects[key].stop()

        doc_root, router_path = self.detect_project_structure(target)
        app_port = self.find_free_port(8000)

        env = os.environ.copy()
        php_dir = str(Path(php_bin).parent)
        env["PATH"] = php_dir + os.pathsep + env.get("PATH", "")

        if self.db_port:
            env["DB_HOST"] = "127.0.0.1"
            env["DB_PORT"] = str(self.db_port)
            env["DB_USER"] = "root"
            env["DB_PASS"] = ""

        project_env = self.load_project_env(target)
        env.update(project_env)

        cmd = [php_bin, "-S", f"127.0.0.1:{app_port}", "-t", str(doc_root)]
        if router_path and router_path.is_file():
            cmd.append(str(router_path))

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=env,
            cwd=str(doc_root),
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )

        instance = ProjectInstance(
            name=target.name,
            root_path=target,
            doc_root=doc_root,
            port=app_port,
            proc=proc,
            router=router_path
        )
        self.active_projects[key] = instance
        self.selected_project_key = key

        threading.Thread(target=self._stream_output, args=(proc, target.name), daemon=True).start()
        self.start_adminer(php_bin)

        self.log(f"[PHP] Serving '{target.name}' -> {instance.url}")
        return instance

    def stop_project(self, key: str):
        if key in self.active_projects:
            inst = self.active_projects.pop(key)
            inst.stop()
            self.log(f"[PHP] Stopped instance: {inst.name}")

    def get_selected_instance(self) -> ProjectInstance | None:
        if self.selected_project_key and self.selected_project_key in self.active_projects:
            return self.active_projects[self.selected_project_key]
        return None

    def shutdown_all(self):
        for inst in list(self.active_projects.values()):
            inst.stop()
        self.active_projects.clear()

        for proc in (self.adminer_proc, self.db_proc):
            if proc and proc.poll() is None:
                if os.name == "nt":
                    try:
                        subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            creationflags=subprocess.CREATE_NO_WINDOW
                        )
                    except Exception:
                        pass
                try:
                    proc.terminate()
                    proc.wait(timeout=1)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
