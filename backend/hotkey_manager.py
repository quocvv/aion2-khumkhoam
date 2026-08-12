"""
FEATURE B: Global Hotkey Manager
File: backend/hotkey_manager.py
Chức năng:
  - Đăng ký phím tắt toàn cục (Win32 RegisterHotKey) hoạt động kể cả khi game đang foreground
  - Hỗ trợ modifier: Ctrl, Alt, Shift, Win
  - Quản lý danh sách hotkey theo profile
  - Gọi callback tương ứng khi hotkey được bấm
  - Cung cấp UI snippet để hiển thị hotkey đang đăng ký
"""

import ctypes
import threading
import time
from ctypes import wintypes
from typing import Callable

# ─── WIN32 CONSTANTS ──────────────────────────────────────────────────────────
MOD_ALT     = 0x0001
MOD_CTRL    = 0x0002
MOD_SHIFT   = 0x0004
MOD_WIN     = 0x0008
MOD_NOREPEAT = 0x4000

WM_HOTKEY   = 0x0312

# ─── VK CODE MAP ──────────────────────────────────────────────────────────────
VK = {
    "F1": 0x70, "F2": 0x71, "F3": 0x72, "F4": 0x73,
    "F5": 0x74, "F6": 0x75, "F7": 0x76, "F8": 0x77,
    "F9": 0x78, "F10": 0x79, "F11": 0x7A, "F12": 0x7B,
    "0": 0x30, "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34,
    "5": 0x35, "6": 0x36, "7": 0x37, "8": 0x38, "9": 0x39,
    "A": 0x41, "B": 0x42, "C": 0x43, "D": 0x44, "E": 0x45,
    "F": 0x46, "G": 0x47, "H": 0x48, "I": 0x49, "J": 0x4A,
    "K": 0x4B, "L": 0x4C, "M": 0x4D, "N": 0x4E, "O": 0x4F,
    "P": 0x50, "Q": 0x51, "R": 0x52, "S": 0x53, "T": 0x54,
    "U": 0x55, "V": 0x56, "W": 0x57, "X": 0x58, "Y": 0x59,
    "Z": 0x5A,
    "HOME": 0x24, "END": 0x23, "INS": 0x2D, "DEL": 0x2E,
    "PGUP": 0x21, "PGDN": 0x22,
}

MOD_MAP = {
    "CTRL":  MOD_CTRL,
    "ALT":   MOD_ALT,
    "SHIFT": MOD_SHIFT,
    "WIN":   MOD_WIN,
}

user32 = ctypes.windll.user32


def parse_hotkey(hotkey_str: str) -> tuple[int, int]:
    """
    Chuyển chuỗi hotkey thành (mod, vk).
    VD: 'CTRL+ALT+F1' → (MOD_CTRL|MOD_ALT, 0x70)
         'F5' → (0, 0x74)
         'ALT+P' → (MOD_ALT, 0x50)
    """
    parts = [p.strip().upper() for p in hotkey_str.split("+")]
    mod = MOD_NOREPEAT
    vk  = 0
    for part in parts:
        if part in MOD_MAP:
            mod |= MOD_MAP[part]
        elif part in VK:
            vk = VK[part]
        elif len(part) == 1 and part.isalpha():
            vk = ord(part)
    return mod, vk


# ─── HOTKEY MANAGER ───────────────────────────────────────────────────────────
class HotkeyManager:
    """
    Đăng ký và quản lý global hotkeys bằng Win32 RegisterHotKey.
    Chạy message pump trong background thread riêng.
    """

    # Preset hotkeys mặc định
    DEFAULT_HOTKEYS = {
        "toggle_viet_hoa":    ("CTRL+ALT+F1",  "Bat/tat Viet Hoa"),
        "toggle_auto_potion": ("CTRL+ALT+F2",  "Bat/tat Auto-Potion"),
        "toggle_dps_meter":   ("CTRL+ALT+F3",  "Hien/an DPS Meter"),
        "open_suite":         ("CTRL+ALT+HOME","Mo cua so AION2 Suite"),
        "emergency_stop":     ("CTRL+ALT+END", "Dung khan cap tat ca"),
    }

    def __init__(self):
        self._hotkeys: dict[int, dict] = {}     # id → {action, callback, label}
        self._next_id  = 100
        self._running  = False
        self._thread   = None
        self._hwnd     = None
        self._callbacks: dict[str, Callable] = {}

    # ─── REGISTER ─────────────────────────────────────────────────────────────
    def register(self, action: str, hotkey_str: str, callback: Callable, label: str = "") -> bool:
        """
        Đăng ký một hotkey toàn cục.
        action: định danh duy nhất (vd: 'toggle_auto_potion')
        hotkey_str: chuỗi (vd: 'CTRL+ALT+F2')
        callback: hàm được gọi khi hotkey được bấm
        """
        mod, vk = parse_hotkey(hotkey_str)
        if not vk:
            print(f"[Hotkey] Khong phan tich duoc hotkey: {hotkey_str}")
            return False

        hk_id = self._next_id
        self._next_id += 1

        # Unregister cũ nếu action đã tồn tại
        self.unregister(action)

        ok = user32.RegisterHotKey(None, hk_id, mod, vk)
        if ok:
            self._hotkeys[hk_id] = {
                "action":   action,
                "hotkey":   hotkey_str,
                "callback": callback,
                "label":    label or action,
            }
            self._callbacks[action] = callback
            print(f"[Hotkey] Registered: {hotkey_str} → {action}")
            return True
        else:
            err = ctypes.GetLastError()
            print(f"[Hotkey] RegisterHotKey that bai (err={err}): {hotkey_str}")
            return False

    def unregister(self, action: str):
        """Hủy đăng ký hotkey theo action name."""
        to_remove = [hid for hid, v in self._hotkeys.items() if v["action"] == action]
        for hid in to_remove:
            user32.UnregisterHotKey(None, hid)
            del self._hotkeys[hid]
        self._callbacks.pop(action, None)

    def unregister_all(self):
        for hid in list(self._hotkeys.keys()):
            user32.UnregisterHotKey(None, hid)
        self._hotkeys.clear()
        self._callbacks.clear()

    # ─── MESSAGE PUMP ─────────────────────────────────────────────────────────
    def start(self):
        """Bắt đầu message pump trong background thread."""
        if self._running:
            return
        self._running = True
        self._thread  = threading.Thread(target=self._pump, daemon=True)
        self._thread.start()
        print("[Hotkey] Message pump started.")

    def stop(self):
        self._running = False
        self.unregister_all()
        print("[Hotkey] Stopped.")

    def _pump(self):
        """Windows message pump – nhận WM_HOTKEY và dispatch callback."""
        msg = wintypes.MSG()
        while self._running:
            # PeekMessage non-blocking để không treo thread
            if user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                if msg.message == WM_HOTKEY:
                    hk_id = msg.wParam
                    if hk_id in self._hotkeys:
                        entry = self._hotkeys[hk_id]
                        try:
                            threading.Thread(
                                target=entry["callback"],
                                daemon=True
                            ).start()
                        except Exception as e:
                            print(f"[Hotkey] Callback error: {e}")
            time.sleep(0.02)   # 50 Hz polling – đủ nhanh, không tốn CPU

    # ─── HELPERS ──────────────────────────────────────────────────────────────
    def get_registered(self) -> list[dict]:
        """Trả về danh sách các hotkey đã đăng ký."""
        return [
            {"action": v["action"], "hotkey": v["hotkey"], "label": v["label"]}
            for v in self._hotkeys.values()
        ]

    def update_hotkey(self, action: str, new_hotkey_str: str) -> bool:
        """Cập nhật hotkey cho một action (unregister cũ, register mới)."""
        old_cb = self._callbacks.get(action)
        old_label = next((v["label"] for v in self._hotkeys.values()
                          if v["action"] == action), action)
        if not old_cb:
            return False
        self.unregister(action)
        return self.register(action, new_hotkey_str, old_cb, old_label)


# ─── SINGLETON ────────────────────────────────────────────────────────────────
_manager: HotkeyManager | None = None

def get_hotkey_manager() -> HotkeyManager:
    global _manager
    if _manager is None:
        _manager = HotkeyManager()
    return _manager


if __name__ == "__main__":
    import time
    mgr = get_hotkey_manager()

    def on_potion():
        print("  → Auto-Potion toggled!")
    def on_stop():
        print("  → Emergency STOP!")

    mgr.register("toggle_auto_potion", "CTRL+ALT+F2",  on_potion, "Bat/Tat Auto-Potion")
    mgr.register("emergency_stop",     "CTRL+ALT+END", on_stop,   "Dung khan cap")
    mgr.start()

    print("Hotkey Manager dang chay. Thu bam CTRL+ALT+F2 hoac CTRL+ALT+END.")
    print("Nhan ENTER de thoat.")
    input()
    mgr.stop()
