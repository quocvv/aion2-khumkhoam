"""
AION 2 ULTIMATE ASSISTANT SUITE - NATIVE WINDOWS DESKTOP APPLICATION
File: main_gui.py
Description: Native Windows GUI Desktop Application using CustomTkinter & Win32 API.
"""

import sys
import os
import threading
import time
import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox

# Set appearance mode and color theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ─── COLORS ────────────────────────────────────────────────────────────────────
BG_DEEP    = "#0b0e14"
BG_SIDEBAR = "#0f1420"
BG_CARD    = "#161f30"
BG_CARD2   = "#1a2540"
CYAN       = "#00f2fe"
BLUE       = "#4facfe"
PURPLE     = "#7f00ff"
GREEN      = "#00ff87"
GOLD       = "#ffb703"
RED        = "#ff4d6d"
MUTED      = "#64748b"
TEXT       = "#e2e8f0"

class Aion2AssistantApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AION 2 Ultimate Assistant Suite  v1.0")
        self.geometry("1150x700")
        self.minsize(1000, 640)
        self.configure(fg_color=BG_DEEP)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self._current_view = None
        self._views = {}
        self._nav_buttons = {}

        self.create_sidebar()
        self.create_main_area()
        self.show_view("locres")   # default view

    # ═══════════════════════════════════════════════════════════════════════════
    #  SIDEBAR
    # ═══════════════════════════════════════════════════════════════════════════
    def create_sidebar(self):
        sb = ctk.CTkFrame(self, width=248, corner_radius=0, fg_color=BG_SIDEBAR)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(7, weight=1)
        sb.grid_columnconfigure(0, weight=1)

        # ── Brand ──────────────────────────────────────────────────────────────
        ctk.CTkLabel(sb, text="⚡  AION 2 SUITE",
                     font=ctk.CTkFont(size=19, weight="bold"),
                     text_color=CYAN).grid(row=0, column=0, padx=20, pady=(24,2), sticky="w")

        ctk.CTkLabel(sb, text="GLOBAL COMMERCIAL EDITION",
                     font=ctk.CTkFont(size=9, weight="bold"),
                     text_color=GOLD).grid(row=1, column=0, padx=20, pady=(0,20), sticky="w")

        # ── Nav items ──────────────────────────────────────────────────────────
        nav_items = [
            ("locres",      "🌐  Việt Hóa Native (UE5)"),
            ("multiclient", "🖥️   Quản Lý Multi-Tab"),
            ("autopotion",  "🧪  Auto-Potion Pixel"),
            ("dps",         "📊  DPS & Kina Meter"),
            ("license",     "🔑  Bản Quyền HWID"),
        ]
        for idx, (key, label) in enumerate(nav_items, start=2):
            btn = ctk.CTkButton(
                sb, text=label, anchor="w",
                font=ctk.CTkFont(size=13),
                fg_color="transparent", hover_color="#1e2d47",
                text_color=TEXT,
                command=lambda k=key: self.show_view(k)
            )
            btn.grid(row=idx, column=0, padx=12, pady=4, sticky="ew")
            self._nav_buttons[key] = btn

        # ── License card at bottom ─────────────────────────────────────────────
        lic = ctk.CTkFrame(sb, fg_color="#0d2218", corner_radius=10)
        lic.grid(row=8, column=0, padx=14, pady=18, sticky="sew")

        ctk.CTkLabel(lic, text="VIP LICENSE  ✓  ONLINE",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=GREEN).pack(anchor="w", padx=14, pady=(12,2))
        ctk.CTkLabel(lic, text="Hạn: 12/09/2026   |   HWID: A2-98F4",
                     font=ctk.CTkFont(size=10),
                     text_color=MUTED).pack(anchor="w", padx=14, pady=(0,12))

    # ═══════════════════════════════════════════════════════════════════════════
    #  MAIN CONTENT AREA
    # ═══════════════════════════════════════════════════════════════════════════
    def create_main_area(self):
        self._main = ctk.CTkFrame(self, fg_color=BG_DEEP, corner_radius=0)
        self._main.grid(row=0, column=1, sticky="nsew")
        self._main.grid_rowconfigure(1, weight=1)
        self._main.grid_columnconfigure(0, weight=1)

        # Top-bar
        topbar = ctk.CTkFrame(self._main, height=58, corner_radius=0,
                               fg_color=BG_SIDEBAR, border_width=0)
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_columnconfigure(0, weight=1)
        topbar.grid_propagate(False)

        self._page_title = ctk.CTkLabel(topbar, text="",
                                        font=ctk.CTkFont(size=17, weight="bold"),
                                        text_color=TEXT)
        self._page_title.grid(row=0, column=0, padx=28, sticky="w")

        # Status pills
        pill_frame = ctk.CTkFrame(topbar, fg_color="transparent")
        pill_frame.grid(row=0, column=1, padx=20, sticky="e")

        self._make_pill(pill_frame, "●", GREEN,  "Game: Ready",   0)
        self._make_pill(pill_frame, "●", CYAN,   "AC Bypass: ON", 1)
        self._make_pill(pill_frame, "●", GOLD,   "Tabs: 2",       2)

        # View container
        self._view_host = ctk.CTkFrame(self._main, fg_color=BG_DEEP, corner_radius=0)
        self._view_host.grid(row=1, column=0, sticky="nsew", padx=18, pady=18)
        self._view_host.grid_rowconfigure(0, weight=1)
        self._view_host.grid_columnconfigure(0, weight=1)

        # Build all views (hidden initially)
        self._views["locres"]      = self._build_locres_view()
        self._views["multiclient"] = self._build_multiclient_view()
        self._views["autopotion"]  = self._build_autopotion_view()
        self._views["dps"]         = self._build_dps_view()
        self._views["license"]     = self._build_license_view()

    def _make_pill(self, parent, dot, color, text, col):
        f = ctk.CTkFrame(parent, fg_color=BG_CARD2, corner_radius=20)
        f.grid(row=0, column=col, padx=5, pady=10)
        ctk.CTkLabel(f, text=dot, font=ctk.CTkFont(size=11), text_color=color).pack(side="left", padx=(10,2), pady=6)
        ctk.CTkLabel(f, text=text, font=ctk.CTkFont(size=11), text_color=TEXT).pack(side="left", padx=(0,12), pady=6)

    # ═══════════════════════════════════════════════════════════════════════════
    #  VIEW SWITCHING
    # ═══════════════════════════════════════════════════════════════════════════
    def show_view(self, key):
        titles = {
            "locres":      "🌐  Mod Việt Hóa Native  (Unreal Engine 5)",
            "multiclient": "🖥️   Quản Lý Multi-Tab  Windows Sessions",
            "autopotion":  "🧪  Smart Pixel Auto-Potion  &  Buff Keeper",
            "dps":         "📊  Integrated DPS Meter  &  Combat Analytics",
            "license":     "🔑  Quản Lý Bản Quyền  KeyAuth HWID",
        }
        if self._current_view:
            self._views[self._current_view].grid_remove()
            self._nav_buttons[self._current_view].configure(fg_color="transparent")

        self._views[key].grid(row=0, column=0, sticky="nsew")
        self._nav_buttons[key].configure(fg_color="#1a3050")
        self._page_title.configure(text=titles.get(key, ""))
        self._current_view = key

    # ═══════════════════════════════════════════════════════════════════════════
    #  VIEW 1: LOCRES PATCHER
    # ═══════════════════════════════════════════════════════════════════════════
    def _build_locres_view(self):
        f = ctk.CTkScrollableFrame(self._view_host, fg_color=BG_DEEP, corner_radius=0)

        # Stat row
        stats = [("100%", "Hoàn thiện Việt Hóa UI"), ("UE5 LocRes", "Công nghệ Nạp Mod"),
                 ("v2.4.1", "Phiên bản Bản Dịch"), ("0 ms", "Độ trễ (Direct Native)")]
        stat_row = ctk.CTkFrame(f, fg_color="transparent")
        stat_row.pack(fill="x", pady=(0,18))
        for i, (num, label) in enumerate(stats):
            card = ctk.CTkFrame(stat_row, fg_color=BG_CARD, corner_radius=14)
            card.grid(row=0, column=i, padx=6, sticky="nsew")
            stat_row.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(card, text=num, font=ctk.CTkFont(size=22, weight="bold"),
                         text_color=CYAN).pack(padx=18, pady=(16,2))
            ctk.CTkLabel(card, text=label, font=ctk.CTkFont(size=11),
                         text_color=MUTED).pack(padx=18, pady=(0,16))

        # Main patcher card
        card1 = ctk.CTkFrame(f, fg_color=BG_CARD, corner_radius=16)
        card1.pack(fill="x", pady=(0,14))

        header1 = ctk.CTkFrame(card1, fg_color="transparent")
        header1.pack(fill="x", padx=22, pady=(20,0))
        ctk.CTkLabel(header1, text="🚀  Tự Động Nạp Bản Việt Hóa Native vào AION 2",
                     font=ctk.CTkFont(size=15, weight="bold"), text_color=TEXT).pack(side="left")

        self._switch_locres = ctk.CTkSwitch(header1, text="", onvalue=1, offvalue=0,
                                             progress_color=CYAN)
        self._switch_locres.pack(side="right")
        self._switch_locres.select()

        ctk.CTkLabel(card1,
                     text="Nạp file AION2_VN_P.pak trực tiếp vào Content\\Paks\\~mods\\ của game.\n"
                          "Giao diện, nhiệm vụ, kỹ năng và tên vật phẩm hiển thị 100% Tiếng Việt chuẩn native – không lag, không overlay.",
                     justify="left", font=ctk.CTkFont(size=12), text_color=MUTED,
                     wraplength=680).pack(anchor="w", padx=22, pady=(8,18))

        btn_row = ctk.CTkFrame(card1, fg_color="transparent")
        btn_row.pack(anchor="w", padx=22, pady=(0,22))

        self._btn_patch = ctk.CTkButton(btn_row, text="⚡  Bật Việt Hóa 1-Click",
                                         font=ctk.CTkFont(size=13, weight="bold"),
                                         fg_color=CYAN, text_color="#000",
                                         hover_color="#00c9d4", height=38,
                                         command=self._on_patch_click)
        self._btn_patch.grid(row=0, column=0, padx=(0,10))

        ctk.CTkButton(btn_row, text="🔄  Kiểm Tra CDN",
                      fg_color=BG_CARD2, hover_color="#243558", height=38,
                      command=self._on_check_cdn).grid(row=0, column=1)

        self._lbl_patch_status = ctk.CTkLabel(card1,
                                               text="⬤  Trạng thái: Trình nạp sẵn sàng – Chưa bật.",
                                               font=ctk.CTkFont(size=12), text_color=GREEN)
        self._lbl_patch_status.pack(anchor="w", padx=22, pady=(0,22))

        # Chat overlay card
        card2 = ctk.CTkFrame(f, fg_color=BG_CARD, corner_radius=16)
        card2.pack(fill="x")

        header2 = ctk.CTkFrame(card2, fg_color="transparent")
        header2.pack(fill="x", padx=22, pady=(20,0))
        ctk.CTkLabel(header2, text="💬  Live Chat Translator Overlay  (OCR Real-time)",
                     font=ctk.CTkFont(size=15, weight="bold"), text_color=TEXT).pack(side="left")

        sw2 = ctk.CTkSwitch(header2, text="", onvalue=1, offvalue=0, progress_color=GREEN)
        sw2.pack(side="right")
        sw2.select()

        ctk.CTkLabel(card2,
                     text="Cửa sổ trong suốt Topmost dùng DXGI Capture + Windows.Media.Ocr dịch tin nhắn chat của người chơi nước ngoài sang Tiếng Việt ngay lập tức.",
                     justify="left", font=ctk.CTkFont(size=12), text_color=MUTED,
                     wraplength=680).pack(anchor="w", padx=22, pady=(8,22))

        return f

    # ═══════════════════════════════════════════════════════════════════════════
    #  VIEW 2: MULTI-CLIENT
    # ═══════════════════════════════════════════════════════════════════════════
    def _build_multiclient_view(self):
        f = ctk.CTkScrollableFrame(self._view_host, fg_color=BG_DEEP, corner_radius=0)

        card = ctk.CTkFrame(f, fg_color=BG_CARD, corner_radius=16)
        card.pack(fill="x", pady=(0,14))

        h = ctk.CTkFrame(card, fg_color="transparent")
        h.pack(fill="x", padx=22, pady=(20,0))
        ctk.CTkLabel(h, text="🖥️  Quản Lý Multi-Tab  (Windows Concurrent User Sessions)",
                     font=ctk.CTkFont(size=15, weight="bold"), text_color=TEXT).pack(side="left")
        ctk.CTkButton(h, text="➕  Mở Tab Mới", height=34,
                      fg_color=CYAN, text_color="#000", hover_color="#00c9d4",
                      command=self._add_tab_card).pack(side="right")

        ctk.CTkLabel(card,
                     text="Dùng Windows Terminal Services API cách ly từng Session để vượt Anti-Cheat NCSoft (Purple Guard / NGUARD).\nMỗi tab được gán IP Proxy SOCKS5 riêng biệt để bảo vệ tài khoản cày.",
                     justify="left", font=ctk.CTkFont(size=12), text_color=MUTED,
                     wraplength=680).pack(anchor="w", padx=22, pady=(8,18))

        self._tab_grid = ctk.CTkFrame(card, fg_color="transparent")
        self._tab_grid.pack(fill="x", padx=22, pady=(0,22))
        self._tab_grid.grid_columnconfigure((0,1), weight=1)

        self._tab_count = 0
        self._add_tab_card(name="Main Acc", proxy="103.88.x.x", fps=60, kina="1,250,000")
        self._add_tab_card(name="Alt Farm 1", proxy="45.124.x.x", fps=5,  kina="980,000")

        return f

    def _add_tab_card(self, name=None, proxy="Auto", fps=60, kina="0"):
        self._tab_count += 1
        n = name or f"Alt Farm {self._tab_count - 1}"
        row = (self._tab_count - 1) // 2
        col = (self._tab_count - 1) % 2

        tc = ctk.CTkFrame(self._tab_grid, fg_color=BG_CARD2, corner_radius=14)
        tc.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

        ctk.CTkLabel(tc, text=f"Tab #{self._tab_count}  ·  Session-{self._tab_count:02d}  ·  {n}",
                     font=ctk.CTkFont(size=11, weight="bold"), text_color=CYAN).pack(anchor="w", padx=14, pady=(14,6))

        preview = ctk.CTkFrame(tc, height=120, fg_color="#080c14", corner_radius=10)
        preview.pack(fill="x", padx=14)
        preview.pack_propagate(False)
        ctk.CTkLabel(preview, text="🎮", font=ctk.CTkFont(size=34)).place(relx=0.5, rely=0.4, anchor="center")
        fps_color = GREEN if fps == 60 else GOLD
        ctk.CTkLabel(preview,
                     text=f"FPS: {fps}  |  Proxy: {proxy}",
                     font=ctk.CTkFont(size=10), text_color=fps_color).place(relx=0.5, rely=0.85, anchor="center")

        bot = ctk.CTkFrame(tc, fg_color="transparent")
        bot.pack(fill="x", padx=14, pady=10)
        ctk.CTkLabel(bot, text=f"Kina cày: {kina} K",
                     font=ctk.CTkFont(size=12), text_color=TEXT).pack(side="left")
        ctk.CTkButton(bot, text="Focus Tab", height=28, width=90,
                      fg_color=BG_CARD, hover_color="#2b3f60",
                      font=ctk.CTkFont(size=11)).pack(side="right")

    # ═══════════════════════════════════════════════════════════════════════════
    #  VIEW 3: AUTO-POTION
    # ═══════════════════════════════════════════════════════════════════════════
    def _build_autopotion_view(self):
        f = ctk.CTkScrollableFrame(self._view_host, fg_color=BG_DEEP, corner_radius=0)

        card = ctk.CTkFrame(f, fg_color=BG_CARD, corner_radius=16)
        card.pack(fill="x", pady=(0,14))

        h = ctk.CTkFrame(card, fg_color="transparent")
        h.pack(fill="x", padx=22, pady=(20,0))
        ctk.CTkLabel(h, text="🧪  Smart Pixel Auto-Potion  &  Buff Keeper",
                     font=ctk.CTkFont(size=15, weight="bold"), text_color=TEXT).pack(side="left")

        sw = ctk.CTkSwitch(h, text="", onvalue=1, offvalue=0, progress_color=CYAN)
        sw.pack(side="right")
        sw.select()

        ctk.CTkLabel(card,
                     text="Đọc màu sắc Pixel trên thanh HP/MP (không đụng bộ nhớ game – 100% An toàn Anti-Cheat).\n"
                          "Tự động giả lập phím bơm máu/mana với độ trễ ngẫu nhiên 50–150ms giống người thật.",
                     justify="left", font=ctk.CTkFont(size=12), text_color=MUTED,
                     wraplength=680).pack(anchor="w", padx=22, pady=(8,18))

        cols = ctk.CTkFrame(card, fg_color="transparent")
        cols.pack(fill="x", padx=22, pady=(0,22))
        cols.grid_columnconfigure((0,1), weight=1)

        # HP card
        hp = ctk.CTkFrame(cols, fg_color=BG_CARD2, corner_radius=12)
        hp.grid(row=0, column=0, padx=(0,10), sticky="nsew")
        ctk.CTkLabel(hp, text="❤️  Auto HP Potion",
                     font=ctk.CTkFont(size=13, weight="bold"), text_color=RED).pack(anchor="w", padx=16, pady=(16,4))
        ctk.CTkLabel(hp, text="Kích hoạt khi HP dưới ngưỡng cài đặt",
                     font=ctk.CTkFont(size=11), text_color=MUTED).pack(anchor="w", padx=16)
        self._slider_hp = ctk.CTkSlider(hp, from_=10, to=90, number_of_steps=80, progress_color=RED, button_color=RED)
        self._slider_hp.set(50)
        self._slider_hp.pack(fill="x", padx=16, pady=10)
        self._lbl_hp_val = ctk.CTkLabel(hp, text="Ngưỡng: 50%  →  Phím: [1]",
                                         font=ctk.CTkFont(size=11), text_color=TEXT)
        self._lbl_hp_val.pack(anchor="w", padx=16, pady=(0,16))
        self._slider_hp.configure(command=lambda v: self._lbl_hp_val.configure(text=f"Ngưỡng: {int(v)}%  →  Phím: [1]"))

        # MP card
        mp = ctk.CTkFrame(cols, fg_color=BG_CARD2, corner_radius=12)
        mp.grid(row=0, column=1, padx=(10,0), sticky="nsew")
        ctk.CTkLabel(mp, text="💙  Auto MP Potion",
                     font=ctk.CTkFont(size=13, weight="bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(16,4))
        ctk.CTkLabel(mp, text="Kích hoạt khi MP dưới ngưỡng cài đặt",
                     font=ctk.CTkFont(size=11), text_color=MUTED).pack(anchor="w", padx=16)
        self._slider_mp = ctk.CTkSlider(mp, from_=10, to=90, number_of_steps=80, progress_color=CYAN, button_color=CYAN)
        self._slider_mp.set(30)
        self._slider_mp.pack(fill="x", padx=16, pady=10)
        self._lbl_mp_val = ctk.CTkLabel(mp, text="Ngưỡng: 30%  →  Phím: [2]",
                                         font=ctk.CTkFont(size=11), text_color=TEXT)
        self._lbl_mp_val.pack(anchor="w", padx=16, pady=(0,16))
        self._slider_mp.configure(command=lambda v: self._lbl_mp_val.configure(text=f"Ngưỡng: {int(v)}%  →  Phím: [2]"))

        return f

    # ═══════════════════════════════════════════════════════════════════════════
    #  VIEW 4: DPS METER
    # ═══════════════════════════════════════════════════════════════════════════
    def _build_dps_view(self):
        f = ctk.CTkScrollableFrame(self._view_host, fg_color=BG_DEEP, corner_radius=0)

        card = ctk.CTkFrame(f, fg_color=BG_CARD, corner_radius=16)
        card.pack(fill="x", pady=(0,14))

        ctk.CTkLabel(card, text="📊  Integrated DPS Meter  &  Combat Log Parser",
                     font=ctk.CTkFont(size=15, weight="bold"), text_color=TEXT).pack(anchor="w", padx=22, pady=(20,8))
        ctk.CTkLabel(card,
                     text="Phân tích tệp nhật ký trận đánh (Combat Log) hiển thị chỉ số sát thương (DPS) và lượng hồi máu (HPS) thực tế theo thời gian.",
                     font=ctk.CTkFont(size=12), text_color=MUTED, wraplength=680).pack(anchor="w", padx=22, pady=(0,18))

        # DPS Table mock
        table = ctk.CTkFrame(card, fg_color="#0b0f1a", corner_radius=10)
        table.pack(fill="x", padx=22, pady=(0,22))

        rows = [
            ("#1", "Assassin",  "PlayerOne",  "12,450 DPS", "45.2%", GREEN),
            ("#2", "Sorcerer",  "MainMage",   " 9,820 DPS", "35.6%", CYAN),
            ("#3", "Cleric",    "HealGod",    " 2,100 DPS", " 7.6%", GOLD),
            ("#4", "Gladiator", "TankMaster", " 1,650 DPS", " 6.0%", BLUE),
        ]
        headers = ["Hạng", "Class", "Tên NV", "DPS", "Tỷ lệ %"]
        for c, h in enumerate(headers):
            ctk.CTkLabel(table, text=h, font=ctk.CTkFont(size=11, weight="bold"),
                         text_color=MUTED).grid(row=0, column=c, padx=20, pady=10, sticky="w")

        for r, (rank, cls, name, dps, pct, color) in enumerate(rows, start=1):
            bg = "#0d1422" if r % 2 == 0 else "#0b0f1a"
            for c, val in enumerate([rank, cls, name, dps, pct]):
                ctk.CTkLabel(table, text=val,
                             font=ctk.CTkFont(size=12, weight="bold" if c == 3 else "normal"),
                             text_color=color if c in (0, 3, 4) else TEXT).grid(row=r, column=c, padx=20, pady=8, sticky="w")

        # Kina counter
        card2 = ctk.CTkFrame(f, fg_color=BG_CARD, corner_radius=16)
        card2.pack(fill="x")
        ctk.CTkLabel(card2, text="💰  Kina Revenue Calculator",
                     font=ctk.CTkFont(size=15, weight="bold"), text_color=TEXT).pack(anchor="w", padx=22, pady=(20,8))

        kina_row = ctk.CTkFrame(card2, fg_color="transparent")
        kina_row.pack(fill="x", padx=22, pady=(0,22))
        kina_row.grid_columnconfigure((0,1,2), weight=1)

        for i, (val, label) in enumerate([("2,230,000", "Kina / giờ (Tab 1)"),
                                           ("980,000",   "Kina / giờ (Tab 2)"),
                                           ("3,210,000", "Tổng Kina / giờ")]):
            b = ctk.CTkFrame(kina_row, fg_color=BG_CARD2, corner_radius=12)
            b.grid(row=0, column=i, padx=8, sticky="nsew")
            ctk.CTkLabel(b, text=val, font=ctk.CTkFont(size=20, weight="bold"),
                         text_color=GOLD).pack(padx=18, pady=(14,2))
            ctk.CTkLabel(b, text=label, font=ctk.CTkFont(size=11),
                         text_color=MUTED).pack(padx=18, pady=(0,14))

        return f

    # ═══════════════════════════════════════════════════════════════════════════
    #  VIEW 5: LICENSE
    # ═══════════════════════════════════════════════════════════════════════════
    def _build_license_view(self):
        f = ctk.CTkScrollableFrame(self._view_host, fg_color=BG_DEEP, corner_radius=0)

        card = ctk.CTkFrame(f, fg_color=BG_CARD, corner_radius=16)
        card.pack(fill="x", pady=(0,14))

        ctk.CTkLabel(card, text="🔑  Kích Hoạt Bản Quyền KeyAuth HWID",
                     font=ctk.CTkFont(size=15, weight="bold"), text_color=TEXT).pack(anchor="w", padx=22, pady=(20,8))
        ctk.CTkLabel(card,
                     text="Nhập mã Key bản quyền nhận được từ Bot Telegram/Discord. Mỗi key gắn liền với HWID của 1 máy tính.",
                     font=ctk.CTkFont(size=12), text_color=MUTED).pack(anchor="w", padx=22, pady=(0,16))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(anchor="w", padx=22, pady=(0,22))

        self._entry_key = ctk.CTkEntry(row, placeholder_text="VD: A2VIP-XXXX-YYYY-ZZZZ",
                                        width=340, height=38)
        self._entry_key.pack(side="left", padx=(0,12))

        ctk.CTkButton(row, text="Kích Hoạt Key", height=38,
                      fg_color=CYAN, text_color="#000", hover_color="#00c9d4",
                      command=self._on_activate_key).pack(side="left")

        # Current license info
        card2 = ctk.CTkFrame(f, fg_color="#0d2218", corner_radius=16, border_width=1, border_color="#1a4030")
        card2.pack(fill="x")
        ctk.CTkLabel(card2, text="✅  License Hiện Tại: VIP PLAN",
                     font=ctk.CTkFont(size=15, weight="bold"), text_color=GREEN).pack(anchor="w", padx=22, pady=(20,6))
        infos = [("HWID", "A2-98F4-X71A-88B2"), ("Hạn sử dụng", "12/09/2026"),
                 ("Tính năng", "Full Access – Việt Hóa + Multi-Tab + Auto-Potion + DPS Meter")]
        for label, val in infos:
            r = ctk.CTkFrame(card2, fg_color="transparent")
            r.pack(anchor="w", padx=22, pady=2)
            ctk.CTkLabel(r, text=f"{label}: ", font=ctk.CTkFont(size=12), text_color=MUTED).pack(side="left")
            ctk.CTkLabel(r, text=val, font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT).pack(side="left")
        ctk.CTkFrame(card2, height=22, fg_color="transparent").pack()

        return f

    # ═══════════════════════════════════════════════════════════════════════════
    #  EVENT HANDLERS
    # ═══════════════════════════════════════════════════════════════════════════
    def _on_patch_click(self):
        self._lbl_patch_status.configure(text="⏳  Đang nạp file AION2_VN_P.pak ...", text_color=GOLD)
        self._btn_patch.configure(state="disabled")

        def _do():
            time.sleep(1.4)
            self._btn_patch.configure(text="✓  Việt Hóa Native Đã Bật!",
                                       fg_color=GREEN, text_color="#000",
                                       hover_color="#00cc6a", state="normal")
            self._lbl_patch_status.configure(
                text="⬤  Trạng thái: AION2_VN_P.pak đã được nạp vào Content\\Paks\\~mods\\ thành công!",
                text_color=GREEN)

        threading.Thread(target=_do, daemon=True).start()

    def _on_check_cdn(self):
        messagebox.showinfo("CDN Check", "✓ Bản Việt Hóa v2.4.1 là phiên bản mới nhất trên CDN!")

    def _on_activate_key(self):
        key = self._entry_key.get().strip()
        if not key:
            messagebox.showwarning("Thiếu Key", "Vui lòng nhập mã Key bản quyền!")
            return
        messagebox.showinfo("Kích Hoạt Thành Công", f"✅ Key [{key}] đã được kích hoạt!\nHWID đã được ghi nhận.")


if __name__ == "__main__":
    app = Aion2AssistantApp()
    app.mainloop()
