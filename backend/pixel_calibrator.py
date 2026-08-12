"""
pixel_calibrator.py
Aion2 Assistant Suite – Pixel Calibration Window
Uses Win32 API (ctypes) to track cursor position & pixel colour in real-time.
UI built with customtkinter.
"""

import ctypes
import ctypes.wintypes
import json
import os
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional, Tuple

try:
    import customtkinter as ctk
    from tkinter import messagebox
except ImportError as exc:
    raise SystemExit(
        "customtkinter is required: pip install customtkinter"
    ) from exc

# ---------------------------------------------------------------------------
# Win32 helpers
# ---------------------------------------------------------------------------

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

POINT = ctypes.wintypes.POINT


def get_cursor_pos() -> Tuple[int, int]:
    """Return current cursor screen position (x, y)."""
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def get_pixel_color(x: int, y: int) -> Tuple[int, int, int]:
    """
    Return (R, G, B) of the screen pixel at (x, y).
    Uses GetDC(0) which captures the entire desktop.
    """
    hdc = user32.GetDC(0)
    color = gdi32.GetPixel(hdc, x, y)
    user32.ReleaseDC(0, hdc)
    r = color & 0xFF
    g = (color >> 8) & 0xFF
    b = (color >> 16) & 0xFF
    return r, g, b


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{r:02X}{g:02X}{b:02X}"


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class BarPoint:
    x: int = 0
    y: int = 0
    r: int = 0
    g: int = 0
    b: int = 0

    def is_set(self) -> bool:
        return not (self.x == 0 and self.y == 0)

    def __str__(self) -> str:
        if self.is_set():
            return f"({self.x}, {self.y})  RGB({self.r},{self.g},{self.b})"
        return "— not set —"


@dataclass
class PotionProfile:
    """Stores calibrated HP/MP bar anchor points."""
    hp_bar_start: BarPoint = field(default_factory=BarPoint)
    hp_bar_end:   BarPoint = field(default_factory=BarPoint)
    mp_bar_start: BarPoint = field(default_factory=BarPoint)
    mp_bar_end:   BarPoint = field(default_factory=BarPoint)

    def is_complete(self) -> bool:
        return all([
            self.hp_bar_start.is_set(),
            self.hp_bar_end.is_set(),
            self.mp_bar_start.is_set(),
            self.mp_bar_end.is_set(),
        ])

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=2)

    @classmethod
    def load(cls, path: str) -> "PotionProfile":
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        pp = cls()
        for bar_name in ("hp_bar_start", "hp_bar_end",
                         "mp_bar_start", "mp_bar_end"):
            bp_data = data.get(bar_name, {})
            setattr(pp, bar_name, BarPoint(**bp_data))
        return pp


# ---------------------------------------------------------------------------
# PixelCalibratorWindow
# ---------------------------------------------------------------------------

class PixelCalibratorWindow(ctk.CTkToplevel):
    """
    Floating calibration window.
    Shows real-time cursor X/Y and pixel RGB while the user hovers over the game.
    Four capture buttons let the user lock the HP/MP bar corner coordinates.
    """

    _POLL_MS = 80          # cursor/pixel refresh interval (ms)
    _PREVIEW_SIZE = 40     # colour preview square size

    def __init__(self, master=None,
                 profile: Optional[PotionProfile] = None,
                 save_path: str = "potion_profile.json"):
        super().__init__(master)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("🎯 Pixel Calibrator – Aion2")
        self.geometry("520x560")
        self.resizable(False, False)
        self.attributes("-topmost", True)   # always on top so user can aim at game

        self.profile = profile or PotionProfile()
        self.save_path = save_path

        self._tracking = True
        self._cursor_x = 0
        self._cursor_y = 0
        self._rgb = (0, 0, 0)

        self._build_ui()
        self._start_tracking()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        pad = {"padx": 12, "pady": 6}

        # ── Title ──────────────────────────────────────────────────────
        ctk.CTkLabel(
            self, text="🎯 Pixel Calibrator",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(16, 4))

        ctk.CTkLabel(
            self,
            text="Rê chuột đến vị trí cần lấy → nhấn nút bên dưới để lưu tọa độ",
            font=ctk.CTkFont(size=12),
            text_color="gray70",
        ).pack()

        # ── Live tracker frame ─────────────────────────────────────────
        tracker_frame = ctk.CTkFrame(self, corner_radius=10)
        tracker_frame.pack(fill="x", **pad, pady=(12, 6))

        # Colour preview square
        self._color_box = ctk.CTkLabel(
            tracker_frame, text="",
            width=self._PREVIEW_SIZE, height=self._PREVIEW_SIZE,
            fg_color="#000000", corner_radius=6,
        )
        self._color_box.grid(row=0, column=0, rowspan=2, padx=(12, 8), pady=10)

        # Coordinate & colour labels
        self._lbl_xy = ctk.CTkLabel(
            tracker_frame, text="X: 0    Y: 0",
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self._lbl_xy.grid(row=0, column=1, sticky="w")

        self._lbl_rgb = ctk.CTkLabel(
            tracker_frame, text="R: 0   G: 0   B: 0",
            font=ctk.CTkFont(size=13),
            text_color="gray70",
        )
        self._lbl_rgb.grid(row=1, column=1, sticky="w")

        self._lbl_hex = ctk.CTkLabel(
            tracker_frame, text="#000000",
            font=ctk.CTkFont(size=13),
            text_color="gray60",
        )
        self._lbl_hex.grid(row=0, column=2, padx=16, rowspan=2)

        # ── Capture buttons ────────────────────────────────────────────
        btn_frame = ctk.CTkFrame(self, corner_radius=10)
        btn_frame.pack(fill="x", **pad)

        ctk.CTkLabel(
            btn_frame, text="📍 Capture điểm HP / MP Bar",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(10, 6))

        grid = ctk.CTkFrame(btn_frame, fg_color="transparent")
        grid.pack(padx=8, pady=(0, 10))

        buttons = [
            ("🟥 Đặt HP Bar Start", "hp_bar_start", "#8B0000"),
            ("🟥 Đặt HP Bar End",   "hp_bar_end",   "#FF4444"),
            ("🟦 Đặt MP Bar Start", "mp_bar_start",  "#00008B"),
            ("🟦 Đặt MP Bar End",   "mp_bar_end",    "#4488FF"),
        ]

        self._point_labels: dict[str, ctk.CTkLabel] = {}

        for i, (label_text, attr, color) in enumerate(buttons):
            row, col = divmod(i, 2)

            btn = ctk.CTkButton(
                grid,
                text=label_text,
                fg_color=color,
                hover_color=self._darken(color),
                width=200, height=36,
                command=lambda a=attr: self._capture_point(a),
            )
            btn.grid(row=row * 2, column=col, padx=6, pady=4)

            lbl = ctk.CTkLabel(
                grid,
                text=str(getattr(self.profile, attr)),
                font=ctk.CTkFont(size=11),
                text_color="gray60",
                width=200,
            )
            lbl.grid(row=row * 2 + 1, column=col, padx=6, pady=(0, 6))
            self._point_labels[attr] = lbl

        # ── Status / result area ───────────────────────────────────────
        self._status_var = ctk.StringVar(value="Rê chuột vào game…")
        ctk.CTkLabel(
            self,
            textvariable=self._status_var,
            font=ctk.CTkFont(size=12),
            text_color="gray70",
        ).pack(pady=4)

        # ── Action buttons ─────────────────────────────────────────────
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.pack(pady=8)

        ctk.CTkButton(
            action_frame, text="💾 Lưu Profile",
            fg_color="#2E7D32", hover_color="#1B5E20",
            width=160, height=38,
            command=self._save_profile,
        ).grid(row=0, column=0, padx=8)

        ctk.CTkButton(
            action_frame, text="📂 Tải Profile",
            fg_color="#1565C0", hover_color="#0D47A1",
            width=160, height=38,
            command=self._load_profile,
        ).grid(row=0, column=1, padx=8)

        ctk.CTkButton(
            action_frame, text="🔄 Reset tất cả",
            fg_color="#6D4C41", hover_color="#4E342E",
            width=140, height=38,
            command=self._reset_profile,
        ).grid(row=0, column=2, padx=8)

        # ── Profile complete indicator ─────────────────────────────────
        self._lbl_complete = ctk.CTkLabel(
            self, text="",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self._lbl_complete.pack(pady=(2, 10))
        self._update_complete_label()

    # ------------------------------------------------------------------
    # Real-time cursor tracking
    # ------------------------------------------------------------------

    def _start_tracking(self) -> None:
        self._poll()

    def _poll(self) -> None:
        if not self._tracking:
            return
        try:
            x, y = get_cursor_pos()
            r, g, b = get_pixel_color(x, y)
            self._cursor_x, self._cursor_y = x, y
            self._rgb = (r, g, b)
            hex_col = rgb_to_hex(r, g, b)

            self._lbl_xy.configure(text=f"X: {x}    Y: {y}")
            self._lbl_rgb.configure(text=f"R: {r}   G: {g}   B: {b}")
            self._lbl_hex.configure(text=hex_col)
            self._color_box.configure(fg_color=hex_col)
        except Exception:
            pass  # ignore transient errors

        self.after(self._POLL_MS, self._poll)

    # ------------------------------------------------------------------
    # Capture logic
    # ------------------------------------------------------------------

    def _capture_point(self, attr: str) -> None:
        x, y = self._cursor_x, self._cursor_y
        r, g, b = self._rgb
        bp = BarPoint(x=x, y=y, r=r, g=g, b=b)
        setattr(self.profile, attr, bp)
        self._point_labels[attr].configure(text=str(bp))
        self._status_var.set(f"✅ Đã lưu {attr}: {bp}")
        self._update_complete_label()

    # ------------------------------------------------------------------
    # Profile I/O
    # ------------------------------------------------------------------

    def _save_profile(self) -> None:
        try:
            self.profile.save(self.save_path)
            self._status_var.set(f"💾 Đã lưu → {self.save_path}")
            messagebox.showinfo("Lưu thành công",
                                f"Profile đã được lưu tại:\n{self.save_path}")
        except Exception as exc:
            messagebox.showerror("Lỗi", str(exc))

    def _load_profile(self) -> None:
        if not Path(self.save_path).exists():
            messagebox.showwarning("Không tìm thấy",
                                   f"File không tồn tại:\n{self.save_path}")
            return
        try:
            self.profile = PotionProfile.load(self.save_path)
            for attr in ("hp_bar_start", "hp_bar_end",
                         "mp_bar_start", "mp_bar_end"):
                self._point_labels[attr].configure(
                    text=str(getattr(self.profile, attr))
                )
            self._status_var.set(f"📂 Đã tải profile từ {self.save_path}")
            self._update_complete_label()
        except Exception as exc:
            messagebox.showerror("Lỗi tải profile", str(exc))

    def _reset_profile(self) -> None:
        self.profile = PotionProfile()
        for attr in ("hp_bar_start", "hp_bar_end",
                     "mp_bar_start", "mp_bar_end"):
            self._point_labels[attr].configure(text="— not set —")
        self._status_var.set("🔄 Đã reset profile.")
        self._update_complete_label()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _update_complete_label(self) -> None:
        if self.profile.is_complete():
            self._lbl_complete.configure(
                text="✅ Profile đầy đủ – sẵn sàng sử dụng!",
                text_color="#66BB6A",
            )
        else:
            missing = sum(1 for a in ("hp_bar_start", "hp_bar_end",
                                      "mp_bar_start", "mp_bar_end")
                          if not getattr(self.profile, a).is_set())
            self._lbl_complete.configure(
                text=f"⚠️ Còn {missing} điểm chưa được đặt",
                text_color="#FFA726",
            )

    @staticmethod
    def _darken(hex_color: str) -> str:
        """Return a darker shade of a hex color string."""
        hex_color = hex_color.lstrip("#")
        r, g, b = (int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r, g, b = max(0, r - 40), max(0, g - 40), max(0, b - 40)
        return f"#{r:02X}{g:02X}{b:02X}"

    def destroy(self) -> None:
        self._tracking = False
        super().destroy()

    # Expose the calibrated profile
    def get_profile(self) -> PotionProfile:
        return self.profile


# ---------------------------------------------------------------------------
# Standalone runner helper
# ---------------------------------------------------------------------------

def open_calibrator(parent=None,
                    profile: Optional[PotionProfile] = None,
                    save_path: str = "potion_profile.json") -> PixelCalibratorWindow:
    """Open the calibration window from external code."""
    win = PixelCalibratorWindow(master=parent, profile=profile,
                                save_path=save_path)
    return win


# ---------------------------------------------------------------------------
# __main__ – standalone demo
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    root.withdraw()   # hide the root window; use only the Toplevel

    SAVE_PATH = os.path.join(os.path.dirname(__file__), "potion_profile.json")

    win = PixelCalibratorWindow(master=root, save_path=SAVE_PATH)
    win.protocol("WM_DELETE_WINDOW", root.destroy)

    # When the calibrator closes, print the result and exit
    def _on_close():
        profile = win.get_profile()
        print("\n=== Calibration Result ===")
        for attr in ("hp_bar_start", "hp_bar_end", "mp_bar_start", "mp_bar_end"):
            print(f"  {attr}: {getattr(profile, attr)}")
        print("==========================")
        root.destroy()

    win.protocol("WM_DELETE_WINDOW", _on_close)

    root.mainloop()
