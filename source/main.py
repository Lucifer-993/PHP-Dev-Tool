import json
import os
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tkinter import Tk, filedialog
import webview

from backend import RuntimeSupervisor

BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"


class LocalUIHandler(SimpleHTTPRequestHandler):
    """Zero-delay local HTTP handler serving the liquid glass UI."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(UI_DIR), **kwargs)

    def log_message(self, format, *args):
        pass  # Silent


class ToolboxAPI:
    """Non-blocking Python API with native tkinter dialog for zero-hang file picking."""
    def __init__(self):
        self.config_file = BASE_DIR / "toolbox_config.json"
        self.recent_projects = []

        self.supervisor = RuntimeSupervisor(self.dummy_log, self.dummy_log)
        self.current_folder: Path | None = None
        self.project_aliases: dict[str, str] = {}
        self._load_config()

    def dummy_log(self, *args):
        pass

    def _load_config(self):
        if self.config_file.exists():
            try:
                data = json.loads(self.config_file.read_text(encoding="utf-8"))
                self.recent_projects = data.get("recent_projects", [])
                self.project_aliases = data.get("project_aliases", {})
                custom_php = data.get("custom_php_path")
                if custom_php and Path(custom_php).exists():
                    self.supervisor.custom_php_path = custom_php
            except Exception:
                self.recent_projects = []
                self.project_aliases = {}

    def _save_config(self):
        try:
            data = {
                "recent_projects": self.recent_projects[:15],
                "project_aliases": self.project_aliases,
                "custom_php_path": self.supervisor.custom_php_path
            }
            self.config_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _projects_payload(self) -> list[dict]:
        projects = []
        for p in self.recent_projects:
            p_obj = Path(p)
            if p_obj.exists():
                p_str = str(p_obj)
                projects.append({
                    "name": self.project_aliases.get(p_str, p_obj.name),
                    "path": p_str
                })
        return projects

    def _add_recent(self, path_str: str):
        if path_str in self.recent_projects:
            self.recent_projects.remove(path_str)
        self.recent_projects.insert(0, path_str)
        self._save_config()

    def get_initial_state(self) -> dict:
        projects = self._projects_payload()

        cur_str = str(self.current_folder) if self.current_folder else (projects[0]["path"] if projects else "")
        if cur_str and not self.current_folder:
            self.current_folder = Path(cur_str)

        active_php = self.supervisor.resolve_php()
        installed_phps = self.supervisor.get_installed_versions_fast()
        catalog = list(self.supervisor.OFFICIAL_PHP_CATALOG.keys())

        return {
            "projects": projects,
            "current_project": cur_str,
            "active_php": active_php,
            "installed_phps": installed_phps,
            "downloadable_phps": catalog
        }

    def select_folder(self) -> dict:
        """Uses isolated invisible Tkinter dialog to prevent WebView2 main-thread lockup."""
        try:
            root = Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            folder = filedialog.askdirectory(title="Select Project Directory")
            root.destroy()
        except Exception:
            folder = None

        if folder:
            chosen = Path(folder)
            self.current_folder = chosen
            self._add_recent(str(chosen))
            p_str = str(chosen)
            return {
                "success": True,
                "name": self.project_aliases.get(p_str, chosen.name),
                "path": p_str,
                "projects": self._projects_payload()
            }
        return {"success": False}

    def remove_project(self, path_str: str) -> dict:
        """Stops server if running and removes project from saved list."""
        self.supervisor.stop_project(path_str)
        norm = str(Path(path_str))
        self.recent_projects = [p for p in self.recent_projects if str(Path(p)) != norm]
        self.project_aliases.pop(norm, None)
        self.project_aliases.pop(path_str, None)

        if self.current_folder and str(self.current_folder) == norm:
            self.current_folder = Path(self.recent_projects[0]) if self.recent_projects else None
            self.supervisor.selected_project_key = str(self.current_folder) if self.current_folder else None

        self._save_config()
        return {
            "success": True,
            "projects": self._projects_payload(),
            "current_project": str(self.current_folder) if self.current_folder else ""
        }

    def rename_project(self, path_str: str, new_name: str) -> dict:
        """Updates display name (alias) for a project."""
        clean = (new_name or "").strip()
        norm = str(Path(path_str))
        if clean:
            self.project_aliases[norm] = clean
        else:
            self.project_aliases.pop(norm, None)
        self._save_config()
        return {
            "success": True,
            "projects": self._projects_payload(),
            "current_project": str(self.current_folder) if self.current_folder else ""
        }

    def pick_folder_only(self) -> str:
        """Opens folder dialog and returns selected path string (or empty)."""
        try:
            root = Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            folder = filedialog.askdirectory(title="Select New Project Folder")
            root.destroy()
            return str(Path(folder)) if folder else ""
        except Exception:
            return ""

    def change_project_path(self, old_path_str: str, new_path_str: str = "") -> dict:
        """Changes a saved project's folder path (via dialog if new_path_str omitted)."""
        if not new_path_str:
            new_path_str = self.pick_folder_only()
        if not new_path_str:
            return {"success": False}

        new_path = Path(new_path_str)
        if not new_path.is_dir():
            return {"success": False, "error": "Selected directory does not exist."}

        old_norm = str(Path(old_path_str))
        new_norm = str(new_path)
        self.supervisor.stop_project(old_path_str)

        # Preserve order in recent_projects
        updated = []
        replaced = False
        for p in self.recent_projects:
            if str(Path(p)) == old_norm:
                if new_norm not in updated:
                    updated.append(new_norm)
                replaced = True
            elif str(Path(p)) != new_norm:
                updated.append(p)
        if not replaced:
            updated.insert(0, new_norm)
        self.recent_projects = updated

        # Transfer alias if one existed
        if old_norm in self.project_aliases:
            self.project_aliases[new_norm] = self.project_aliases.pop(old_norm)

        if self.current_folder and str(self.current_folder) == old_norm:
            self.current_folder = new_path
            self.supervisor.selected_project_key = new_norm

        self._save_config()
        return {
            "success": True,
            "path": new_norm,
            "projects": self._projects_payload(),
            "current_project": str(self.current_folder) if self.current_folder else ""
        }

    def open_project_folder(self, path_str: str):
        if os.name == "nt" and Path(path_str).exists():
            os.startfile(str(Path(path_str)))

    def switch_project(self, path_str: str) -> dict:
        target = Path(path_str)
        if target.exists():
            self.current_folder = target
            self.supervisor.selected_project_key = str(target)
            inst = self.supervisor.get_selected_instance()
            return {
                "name": target.name,
                "path": str(target),
                "is_running": bool(inst and inst.is_alive()),
                "url": inst.url if (inst and inst.is_alive()) else None
            }
        return {}

    def get_file_tree(self) -> dict:
        if not self.current_folder or not self.current_folder.exists():
            return {"name": "", "files": []}

        doc_root, _ = self.supervisor.detect_project_structure(self.current_folder)
        rel_doc = str(doc_root.relative_to(self.current_folder)) if doc_root != self.current_folder else None

        files = []
        count = 0
        try:
            for item in sorted(self.current_folder.rglob("*")):
                rel = item.relative_to(self.current_folder)
                if any(part.startswith((".", "node_modules", "vendor")) for part in rel.parts):
                    continue
                count += 1
                if count > 200:
                    break
                files.append({
                    "rel_path": rel.as_posix(),
                    "full_path": str(item),
                    "is_dir": item.is_dir()
                })
        except Exception:
            pass

        return {
            "name": self.current_folder.name,
            "doc_root_rel": rel_doc,
            "files": files
        }

    def read_file(self, full_path: str) -> str:
        try:
            return Path(full_path).read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            return f"Error reading file: {e}"

    def save_file(self, full_path: str, content: str) -> bool:
        try:
            Path(full_path).write_text(content, encoding="utf-8")
            return True
        except Exception:
            return False

    def create_file(self, rel_name: str) -> bool:
        if not self.current_folder:
            return False
        try:
            target = (self.current_folder / rel_name).resolve()
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_text("<?php\n// New script\n", encoding="utf-8")
            return True
        except Exception:
            return False

    def launch_server(self) -> dict:
        if not self.current_folder:
            return {"success": False, "error": "No project selected"}
        try:
            inst = self.supervisor.start_project(str(self.current_folder))
            self._add_recent(str(self.current_folder))
            webbrowser.open(inst.url)
            return {"success": True, "url": inst.url, "port": inst.port}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def stop_server(self) -> bool:
        if self.current_folder:
            self.supervisor.stop_project(str(self.current_folder))
            return True
        return False

    def stop_specific_project(self, path_str: str) -> bool:
        self.supervisor.stop_project(path_str)
        return True

    def open_live_site(self):
        inst = self.supervisor.get_selected_instance()
        if inst and inst.is_alive():
            webbrowser.open(inst.url)

    def open_adminer(self):
        if self.supervisor.adminer_port:
            webbrowser.open(f"http://127.0.0.1:{self.supervisor.adminer_port}/adminer.php")
        else:
            php_bin = self.supervisor.resolve_php()
            if php_bin:
                port = self.supervisor.start_adminer(php_bin)
                if port:
                    webbrowser.open(f"http://127.0.0.1:{port}/adminer.php")

    def open_browser(self, url: str):
        webbrowser.open(url)

    def get_active_projects(self) -> list:
        res = []
        for key, inst in self.supervisor.active_projects.items():
            res.append({
                "name": inst.name,
                "path": str(inst.root_path),
                "url": inst.url,
                "port": inst.port,
                "doc_root": str(inst.doc_root)
            })
        return res

    def get_php_versions_info(self, force: bool = False) -> dict:
        return {
            "current_active": self.supervisor.resolve_php(),
            "installed": self.supervisor.get_installed_versions_fast(),
            "downloadable": list(self.supervisor.OFFICIAL_PHP_CATALOG.keys())
        }

    def set_active_php(self, path_str: str) -> bool:
        if Path(path_str).exists():
            self.supervisor.custom_php_path = path_str
            self._save_config()
            return True
        return False

    def download_php_version(self, label: str):
        threading.Thread(target=lambda: self.supervisor.download_and_install_php(label), daemon=True).start()

    def get_extensions(self) -> dict:
        return self.supervisor.get_available_extensions()

    def toggle_ext(self, ext_name: str, enabled: bool):
        self.supervisor.toggle_extension(ext_name, enabled)

    def open_runtime_dir(self):
        if os.name == "nt":
            os.startfile(str(self.supervisor.runtime_dir))


def start_ui_server(port: int):
    server = ThreadingHTTPServer(("127.0.0.1", port), LocalUIHandler)
    server.serve_forever()


def main():
    api = ToolboxAPI()

    # Find ephemeral free port for local UI
    ui_port = RuntimeSupervisor.find_free_port(9020)
    server_thread = threading.Thread(target=start_ui_server, args=(ui_port,), daemon=True)
    server_thread.start()

    window = webview.create_window(
        title="Portable PHP + SQL Live Toolbox",
        url=f"http://127.0.0.1:{ui_port}/index.html",
        js_api=api,
        width=1280,
        height=800,
        min_size=(980, 640),
        background_color="#060913"
    )

    try:
        webview.start(debug=False)
    finally:
        api.supervisor.shutdown_all()


if __name__ == "__main__":
    main()
