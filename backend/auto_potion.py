"""
MILESTONE 3: Pixel Auto-Potion Engine (Thực thi Win32)
File: backend/auto_potion.py
Chức năng:
  - Đọc màu sắc Pixel tại tọa độ thanh HP/MP bằng Win32 GetPixel
  - Phát hiện khi HP/MP xuống dưới ngưỡng cài đặt (dựa trên màu)
  - Giả lập bấm phím với khoảng trễ ngẫu nhiên 50-150ms (Humanized)
  - Chạy vòng lặp kiểm tra 0.2s/lần trong background thread
  - Hỗ trợ nhiều hồ sơ (Profile) cho từng tab/tài khoản khác nhau
"""

import time
import random
import threading
import ctypes
from ctypes import wintypes

# ─── WIN32 API BINDINGS ────────────────────────────────────────────────────────
user32 = ctypes.windll.user32
gdi32  = ctypes.windll.gdi32

def get_pixel_color(x: int, y: int) -> tuple[int, int, int]:
    """Đọc màu RGB tại pixel (x, y) trên màn hình bằng Win32 GetPixel."""
    hdc = user32.GetDC(0)
    color = gdi32.GetPixel(hdc, x, y)
    user32.ReleaseDC(0, hdc)
    if color == -1:
        return (0, 0, 0)
    r = color & 0xFF
    g = (color >> 8) & 0xFF
    b = (color >> 16) & 0xFF
    return (r, g, b)


def press_key(vk_code: int):
    """
    Gửi sự kiện bấm phím bằng Win32 SendInput (an toàn hơn keybd_event).
    Các VK code phổ biến: 0x31='1', 0x32='2', 0x70=F1, 0x71=F2
    """
    KEYEVENTF_KEYUP = 0x0002
    INPUT_KEYBOARD  = 1

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk",         wintypes.WORD),
            ("wScan",       wintypes.WORD),
            ("dwFlags",     wintypes.DWORD),
            ("time",        wintypes.DWORD),
            ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
        ]

    class INPUT(ctypes.Structure):
        class _INPUT(ctypes.Union):
            _fields_ = [("ki", KEYBDINPUT)]
        _anonymous_ = ("_input",)
        _fields_    = [("type", wintypes.DWORD), ("_input", _INPUT)]

    extra = ctypes.c_ulong(0)
    ii    = INPUT()
    ii.type           = INPUT_KEYBOARD
    ii.ki.wVk         = vk_code
    ii.ki.wScan       = 0
    ii.ki.dwFlags     = 0
    ii.ki.time        = 0
    ii.ki.dwExtraInfo = ctypes.pointer(extra)
    ctypes.windll.user32.SendInput(1, ctypes.byref(ii), ctypes.sizeof(ii))

    # Key up
    time.sleep(random.uniform(0.04, 0.09))
    ii.ki.dwFlags = KEYEVENTF_KEYUP
    ctypes.windll.user32.SendInput(1, ctypes.byref(ii), ctypes.sizeof(ii))


def humanized_press(vk_code: int):
    """Bấm phím với khoảng trễ ngẫu nhiên trước + sau (50-150ms) giống người thật."""
    pre_delay  = random.uniform(0.05, 0.15)
    post_delay = random.uniform(0.05, 0.12)
    time.sleep(pre_delay)
    press_key(vk_code)
    time.sleep(post_delay)


# ─── VK CODE MAP ──────────────────────────────────────────────────────────────
VK_MAP = {
    "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34,
    "5": 0x35, "6": 0x36, "7": 0x37, "8": 0x38,
    "F1": 0x70, "F2": 0x71, "F3": 0x72, "F4": 0x73,
    "F5": 0x74, "F6": 0x75, "F7": 0x76, "F8": 0x77,
}


# ─── BAR DETECTOR ─────────────────────────────────────────────────────────────
def detect_bar_percent(
    bar_x: int, bar_y: int, bar_width: int,
    full_color: tuple, empty_color: tuple
) -> float:
    """
    Ước tính % còn lại của thanh HP/MP bằng cách quét pixel từ trái sang phải.
    Trả về giá trị 0.0 - 1.0 (0% - 100%).
    """
    filled = 0
    tolerance = 40  # Dung sai màu sắc do anti-aliasing

    for i in range(bar_width):
        px, py = bar_x + i, bar_y
        r, g, b = get_pixel_color(px, py)
        fr, fg, fb = full_color

        # Kiểm tra pixel có gần màu "full" không
        diff = abs(r - fr) + abs(g - fg) + abs(b - fb)
        if diff < tolerance:
            filled += 1

    return filled / bar_width if bar_width > 0 else 0.0


# ─── PROFILE ──────────────────────────────────────────────────────────────────
class PotionProfile:
    """Cấu hình pixel auto-potion cho 1 tab/tài khoản."""

    def __init__(self, name: str = "Default"):
        self.name = name

        # Tọa độ + màu thanh HP (cần hiệu chỉnh theo màn hình thực)
        self.hp_bar_x     = 100    # Pixel X bắt đầu thanh HP
        self.hp_bar_y     = 50     # Pixel Y của thanh HP
        self.hp_bar_width = 200    # Chiều rộng (pixel) thanh HP
        self.hp_full_color = (220, 60, 60)    # Màu đỏ khi HP đầy
        self.hp_threshold  = 0.50             # Kích hoạt khi < 50%
        self.hp_vk_key     = VK_MAP.get("1")  # Phím bấm bơm máu

        # Tọa độ + màu thanh MP
        self.mp_bar_x     = 100
        self.mp_bar_y     = 70
        self.mp_bar_width = 200
        self.mp_full_color = (60, 100, 220)    # Màu xanh khi MP đầy
        self.mp_threshold  = 0.30              # Kích hoạt khi < 30%
        self.mp_vk_key     = VK_MAP.get("2")   # Phím bấm bơm mana

        # Buff keeper
        self.buff_keys: list[int] = []  # Danh sách VK codes cần re-apply buff


# ─── ENGINE ───────────────────────────────────────────────────────────────────
class AutoPotionEngine:
    """Engine chạy vòng lặp kiểm tra HP/MP và tự động bấm phím."""

    def __init__(self):
        self.profiles: dict[str, PotionProfile] = {}
        self._running   = False
        self._thread    = None
        self._log_cb    = None     # Optional log callback(msg: str)
        self.check_interval = 0.25  # Giây giữa mỗi lần quét (4 lần/giây)

    def add_profile(self, profile: PotionProfile):
        self.profiles[profile.name] = profile

    def set_log_callback(self, cb):
        self._log_cb = cb

    def _log(self, msg: str):
        if self._log_cb:
            self._log_cb(msg)
        else:
            print(msg)

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        self._log("[AutoPotion] Engine da bat dau.")

    def stop(self):
        self._running = False
        self._log("[AutoPotion] Engine da dung.")

    def _loop(self):
        while self._running:
            try:
                for name, p in self.profiles.items():
                    self._check_profile(name, p)
            except Exception as e:
                self._log(f"[AutoPotion] Loi vong lap: {e}")
            time.sleep(self.check_interval)

    def _check_profile(self, name: str, p: PotionProfile):
        # ── HP Check ──────────────────────────────────────────────────────────
        hp_pct = detect_bar_percent(
            p.hp_bar_x, p.hp_bar_y, p.hp_bar_width,
            p.hp_full_color, (30, 10, 10)
        )
        if hp_pct < p.hp_threshold and p.hp_vk_key:
            self._log(f"[{name}] HP thap ({hp_pct*100:.0f}%) → Bom mau phim VK={p.hp_vk_key:#04x}")
            humanized_press(p.hp_vk_key)

        # ── MP Check ──────────────────────────────────────────────────────────
        mp_pct = detect_bar_percent(
            p.mp_bar_x, p.mp_bar_y, p.mp_bar_width,
            p.mp_full_color, (10, 10, 30)
        )
        if mp_pct < p.mp_threshold and p.mp_vk_key:
            self._log(f"[{name}] MP thap ({mp_pct*100:.0f}%) → Bom mana phim VK={p.mp_vk_key:#04x}")
            humanized_press(p.mp_vk_key)


# ─── SINGLETON ────────────────────────────────────────────────────────────────
_engine = AutoPotionEngine()

def get_engine() -> AutoPotionEngine:
    return _engine


if __name__ == "__main__":
    print("Test AutoPotionEngine – kiem tra GetPixel tai (0, 0)...")
    r, g, b = get_pixel_color(0, 0)
    print(f"  Pixel (0,0): R={r} G={g} B={b}")

    p = PotionProfile("TestAcc")
    engine = get_engine()
    engine.add_profile(p)
    engine.start()
    print("  Engine dang chay 3 giay...")
    time.sleep(3)
    engine.stop()
    print("  Xong.")
