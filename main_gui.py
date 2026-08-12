"""
AION 2 ULTIMATE ASSISTANT SUITE - NATIVE WINDOWS DESKTOP APPLICATION
File: main_gui.py  |  v1.1 - UX/UI Overhaul
"""

import sys, os, threading, time, tkinter as tk
import customtkinter as ctk
from tkinter import messagebox

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ─── DESIGN TOKENS ────────────────────────────────────────────────────────────
BG_ROOT    = "#080b12"
BG_SIDEBAR = "#0d1120"
BG_CARD    = "#111827"
BG_CARD2   = "#162033"
BG_INPUT   = "#0f1c2e"

CYAN   = "#00d4f5"     # brand / primary action
GREEN  = "#22c55e"     # success / status OK
GOLD   = "#f59e0b"     # warning / kina / tab count
RED    = "#ef4444"     # HP / danger
BLUE   = "#3b82f6"     # secondary
PURPLE = "#8b5cf6"

TEXT_H = "#f1f5f9"     # headings
TEXT_B = "#cbd5e1"     # body
TEXT_M = "#64748b"     # muted / captions

RADIUS = 14

# ─── HELPERS ──────────────────────────────────────────────────────────────────
def card(parent, **kw):
    return ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=RADIUS, **kw)

def h2(parent, text, color=TEXT_H, **kw):
    return ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=14, weight="bold"),
                        text_color=color, **kw)

def body(parent, text, color=TEXT_M, wrap=680, **kw):
    return ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=12),
                        text_color=color, wraplength=wrap, justify="left", **kw)

def sep(parent):
    ctk.CTkFrame(parent, height=1, fg_color="#1e2a3a").pack(fill="x", padx=0, pady=8)


class Aion2AssistantApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AION 2 Ultimate Assistant Suite  v1.1")
        self.geometry("1160x720")
        self.minsize(1020, 660)
        self.configure(fg_color=BG_ROOT)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self._current = None
        self._views   = {}
        self._nav_btns = {}

        self._create_sidebar()
        self._create_main()
        self.show_view("locres")

    # ═══════════════════════════════════════════════════════════════════════════
    # SIDEBAR
    # ═══════════════════════════════════════════════════════════════════════════
    def _create_sidebar(self):
        sb = ctk.CTkFrame(self, width=242, corner_radius=0, fg_color=BG_SIDEBAR)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(6, weight=1)
        sb.grid_columnconfigure(0, weight=1)

        # Brand
        brand = ctk.CTkFrame(sb, fg_color="transparent")
        brand.grid(row=0, column=0, padx=18, pady=(22, 20), sticky="w")
        ctk.CTkLabel(brand, text="AION 2 SUITE",
                     font=ctk.CTkFont(size=17, weight="bold"),
                     text_color=CYAN).pack(anchor="w")
        ctk.CTkLabel(brand, text="GLOBAL COMMERCIAL EDITION",
                     font=ctk.CTkFont(size=9, weight="bold"),
                     text_color=GOLD).pack(anchor="w", pady=(2, 0))

        # Divider
        ctk.CTkFrame(sb, height=1, fg_color="#1a2236").grid(
            row=1, column=0, sticky="ew", padx=14, pady=(0, 12))

        # Nav items  {key: (icon_text, label)}
        nav = [
            ("locres",      ("Viet Hoa",   "Viet Hoa Native  (UE5)")),
            ("multiclient", ("Multi-Tab",  "Quan Ly Multi-Tab")),
            ("autopotion",  ("Auto-Potion","Auto-Potion Pixel")),
            ("dps",         ("DPS Meter",  "DPS & Kina Meter")),
            ("license",     ("Ban Quyen",  "Ban Quyen HWID")),
        ]
        for row_idx, (key, (_, label)) in enumerate(nav, start=2):
            btn = ctk.CTkButton(
                sb, text=label, anchor="w",
                font=ctk.CTkFont(size=13),
                height=40,
                fg_color="transparent",
                hover_color="#1a2b45",
                text_color=TEXT_B,
                corner_radius=10,
                command=lambda k=key: self.show_view(k)
            )
            btn.grid(row=row_idx, column=0, padx=10, pady=2, sticky="ew")
            self._nav_btns[key] = btn

        # License card
        lic = ctk.CTkFrame(sb, fg_color="#0c2218", corner_radius=12,
                           border_width=1, border_color="#1a4030")
        lic.grid(row=8, column=0, padx=12, pady=(0, 16), sticky="sew")
        ctk.CTkLabel(lic, text="VIP LICENSE  ACTIVE",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=GREEN).pack(anchor="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(lic, text="Het han: 12/09/2026  |  HWID: A2-98F4",
                     font=ctk.CTkFont(size=10), text_color=TEXT_M).pack(
                     anchor="w", padx=14, pady=(0, 12))

    # ═══════════════════════════════════════════════════════════════════════════
    # MAIN AREA
    # ═══════════════════════════════════════════════════════════════════════════
    def _create_main(self):
        self._main = ctk.CTkFrame(self, fg_color=BG_ROOT, corner_radius=0)
        self._main.grid(row=0, column=1, sticky="nsew")
        self._main.grid_rowconfigure(1, weight=1)
        self._main.grid_columnconfigure(0, weight=1)

        # ── Top bar ────────────────────────────────────────────────────────────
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
        self._pill(pills, "●", GREEN, "Game: Ready", 0)
        self._pill(pills, "●", CYAN,  "AC Bypass: ON", 1)
        self._pill(pills, "●", GOLD,  "Tabs: 2", 2)

        # ── View host ─────────────────────────────────────────────────────────
        self._host = ctk.CTkFrame(self._main, fg_color=BG_ROOT, corner_radius=0)
        self._host.grid(row=1, column=0, sticky="nsew", padx=20, pady=18)
        self._host.grid_rowconfigure(0, weight=1)
        self._host.grid_columnconfigure(0, weight=1)

        self._views["locres"]      = self._v_locres()
        self._views["multiclient"] = self._v_multiclient()
        self._views["autopotion"]  = self._v_autopotion()
        self._views["dps"]         = self._v_dps()
        self._views["license"]     = self._v_license()

    def _pill(self, parent, dot, color, text, col):
        f = ctk.CTkFrame(parent, fg_color=BG_CARD2, corner_radius=20)
        f.grid(row=0, column=col, padx=4, pady=10)
        ctk.CTkLabel(f, text=dot, font=ctk.CTkFont(size=10),
                     text_color=color).pack(side="left", padx=(10, 3), pady=6)
        ctk.CTkLabel(f, text=text, font=ctk.CTkFont(size=11),
                     text_color=TEXT_B).pack(side="left", padx=(0, 12), pady=6)

    def show_view(self, key):
        titles = {
            "locres":      "Mod Viet Hoa Native  (Unreal Engine 5)",
            "multiclient": "Quan Ly Multi-Tab  Windows Sessions",
            "autopotion":  "Smart Pixel Auto-Potion  &  Buff Keeper",
            "dps":         "DPS Meter  &  Combat Analytics",
            "license":     "Quan Ly Ban Quyen  KeyAuth HWID",
        }
        if self._current:
            self._views[self._current].grid_remove()
            self._nav_btns[self._current].configure(
                fg_color="transparent", text_color=TEXT_B)

        self._views[key].grid(row=0, column=0, sticky="nsew")
        self._nav_btns[key].configure(fg_color="#1a3254", text_color=CYAN)
        self._page_title.configure(text=titles.get(key, ""))
        self._current = key

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 1 – LOCRES PATCHER
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_locres(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT,
                                        corner_radius=0, scrollbar_button_color=BG_CARD2)
        scroll.grid_columnconfigure(0, weight=1)

        # ── Stat row ──────────────────────────────────────────────────────────
        sr = ctk.CTkFrame(scroll, fg_color="transparent")
        sr.pack(fill="x", pady=(0, 16))
        stats = [("100%", "Hoan thien Viet Hoa UI"), ("UE5 LocRes", "Cong nghe Nap Mod"),
                 ("v2.4.1", "Phien ban Ban Dich"),   ("0 ms",       "Do tre Native")]
        for i, (num, lbl) in enumerate(stats):
            c = ctk.CTkFrame(sr, fg_color=BG_CARD, corner_radius=RADIUS)
            c.grid(row=0, column=i, padx=(0, 12) if i < 3 else 0, sticky="nsew")
            sr.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(c, text=num,
                         font=ctk.CTkFont(size=20, weight="bold"),
                         text_color=CYAN).pack(padx=18, pady=(16, 2))
            ctk.CTkLabel(c, text=lbl,
                         font=ctk.CTkFont(size=11),
                         text_color=TEXT_M).pack(padx=18, pady=(0, 16))

        # ── Patcher card ──────────────────────────────────────────────────────
        c1 = card(scroll)
        c1.pack(fill="x", pady=(0, 14))

        hrow = ctk.CTkFrame(c1, fg_color="transparent")
        hrow.pack(fill="x", padx=20, pady=(20, 0))
        h2(hrow, "Tu Dong Nap Ban Viet Hoa Native vao AION 2").pack(side="left")
        self._sw_locres = ctk.CTkSwitch(hrow, text="", onvalue=1, offvalue=0,
                                         progress_color=CYAN, width=46)
        self._sw_locres.pack(side="right")
        self._sw_locres.select()

        body(c1,
             "Nap file AION2_VN_P.pak truc tiep vao Content\\Paks\\~mods\\ cua game.\n"
             "Giao dien, nhiem vu, ky nang va ten vat pham hien thi 100% Tieng Viet chuan native.",
             ).pack(anchor="w", padx=20, pady=(8, 14))

        sep(c1)

        # Game path row
        path_row = ctk.CTkFrame(c1, fg_color="transparent")
        path_row.pack(fill="x", padx=20, pady=(6, 10))
        ctk.CTkLabel(path_row, text="Duong dan game:",
                     font=ctk.CTkFont(size=12), text_color=TEXT_M).pack(side="left")
        self._entry_gamepath = ctk.CTkEntry(path_row,
                                             placeholder_text="C:\\NCSoft\\AION2",
                                             width=320, height=32,
                                             fg_color=BG_INPUT, border_color="#1e3050")
        self._entry_gamepath.pack(side="left", padx=(10, 8))
        ctk.CTkButton(path_row, text="Chon...", width=70, height=32,
                      fg_color=BG_CARD2, hover_color="#1e3a60",
                      command=self._browse_path).pack(side="left")

        # Version + backup info
        info_row = ctk.CTkFrame(c1, fg_color=BG_CARD2, corner_radius=10)
        info_row.pack(fill="x", padx=20, pady=(0, 10))
        for label, val in [("Phien ban game tuong thich:", "Global v1.0 – v1.x"),
                            ("File Pak hien tai:", "AION2_VN_P.pak  (v2.4.1 · 18.4 MB)")]:
            r = ctk.CTkFrame(info_row, fg_color="transparent")
            r.pack(anchor="w", padx=14, pady=3)
            ctk.CTkLabel(r, text=label, font=ctk.CTkFont(size=11), text_color=TEXT_M).pack(side="left")
            ctk.CTkLabel(r, text=val,   font=ctk.CTkFont(size=11, weight="bold"),
                         text_color=TEXT_B).pack(side="left", padx=(6, 0))
        ctk.CTkFrame(info_row, height=10, fg_color="transparent").pack()

        # Action buttons
        btn_row = ctk.CTkFrame(c1, fg_color="transparent")
        btn_row.pack(anchor="w", padx=20, pady=(4, 6))

        self._btn_patch = ctk.CTkButton(btn_row,
                                         text="Bat Viet Hoa  (1-Click)",
                                         font=ctk.CTkFont(size=13, weight="bold"),
                                         fg_color=CYAN, text_color="#000",
                                         hover_color="#00aece", height=40, width=200,
                                         command=self._on_patch_click)
        self._btn_patch.grid(row=0, column=0, padx=(0, 10))

        ctk.CTkButton(btn_row, text="Kiem Tra CDN",
                      fg_color=BG_CARD2, hover_color="#1e3a60", height=40, width=140,
                      command=self._on_check_cdn).grid(row=0, column=1, padx=(0, 10))

        ctk.CTkButton(btn_row, text="Khoi Phuc Ban Goc",
                      fg_color="#2a1a1a", hover_color="#3d1f1f",
                      text_color=RED, height=40, width=170,
                      command=self._on_restore).grid(row=0, column=2)

        # Status bar
        self._status_frame = ctk.CTkFrame(c1, fg_color="#0c1e10", corner_radius=8)
        self._status_frame.pack(fill="x", padx=20, pady=(10, 20))
        self._lbl_status = ctk.CTkLabel(
            self._status_frame,
            text="  Trang thai: Trinh nap san sang – Chua kich hoat.",
            font=ctk.CTkFont(size=12), text_color=TEXT_M, anchor="w")
        self._lbl_status.pack(fill="x", padx=10, pady=8)

        # ── Live Chat Overlay card ─────────────────────────────────────────────
        c2 = card(scroll)
        c2.pack(fill="x")

        hrow2 = ctk.CTkFrame(c2, fg_color="transparent")
        hrow2.pack(fill="x", padx=20, pady=(20, 0))
        h2(hrow2, "Live Chat Translator Overlay  (OCR Real-time)").pack(side="left")
        sw2 = ctk.CTkSwitch(hrow2, text="", onvalue=1, offvalue=0,
                              progress_color=CYAN, width=46)
        sw2.pack(side="right")
        sw2.select()

        body(c2,
             "Cua so trong suot Topmost dung DXGI Capture + Windows.Media.Ocr dich tin nhan chat\n"
             "cua nguoi choi nuoc ngoai sang Tieng Viet ngay lap tuc.  Tat ca xu ly TREN MAY TINH CUA BAN – khong gui data ra ngoai."
             ).pack(anchor="w", padx=20, pady=(8, 14))

        sep(c2)

        ocr_row = ctk.CTkFrame(c2, fg_color="transparent")
        ocr_row.pack(fill="x", padx=20, pady=(4, 16))

        # Source lang
        ctk.CTkLabel(ocr_row, text="Nguon:",
                     font=ctk.CTkFont(size=12), text_color=TEXT_M).grid(row=0, column=0, sticky="w")
        self._cmb_src = ctk.CTkComboBox(ocr_row,
                                         values=["Tieng Han (ko)", "Tieng Anh (en)", "Tieng Nhat (ja)"],
                                         width=170, height=32, fg_color=BG_INPUT, border_color="#1e3050")
        self._cmb_src.set("Tieng Han (ko)")
        self._cmb_src.grid(row=0, column=1, padx=(8, 24), sticky="w")

        ctk.CTkLabel(ocr_row, text="Dich sang:",
                     font=ctk.CTkFont(size=12), text_color=TEXT_M).grid(row=0, column=2, sticky="w")
        self._cmb_dst = ctk.CTkComboBox(ocr_row,
                                         values=["Tieng Viet (vi)", "Tieng Anh (en)"],
                                         width=160, height=32, fg_color=BG_INPUT, border_color="#1e3050")
        self._cmb_dst.set("Tieng Viet (vi)")
        self._cmb_dst.grid(row=0, column=3, padx=(8, 24), sticky="w")

        ctk.CTkLabel(ocr_row, text="Engine:",
                     font=ctk.CTkFont(size=12), text_color=TEXT_M).grid(row=0, column=4, sticky="w")
        self._cmb_eng = ctk.CTkComboBox(ocr_row,
                                         values=["Windows OCR (offline)", "Tesseract (offline)", "Google Lens API"],
                                         width=200, height=32, fg_color=BG_INPUT, border_color="#1e3050")
        self._cmb_eng.set("Windows OCR (offline)")
        self._cmb_eng.grid(row=0, column=5, padx=(8, 0), sticky="w")

        note = ctk.CTkFrame(c2, fg_color="#0d1f30", corner_radius=8)
        note.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkLabel(note,
                     text="  Bao mat: Toan bo OCR va dich xu ly offline tren may tinh cua ban. Khong co du lieu nao duoc gui len may chu.",
                     font=ctk.CTkFont(size=11), text_color=TEXT_M).pack(anchor="w", padx=10, pady=8)

        return scroll

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 2 – MULTI-CLIENT
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_multiclient(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT,
                                        corner_radius=0, scrollbar_button_color=BG_CARD2)
        c = card(scroll)
        c.pack(fill="x", pady=(0, 14))

        hrow = ctk.CTkFrame(c, fg_color="transparent")
        hrow.pack(fill="x", padx=20, pady=(20, 0))
        h2(hrow, "Quan Ly Multi-Tab  (Windows Concurrent Sessions)").pack(side="left")
        ctk.CTkButton(hrow, text="Mo Tab Moi", height=34, width=130,
                      fg_color=CYAN, text_color="#000", hover_color="#00aece",
                      command=self._add_tab).pack(side="right")

        body(c,
             "Dung Windows Terminal Services API cach ly tung Session de vuot Anti-Cheat NCSoft (Purple Guard / NGUARD).\n"
             "Moi tab duoc gan IP Proxy SOCKS5 rieng biet. Khong dung Sandboxie – khong inject DLL – an toan tuyet doi."
             ).pack(anchor="w", padx=20, pady=(8, 16))

        sep(c)

        self._grid = ctk.CTkFrame(c, fg_color="transparent")
        self._grid.pack(fill="x", padx=20, pady=(4, 20))
        self._grid.grid_columnconfigure((0, 1), weight=1)
        self._tab_count = 0
        self._add_tab(name="Main Acc",    proxy="103.88.x.x", fps=60, kina="1,250,000")
        self._add_tab(name="Alt Farm 1",  proxy="45.124.x.x", fps=5,  kina="980,000")

        return scroll

    def _add_tab(self, name=None, proxy="Auto-Assign", fps=60, kina="0"):
        self._tab_count += 1
        n = name or f"Alt Farm {self._tab_count - 1}"
        row = (self._tab_count - 1) // 2
        col = (self._tab_count - 1) % 2

        tc = ctk.CTkFrame(self._grid, fg_color=BG_CARD2, corner_radius=12)
        tc.grid(row=row, column=col, padx=(0, 12) if col == 0 else 0, pady=8, sticky="nsew")

        # Header
        th = ctk.CTkFrame(tc, fg_color="transparent")
        th.pack(fill="x", padx=14, pady=(14, 6))
        ctk.CTkLabel(th,
                     text=f"Tab #{self._tab_count}  |  Session-{self._tab_count:02d}",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=CYAN).pack(side="left")
        fps_color = GREEN if fps == 60 else GOLD
        ctk.CTkLabel(th, text=f"FPS: {fps}",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=fps_color).pack(side="right")

        # Screen preview
        pv = ctk.CTkFrame(tc, height=100, fg_color="#07090f", corner_radius=8)
        pv.pack(fill="x", padx=14)
        pv.pack_propagate(False)
        ctk.CTkLabel(pv, text="[GAME SCREEN PREVIEW]",
                     font=ctk.CTkFont(size=11), text_color=TEXT_M).place(relx=0.5, rely=0.5, anchor="center")

        # Info row
        ir = ctk.CTkFrame(tc, fg_color="transparent")
        ir.pack(fill="x", padx=14, pady=8)

        info = ctk.CTkFrame(ir, fg_color="transparent")
        info.pack(side="left")
        ctk.CTkLabel(info, text=n,
                     font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_B).pack(anchor="w")
        ctk.CTkLabel(info, text=f"Proxy: {proxy}",
                     font=ctk.CTkFont(size=11), text_color=TEXT_M).pack(anchor="w")
        ctk.CTkLabel(info, text=f"Kina: {kina} K/h",
                     font=ctk.CTkFont(size=11), text_color=GOLD).pack(anchor="w")

        btns = ctk.CTkFrame(ir, fg_color="transparent")
        btns.pack(side="right", anchor="n")
        ctk.CTkButton(btns, text="Focus Tab", height=28, width=90,
                      fg_color=BG_CARD, hover_color="#1e3a60",
                      font=ctk.CTkFont(size=11)).pack(pady=(0, 4))
        ctk.CTkButton(btns, text="Dong Tab", height=28, width=90,
                      fg_color="#2a1a1a", hover_color="#3d1f1f",
                      text_color=RED, font=ctk.CTkFont(size=11)).pack()

        ctk.CTkFrame(tc, height=14, fg_color="transparent").pack()

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 3 – AUTO-POTION
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_autopotion(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT,
                                        corner_radius=0, scrollbar_button_color=BG_CARD2)
        c = card(scroll)
        c.pack(fill="x", pady=(0, 14))

        hrow = ctk.CTkFrame(c, fg_color="transparent")
        hrow.pack(fill="x", padx=20, pady=(20, 0))
        h2(hrow, "Smart Pixel Auto-Potion  &  Buff Keeper").pack(side="left")
        sw = ctk.CTkSwitch(hrow, text="", onvalue=1, offvalue=0,
                            progress_color=CYAN, width=46)
        sw.pack(side="right")
        sw.select()

        body(c,
             "Doc mau sac Pixel tren thanh HP/MP – khong can thiep bo nho game – 100% An toan Anti-Cheat.\n"
             "Tu dong gia lap phim bom mau/mana voi do tre ngau nhien 50-150ms giong nguoi that."
             ).pack(anchor="w", padx=20, pady=(8, 16))

        sep(c)

        cols = ctk.CTkFrame(c, fg_color="transparent")
        cols.pack(fill="x", padx=20, pady=(4, 20))
        cols.grid_columnconfigure((0, 1), weight=1)

        def slider_card(parent, col, title, color, key_str, default_pct):
            sc = ctk.CTkFrame(parent, fg_color=BG_CARD2, corner_radius=12)
            sc.grid(row=0, column=col, padx=(0, 12) if col == 0 else 0, sticky="nsew")

            h2(sc, title, color=color).pack(anchor="w", padx=16, pady=(16, 4))
            body(sc, f"Kich hoat khi du\u01a1\u0301i nguong – nhan phim {key_str}").pack(anchor="w", padx=16)

            lbl = ctk.CTkLabel(sc,
                               text=f"Nguong: {default_pct}%   Phim: {key_str}   Do tre: 80-130ms",
                               font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_B)
            lbl.pack(anchor="w", padx=16, pady=(10, 6))

            sl = ctk.CTkSlider(sc, from_=10, to=90, number_of_steps=80,
                               progress_color=color, button_color=color, height=16)
            sl.set(default_pct)
            sl.pack(fill="x", padx=16, pady=(0, 16))
            sl.configure(command=lambda v, l=lbl, k=key_str:
                         l.configure(text=f"Nguong: {int(v)}%   Phim: {k}   Do tre: 80-130ms"))

        slider_card(cols, 0, "Auto HP Potion  (Bom Mau)",  RED,  "[1]", 50)
        slider_card(cols, 1, "Auto MP Potion  (Bom Mana)", CYAN, "[2]", 30)

        # Buff keeper
        c2 = card(scroll)
        c2.pack(fill="x")
        hrow2 = ctk.CTkFrame(c2, fg_color="transparent")
        hrow2.pack(fill="x", padx=20, pady=(20, 0))
        h2(hrow2, "Auto Buff Keeper  (Tu Dong Gia Han Buff)").pack(side="left")
        sw2 = ctk.CTkSwitch(hrow2, text="", onvalue=1, offvalue=0,
                              progress_color=CYAN, width=46)
        sw2.pack(side="right")

        body(c2,
             "Tu dong nhan lai phim buff khi phat hien buff da het hieu luc. Quet trang thai bang Pixel color – khong can memory read."
             ).pack(anchor="w", padx=20, pady=(8, 20))

        return scroll

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 4 – DPS METER
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_dps(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT,
                                        corner_radius=0, scrollbar_button_color=BG_CARD2)

        c = card(scroll)
        c.pack(fill="x", pady=(0, 14))
        h2(c, "Integrated DPS Meter  &  Combat Log Parser").pack(anchor="w", padx=20, pady=(20, 6))
        body(c, "Phan tich tep nhat ky tran danh (Combat Log) hien thi chi so sat thuong (DPS) va luong hoi mau (HPS) thoi gian thuc.").pack(anchor="w", padx=20, pady=(0, 14))

        sep(c)

        # Table
        tbl = ctk.CTkFrame(c, fg_color="#07090f", corner_radius=10)
        tbl.pack(fill="x", padx=20, pady=(4, 20))

        headers = ["Hang", "Class",       "Ten NV",     "DPS",        "Ti le %", "HPS"]
        rows    = [
            ("#1", "Assassin",  "PlayerOne",  "12,450 DPS", "45.2%", "–",       GREEN),
            ("#2", "Sorcerer",  "MainMage",   " 9,820 DPS", "35.6%", "–",       CYAN),
            ("#3", "Cleric",    "HealGod",    " 2,100 DPS", " 7.6%", "8,400",   GOLD),
            ("#4", "Gladiator", "TankMaster", " 1,650 DPS", " 6.0%", "–",       BLUE),
        ]
        for ci, h in enumerate(headers):
            ctk.CTkLabel(tbl, text=h,
                         font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_M
                         ).grid(row=0, column=ci, padx=18, pady=10, sticky="w")

        for ri, (*vals, color) in enumerate(rows, start=1):
            for ci, val in enumerate(vals):
                is_dps = ci == 3
                ctk.CTkLabel(tbl, text=val,
                             font=ctk.CTkFont(size=12, weight="bold" if is_dps else "normal"),
                             text_color=color if ci in (0, 3, 4) else TEXT_B
                             ).grid(row=ri, column=ci, padx=18, pady=7, sticky="w")

        # Kina
        c2 = card(scroll)
        c2.pack(fill="x")
        h2(c2, "Kina Revenue Calculator").pack(anchor="w", padx=20, pady=(20, 6))
        body(c2, "Dem luong Kina cao duoc theo tung tab va tong tat ca tab hoat dong.").pack(anchor="w", padx=20, pady=(0, 14))

        sep(c2)

        kr = ctk.CTkFrame(c2, fg_color="transparent")
        kr.pack(fill="x", padx=20, pady=(4, 20))
        kr.grid_columnconfigure((0, 1, 2), weight=1)
        for i, (v, l) in enumerate([("2,230,000", "Kina/h  Tab 1"),
                                     ("  980,000", "Kina/h  Tab 2"),
                                     ("3,210,000", "Tong Kina/h")]):
            b = ctk.CTkFrame(kr, fg_color=BG_CARD2, corner_radius=12)
            b.grid(row=0, column=i, padx=(0, 12) if i < 2 else 0, sticky="nsew")
            ctk.CTkLabel(b, text=v,
                         font=ctk.CTkFont(size=20, weight="bold"),
                         text_color=GOLD).pack(padx=18, pady=(14, 2))
            ctk.CTkLabel(b, text=l,
                         font=ctk.CTkFont(size=11), text_color=TEXT_M).pack(padx=18, pady=(0, 14))

        return scroll

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 5 – LICENSE
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_license(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT,
                                        corner_radius=0, scrollbar_button_color=BG_CARD2)

        c = card(scroll)
        c.pack(fill="x", pady=(0, 14))
        h2(c, "Kich Hoat Ban Quyen  KeyAuth HWID").pack(anchor="w", padx=20, pady=(20, 6))
        body(c, "Nhap ma Key ban quyen nhan duoc tu Bot Telegram/Discord. Moi key gan lien voi HWID cua 1 may tinh.").pack(anchor="w", padx=20, pady=(0, 14))

        sep(c)

        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(anchor="w", padx=20, pady=(4, 20))
        self._ent_key = ctk.CTkEntry(row,
                                      placeholder_text="A2VIP-XXXX-YYYY-ZZZZ",
                                      width=320, height=38,
                                      fg_color=BG_INPUT, border_color="#1e3050")
        self._ent_key.pack(side="left", padx=(0, 12))
        ctk.CTkButton(row, text="Kich Hoat Key", height=38, width=140,
                      fg_color=CYAN, text_color="#000", hover_color="#00aece",
                      command=self._on_activate_key).pack(side="left")

        # Current license
        c2 = ctk.CTkFrame(scroll, fg_color="#0c2218", corner_radius=RADIUS,
                           border_width=1, border_color="#1a4030")
        c2.pack(fill="x")
        ctk.CTkLabel(c2, text="License Hien Tai:  VIP PLAN  (ACTIVE)",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=GREEN).pack(anchor="w", padx=20, pady=(20, 8))

        for label, val in [("HWID",        "A2-98F4-X71A-88B2"),
                            ("Het han",     "12/09/2026"),
                            ("Tinh nang",   "Full Access – Viet Hoa + Multi-Tab + Auto-Potion + DPS Meter")]:
            r = ctk.CTkFrame(c2, fg_color="transparent")
            r.pack(anchor="w", padx=20, pady=3)
            ctk.CTkLabel(r, text=f"{label}: ",
                         font=ctk.CTkFont(size=12), text_color=TEXT_M).pack(side="left")
            ctk.CTkLabel(r, text=val,
                         font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_B).pack(side="left")

        ctk.CTkFrame(c2, height=20, fg_color="transparent").pack()
        return scroll

    # ═══════════════════════════════════════════════════════════════════════════
    # HANDLERS
    # ═══════════════════════════════════════════════════════════════════════════
    def _on_patch_click(self):
        self._lbl_status.configure(
            text="  Dang kiem tra thu muc game va nap AION2_VN_P.pak ...", text_color=GOLD)
        self._btn_patch.configure(state="disabled", text="Dang xu ly...")

        def _do():
            time.sleep(1.6)
            self.after(0, lambda: [
                self._btn_patch.configure(
                    state="normal", text="Viet Hoa Dang Bat  (Nhan de Tat)",
                    fg_color=GREEN, hover_color="#16a34a", text_color="#000"),
                self._status_frame.configure(fg_color="#0a2810"),
                self._lbl_status.configure(
                    text="  AION2_VN_P.pak da duoc nap vao Content\\Paks\\~mods\\ thanh cong!  "
                         "Mo game len de trai nghiem.",
                    text_color=GREEN)
            ])

        threading.Thread(target=_do, daemon=True).start()

    def _on_check_cdn(self):
        messagebox.showinfo("CDN Check",
                            "Ban Viet Hoa v2.4.1 la phien ban moi nhat tren Server CDN!\n"
                            "Khong co cap nhat moi.")

    def _on_restore(self):
        if messagebox.askyesno("Khoi phuc ban goc",
                               "Ban muon xoa file Viet Hoa va khoi phuc ngon ngu goc cua game?"):
            self._status_frame.configure(fg_color="#1a0a0a")
            self._lbl_status.configure(
                text="  Da xoa AION2_VN_P.pak. Game se hien thi ngon ngu goc sau khi khoi dong lai.",
                text_color=RED)
            self._btn_patch.configure(
                text="Bat Viet Hoa  (1-Click)",
                fg_color=CYAN, hover_color="#00aece", text_color="#000")

    def _on_activate_key(self):
        key = self._ent_key.get().strip()
        if not key:
            messagebox.showwarning("Thieu Key", "Vui long nhap ma Key ban quyen!")
            return
        messagebox.showinfo("Kich Hoat Thanh Cong",
                            f"Key [{key}] da duoc kich hoat thanh cong!\nHWID may tinh da duoc ghi nhan.")

    def _browse_path(self):
        from tkinter import filedialog
        p = filedialog.askdirectory(title="Chon thu muc cai dat AION 2")
        if p:
            self._entry_gamepath.delete(0, "end")
            self._entry_gamepath.insert(0, p.replace("/", "\\"))


if __name__ == "__main__":
    app = Aion2AssistantApp()
    app.mainloop()
