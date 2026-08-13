"""
Multi-Client Manager for AION 2 TW
====================================
Hoat dong giong tool Golden Age cua VK:
- Scan tien trinh PURPLE de lay authnToken cua tung acc
- Goi thang Aion2.exe voi token do - khong can mo launcher
- Quan ly nhieu cua so game doc lap
"""

import subprocess
import psutil
import os
import re
import threading
import time
import ctypes
import json
from pathlib import Path


# Duong dan cai dat game
AION2_EXE = r"C:\Program Files (x86)\NC\AION2_TW\Aion2\Binaries\Win64\Aion2.exe"
PURPLE_EXE = r"C:\Program Files (x86)\NC\Purple\Purple.exe"

# Tham so mac dinh khi goi game
DEFAULT_ARGS = {
    "authProviderCode": "np",
    "gameId": "A2_TW_L_GA_PURPLE",
    "gameCode": "aion2_tw",
    "countryCode": "TW",
    "textLang": "zh-TW",
    "voiceLang": "zh-TW",
    "purpleLang": "en-US",
    "serviceNetwork": "Live",
    "serviceRegion": "NCS",
    "useOverlay": "0",
}


class ClientSession:
    """Dai dien cho mot phien choi game (1 acc)"""
    def __init__(self, session_id: int, account_label: str, process: subprocess.Popen = None):
        self.session_id = session_id
        self.account_label = account_label
        self.process = process
        self.pid = process.pid if process else None
        self.start_time = time.time()
        self.status = "running"

    def is_alive(self) -> bool:
        if self.process:
            return self.process.poll() is None
        return False

    def terminate(self):
        if self.process and self.is_alive():
            self.process.terminate()
            self.status = "terminated"

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "account_label": self.account_label,
            "pid": self.pid,
            "status": self.status if self.is_alive() else "stopped",
            "uptime_sec": int(time.time() - self.start_time),
        }


class MultiClientManager:
    """
    Quan ly nhieu phien AION 2 chay song song.
    
    Cach su dung:
        manager = MultiClientManager()
        
        # Cach 1: Lay token tu PURPLE (can PURPLE dang chay va da login)
        token = manager.capture_token_from_purple()
        manager.launch_with_token(token, label="Acc Farm 1")
        
        # Cach 2: Nhap tay token (dan tu PURPLE hoac tu tool khac)
        manager.launch_with_token("RDVB...", label="Acc Farm 2")
        
        # Kiem tra trang thai
        for s in manager.get_sessions():
            print(s)
    """

    def __init__(self, game_exe: str = AION2_EXE, log_callback=None):
        self.game_exe = game_exe
        self.sessions: list[ClientSession] = []
        self._session_counter = 0
        self._monitor_thread = None
        self._running = False
        self.log_callback = log_callback or print
        self._token_cache: dict[str, str] = {}  # account_id -> token

    # ------------------------------------------------------------------
    # PHAN 1: LAY TOKEN TU PURPLE
    # ------------------------------------------------------------------

    def capture_token_from_purple(self) -> str | None:
        """
        Doc command line cua PURPLE de lay authnToken moi nhat.
        PURPLE truyen token nay vao Aion2.exe khi ban bam 'Start Game'.
        Chung ta hook vao buoc nay.
        """
        self.log_callback("[MultiClient] Dang quet tien trinh PURPLE de lay token...")
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                name = proc.info['name'] or ''
                cmdline = proc.info['cmdline'] or []
                cmdline_str = ' '.join(cmdline)

                # PURPLE goi Aion2.exe voi token trong cmdline
                if 'Aion2' in name and '-authnToken:' in cmdline_str:
                    token_match = re.search(r'-authnToken:(\S+)', cmdline_str)
                    if token_match:
                        token = token_match.group(1)
                        self.log_callback(f"[MultiClient] Da bat duoc token: {token[:20]}...")
                        return token

                # Hoac PURPLE process chinh co chua token
                if 'Purple' in name and 'authnToken' in cmdline_str:
                    token_match = re.search(r'authnToken[=:]([A-Za-z0-9+/=]+)', cmdline_str)
                    if token_match:
                        token = token_match.group(1)
                        self.log_callback(f"[MultiClient] Tim thay token trong PURPLE: {token[:20]}...")
                        return token

            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        self.log_callback("[MultiClient] Khong tim thay token. Hay bam 'Start Game' trong PURPLE truoc!")
        return None

    def capture_full_args_from_purple(self) -> dict | None:
        """
        Doc toan bo tham so ma PURPLE truyen vao game,
        bao gom ca pushToken, presenceId, pzToken, v.v.
        """
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                name = proc.info['name'] or ''
                cmdline = proc.info['cmdline'] or []
                cmdline_str = ' '.join(cmdline)

                if 'Aion2' in name and '-authnToken:' in cmdline_str:
                    args = {}
                    # Parse toan bo -key:value
                    matches = re.findall(r'-(\w+):(\S+)', cmdline_str)
                    for key, val in matches:
                        args[key] = val

                    self.log_callback(f"[MultiClient] Da bat duoc {len(args)} tham so tu PURPLE!")
                    return args

            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return None

    # ------------------------------------------------------------------
    # PHAN 2: KHOI DONG GAME TRUC TIEP
    # ------------------------------------------------------------------

    def build_cmdline(self, token: str, extra_args: dict = None) -> list[str]:
        """Xay dung command line de goi Aion2.exe truc tiep."""
        args = dict(DEFAULT_ARGS)
        args["authnToken"] = token
        if extra_args:
            args.update(extra_args)

        cmd = [self.game_exe]
        for key, val in args.items():
            cmd.append(f"-{key}:{val}")
        return cmd

    def launch_with_token(self, token: str, label: str = None, extra_args: dict = None) -> ClientSession | None:
        """
        Khoi dong mot phien AION 2 moi bang token.
        Khong can PURPLE launcher - goi thang Aion2.exe!
        """
        if not os.path.exists(self.game_exe):
            self.log_callback(f"[MultiClient] LOI: Khong tim thay game tai {self.game_exe}")
            return None

        self._session_counter += 1
        session_id = self._session_counter
        label = label or f"Session #{session_id}"

        self.log_callback(f"[MultiClient] Dang khoi dong {label}...")
        cmd = self.build_cmdline(token, extra_args)

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
            )
            session = ClientSession(session_id, label, proc)
            self.sessions.append(session)
            self.log_callback(f"[MultiClient] {label} da khoi dong! PID: {proc.pid}")
            return session

        except Exception as e:
            self.log_callback(f"[MultiClient] LOI khi khoi dong {label}: {e}")
            return None

    def launch_from_purple(self, label: str = None) -> ClientSession | None:
        """
        Mot clic de bat phien moi:
        1. Bat token hien tai tu PURPLE
        2. Khoi dong game voi token do
        
        Luong su dung:
        - Login acc trong PURPLE
        - Bam "Start Game" trong PURPLE 1 lan (de PURPLE lay token)
        - Bam nut nay trong Tool -> Game se mo cua so thu 2 
        """
        # Thu lay full args truoc (tot hon)
        full_args = self.capture_full_args_from_purple()
        if full_args and 'authnToken' in full_args:
            token = full_args.pop('authnToken')
            return self.launch_with_token(token, label=label, extra_args=full_args)

        # Fallback: chi lay token
        token = self.capture_token_from_purple()
        if token:
            return self.launch_with_token(token, label=label)

        return None

    # ------------------------------------------------------------------
    # PHAN 3: QUAN LY SESSION
    # ------------------------------------------------------------------

    def get_sessions(self) -> list[dict]:
        """Tra ve danh sach tat ca session dang chay."""
        return [s.to_dict() for s in self.sessions]

    def get_active_count(self) -> int:
        return sum(1 for s in self.sessions if s.is_alive())

    def terminate_session(self, session_id: int):
        """Tat mot session theo ID."""
        for s in self.sessions:
            if s.session_id == session_id:
                s.terminate()
                self.log_callback(f"[MultiClient] Da tat Session #{session_id}")
                return
        self.log_callback(f"[MultiClient] Khong tim thay Session #{session_id}")

    def terminate_all(self):
        """Tat tat ca session."""
        for s in self.sessions:
            s.terminate()
        self.log_callback(f"[MultiClient] Da tat tat ca {len(self.sessions)} session")

    def cleanup_dead_sessions(self):
        """Xoa cac session da tat ra khoi danh sach."""
        before = len(self.sessions)
        self.sessions = [s for s in self.sessions if s.is_alive()]
        removed = before - len(self.sessions)
        if removed:
            self.log_callback(f"[MultiClient] Da don dep {removed} session da tat")

    # ------------------------------------------------------------------
    # PHAN 4: MONITOR TU DONG
    # ------------------------------------------------------------------

    def start_monitor(self, check_interval: int = 30):
        """Chay vong lap ngam theo doi trang thai cac session."""
        if self._monitor_thread and self._monitor_thread.is_alive():
            return

        self._running = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            args=(check_interval,),
            daemon=True
        )
        self._monitor_thread.start()
        self.log_callback("[MultiClient] Da bat dau giam sat cac session")

    def stop_monitor(self):
        self._running = False

    def _monitor_loop(self, interval: int):
        while self._running:
            self.cleanup_dead_sessions()
            active = self.get_active_count()
            self.log_callback(f"[MultiClient] Dang chay: {active} session")
            time.sleep(interval)


# ------------------------------------------------------------------
# SINGLETON
# ------------------------------------------------------------------

_manager: MultiClientManager | None = None


def get_manager(log_callback=None) -> MultiClientManager:
    global _manager
    if _manager is None:
        _manager = MultiClientManager(log_callback=log_callback)
    return _manager


# ------------------------------------------------------------------
# DEMO CHAY THU
# ------------------------------------------------------------------

if __name__ == "__main__":
    print("=== AION 2 MULTI-CLIENT MANAGER DEMO ===")
    manager = MultiClientManager()

    print("\n[1] Dang thu bat token tu PURPLE...")
    full_args = manager.capture_full_args_from_purple()

    if full_args:
        print(f"[OK] Bat duoc {len(full_args)} tham so:")
        for k, v in list(full_args.items())[:5]:
            print(f"  -{k}: {v[:30] if len(str(v)) > 30 else v}")
        print("  ...")
        print("\n[2] Khoi dong Session #1...")
        token = full_args.pop('authnToken', '')
        session = manager.launch_with_token(token, label="Test Session", extra_args=full_args)
        if session:
            print(f"[OK] Session da chay voi PID: {session.pid}")
    else:
        print("[!] Chua co token. Hay mo PURPLE va bam 'Start Game' truoc!")
        print("\n[Demo] Hien thi cau truc command se duoc dung:")
        demo_cmd = manager.build_cmdline("DEMO_TOKEN_XXXX")
        for arg in demo_cmd:
            print(f"  {arg}")
