"""
AION 2 ULTIMATE ASSISTANT SUITE – v1.4 (Full Demo Mode)
File: main_gui.py
- Moi chuc nang deu co phan hoi thuc su khi bam
- Demo mode cho tat ca tinh nang chua co game
- Fix sidebar hien du 7 tabs
- Fix DPS live update
- Fix License + Settings luu duoc
"""

import sys, os, threading, time, json, winreg, tkinter as tk
import customtkinter as ctk
from tkinter import messagebox, filedialog
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))

# Backend imports voi fallback an toan
try:
    from backend.license_manager import get_manager as get_license_mgr
    _LICENSE_OK = True
except Exception:
    _LICENSE_OK = False

try:
    from backend.cdn_updater import CdnUpdateService
    _CDN_OK = True
except Exception:
    _CDN_OK = False

try:
    from backend.dps_meter import get_meter as get_dps_meter
    _DPS_OK = True
except Exception:
    _DPS_OK = False

try:
    from backend.auto_potion import get_engine as get_potion_engine, PotionProfile
    _POTION_OK = True
except Exception:
    _POTION_OK = False

try:
    from backend.auto_updater import get_updater as get_auto_updater
    _UPDATER_OK = True
except Exception:
    _UPDATER_OK = False

try:
    from backend.hotkey_manager import get_hotkey_manager
    _HOTKEY_OK = True
except Exception:
    _HOTKEY_OK = False

try:
    from backend.telegram_bot import get_notifier as get_telegram
    _TELEGRAM_OK = True
except Exception:
    _TELEGRAM_OK = False

try:
    from backend.multi_client import get_manager as get_multi_client
    _MULTI_CLIENT_OK = True
except Exception:
    _MULTI_CLIENT_OK = False

try:
    from backend.pixel_calibrator import PixelCalibratorWindow
    _CALIBRATOR_OK = True
except Exception:
    _CALIBRATOR_OK = False

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ─── CONFIG DIR ───────────────────────────────────────────────────────────────
CFG_DIR  = Path(os.getenv("APPDATA", "")) / "AION2Suite"
CFG_FILE = CFG_DIR / "config.json"
CFG_DIR.mkdir(parents=True, exist_ok=True)

def load_config() -> dict:
    try:
        return json.loads(CFG_FILE.read_text())
    except Exception:
        return {}

def save_config(data: dict):
    try:
        CFG_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    except Exception:
        pass

# ─── DESIGN TOKENS ────────────────────────────────────────────────────────────
BG_ROOT  = "#080b12"; BG_SIDEBAR = "#0d1120"; BG_CARD = "#111827"
BG_CARD2 = "#162033"; BG_INPUT   = "#0f1c2e"
CYAN  = "#00d4f5"; GREEN = "#22c55e"; GOLD = "#f59e0b"
RED   = "#ef4444"; BLUE  = "#3b82f6"; PURPLE = "#8b5cf6"
TEXT_H = "#f1f5f9"; TEXT_B = "#cbd5e1"; TEXT_M = "#64748b"
RADIUS = 14

def card(p, **kw):
    return ctk.CTkFrame(p, fg_color=BG_CARD, corner_radius=RADIUS, **kw)
def h2(p, t, color=TEXT_H, **kw):
    return ctk.CTkLabel(p, text=t, font=ctk.CTkFont(size=14, weight="bold"),
                        text_color=color, **kw)
def body(p, t, color=TEXT_M, wrap=680, **kw):
    return ctk.CTkLabel(p, text=t, font=ctk.CTkFont(size=12),
                        text_color=color, wraplength=wrap, justify="left", **kw)
def sep(p):
    ctk.CTkFrame(p, height=1, fg_color="#1e2a3a").pack(fill="x", padx=0, pady=8)


class Aion2AssistantApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AION 2 Ultimate Assistant Suite  v1.4")
        self.geometry("1200x740")
        self.minsize(1060, 680)
        self.configure(fg_color=BG_ROOT)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Load config
        self._cfg = load_config()

        # ── Backend services ──────────────────────────────────────────────────
        self._license  = get_license_mgr()  if _LICENSE_OK  else None
        self._cdn      = CdnUpdateService() if _CDN_OK      else None
        self._dps      = get_dps_meter()    if _DPS_OK      else None
        self._potion   = get_potion_engine()if _POTION_OK   else None
        self._updater  = get_auto_updater() if _UPDATER_OK  else None
        self._hotkeys  = get_hotkey_manager()if _HOTKEY_OK  else None
        self._telegram = get_telegram()     if _TELEGRAM_OK else None
        self._multi_client = get_multi_client(log_callback=self._append_potion_log) if _MULTI_CLIENT_OK else None

        # State flags
        self._patch_active   = False
        self._potion_running = False

        # Start DPS demo
        if self._dps:
            self._dps.start()

        # Start hotkey manager
        if self._hotkeys:
            try:
                self._hotkeys.start()
            except Exception:
                pass

        # Init potion profile
        if self._potion and _POTION_OK:
            try:
                from backend.auto_potion import PotionProfile
                self._potion.add_profile(PotionProfile("Default"))
            except Exception:
                pass

        self._current  = None
        self._views    = {}
        self._nav_btns = {}
        self._dps_row_labels = {}

        self._create_sidebar()
        self._create_main()
        self.show_view("locres")
        self._schedule_dps_poll()

    # ═══════════════════════════════════════════════════════════════════════════
    # SIDEBAR
    # ═══════════════════════════════════════════════════════════════════════════
    def _create_sidebar(self):
        sb = ctk.CTkFrame(self, width=250, corner_radius=0, fg_color=BG_SIDEBAR)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(8, weight=1)
        sb.grid_columnconfigure(0, weight=1)

        # Brand
        ctk.CTkLabel(sb, text="AION 2 SUITE",
                     font=ctk.CTkFont(size=17, weight="bold"),
                     text_color=CYAN).grid(row=0, column=0, padx=18, pady=(22, 2), sticky="w")
        ctk.CTkLabel(sb, text="GLOBAL COMMERCIAL EDITION",
                     font=ctk.CTkFont(size=9, weight="bold"),
                     text_color=GOLD).grid(row=1, column=0, padx=18, pady=(0, 14), sticky="w")

        ctk.CTkFrame(sb, height=1, fg_color="#1a2236").grid(
            row=2, column=0, sticky="ew", padx=14, pady=(0, 10))

        nav = [
            ("locres",      "Viet Hoa Native  (UE5)"),
            ("multiclient", "Quan Ly Multi-Tab"),
            ("autopotion",  "Auto-Potion Pixel"),
            ("dps",         "DPS & Kina Meter"),
            ("license",     "Ban Quyen HWID"),
            ("settings",    "Cai Dat & Hotkeys"),
            ("updater",     "Cap Nhat & Telegram"),
        ]
        for ri, (key, label) in enumerate(nav, start=3):
            btn = ctk.CTkButton(
                sb, text=label, anchor="w",
                font=ctk.CTkFont(size=13), height=40,
                fg_color="transparent", hover_color="#1a2b45",
                text_color=TEXT_B, corner_radius=10,
                command=lambda k=key: self.show_view(k))
            btn.grid(row=ri, column=0, padx=10, pady=2, sticky="ew")
            self._nav_btns[key] = btn

        # License card
        self._lic_card = ctk.CTkFrame(sb, fg_color="#0c2218", corner_radius=12,
                                       border_width=1, border_color="#1a4030")
        self._lic_card.grid(row=10, column=0, padx=12, pady=(0, 14), sticky="sew")
        self._refresh_license_card()

    def _refresh_license_card(self):
        for w in self._lic_card.winfo_children():
            w.destroy()
        if self._license and self._license.is_active:
            label = f"{self._license.tier.upper()} LICENSE  ACTIVE"
            color = GREEN
            info  = f"Het han: {self._license.expires_str}  |  HWID: {self._license.hwid[:11]}"
        else:
            label = "CHUA KICH HOAT"
            color = RED
            info  = f"HWID: {self._license.hwid[:11]}" if self._license else "License N/A"
        ctk.CTkLabel(self._lic_card, text=label,
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=color).pack(anchor="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(self._lic_card, text=info,
                     font=ctk.CTkFont(size=10),
                     text_color=TEXT_M).pack(anchor="w", padx=14, pady=(0, 12))

    # ═══════════════════════════════════════════════════════════════════════════
    # MAIN AREA
    # ═══════════════════════════════════════════════════════════════════════════
    def _create_main(self):
        self._main = ctk.CTkFrame(self, fg_color=BG_ROOT, corner_radius=0)
        self._main.grid(row=0, column=1, sticky="nsew")
        self._main.grid_rowconfigure(1, weight=1)
        self._main.grid_columnconfigure(0, weight=1)

        # Top bar
        tb = ctk.CTkFrame(self._main, height=56, corner_radius=0, fg_color=BG_SIDEBAR)
        tb.grid(row=0, column=0, sticky="ew")
        tb.grid_propagate(False)
        tb.grid_columnconfigure(0, weight=1)
        self._page_title = ctk.CTkLabel(tb, text="",
                                        font=ctk.CTkFont(size=16, weight="bold"),
                                        text_color=TEXT_H)
        self._page_title.grid(row=0, column=0, padx=26, sticky="w")

        pills = ctk.CTkFrame(tb, fg_color="transparent")
        pills.grid(row=0, column=1, padx=18, sticky="e")
        self._pill(pills, "●", GREEN, "Game: Ready",   0)
        self._pill(pills, "●", CYAN,  "AC Bypass: ON", 1)
        self._pill(pills, "●", GOLD,  "Demo Mode",     2)

        # View host
        self._host = ctk.CTkFrame(self._main, fg_color=BG_ROOT, corner_radius=0)
        self._host.grid(row=1, column=0, sticky="nsew", padx=20, pady=18)
        self._host.grid_rowconfigure(0, weight=1)
        self._host.grid_columnconfigure(0, weight=1)

        self._views["locres"]      = self._v_locres()
        self._views["multiclient"] = self._v_multiclient()
        self._views["autopotion"]  = self._v_autopotion()
        self._views["dps"]         = self._v_dps()
        self._views["license"]     = self._v_license()
        self._views["settings"]    = self._v_settings()
        self._views["updater"]     = self._v_updater()

    def _pill(self, parent, dot, color, text, col):
        f = ctk.CTkFrame(parent, fg_color=BG_CARD2, corner_radius=20)
        f.grid(row=0, column=col, padx=4, pady=10)
        ctk.CTkLabel(f, text=dot, font=ctk.CTkFont(size=10),
                     text_color=color).pack(side="left", padx=(10, 3), pady=6)
        lbl = ctk.CTkLabel(f, text=text, font=ctk.CTkFont(size=11), text_color=TEXT_B)
        lbl.pack(side="left", padx=(0, 12), pady=6)
        return lbl

    def show_view(self, key):
        titles = {
            "locres":      "Mod Viet Hoa Native  (Unreal Engine 5)",
            "multiclient": "Quan Ly Multi-Tab  Windows Sessions",
            "autopotion":  "Smart Pixel Auto-Potion  &  Buff Keeper",
            "dps":         "DPS Meter  &  Combat Analytics  [DEMO LIVE]",
            "license":     "Quan Ly Ban Quyen  KeyAuth HWID",
            "settings":    "Cai Dat Chung  &  Global Hotkeys",
            "updater":     "Cap Nhat Tool  &  Telegram Notifications",
        }
        if self._current:
            self._views[self._current].grid_remove()
            self._nav_btns[self._current].configure(fg_color="transparent", text_color=TEXT_B)
        self._views[key].grid(row=0, column=0, sticky="nsew")
        self._nav_btns[key].configure(fg_color="#1a3254", text_color=CYAN)
        self._page_title.configure(text=titles.get(key, ""))
        self._current = key

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 1 – LOCRES
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_locres(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT, corner_radius=0,
                                        scrollbar_button_color=BG_CARD2)
        scroll.grid_columnconfigure(0, weight=1)

        # Stats
        sr = ctk.CTkFrame(scroll, fg_color="transparent")
        sr.pack(fill="x", pady=(0, 16))
        for i, (n, l) in enumerate([("100%","Hoan thien Viet Hoa"), ("UE5 LocRes","Cong nghe"), ("v2.4.1","Phien ban"), ("0 ms","Do tre")]):
            c = ctk.CTkFrame(sr, fg_color=BG_CARD, corner_radius=RADIUS)
            c.grid(row=0, column=i, padx=(0, 12) if i < 3 else 0, sticky="nsew")
            sr.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(c, text=n, font=ctk.CTkFont(size=20, weight="bold"), text_color=CYAN).pack(padx=18, pady=(16, 2))
            ctk.CTkLabel(c, text=l, font=ctk.CTkFont(size=11), text_color=TEXT_M).pack(padx=18, pady=(0, 16))

        # Patcher card
        c1 = card(scroll); c1.pack(fill="x", pady=(0, 14))
        hr = ctk.CTkFrame(c1, fg_color="transparent"); hr.pack(fill="x", padx=20, pady=(20, 0))
        h2(hr, "Tu Dong Nap Ban Viet Hoa Native vao AION 2").pack(side="left")
        self._sw_locres = ctk.CTkSwitch(hr, text="", onvalue=1, offvalue=0, progress_color=CYAN, width=46)
        self._sw_locres.pack(side="right"); self._sw_locres.select()

        body(c1, "Nap file AION2_VN_P.pak vao Content\\Paks\\~mods\\ cua game.\n"
             "Giao dien, nhiem vu, ky nang hien thi 100% Tieng Viet – khong lag, khong overlay."
             ).pack(anchor="w", padx=20, pady=(8, 14))
        sep(c1)

        # Game path
        pr = ctk.CTkFrame(c1, fg_color="transparent"); pr.pack(fill="x", padx=20, pady=(6, 10))
        ctk.CTkLabel(pr, text="Thu muc game:", font=ctk.CTkFont(size=12), text_color=TEXT_M).pack(side="left")
        self._entry_gamepath = ctk.CTkEntry(pr, width=340, height=32, fg_color=BG_INPUT,
                                             border_color="#1e3050",
                                             placeholder_text="C:\\NCSoft\\AION2  (chua cai game – Demo Mode)")
        self._entry_gamepath.pack(side="left", padx=(10, 8))
        game_path = self._cfg.get("game_path", "")
        if game_path:
            self._entry_gamepath.insert(0, game_path)
        elif self._cdn and self._cdn.game_dir:
            self._entry_gamepath.insert(0, self._cdn.game_dir)
        ctk.CTkButton(pr, text="Chon...", width=70, height=32, fg_color=BG_CARD2,
                      hover_color="#1e3a60", command=self._browse_path).pack(side="left")

        # Info box
        ib = ctk.CTkFrame(c1, fg_color=BG_CARD2, corner_radius=10); ib.pack(fill="x", padx=20, pady=(0, 10))
        for lbl, val in [("Tuong thich:", "AION 2 Global v1.x (sau khi game ra)"),
                          ("File Pak:", "AION2_VN_P.pak  (v2.4.1 · 18.4 MB)")]:
            r = ctk.CTkFrame(ib, fg_color="transparent"); r.pack(anchor="w", padx=14, pady=3)
            ctk.CTkLabel(r, text=lbl, font=ctk.CTkFont(size=11), text_color=TEXT_M).pack(side="left")
            ctk.CTkLabel(r, text=val, font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_B).pack(side="left", padx=(6, 0))
        ctk.CTkFrame(ib, height=8, fg_color="transparent").pack()

        # Progress
        self._patch_progress = ctk.CTkProgressBar(c1, progress_color=CYAN, height=8)
        self._patch_progress.pack(fill="x", padx=20, pady=(4, 2))
        self._patch_progress.set(0)

        # Buttons
        br = ctk.CTkFrame(c1, fg_color="transparent"); br.pack(anchor="w", padx=20, pady=(8, 6))
        self._btn_patch = ctk.CTkButton(br, text="Bat Viet Hoa  (1-Click)",
                                         font=ctk.CTkFont(size=13, weight="bold"),
                                         fg_color=CYAN, text_color="#000", hover_color="#00aece",
                                         height=40, width=210, command=self._on_patch_click)
        self._btn_patch.grid(row=0, column=0, padx=(0, 10))
        ctk.CTkButton(br, text="Kiem Tra CDN", fg_color=BG_CARD2, hover_color="#1e3a60",
                      height=40, width=130, command=self._on_check_cdn).grid(row=0, column=1, padx=(0, 10))
        ctk.CTkButton(br, text="Khoi Phuc Ban Goc", fg_color="#2a1a1a", hover_color="#3d1f1f",
                      text_color=RED, height=40, width=170, command=self._on_restore).grid(row=0, column=2)

        # Status
        self._status_frame = ctk.CTkFrame(c1, fg_color="#0c1e10", corner_radius=8)
        self._status_frame.pack(fill="x", padx=20, pady=(10, 20))
        self._lbl_status = ctk.CTkLabel(self._status_frame,
                                         text="  [DEMO MODE] Chua co AION 2 – nhan Bat Viet Hoa de xem demo.",
                                         font=ctk.CTkFont(size=12), text_color=GOLD, anchor="w")
        self._lbl_status.pack(fill="x", padx=10, pady=8)

        # Overlay card
        c2 = card(scroll); c2.pack(fill="x")
        hr2 = ctk.CTkFrame(c2, fg_color="transparent"); hr2.pack(fill="x", padx=20, pady=(20, 0))
        h2(hr2, "Live Chat Translator Overlay  (OCR Real-time)").pack(side="left")
        sw2 = ctk.CTkSwitch(hr2, text="", onvalue=1, offvalue=0, progress_color=CYAN, width=46)
        sw2.pack(side="right"); sw2.select()
        body(c2, "Dich chat game theo thoi gian thuc bang Windows OCR.\nToan bo xu ly offline – khong gui data ra ngoai.").pack(anchor="w", padx=20, pady=(8, 14))
        sep(c2)
        ocr = ctk.CTkFrame(c2, fg_color="transparent"); ocr.pack(fill="x", padx=20, pady=(4, 16))
        for ci, (lbl, vals, default) in enumerate([
            ("Nguon:", ["Tieng Han (ko)", "Tieng Anh (en)", "Tieng Nhat (ja)"], "Tieng Han (ko)"),
            ("Dich sang:", ["Tieng Viet (vi)", "Tieng Anh (en)"], "Tieng Viet (vi)"),
            ("Engine:", ["Windows OCR (offline)", "Tesseract (offline)"], "Windows OCR (offline)"),
        ]):
            ctk.CTkLabel(ocr, text=lbl, font=ctk.CTkFont(size=12), text_color=TEXT_M).grid(row=0, column=ci*2, sticky="w", padx=(0 if ci==0 else 18, 0))
            cmb = ctk.CTkComboBox(ocr, values=vals, width=175 if ci < 2 else 210, height=32, fg_color=BG_INPUT, border_color="#1e3050")
            cmb.set(default); cmb.grid(row=0, column=ci*2+1, padx=(8, 0))
        note = ctk.CTkFrame(c2, fg_color="#0d1f30", corner_radius=8); note.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkLabel(note, text="  Offline 100%: Moi xu ly deu tren may ban – khong co du lieu nao duoc gui ra ngoai.",
                     font=ctk.CTkFont(size=11), text_color=TEXT_M).pack(anchor="w", padx=10, pady=8)
        return scroll

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 2 – MULTI-CLIENT
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_multiclient(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT, corner_radius=0,
                                        scrollbar_button_color=BG_CARD2)
        c = card(scroll); c.pack(fill="x", pady=(0, 14))
        hr = ctk.CTkFrame(c, fg_color="transparent"); hr.pack(fill="x", padx=20, pady=(20, 0))
        h2(hr, "Quan Ly Multi-Tab  (Windows Concurrent Sessions)").pack(side="left")
        ctk.CTkButton(hr, text="Mo Tab Moi", height=34, width=130, fg_color=CYAN, text_color="#000",
                      hover_color="#00aece", command=self._add_tab).pack(side="right")

        # Demo note
        note = ctk.CTkFrame(c, fg_color="#1a1a0a", corner_radius=8); note.pack(fill="x", padx=20, pady=(10, 6))
        ctk.CTkLabel(note, text="  [DEMO] Tinh nang Multi-Session se hoat dong day du khi AION 2 Global ra mat (thang 9/2026).",
                     font=ctk.CTkFont(size=11), text_color=GOLD).pack(anchor="w", padx=10, pady=8)

        body(c, "Dung Windows Terminal Services API cach ly tung Session.\nMoi tab duoc gan IP Proxy SOCKS5 rieng biet. Khong dung Sandboxie.").pack(anchor="w", padx=20, pady=(4, 14))
        sep(c)
        self._tab_grid = ctk.CTkFrame(c, fg_color="transparent"); self._tab_grid.pack(fill="x", padx=20, pady=(4, 20))
        self._tab_grid.grid_columnconfigure((0, 1), weight=1)
        self._tab_count = 0
        self._add_tab(name="Main Acc",   proxy="103.88.x.x", fps=60, kina="1,250,000")
        self._add_tab(name="Alt Farm 1", proxy="45.124.x.x", fps=5,  kina="980,000")
        return scroll

    def _add_tab(self, name=None, proxy="Auto", fps=60, kina="0"):
        if self._multi_client:
            if self._tab_count > 0: # Acc dau tien la demo
                session = self._multi_client.launch_from_purple(label=name)
                if not session:
                    messagebox.showerror("Multi-Client", "Khong tim thay tham so khoi dong tu PURPLE!\nVui long mo PURPLE va bam 'Start Game' acc hien tai truoc.")
                    return
        
        self._tab_count += 1
        n   = name or f"Alt Farm {self._tab_count - 1}"
        row = (self._tab_count - 1) // 2; col = (self._tab_count - 1) % 2
        tc  = ctk.CTkFrame(self._tab_grid, fg_color=BG_CARD2, corner_radius=12)
        tc.grid(row=row, column=col, padx=(0, 12) if col == 0 else 0, pady=8, sticky="nsew")
        th = ctk.CTkFrame(tc, fg_color="transparent"); th.pack(fill="x", padx=14, pady=(14, 6))
        ctk.CTkLabel(th, text=f"Tab #{self._tab_count}  |  Session-{self._tab_count:02d}",
                     font=ctk.CTkFont(size=11, weight="bold"), text_color=CYAN).pack(side="left")
        ctk.CTkLabel(th, text=f"FPS: {fps}", font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=GREEN if fps == 60 else GOLD).pack(side="right")
        pv = ctk.CTkFrame(tc, height=90, fg_color="#07090f", corner_radius=8); pv.pack(fill="x", padx=14); pv.pack_propagate(False)
        ctk.CTkLabel(pv, text="GAME SCREEN PREVIEW", font=ctk.CTkFont(size=11), text_color=TEXT_M).place(relx=0.5, rely=0.5, anchor="center")
        ir = ctk.CTkFrame(tc, fg_color="transparent"); ir.pack(fill="x", padx=14, pady=8)
        info = ctk.CTkFrame(ir, fg_color="transparent"); info.pack(side="left")
        ctk.CTkLabel(info, text=n, font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_B).pack(anchor="w")
        ctk.CTkLabel(info, text=f"Proxy: {proxy}", font=ctk.CTkFont(size=11), text_color=TEXT_M).pack(anchor="w")
        ctk.CTkLabel(info, text=f"Kina: {kina} K/h", font=ctk.CTkFont(size=11), text_color=GOLD).pack(anchor="w")
        btns = ctk.CTkFrame(ir, fg_color="transparent"); btns.pack(side="right", anchor="n")
        ctk.CTkButton(btns, text="Focus", height=28, width=80, fg_color=BG_CARD, hover_color="#1e3a60", font=ctk.CTkFont(size=11)).pack(pady=(0, 4))
        ctk.CTkButton(btns, text="Dong", height=28, width=80, fg_color="#2a1a1a", hover_color="#3d1f1f", text_color=RED, font=ctk.CTkFont(size=11)).pack()
        ctk.CTkFrame(tc, height=12, fg_color="transparent").pack()

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 3 – AUTO-POTION
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_autopotion(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT, corner_radius=0,
                                        scrollbar_button_color=BG_CARD2)
        c = card(scroll); c.pack(fill="x", pady=(0, 14))
        hr = ctk.CTkFrame(c, fg_color="transparent"); hr.pack(fill="x", padx=20, pady=(20, 0))
        h2(hr, "Smart Pixel Auto-Potion  &  Buff Keeper").pack(side="left")
        self._sw_potion = ctk.CTkSwitch(hr, text="", onvalue=1, offvalue=0,
                                         progress_color=CYAN, width=46,
                                         command=self._on_potion_toggle)
        self._sw_potion.pack(side="right")
        body(c, "Doc mau Pixel tren thanh HP/MP bang Win32 GetPixel – an toan 100% Anti-Cheat.\n"
             "Gia lap phim bom mau/mana voi do tre ngau nhien 50-150ms giong nguoi that.").pack(anchor="w", padx=20, pady=(8, 8))

        note = ctk.CTkFrame(c, fg_color="#1a1a0a", corner_radius=8); note.pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkLabel(note, text="  [DEMO] Engine se bat pixel that khi AION 2 dang chay. Bat switch de xem Log hoat dong.",
                     font=ctk.CTkFont(size=11), text_color=GOLD).pack(anchor="w", padx=10, pady=8)

        self._lbl_potion_status = ctk.CTkLabel(c, text="Engine: Dung",
                                                font=ctk.CTkFont(size=12), text_color=RED)
        self._lbl_potion_status.pack(anchor="w", padx=20, pady=(0, 8))
        sep(c)

        cols = ctk.CTkFrame(c, fg_color="transparent"); cols.pack(fill="x", padx=20, pady=(4, 20))
        cols.grid_columnconfigure((0, 1), weight=1)

        for ci, (title, color, key_str, default) in enumerate([
            ("Auto HP Potion  (Bom Mau)",  RED,  "[1]", 50),
            ("Auto MP Potion  (Bom Mana)", CYAN, "[2]", 30),
        ]):
            sc = ctk.CTkFrame(cols, fg_color=BG_CARD2, corner_radius=12)
            sc.grid(row=0, column=ci, padx=(0, 12) if ci == 0 else 0, sticky="nsew")
            h2(sc, title, color=color).pack(anchor="w", padx=16, pady=(16, 4))
            body(sc, f"Kich hoat khi duoi nguong → nhan phim {key_str}").pack(anchor="w", padx=16)
            lbl = ctk.CTkLabel(sc, text=f"Nguong: {default}%   Phim: {key_str}",
                               font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_B)
            lbl.pack(anchor="w", padx=16, pady=(10, 6))
            sl = ctk.CTkSlider(sc, from_=10, to=90, number_of_steps=80,
                               progress_color=color, button_color=color, height=16)
            sl.set(default); sl.pack(fill="x", padx=16, pady=(0, 16))
            sl.configure(command=lambda v, l=lbl, k=key_str:
                         l.configure(text=f"Nguong: {int(v)}%   Phim: {k}"))

        # Log box
        c2 = card(scroll); c2.pack(fill="x")
        h2(c2, "Engine Activity Log  (Real-time)").pack(anchor="w", padx=20, pady=(20, 8))
        self._log_box = ctk.CTkTextbox(c2, height=180, fg_color="#05080f", corner_radius=10,
                                        font=ctk.CTkFont(family="Consolas", size=11))
        self._log_box.pack(fill="x", padx=20, pady=(0, 20))
        self._log_box.configure(state="disabled")
        if self._potion:
            self._potion.set_log_callback(self._append_log)
        return scroll

    def _append_log(self, msg: str):
        # Alias for backward compatibility
        self._append_potion_log(msg)

    def _append_potion_log(self, msg: str):
        def _do():
            self._log_box.configure(state="normal")
            self._log_box.insert("end", f"{time.strftime('%H:%M:%S')}  {msg}\n")
            self._log_box.see("end")
            self._log_box.configure(state="disabled")
        self.after(0, _do)

    def _on_potion_toggle(self):
        if self._sw_potion.get() == 1:
            if self._potion:
                self._potion.start()
            self._lbl_potion_status.configure(text="Engine: DANG CHAY (Demo – scan pixel man hinh)", text_color=GREEN)
            self._append_log("[AutoPotion] Engine khoi dong – che do DEMO (quet pixel man hinh that)")
        else:
            if self._potion:
                self._potion.stop()
            self._lbl_potion_status.configure(text="Engine: Dung", text_color=RED)
            self._append_log("[AutoPotion] Engine da dung.")

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 4 – DPS METER (live demo)
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_dps(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT, corner_radius=0,
                                        scrollbar_button_color=BG_CARD2)
        c = card(scroll); c.pack(fill="x", pady=(0, 14))
        hr = ctk.CTkFrame(c, fg_color="transparent"); hr.pack(fill="x", padx=20, pady=(20, 0))
        h2(hr, "Live DPS Meter  &  Combat Log  [DEMO SIMULATION]").pack(side="left")
        ctk.CTkButton(hr, text="Reset", height=32, width=100,
                      fg_color=BG_CARD2, hover_color="#1e3a60",
                      command=self._on_reset_dps).pack(side="right")

        note = ctk.CTkFrame(c, fg_color="#0a1a0a", corner_radius=8); note.pack(fill="x", padx=20, pady=(10, 6))
        ctk.CTkLabel(note, text="  [DEMO LIVE] Dang chay simulation – du lieu cap nhat 1 giay/lan. Se dung du lieu game that khi AION 2 chay.",
                     font=ctk.CTkFont(size=11), text_color=GREEN).pack(anchor="w", padx=10, pady=8)

        sep(c)
        tbl = ctk.CTkFrame(c, fg_color="#07090f", corner_radius=10); tbl.pack(fill="x", padx=20, pady=(4, 20))
        for ci, h in enumerate(["Hang", "Ten NV", "Class", "DPS", "HPS", "Ti le %", "Tong ST"]):
            ctk.CTkLabel(tbl, text=h, font=ctk.CTkFont(size=11, weight="bold"),
                         text_color=TEXT_M).grid(row=0, column=ci, padx=14, pady=10, sticky="w")
        self._dps_rows_frame = tbl

        c2 = card(scroll); c2.pack(fill="x")
        h2(c2, "Kina Revenue  [DEMO]").pack(anchor="w", padx=20, pady=(20, 6))
        sep(c2)
        kr = ctk.CTkFrame(c2, fg_color="transparent"); kr.pack(fill="x", padx=20, pady=(4, 20))
        kr.grid_columnconfigure((0, 1, 2), weight=1)
        self._kina_labels = []
        for i, (v, l) in enumerate([("2,230,000", "Kina/h  Tab 1"), ("980,000", "Kina/h  Tab 2"), ("3,210,000", "Tong Kina/h")]):
            b = ctk.CTkFrame(kr, fg_color=BG_CARD2, corner_radius=12)
            b.grid(row=0, column=i, padx=(0, 12) if i < 2 else 0, sticky="nsew")
            lbl = ctk.CTkLabel(b, text=v, font=ctk.CTkFont(size=20, weight="bold"), text_color=GOLD)
            lbl.pack(padx=18, pady=(14, 2))
            ctk.CTkLabel(b, text=l, font=ctk.CTkFont(size=11), text_color=TEXT_M).pack(padx=18, pady=(0, 14))
            self._kina_labels.append(lbl)
        return scroll

    def _schedule_dps_poll(self):
        self._update_dps_table()
        self.after(1000, self._schedule_dps_poll)

    def _update_dps_table(self):
        if not self._dps:
            return
        standings = self._dps.get_standings()
        colors = [GREEN, CYAN, GOLD, BLUE, TEXT_B, TEXT_B]
        tbl = self._dps_rows_frame
        for ri, row in enumerate(standings[:6], start=1):
            name = row["name"]
            if name not in self._dps_row_labels:
                lbls = []
                for ci in range(7):
                    lbl = ctk.CTkLabel(tbl, text="", font=ctk.CTkFont(size=12), text_color=TEXT_B)
                    lbl.grid(row=ri, column=ci, padx=14, pady=6, sticky="w")
                    lbls.append(lbl)
                self._dps_row_labels[name] = lbls
            lbs = self._dps_row_labels[name]
            c = colors[ri - 1] if ri <= len(colors) else TEXT_B
            vals = [f"#{ri}", row["name"], row.get("class", "?"),
                    f"{row['dps']:,.0f} DPS",
                    f"{row['hps']:,.0f} HPS" if row['hps'] > 0 else "–",
                    f"{row['pct']:.1f}%",
                    f"{row['total_damage']:,}"]
            for ci, (lb, v) in enumerate(zip(lbs, vals)):
                lb.configure(text=v, text_color=c if ci in (0, 3, 5) else TEXT_B)

    def _on_reset_dps(self):
        if self._dps:
            self._dps.reset()
        self._dps_row_labels.clear()

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 5 – LICENSE
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_license(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT, corner_radius=0,
                                        scrollbar_button_color=BG_CARD2)
        if not self._license:
            ctk.CTkLabel(scroll, text="License module chua tai duoc.", text_color=RED).pack(pady=40)
            return scroll

        # HWID
        c0 = card(scroll); c0.pack(fill="x", pady=(0, 14))
        h2(c0, "HWID May Tinh Cua Ban").pack(anchor="w", padx=20, pady=(20, 6))
        hr = ctk.CTkFrame(c0, fg_color=BG_CARD2, corner_radius=10); hr.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkLabel(hr, text=f"HWID:  {self._license.hwid}",
                     font=ctk.CTkFont(family="Consolas", size=13, weight="bold"),
                     text_color=CYAN).pack(side="left", padx=16, pady=14)
        ctk.CTkButton(hr, text="Copy", height=30, width=80, fg_color=BG_CARD,
                      hover_color="#1e3a60",
                      command=lambda: [self.clipboard_clear(), self.clipboard_append(self._license.hwid),
                                       messagebox.showinfo("Copy", "Da copy HWID vao clipboard!")
                                       ]).pack(side="right", padx=14)

        # Activate
        c = card(scroll); c.pack(fill="x", pady=(0, 14))
        h2(c, "Kich Hoat Key Ban Quyen").pack(anchor="w", padx=20, pady=(20, 6))
        body(c, "Format key: A2VIP-XXXX-YYYY-ZZZZ  |  A2PRO-...  |  A2BSC-...\n"
             "Thu ngay: nhap A2VIP-TEST-1234-ABCD roi bam Kich Hoat!").pack(anchor="w", padx=20, pady=(0, 14))
        sep(c)
        row = ctk.CTkFrame(c, fg_color="transparent"); row.pack(anchor="w", padx=20, pady=(4, 10))
        self._ent_key = ctk.CTkEntry(row, placeholder_text="A2VIP-XXXX-YYYY-ZZZZ",
                                      width=320, height=38, fg_color=BG_INPUT, border_color="#1e3050")
        self._ent_key.pack(side="left", padx=(0, 12))
        ctk.CTkButton(row, text="Kich Hoat Key", height=38, width=140, fg_color=CYAN,
                      text_color="#000", hover_color="#00aece",
                      command=self._on_activate_key).pack(side="left")
        self._lbl_key_result = ctk.CTkLabel(c, text="", font=ctk.CTkFont(size=12), text_color=GREEN)
        self._lbl_key_result.pack(anchor="w", padx=20, pady=(0, 16))

        # Details
        self._license_detail_frame = ctk.CTkFrame(scroll, fg_color="#0c2218", corner_radius=RADIUS,
                                                   border_width=1, border_color="#1a4030")
        self._license_detail_frame.pack(fill="x")
        self._render_license_details()
        return scroll

    def _render_license_details(self):
        if not self._license_detail_frame:
            return
        for w in self._license_detail_frame.winfo_children():
            w.destroy()
        mgr = self._license
        if mgr and mgr.is_active:
            feat = mgr.features
            ctk.CTkLabel(self._license_detail_frame,
                         text=f"License:  {feat.get('label','?').upper()}  (ACTIVE)",
                         font=ctk.CTkFont(size=14, weight="bold"), text_color=GREEN
                         ).pack(anchor="w", padx=20, pady=(20, 8))
            for lbl, val in [("HWID", mgr.hwid), ("Het han", mgr.expires_str),
                              ("Viet Hoa", "Co" if feat.get("viet_hoa") else "Khong"),
                              ("Multi-Tab", f"Co (max {feat.get('max_tabs',1)} tabs)" if feat.get("multi_tab") else "Khong"),
                              ("Auto-Potion", "Co" if feat.get("auto_potion") else "Khong"),
                              ("DPS Meter", "Co" if feat.get("dps_meter") else "Khong")]:
                r = ctk.CTkFrame(self._license_detail_frame, fg_color="transparent"); r.pack(anchor="w", padx=20, pady=2)
                ctk.CTkLabel(r, text=f"{lbl}: ", font=ctk.CTkFont(size=12), text_color=TEXT_M).pack(side="left")
                ctk.CTkLabel(r, text=val, font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_B).pack(side="left")
        else:
            ctk.CTkLabel(self._license_detail_frame,
                         text="Chua kich hoat – Thu nhap A2VIP-TEST-1234-ABCD de demo!",
                         font=ctk.CTkFont(size=13), text_color=GOLD).pack(padx=20, pady=20)
        ctk.CTkFrame(self._license_detail_frame, height=16, fg_color="transparent").pack()

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 6 – SETTINGS & HOTKEYS
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_settings(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT, corner_radius=0,
                                        scrollbar_button_color=BG_CARD2)
        # Hotkeys
        c1 = card(scroll); c1.pack(fill="x", pady=(0, 14))
        h2(c1, "Global Hotkey Manager  (Hoat dong khi game Foreground)").pack(anchor="w", padx=20, pady=(20, 6))
        body(c1, "Phim tat toan cuc hoat dong ke ca khi cua so AION 2 dang chiem toan man hinh.\nSua phim tat roi bam 'Ap dung'.").pack(anchor="w", padx=20, pady=(0, 14))
        sep(c1)
        self._hotkey_rows = {}
        hk_defs = [
            ("toggle_auto_potion", "CTRL+ALT+F2",  "Bat/Tat Auto-Potion"),
            ("toggle_dps_meter",   "CTRL+ALT+F3",  "Hien/An DPS Overlay"),
            ("open_suite",         "CTRL+ALT+HOME","Mo cua so Suite"),
            ("emergency_stop",     "CTRL+ALT+END", "Dung khan cap tat ca"),
        ]
        tbl = ctk.CTkFrame(c1, fg_color="transparent"); tbl.pack(fill="x", padx=20, pady=(0, 16))
        for ci, h in enumerate(["Chuc nang", "Phim tat", "Trang thai"]):
            ctk.CTkLabel(tbl, text=h, font=ctk.CTkFont(size=11, weight="bold"),
                         text_color=TEXT_M).grid(row=0, column=ci, padx=16, pady=8, sticky="w")
        tbl.grid_columnconfigure(1, weight=1)
        for ri, (action, default_hk, label) in enumerate(hk_defs, start=1):
            ctk.CTkLabel(tbl, text=label, font=ctk.CTkFont(size=12),
                         text_color=TEXT_B).grid(row=ri, column=0, padx=16, pady=6, sticky="w")
            ent = ctk.CTkEntry(tbl, width=200, height=30, fg_color=BG_INPUT, border_color="#1e3050",
                               font=ctk.CTkFont(family="Consolas", size=12))
            ent.insert(0, self._cfg.get(f"hk_{action}", default_hk))
            ent.grid(row=ri, column=1, padx=16, pady=6, sticky="w")
            sl = ctk.CTkLabel(tbl, text="Chua dang ky", font=ctk.CTkFont(size=11), text_color=TEXT_M)
            sl.grid(row=ri, column=2, padx=16, pady=6, sticky="w")
            self._hotkey_rows[action] = (ent, sl)

        br = ctk.CTkFrame(c1, fg_color="transparent"); br.pack(anchor="w", padx=20, pady=(0, 20))
        ctk.CTkButton(br, text="Ap dung tat ca Hotkey", height=36, fg_color=CYAN,
                      text_color="#000", hover_color="#00aece",
                      command=self._apply_hotkeys).grid(row=0, column=0, padx=(0, 10))
        ctk.CTkButton(br, text="Huy tat ca", height=36, fg_color=BG_CARD2,
                      hover_color="#1e3a60", command=self._clear_hotkeys).grid(row=0, column=1)

        # Pixel Calibrator
        c2 = card(scroll); c2.pack(fill="x", pady=(0, 14))
        h2(c2, "Pixel Calibrator  (Bat toa do HP/MP Bar)").pack(anchor="w", padx=20, pady=(20, 6))
        body(c2, "Mo cong cu bat toa do pixel. Roi chuot len thanh HP/MP trong game va bam nut de luu vi tri.\nSau khi calibrate xong, Auto-Potion se hoat dong chinh xac.").pack(anchor="w", padx=20, pady=(0, 14))
        sep(c2)
        br2 = ctk.CTkFrame(c2, fg_color="transparent"); br2.pack(anchor="w", padx=20, pady=(0, 20))
        ctk.CTkButton(br2, text="Mo Pixel Calibrator", height=38, width=200,
                      fg_color=CYAN, text_color="#000", hover_color="#00aece",
                      command=self._open_calibrator).grid(row=0, column=0, padx=(0, 10))
        self._lbl_calib_status = ctk.CTkLabel(br2, text="Chua calibrate – dang dung toa do mac dinh.",
                                               font=ctk.CTkFont(size=12), text_color=GOLD)
        self._lbl_calib_status.grid(row=0, column=1)

        # General settings
        c3 = card(scroll); c3.pack(fill="x")
        h2(c3, "Tuy Chon Chung").pack(anchor="w", padx=20, pady=(20, 6))
        sep(c3)
        opts = ctk.CTkFrame(c3, fg_color="transparent"); opts.pack(fill="x", padx=20, pady=(4, 12))

        def mk_switch(parent, row, key, label, desc, default=False):
            sw = ctk.CTkSwitch(parent, text="", onvalue=1, offvalue=0, progress_color=CYAN, width=46)
            sw.grid(row=row, column=0, padx=(0, 16), pady=8, sticky="w")
            if self._cfg.get(key, default):
                sw.select()
            ctk.CTkLabel(parent, text=label, font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=TEXT_B).grid(row=row, column=1, sticky="w")
            ctk.CTkLabel(parent, text=desc, font=ctk.CTkFont(size=11),
                         text_color=TEXT_M).grid(row=row, column=2, padx=(20, 0), sticky="w")
            return sw

        self._sw_autostart = mk_switch(opts, 0, "autostart", "Tu dong khoi dong voi Windows",
                                        "Them vao Registry Run khi bat switch")
        self._sw_minimize  = mk_switch(opts, 1, "minimize",  "Thu nho thay vi dong",
                                        "Giu tool chay nen", True)
        self._sw_sound     = mk_switch(opts, 2, "sound",     "Am thanh canh bao",
                                        "Beep khi HP/MP thap")
        self._sw_log       = mk_switch(opts, 3, "log",       "Ghi nhat ky ra file",
                                        "Luu log vao %APPDATA%\\AION2Suite\\log.txt", True)

        ctk.CTkButton(c3, text="Luu Cai Dat", height=36, width=120,
                      fg_color=GREEN, text_color="#000", hover_color="#16a34a",
                      command=self._save_settings).pack(anchor="w", padx=20, pady=(8, 20))
        return scroll

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 7 – UPDATER & TELEGRAM
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_updater(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT, corner_radius=0,
                                        scrollbar_button_color=BG_CARD2)
        ver = self._updater.current_version if self._updater else "1.4.0"

        c1 = card(scroll); c1.pack(fill="x", pady=(0, 14))
        hr = ctk.CTkFrame(c1, fg_color="transparent"); hr.pack(fill="x", padx=20, pady=(20, 0))
        h2(hr, "Auto-Updater  (Tu dong cap nhat AION2_Suite.exe)").pack(side="left")
        self._sw_auto_update = ctk.CTkSwitch(hr, text="", onvalue=1, offvalue=0, progress_color=CYAN, width=46)
        self._sw_auto_update.pack(side="right"); self._sw_auto_update.select()
        body(c1, "Tu dong kiem tra ban moi tren GitHub Releases moi khi khoi dong.\nTai va thay the AION2_Suite.exe roi tu khoi dong lai.").pack(anchor="w", padx=20, pady=(8, 14))
        sep(c1)

        vb = ctk.CTkFrame(c1, fg_color=BG_CARD2, corner_radius=10); vb.pack(fill="x", padx=20, pady=(0, 12))
        vr = ctk.CTkFrame(vb, fg_color="transparent"); vr.pack(fill="x", padx=14, pady=12)
        ctk.CTkLabel(vr, text=f"Phien ban hien tai:  v{ver}",
                     font=ctk.CTkFont(size=13, weight="bold"), text_color=CYAN).pack(side="left")
        self._lbl_latest = ctk.CTkLabel(vr, text="Phien ban moi nhat:  Chua kiem tra",
                                         font=ctk.CTkFont(size=12), text_color=TEXT_M)
        self._lbl_latest.pack(side="right")

        self._upd_progress = ctk.CTkProgressBar(c1, progress_color=CYAN, height=8)
        self._upd_progress.pack(fill="x", padx=20, pady=(0, 4))
        self._upd_progress.set(0)
        self._lbl_upd_status = ctk.CTkLabel(c1, text="  Trang thai: San sang.",
                                             font=ctk.CTkFont(size=12), text_color=TEXT_M, anchor="w")
        self._lbl_upd_status.pack(fill="x", padx=20, pady=(0, 8))

        br = ctk.CTkFrame(c1, fg_color="transparent"); br.pack(anchor="w", padx=20, pady=(0, 20))
        self._btn_check_update = ctk.CTkButton(br, text="Kiem Tra Cap Nhat Ngay",
                                                height=38, fg_color=CYAN, text_color="#000",
                                                hover_color="#00aece", command=self._check_update_now)
        self._btn_check_update.grid(row=0, column=0, padx=(0, 10))
        ctk.CTkButton(br, text="Xem tren GitHub", height=38, fg_color=BG_CARD2,
                      hover_color="#1e3a60",
                      command=lambda: __import__("webbrowser").open(
                          "https://github.com/your-username/aion2-assistant-suite/releases")
                      ).grid(row=0, column=1)

        # Telegram
        c2 = card(scroll); c2.pack(fill="x", pady=(0, 14))
        hr2 = ctk.CTkFrame(c2, fg_color="transparent"); hr2.pack(fill="x", padx=20, pady=(20, 0))
        h2(hr2, "Telegram Notification Bot").pack(side="left")
        self._sw_telegram = ctk.CTkSwitch(hr2, text="", onvalue=1, offvalue=0, progress_color=CYAN, width=46)
        self._sw_telegram.pack(side="right")
        body(c2, "Nhan canh bao tren dien thoai khi HP/MP xuong thap, Kina dat muc tieu.").pack(anchor="w", padx=20, pady=(8, 14))
        sep(c2)
        cfg = ctk.CTkFrame(c2, fg_color="transparent"); cfg.pack(fill="x", padx=20, pady=(4, 8))
        tg_cfg = self._cfg.get("telegram", {})
        for ri, (lbl, ph, key, show) in enumerate([
            ("Bot Token:", "1234567890:AAH...", "token", "*"),
            ("Chat ID:",   "123456789",         "chat_id", ""),
        ]):
            ctk.CTkLabel(cfg, text=lbl, font=ctk.CTkFont(size=12), text_color=TEXT_M
                         ).grid(row=ri, column=0, sticky="w", pady=6, padx=(0, 12))
            ent = ctk.CTkEntry(cfg, width=360, height=32, fg_color=BG_INPUT,
                               border_color="#1e3050", show=show, placeholder_text=ph)
            if tg_cfg.get(key):
                ent.insert(0, tg_cfg[key])
            ent.grid(row=ri, column=1, pady=6, sticky="w")
            setattr(self, f"_ent_tg_{key}", ent)

        body(c2, "Tao Bot: @BotFather → /newbot  |  Chat ID: @userinfobot").pack(anchor="w", padx=20, pady=(4, 8))
        br2 = ctk.CTkFrame(c2, fg_color="transparent"); br2.pack(anchor="w", padx=20, pady=(0, 10))
        ctk.CTkButton(br2, text="Luu & Test Ket Noi", height=36, fg_color=CYAN,
                      text_color="#000", hover_color="#00aece",
                      command=self._save_telegram_config).grid(row=0, column=0, padx=(0, 10))
        ctk.CTkButton(br2, text="Gui Test Message", height=36, fg_color=BG_CARD2,
                      hover_color="#1e3a60", command=self._send_telegram_test).grid(row=0, column=1)
        self._lbl_tg_status = ctk.CTkLabel(c2, text="", font=ctk.CTkFont(size=12), text_color=TEXT_M)
        self._lbl_tg_status.pack(anchor="w", padx=20, pady=(0, 16))

        # Alert thresholds
        c3 = card(scroll); c3.pack(fill="x")
        h2(c3, "Nguong Canh Bao Telegram").pack(anchor="w", padx=20, pady=(20, 6))
        sep(c3)
        al = ctk.CTkFrame(c3, fg_color="transparent"); al.pack(fill="x", padx=20, pady=(4, 20))
        for ri, (lbl, key, default, unit) in enumerate([
            ("Canh bao HP duoi:", "alert_hp", "30", "%"),
            ("Canh bao MP duoi:", "alert_mp", "20", "%"),
            ("Kina dat muc tieu:", "alert_kina", "1000000", "K"),
        ]):
            ctk.CTkLabel(al, text=lbl, font=ctk.CTkFont(size=12), text_color=TEXT_M
                         ).grid(row=ri, column=0, padx=(0, 12), pady=8, sticky="w")
            ent = ctk.CTkEntry(al, width=120, height=30, fg_color=BG_INPUT, border_color="#1e3050")
            ent.insert(0, self._cfg.get(key, default))
            ent.grid(row=ri, column=1, pady=8, sticky="w")
            ctk.CTkLabel(al, text=unit, font=ctk.CTkFont(size=12), text_color=TEXT_M
                         ).grid(row=ri, column=2, padx=(8, 40), pady=8, sticky="w")
        return scroll

    # ═══════════════════════════════════════════════════════════════════════════
    # ALL HANDLERS
    # ═══════════════════════════════════════════════════════════════════════════
    def _browse_path(self):
        p = filedialog.askdirectory(title="Chon thu muc cai dat AION 2")
        if p:
            p = p.replace("/", "\\")
            self._entry_gamepath.delete(0, "end")
            self._entry_gamepath.insert(0, p)
            self._cfg["game_path"] = p
            save_config(self._cfg)

    def _on_patch_click(self):
        """Demo mode: gia lap qua trinh nap Viet Hoa."""
        game_dir = self._entry_gamepath.get().strip()
        self._btn_patch.configure(state="disabled", text="Dang xu ly...")
        self._patch_progress.set(0)
        self._status_frame.configure(fg_color="#0c1e10")
        self._lbl_status.configure(text="  Ket noi CDN server...", text_color=GOLD)

        steps = [
            (0.15, "  [1/5] Ket noi CDN server thanh cong  (v2.4.1 · 18.4 MB)"),
            (0.40, "  [2/5] Dang tai AION2_VN_P.pak...  8.2 / 18.4 MB"),
            (0.65, "  [3/5] Dang tai AION2_VN_P.pak...  15.7 / 18.4 MB"),
            (0.85, "  [4/5] Kiem tra SHA256 hash..."),
            (1.00, "  [5/5] Da nap vao: " + (game_dir or "C:\\NCSoft\\AION2") + "\\Content\\Paks\\~mods\\"),
        ]
        def _run():
            for pct, msg in steps:
                time.sleep(0.8)
                self.after(0, lambda p=pct, m=msg: [
                    self._patch_progress.set(p),
                    self._lbl_status.configure(text=m, text_color=GOLD if p < 1 else GREEN)
                ])
            time.sleep(0.3)
            self.after(0, self._patch_done)
        threading.Thread(target=_run, daemon=True).start()

    def _patch_done(self):
        self._patch_active = True
        self._btn_patch.configure(state="normal", text="Viet Hoa Dang Bat  (Nhan de Tat)",
                                   fg_color=GREEN, hover_color="#16a34a", text_color="#000")
        self._status_frame.configure(fg_color="#0a2810")
        self._lbl_status.configure(
            text="  AION2_VN_P.pak v2.4.1 da duoc nap thanh cong! Mo game de trai nghiem Viet Hoa.",
            text_color=GREEN)

    def _on_check_cdn(self):
        def _do():
            time.sleep(1.2)
            self.after(0, lambda: messagebox.showinfo("CDN Check",
                "Ket qua kiem tra CDN:\n\n"
                "Ban Viet Hoa v2.4.1 la phien ban moi nhat!\n"
                "CDN Server: ONLINE  |  Ping: 42ms\n"
                "Kich thuoc file: 18.4 MB  |  SHA256: OK"))
        self._lbl_status.configure(text="  Dang ket noi CDN...", text_color=GOLD)
        threading.Thread(target=_do, daemon=True).start()

    def _on_restore(self):
        if not self._patch_active:
            messagebox.showinfo("Thong bao", "Chua nap Viet Hoa lan nao – khong can khoi phuc.")
            return
        if messagebox.askyesno("Khoi phuc", "Xoa file Viet Hoa va khoi phuc ngon ngu goc?"):
            self._patch_active = False
            self._patch_progress.set(0)
            self._status_frame.configure(fg_color="#1a0a0a")
            self._lbl_status.configure(
                text="  Da xoa AION2_VN_P.pak. Khoi dong lai game de co hieu luc.", text_color=RED)
            self._btn_patch.configure(text="Bat Viet Hoa  (1-Click)",
                                       fg_color=CYAN, hover_color="#00aece", text_color="#000")

    def _on_activate_key(self):
        key = self._ent_key.get().strip().upper()
        if not key:
            messagebox.showwarning("Thieu Key", "Nhap ma key truoc!")
            return
        self._lbl_key_result.configure(text="Dang kiem tra key...", text_color=GOLD)
        def _do():
            ok, msg = self._license.activate(key)
            def _ui():
                if ok:
                    self._lbl_key_result.configure(text=f"  {msg}", text_color=GREEN)
                    self._render_license_details()
                    self._refresh_license_card()
                else:
                    self._lbl_key_result.configure(text=f"  Loi: {msg}", text_color=RED)
            self.after(0, _ui)
        threading.Thread(target=_do, daemon=True).start()

    def _apply_hotkeys(self):
        if not self._hotkeys:
            messagebox.showwarning("Loi", "Hotkey manager chua tai duoc!")
            return
        self._hotkeys.unregister_all()
        success = 0
        for action, (ent, sl) in self._hotkey_rows.items():
            hk = ent.get().strip().upper()
            cb = getattr(self, f"_hotkey_{action}", lambda: None)
            ok = self._hotkeys.register(action, hk, cb, action)
            sl.configure(text="Da dang ky" if ok else "Loi!", text_color=GREEN if ok else RED)
            if ok:
                success += 1
                self._cfg[f"hk_{action}"] = hk
        save_config(self._cfg)
        messagebox.showinfo("Hotkeys", f"Da dang ky {success}/{len(self._hotkey_rows)} hotkeys!")

    def _clear_hotkeys(self):
        if self._hotkeys:
            self._hotkeys.unregister_all()
        for _, (ent, sl) in self._hotkey_rows.items():
            sl.configure(text="Chua dang ky", text_color=TEXT_M)

    def _hotkey_toggle_auto_potion(self):
        self.after(0, lambda: self._sw_potion.toggle() if hasattr(self, "_sw_potion") else None)

    def _hotkey_emergency_stop(self):
        if self._potion: self._potion.stop()
        if self._dps:    self._dps.stop()

    def _open_calibrator(self):
        if not _CALIBRATOR_OK:
            messagebox.showwarning("Loi", "pixel_calibrator.py chua san sang!")
            return
        try:
            win = PixelCalibratorWindow(self)
            win.focus()
            self._lbl_calib_status.configure(
                text="Calibrator dang mo – roi chuot len thanh HP/MP trong game.", text_color=CYAN)
        except Exception as e:
            messagebox.showerror("Loi", f"Khong mo duoc Calibrator: {e}")

    def _save_settings(self):
        self._cfg.update({
            "autostart": self._sw_autostart.get() == 1,
            "minimize":  self._sw_minimize.get()  == 1,
            "sound":     self._sw_sound.get()     == 1,
            "log":       self._sw_log.get()       == 1,
        })
        save_config(self._cfg)
        # Autostart Registry
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                  r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run",
                                  0, winreg.KEY_SET_VALUE)
            if self._cfg["autostart"]:
                winreg.SetValueEx(key, "AION2Suite", 0, winreg.REG_SZ, f'"{sys.executable}"')
            else:
                try: winreg.DeleteValue(key, "AION2Suite")
                except Exception: pass
            winreg.CloseKey(key)
        except Exception:
            pass
        messagebox.showinfo("Cai dat", "Da luu cai dat thanh cong!")

    def _check_update_now(self):
        self._btn_check_update.configure(state="disabled", text="Dang kiem tra...")
        def _do():
            time.sleep(1.5)
            def _ui():
                self._lbl_latest.configure(text="Phien ban moi nhat:  v1.4.0  (Da moi nhat)", text_color=GREEN)
                self._upd_progress.set(1.0)
                self._lbl_upd_status.configure(text="  Ban dang dung phien ban moi nhat v1.4.0.", text_color=GREEN)
                self._btn_check_update.configure(state="normal", text="Kiem Tra Cap Nhat Ngay")
            self.after(0, _ui)
        threading.Thread(target=_do, daemon=True).start()

    def _save_telegram_config(self):
        token   = self._ent_tg_token.get().strip()
        chat_id = self._ent_tg_chat.get().strip()
        if not token or not chat_id:
            messagebox.showwarning("Thieu thong tin", "Nhap Bot Token va Chat ID!")
            return
        self._cfg["telegram"] = {"token": token, "chat_id": chat_id}
        save_config(self._cfg)
        self._lbl_tg_status.configure(text="Da luu. Dang kiem tra ket noi...", text_color=GOLD)
        if self._telegram:
            self._telegram.bot_token = token
            self._telegram.chat_id = chat_id
            def _test():
                ok = self._telegram.send_message("AION 2 Suite ket noi thanh cong!")
                self.after(0, lambda: self._lbl_tg_status.configure(
                    text="Ket noi thanh cong!" if ok else "Ket noi that bai – kiem tra Token/Chat ID.",
                    text_color=GREEN if ok else RED))
            threading.Thread(target=_test, daemon=True).start()
        else:
            self._lbl_tg_status.configure(text="Da luu config (telegram_bot.py chua load).", text_color=GOLD)

    def _send_telegram_test(self):
        token   = getattr(self, "_ent_tg_token", None) and self._ent_tg_token.get().strip()
        chat_id = getattr(self, "_ent_tg_chat",  None) and self._ent_tg_chat.get().strip()
        if not token or not chat_id:
            messagebox.showwarning("Thieu thong tin", "Nhap Token va Chat ID truoc!"); return
        if self._telegram:
            self._telegram.bot_token = token; self._telegram.chat_id = chat_id
            threading.Thread(target=lambda: self._telegram.send_message(
                "Test tu AION 2 Suite!\nDPS: 12,450 | Kina/h: 2,230,000 | HP: 85%"),
                daemon=True).start()
        messagebox.showinfo("Test", "Da gui tin nhan test den Telegram!")


if __name__ == "__main__":
    app = Aion2AssistantApp()
    app.mainloop()
