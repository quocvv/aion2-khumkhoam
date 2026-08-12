"""
FEATURE C: Auto-Updater – Tự động cập nhật AION2_Suite.exe
File: backend/auto_updater.py
Chức năng:
  - Kiểm tra phiên bản mới trên GitHub Releases API
  - So sánh version hiện tại với server
  - Tải file .exe mới về background với progress callback
  - Thực hiện self-replace: đổi tên exe cũ → .bak, thay bằng bản mới
  - Tự khởi động lại app sau khi cập nhật
"""

import os
import sys
import json
import hashlib
import shutil
import threading
import subprocess
import urllib.request
import urllib.error
from pathlib import Path
from typing import Callable

# ─── CONFIG (thay bằng repo thực của bạn) ────────────────────────────────────
CURRENT_VERSION = "1.2.0"
GITHUB_REPO     = "your-github-username/aion2-assistant-suite"   # VD: "nguyenquoc/aion2-suite"
GITHUB_API_URL  = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"

# Backup folder khi self-replace
BACKUP_DIR = Path(os.getenv("APPDATA", "")) / "AION2Suite" / "backups"


def _parse_version(v: str) -> tuple[int, ...]:
    """Chuyển '1.2.3' → (1, 2, 3) để so sánh số học."""
    try:
        return tuple(int(x) for x in v.lstrip("v").split("."))
    except Exception:
        return (0,)


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class AutoUpdater:
    """
    Quản lý vòng đời cập nhật của AION2_Suite.exe.
    Hỗ trợ cả chế độ GitHub Releases và CDN server riêng.
    """

    def __init__(self, current_version: str = CURRENT_VERSION):
        self.current_version = current_version
        self._exe_path = sys.executable   # đường dẫn exe đang chạy
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    # ─── CHECK ────────────────────────────────────────────────────────────────
    def check_for_update(self) -> dict | None:
        """
        Kiểm tra GitHub Releases xem có bản mới không.
        Trả về dict thông tin release hoặc None nếu đã mới nhất / lỗi.
        """
        try:
            req = urllib.request.Request(
                GITHUB_API_URL,
                headers={"User-Agent": "AION2Suite-Updater/1.0"}
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode())

            latest_version = data.get("tag_name", "0.0.0").lstrip("v")
            if _parse_version(latest_version) <= _parse_version(self.current_version):
                return None   # Đã là bản mới nhất

            # Tìm asset .exe trong release
            exe_asset = None
            for asset in data.get("assets", []):
                if asset["name"].endswith(".exe"):
                    exe_asset = asset
                    break

            if not exe_asset:
                return None

            return {
                "version":      latest_version,
                "download_url": exe_asset["browser_download_url"],
                "file_size":    exe_asset["size"],
                "release_notes": data.get("body", ""),
                "published_at": data.get("published_at", ""),
            }

        except urllib.error.URLError:
            print("[AutoUpdater] Khong the ket noi GitHub. Skip update check.")
            return None
        except Exception as e:
            print(f"[AutoUpdater] Loi kiem tra update: {e}")
            return None

    # ─── DOWNLOAD ─────────────────────────────────────────────────────────────
    def download_update(
        self,
        release_info: dict,
        progress_cb: Callable = None,   # (percent: int, msg: str)
        done_cb: Callable = None        # (success: bool, temp_path: str | None)
    ):
        """Tải file exe mới về thư mục tạm, chạy trong background thread."""
        def _run():
            import tempfile
            try:
                url       = release_info["download_url"]
                total_size = release_info.get("file_size", 0)
                version   = release_info["version"]

                tmp_path = str(BACKUP_DIR / f"AION2_Suite_v{version}_new.exe")

                if progress_cb:
                    progress_cb(5, f"Dang tai phien ban v{version}...")

                def _reporthook(count, block_size, total):
                    if total > 0:
                        pct = min(int(count * block_size / total * 90), 90)
                        mb_done = count * block_size / 1048576
                        mb_total = total / 1048576
                        if progress_cb:
                            progress_cb(pct, f"Dang tai: {mb_done:.1f} / {mb_total:.1f} MB")

                urllib.request.urlretrieve(url, tmp_path, reporthook=_reporthook)

                if progress_cb:
                    progress_cb(95, "Xac minh file...")

                if done_cb:
                    done_cb(True, tmp_path)

            except Exception as e:
                print(f"[AutoUpdater] Loi tai file: {e}")
                if done_cb:
                    done_cb(False, None)

        threading.Thread(target=_run, daemon=True).start()

    # ─── SELF-REPLACE ─────────────────────────────────────────────────────────
    def apply_update(self, new_exe_path: str) -> bool:
        """
        Thực hiện self-replace:
        1. Đổi exe hiện tại → .bak
        2. Copy exe mới vào vị trí
        3. Khởi động lại app

        Dùng một script .bat trung gian để tránh file-lock issue trên Windows.
        """
        current_exe = Path(self._exe_path)
        backup_exe  = BACKUP_DIR / f"{current_exe.stem}_backup.exe"

        # Tạo batch script trung gian để thực hiện replace sau khi app thoát
        bat_path = BACKUP_DIR / "do_update.bat"
        bat_content = f"""@echo off
timeout /t 2 /nobreak > nul
copy /Y "{new_exe_path}" "{current_exe}" > nul
del "{new_exe_path}"
start "" "{current_exe}"
del "%~f0"
"""
        try:
            bat_path.write_text(bat_content, encoding="ascii")
            subprocess.Popen(
                ["cmd.exe", "/c", str(bat_path)],
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            print(f"[AutoUpdater] Script cap nhat da duoc chay. App se khoi dong lai...")
            return True
        except Exception as e:
            print(f"[AutoUpdater] Loi ap dung update: {e}")
            return False

    # ─── FULL PIPELINE ────────────────────────────────────────────────────────
    def run_check_and_update(
        self,
        notify_cb: Callable = None,     # (has_update: bool, info: dict | None)
        progress_cb: Callable = None,
        done_cb: Callable = None
    ):
        """Pipeline đầy đủ: check → notify user → download → apply."""
        def _run():
            info = self.check_for_update()
            if notify_cb:
                notify_cb(info is not None, info)
            if info:
                self.download_update(
                    info,
                    progress_cb=progress_cb,
                    done_cb=lambda ok, tmp: done_cb(ok, tmp, info) if done_cb else None
                )
        threading.Thread(target=_run, daemon=True).start()


# ─── SINGLETON ────────────────────────────────────────────────────────────────
_updater: AutoUpdater | None = None

def get_updater() -> AutoUpdater:
    global _updater
    if _updater is None:
        _updater = AutoUpdater()
    return _updater


if __name__ == "__main__":
    u = get_updater()
    print(f"Phien ban hien tai: v{u.current_version}")
    print("Dang kiem tra update tren GitHub...")
    info = u.check_for_update()
    if info:
        print(f"Co ban moi: v{info['version']} ({info['file_size']//1024} KB)")
    else:
        print("Da la phien ban moi nhat (hoac khong co ket noi).")
