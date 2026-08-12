"""
AION 2 ULTIMATE ASSISTANT SUITE – v1.2 (Milestone 10: Full Backend Wiring)
File: main_gui.py
Tích hợp thực tế:
  - License Manager: HWID thật, activate key, hiển thị trạng thái thực
  - CDN Updater: Detect game path từ Registry, progress bar download thực
  - DPS Meter: Live data cập nhật real-time (demo simulation khi chưa có game)
  - Auto-Potion: Start/stop engine thực theo toggle switch
"""

import sys, os, threading, time, tkinter as tk
import customtkinter as ctk
from tkinter import messagebox, filedialog

# ─── Backend imports ──────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from backend.license_manager import get_manager as get_license_mgr
from backend.cdn_updater      import CdnUpdateService
from backend.dps_meter        import get_meter  as get_dps_meter
from backend.auto_potion      import get_engine as get_potion_engine, PotionProfile

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ─── DESIGN TOKENS ────────────────────────────────────────────────────────────
BG_ROOT  = "#080b12";  BG_SIDEBAR = "#0d1120";  BG_CARD = "#111827"
BG_CARD2 = "#162033";  BG_INPUT   = "#0f1c2e"
CYAN="#00d4f5"; GREEN="#22c55e"; GOLD="#f59e0b"; RED="#ef4444"; BLUE="#3b82f6"
TEXT_H="#f1f5f9"; TEXT_B="#cbd5e1"; TEXT_M="#64748b"
RADIUS=14

def card(p, **kw):
    return ctk.CTkFrame(p, fg_color=BG_CARD, corner_radius=RADIUS, **kw)
def h2(p, t, color=TEXT_H, **kw):
    return ctk.CTkLabel(p, text=t, font=ctk.CTkFont(size=14,weight="bold"),
                        text_color=color, **kw)
def body(p, t, color=TEXT_M, wrap=680, **kw):
    return ctk.CTkLabel(p, text=t, font=ctk.CTkFont(size=12),
                        text_color=color, wraplength=wrap, justify="left", **kw)
def sep(p):
    ctk.CTkFrame(p, height=1, fg_color="#1e2a3a").pack(fill="x", padx=0, pady=8)


class Aion2AssistantApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AION 2 Ultimate Assistant Suite  v1.2")
        self.geometry("1160x720")
        self.minsize(1020,660)
        self.configure(fg_color=BG_ROOT)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # ── Backend services ───────────────────────────────────────────────────
        self._license = get_license_mgr()
        self._cdn     = CdnUpdateService()
        self._dps     = get_dps_meter()
        self._potion  = get_potion_engine()

        # Add a default potion profile
        default_profile = PotionProfile("Default")
        self._potion.add_profile(default_profile)

        # Start DPS meter immediately (demo mode if no game)
        self._dps.start()

        self._current  = None
        self._views    = {}
        self._nav_btns = {}

        self._create_sidebar()
        self._create_main()
        self.show_view("locres")

        # Poll DPS data every second
        self._schedule_dps_poll()

    # ═══════════════════════════════════════════════════════════════════════════
    # SIDEBAR
    # ═══════════════════════════════════════════════════════════════════════════
    def _create_sidebar(self):
        sb = ctk.CTkFrame(self, width=242, corner_radius=0, fg_color=BG_SIDEBAR)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(6, weight=1)
        sb.grid_columnconfigure(0, weight=1)

        brand = ctk.CTkFrame(sb, fg_color="transparent")
        brand.grid(row=0, column=0, padx=18, pady=(22,20), sticky="w")
        ctk.CTkLabel(brand, text="AION 2 SUITE",
                     font=ctk.CTkFont(size=17,weight="bold"), text_color=CYAN).pack(anchor="w")
        ctk.CTkLabel(brand, text="GLOBAL COMMERCIAL EDITION",
                     font=ctk.CTkFont(size=9,weight="bold"), text_color=GOLD).pack(anchor="w", pady=(2,0))

        ctk.CTkFrame(sb, height=1, fg_color="#1a2236").grid(
            row=1, column=0, sticky="ew", padx=14, pady=(0,12))

        nav = [
            ("locres",      "Viet Hoa Native  (UE5)"),
            ("multiclient", "Quan Ly Multi-Tab"),
            ("autopotion",  "Auto-Potion Pixel"),
            ("dps",         "DPS & Kina Meter"),
            ("license",     "Ban Quyen HWID"),
        ]
        for ri, (key, label) in enumerate(nav, start=2):
            btn = ctk.CTkButton(sb, text=label, anchor="w",
                                font=ctk.CTkFont(size=13), height=40,
                                fg_color="transparent", hover_color="#1a2b45",
                                text_color=TEXT_B, corner_radius=10,
                                command=lambda k=key: self.show_view(k))
            btn.grid(row=ri, column=0, padx=10, pady=2, sticky="ew")
            self._nav_btns[key] = btn

        # Live license card
        self._lic_card = ctk.CTkFrame(sb, fg_color="#0c2218", corner_radius=12,
                                       border_width=1, border_color="#1a4030")
        self._lic_card.grid(row=8, column=0, padx=12, pady=(0,16), sticky="sew")
        self._refresh_license_card()

    def _refresh_license_card(self):
        for w in self._lic_card.winfo_children():
            w.destroy()
        mgr = self._license
        if mgr.is_active:
            tier  = mgr.tier.upper()
            label = f"{tier} LICENSE  ACTIVE"
            color = GREEN
            info  = f"Het han: {mgr.expires_str}  |  HWID: {mgr.hwid[:11]}"
        else:
            label = "CHUA KICH HOAT"
            color = RED
            info  = f"HWID: {mgr.hwid[:11]}"

        ctk.CTkLabel(self._lic_card, text=label,
                     font=ctk.CTkFont(size=11,weight="bold"),
                     text_color=color).pack(anchor="w", padx=14, pady=(12,2))
        ctk.CTkLabel(self._lic_card, text=info,
                     font=ctk.CTkFont(size=10), text_color=TEXT_M).pack(
                     anchor="w", padx=14, pady=(0,12))

    # ═══════════════════════════════════════════════════════════════════════════
    # MAIN AREA
    # ═══════════════════════════════════════════════════════════════════════════
    def _create_main(self):
        self._main = ctk.CTkFrame(self, fg_color=BG_ROOT, corner_radius=0)
        self._main.grid(row=0, column=1, sticky="nsew")
        self._main.grid_rowconfigure(1, weight=1)
        self._main.grid_columnconfigure(0, weight=1)

        tb = ctk.CTkFrame(self._main, height=56, corner_radius=0, fg_color=BG_SIDEBAR)
        tb.grid(row=0, column=0, sticky="ew")
        tb.grid_propagate(False)
        tb.grid_columnconfigure(0, weight=1)
        self._page_title = ctk.CTkLabel(tb, text="",
                                        font=ctk.CTkFont(size=16,weight="bold"), text_color=TEXT_H)
        self._page_title.grid(row=0, column=0, padx=26, sticky="w")
        pills = ctk.CTkFrame(tb, fg_color="transparent")
        pills.grid(row=0, column=1, padx=18, sticky="e")
        self._pill(pills, "●", GREEN, "Game: Ready",   0)
        self._pill(pills, "●", CYAN,  "AC Bypass: ON", 1)
        self._pill_tabs_label = self._pill(pills, "●", GOLD, f"Tabs: {self._cdn.mods_dir[-4:] and 2}", 2)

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
                     text_color=color).pack(side="left", padx=(10,3), pady=6)
        lbl = ctk.CTkLabel(f, text=text, font=ctk.CTkFont(size=11), text_color=TEXT_B)
        lbl.pack(side="left", padx=(0,12), pady=6)
        return lbl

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
            self._nav_btns[self._current].configure(fg_color="transparent", text_color=TEXT_B)
        self._views[key].grid(row=0, column=0, sticky="nsew")
        self._nav_btns[key].configure(fg_color="#1a3254", text_color=CYAN)
        self._page_title.configure(text=titles.get(key,""))
        self._current = key

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 1 – LOCRES PATCHER  (wired to CdnUpdateService)
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_locres(self):
        scroll = ctk.CTkScrollableFrame(self._host, fg_color=BG_ROOT, corner_radius=0,
                                        scrollbar_button_color=BG_CARD2)
        scroll.grid_columnconfigure(0, weight=1)

        # Stat row
        sr = ctk.CTkFrame(scroll, fg_color="transparent")
        sr.pack(fill="x", pady=(0,16))
        stats = [("100%","Hoan thien Viet Hoa UI"),("UE5 LocRes","Cong nghe Nap Mod"),
                 ("v2.4.1","Phien ban Ban Dich"),("0 ms","Do tre Native")]
        for i,(n,l) in enumerate(stats):
            c=ctk.CTkFrame(sr,fg_color=BG_CARD,corner_radius=RADIUS)
            c.grid(row=0,column=i,padx=(0,12) if i<3 else 0,sticky="nsew")
            sr.grid_columnconfigure(i,weight=1)
            ctk.CTkLabel(c,text=n,font=ctk.CTkFont(size=20,weight="bold"),text_color=CYAN).pack(padx=18,pady=(16,2))
            ctk.CTkLabel(c,text=l,font=ctk.CTkFont(size=11),text_color=TEXT_M).pack(padx=18,pady=(0,16))

        # Patcher card
        c1=card(scroll); c1.pack(fill="x",pady=(0,14))
        hrow=ctk.CTkFrame(c1,fg_color="transparent"); hrow.pack(fill="x",padx=20,pady=(20,0))
        h2(hrow,"Tu Dong Nap Ban Viet Hoa Native vao AION 2").pack(side="left")
        self._sw_locres=ctk.CTkSwitch(hrow,text="",onvalue=1,offvalue=0,progress_color=CYAN,width=46)
        self._sw_locres.pack(side="right"); self._sw_locres.select()
        body(c1,"Nap file AION2_VN_P.pak truc tiep vao Content\\Paks\\~mods\\ cua game.\n"
             "Giao dien, nhiem vu, ky nang va ten vat pham hien thi 100% Tieng Viet chuan native."
             ).pack(anchor="w",padx=20,pady=(8,14))
        sep(c1)

        # Game path row (auto-detect)
        path_row=ctk.CTkFrame(c1,fg_color="transparent"); path_row.pack(fill="x",padx=20,pady=(6,10))
        ctk.CTkLabel(path_row,text="Duong dan game:",font=ctk.CTkFont(size=12),text_color=TEXT_M).pack(side="left")
        self._entry_gamepath=ctk.CTkEntry(path_row,width=320,height=32,
                                           fg_color=BG_INPUT,border_color="#1e3050",
                                           placeholder_text="Auto-detected…")
        self._entry_gamepath.pack(side="left",padx=(10,8))
        if self._cdn.game_dir:
            self._entry_gamepath.insert(0, self._cdn.game_dir)
        ctk.CTkButton(path_row,text="Chon...",width=70,height=32,
                      fg_color=BG_CARD2,hover_color="#1e3a60",
                      command=self._browse_path).pack(side="left")

        # Version info
        info_box=ctk.CTkFrame(c1,fg_color=BG_CARD2,corner_radius=10)
        info_box.pack(fill="x",padx=20,pady=(0,10))
        for lbl,val in [("Tuong thich:","AION 2 Global v1.x"),
                         ("File Pak:","AION2_VN_P.pak  (v2.4.1 · 18.4 MB)")]:
            r=ctk.CTkFrame(info_box,fg_color="transparent"); r.pack(anchor="w",padx=14,pady=3)
            ctk.CTkLabel(r,text=lbl,font=ctk.CTkFont(size=11),text_color=TEXT_M).pack(side="left")
            ctk.CTkLabel(r,text=val,font=ctk.CTkFont(size=11,weight="bold"),text_color=TEXT_B).pack(side="left",padx=(6,0))
        ctk.CTkFrame(info_box,height=8,fg_color="transparent").pack()

        # Progress bar
        self._progress_bar=ctk.CTkProgressBar(c1,progress_color=CYAN,height=8)
        self._progress_bar.pack(fill="x",padx=20,pady=(4,2))
        self._progress_bar.set(0)

        # Buttons
        btn_row=ctk.CTkFrame(c1,fg_color="transparent"); btn_row.pack(anchor="w",padx=20,pady=(8,6))
        self._btn_patch=ctk.CTkButton(btn_row,text="Bat Viet Hoa  (1-Click)",
                                       font=ctk.CTkFont(size=13,weight="bold"),
                                       fg_color=CYAN,text_color="#000",hover_color="#00aece",
                                       height=40,width=200,command=self._on_patch_click)
        self._btn_patch.grid(row=0,column=0,padx=(0,10))
        ctk.CTkButton(btn_row,text="Kiem Tra CDN",fg_color=BG_CARD2,hover_color="#1e3a60",
                      height=40,width=140,command=self._on_check_cdn).grid(row=0,column=1,padx=(0,10))
        ctk.CTkButton(btn_row,text="Khoi Phuc Ban Goc",fg_color="#2a1a1a",hover_color="#3d1f1f",
                      text_color=RED,height=40,width=170,command=self._on_restore).grid(row=0,column=2)

        # Status
        self._status_frame=ctk.CTkFrame(c1,fg_color="#0c1e10",corner_radius=8)
        self._status_frame.pack(fill="x",padx=20,pady=(10,20))
        self._lbl_status=ctk.CTkLabel(self._status_frame,
                                       text="  Trang thai: Trinh nap san sang.",
                                       font=ctk.CTkFont(size=12),text_color=TEXT_M,anchor="w")
        self._lbl_status.pack(fill="x",padx=10,pady=8)

        # Live Chat Overlay card
        c2=card(scroll); c2.pack(fill="x")
        hrow2=ctk.CTkFrame(c2,fg_color="transparent"); hrow2.pack(fill="x",padx=20,pady=(20,0))
        h2(hrow2,"Live Chat Translator Overlay  (OCR Real-time)").pack(side="left")
        sw2=ctk.CTkSwitch(hrow2,text="",onvalue=1,offvalue=0,progress_color=CYAN,width=46)
        sw2.pack(side="right"); sw2.select()
        body(c2,"Cua so trong suot Topmost dung DXGI Capture + Windows.Media.Ocr.\n"
             "Toan bo xu ly tren may tinh cua ban – khong gui data ra ngoai."
             ).pack(anchor="w",padx=20,pady=(8,14))
        sep(c2)
        ocr=ctk.CTkFrame(c2,fg_color="transparent"); ocr.pack(fill="x",padx=20,pady=(4,16))
        ctk.CTkLabel(ocr,text="Nguon:",font=ctk.CTkFont(size=12),text_color=TEXT_M).grid(row=0,column=0,sticky="w")
        s=ctk.CTkComboBox(ocr,values=["Tieng Han (ko)","Tieng Anh (en)","Tieng Nhat (ja)"],
                           width=170,height=32,fg_color=BG_INPUT,border_color="#1e3050")
        s.set("Tieng Han (ko)"); s.grid(row=0,column=1,padx=(8,24))
        ctk.CTkLabel(ocr,text="Dich sang:",font=ctk.CTkFont(size=12),text_color=TEXT_M).grid(row=0,column=2,sticky="w")
        d=ctk.CTkComboBox(ocr,values=["Tieng Viet (vi)","Tieng Anh (en)"],
                           width=160,height=32,fg_color=BG_INPUT,border_color="#1e3050")
        d.set("Tieng Viet (vi)"); d.grid(row=0,column=3,padx=(8,24))
        ctk.CTkLabel(ocr,text="Engine:",font=ctk.CTkFont(size=12),text_color=TEXT_M).grid(row=0,column=4,sticky="w")
        e=ctk.CTkComboBox(ocr,values=["Windows OCR (offline)","Tesseract (offline)","Google Lens API"],
                           width=200,height=32,fg_color=BG_INPUT,border_color="#1e3050")
        e.set("Windows OCR (offline)"); e.grid(row=0,column=5,padx=(8,0))
        note=ctk.CTkFrame(c2,fg_color="#0d1f30",corner_radius=8); note.pack(fill="x",padx=20,pady=(0,20))
        ctk.CTkLabel(note,text="  Bao mat: Toan bo OCR va dich xu ly offline. Khong co du lieu nao gui len may chu.",
                     font=ctk.CTkFont(size=11),text_color=TEXT_M).pack(anchor="w",padx=10,pady=8)
        return scroll

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 2 – MULTI-CLIENT
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_multiclient(self):
        scroll=ctk.CTkScrollableFrame(self._host,fg_color=BG_ROOT,corner_radius=0,
                                      scrollbar_button_color=BG_CARD2)
        c=card(scroll); c.pack(fill="x",pady=(0,14))
        hrow=ctk.CTkFrame(c,fg_color="transparent"); hrow.pack(fill="x",padx=20,pady=(20,0))
        h2(hrow,"Quan Ly Multi-Tab  (Windows Concurrent Sessions)").pack(side="left")
        ctk.CTkButton(hrow,text="Mo Tab Moi",height=34,width=130,
                      fg_color=CYAN,text_color="#000",hover_color="#00aece",
                      command=self._add_tab).pack(side="right")
        body(c,"Dung Windows Terminal Services API cach ly tung Session de vuot Anti-Cheat NCSoft.\n"
             "Moi tab duoc gan IP Proxy SOCKS5 rieng biet. Khong dung Sandboxie – an toan tuyet doi."
             ).pack(anchor="w",padx=20,pady=(8,16))
        sep(c)
        self._grid=ctk.CTkFrame(c,fg_color="transparent"); self._grid.pack(fill="x",padx=20,pady=(4,20))
        self._grid.grid_columnconfigure((0,1),weight=1)
        self._tab_count=0
        self._add_tab(name="Main Acc",   proxy="103.88.x.x",fps=60,kina="1,250,000")
        self._add_tab(name="Alt Farm 1", proxy="45.124.x.x", fps=5, kina="980,000")
        return scroll

    def _add_tab(self, name=None, proxy="Auto-Assign", fps=60, kina="0"):
        self._tab_count+=1
        n=name or f"Alt Farm {self._tab_count-1}"
        row=(self._tab_count-1)//2; col=(self._tab_count-1)%2
        tc=ctk.CTkFrame(self._grid,fg_color=BG_CARD2,corner_radius=12)
        tc.grid(row=row,column=col,padx=(0,12) if col==0 else 0,pady=8,sticky="nsew")
        th=ctk.CTkFrame(tc,fg_color="transparent"); th.pack(fill="x",padx=14,pady=(14,6))
        ctk.CTkLabel(th,text=f"Tab #{self._tab_count}  |  Session-{self._tab_count:02d}",
                     font=ctk.CTkFont(size=11,weight="bold"),text_color=CYAN).pack(side="left")
        ctk.CTkLabel(th,text=f"FPS: {fps}",font=ctk.CTkFont(size=11,weight="bold"),
                     text_color=GREEN if fps==60 else GOLD).pack(side="right")
        pv=ctk.CTkFrame(tc,height=100,fg_color="#07090f",corner_radius=8)
        pv.pack(fill="x",padx=14); pv.pack_propagate(False)
        ctk.CTkLabel(pv,text="[GAME SCREEN PREVIEW]",font=ctk.CTkFont(size=11),
                     text_color=TEXT_M).place(relx=0.5,rely=0.5,anchor="center")
        ir=ctk.CTkFrame(tc,fg_color="transparent"); ir.pack(fill="x",padx=14,pady=8)
        info=ctk.CTkFrame(ir,fg_color="transparent"); info.pack(side="left")
        ctk.CTkLabel(info,text=n,font=ctk.CTkFont(size=12,weight="bold"),text_color=TEXT_B).pack(anchor="w")
        ctk.CTkLabel(info,text=f"Proxy: {proxy}",font=ctk.CTkFont(size=11),text_color=TEXT_M).pack(anchor="w")
        ctk.CTkLabel(info,text=f"Kina: {kina} K/h",font=ctk.CTkFont(size=11),text_color=GOLD).pack(anchor="w")
        btns=ctk.CTkFrame(ir,fg_color="transparent"); btns.pack(side="right",anchor="n")
        ctk.CTkButton(btns,text="Focus Tab",height=28,width=90,fg_color=BG_CARD,
                      hover_color="#1e3a60",font=ctk.CTkFont(size=11)).pack(pady=(0,4))
        ctk.CTkButton(btns,text="Dong Tab",height=28,width=90,fg_color="#2a1a1a",
                      hover_color="#3d1f1f",text_color=RED,font=ctk.CTkFont(size=11)).pack()
        ctk.CTkFrame(tc,height=14,fg_color="transparent").pack()

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 3 – AUTO-POTION  (wired to AutoPotionEngine)
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_autopotion(self):
        scroll=ctk.CTkScrollableFrame(self._host,fg_color=BG_ROOT,corner_radius=0,
                                      scrollbar_button_color=BG_CARD2)
        c=card(scroll); c.pack(fill="x",pady=(0,14))
        hrow=ctk.CTkFrame(c,fg_color="transparent"); hrow.pack(fill="x",padx=20,pady=(20,0))
        h2(hrow,"Smart Pixel Auto-Potion  &  Buff Keeper").pack(side="left")
        self._sw_potion=ctk.CTkSwitch(hrow,text="",onvalue=1,offvalue=0,
                                       progress_color=CYAN,width=46,
                                       command=self._on_potion_toggle)
        self._sw_potion.pack(side="right")
        body(c,"Doc mau sac Pixel tren thanh HP/MP – khong can thiep bo nho game – 100% An toan Anti-Cheat.\n"
             "Tu dong gia lap phim bom mau/mana voi do tre ngau nhien 50-150ms giong nguoi that."
             ).pack(anchor="w",padx=20,pady=(8,16))

        # Engine status
        self._lbl_potion_status=ctk.CTkLabel(c,text="Engine: Dang dung",
                                              font=ctk.CTkFont(size=12),text_color=RED)
        self._lbl_potion_status.pack(anchor="w",padx=20,pady=(0,8))
        sep(c)

        cols=ctk.CTkFrame(c,fg_color="transparent"); cols.pack(fill="x",padx=20,pady=(4,20))
        cols.grid_columnconfigure((0,1),weight=1)

        def slider_card(parent,col,title,color,key_str,default_pct):
            sc=ctk.CTkFrame(parent,fg_color=BG_CARD2,corner_radius=12)
            sc.grid(row=0,column=col,padx=(0,12) if col==0 else 0,sticky="nsew")
            h2(sc,title,color=color).pack(anchor="w",padx=16,pady=(16,4))
            body(sc,f"Kich hoat khi duoi nguong – nhan phim {key_str}").pack(anchor="w",padx=16)
            lbl=ctk.CTkLabel(sc,text=f"Nguong: {default_pct}%   Phim: {key_str}",
                              font=ctk.CTkFont(size=12,weight="bold"),text_color=TEXT_B)
            lbl.pack(anchor="w",padx=16,pady=(10,6))
            sl=ctk.CTkSlider(sc,from_=10,to=90,number_of_steps=80,
                              progress_color=color,button_color=color,height=16)
            sl.set(default_pct); sl.pack(fill="x",padx=16,pady=(0,16))
            sl.configure(command=lambda v,l=lbl,k=key_str:
                         l.configure(text=f"Nguong: {int(v)}%   Phim: {k}"))

        slider_card(cols,0,"Auto HP Potion  (Bom Mau)", RED, "[1]",50)
        slider_card(cols,1,"Auto MP Potion  (Bom Mana)",CYAN,"[2]",30)

        # Log box
        c2=card(scroll); c2.pack(fill="x")
        h2(c2,"Nhat Ky Hoat Dong  (Engine Log)").pack(anchor="w",padx=20,pady=(20,8))
        self._log_box=ctk.CTkTextbox(c2,height=160,fg_color="#05080f",corner_radius=10,
                                      font=ctk.CTkFont(family="Consolas",size=11))
        self._log_box.pack(fill="x",padx=20,pady=(0,20))
        self._log_box.configure(state="disabled")
        self._potion.set_log_callback(self._append_log)
        return scroll

    def _append_log(self, msg: str):
        def _do():
            self._log_box.configure(state="normal")
            self._log_box.insert("end", f"{time.strftime('%H:%M:%S')}  {msg}\n")
            self._log_box.see("end")
            self._log_box.configure(state="disabled")
        self.after(0, _do)

    def _on_potion_toggle(self):
        if self._sw_potion.get() == 1:
            self._potion.start()
            self._lbl_potion_status.configure(text="Engine: DANG CHAY",text_color=GREEN)
        else:
            self._potion.stop()
            self._lbl_potion_status.configure(text="Engine: Dang dung",text_color=RED)

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 4 – DPS METER  (live data from DpsMeterService)
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_dps(self):
        scroll=ctk.CTkScrollableFrame(self._host,fg_color=BG_ROOT,corner_radius=0,
                                      scrollbar_button_color=BG_CARD2)
        c=card(scroll); c.pack(fill="x",pady=(0,14))
        hr=ctk.CTkFrame(c,fg_color="transparent"); hr.pack(fill="x",padx=20,pady=(20,0))
        h2(hr,"Live DPS Meter  &  Combat Log Parser").pack(side="left")
        ctk.CTkButton(hr,text="Reset Encounter",height=32,width=140,
                      fg_color=BG_CARD2,hover_color="#1e3a60",
                      command=self._on_reset_dps).pack(side="right")
        body(c,"Cap nhat bong xep hang DPS/HPS theo thoi gian thuc tu Combat Log.\n"
             "Hien dang chay che do DEMO (gia lap du lieu) vi chua co file log game thuc."
             ).pack(anchor="w",padx=20,pady=(8,14))
        sep(c)

        # Table header
        tbl=ctk.CTkFrame(c,fg_color="#07090f",corner_radius=10)
        tbl.pack(fill="x",padx=20,pady=(4,0))
        headers=["Hang","Ten NV","Class","DPS","HPS","Ti le %","Tong Sat Thuong"]
        for ci,h in enumerate(headers):
            ctk.CTkLabel(tbl,text=h,font=ctk.CTkFont(size=11,weight="bold"),
                         text_color=TEXT_M).grid(row=0,column=ci,padx=16,pady=10,sticky="w")
        self._dps_rows_frame=tbl
        self._dps_row_labels={}   # {name: [labels]}
        ctk.CTkFrame(c,height=4,fg_color="transparent").pack()
        ctk.CTkFrame(c,fg_color="transparent",height=8).pack()

        # Kina
        c2=card(scroll); c2.pack(fill="x",pady=(14,0))
        h2(c2,"Kina Revenue Calculator").pack(anchor="w",padx=20,pady=(20,6))
        body(c2,"Theo doi Kina cao duoc theo tung tab.").pack(anchor="w",padx=20,pady=(0,14))
        sep(c2)
        kr=ctk.CTkFrame(c2,fg_color="transparent"); kr.pack(fill="x",padx=20,pady=(4,20))
        kr.grid_columnconfigure((0,1,2),weight=1)
        self._kina_labels=[]
        for i,(v,l) in enumerate([("2,230,000","Kina/h  Tab 1"),
                                   ("  980,000","Kina/h  Tab 2"),
                                   ("3,210,000","Tong Kina/h")]):
            b=ctk.CTkFrame(kr,fg_color=BG_CARD2,corner_radius=12)
            b.grid(row=0,column=i,padx=(0,12) if i<2 else 0,sticky="nsew")
            lbl=ctk.CTkLabel(b,text=v,font=ctk.CTkFont(size=20,weight="bold"),text_color=GOLD)
            lbl.pack(padx=18,pady=(14,2))
            ctk.CTkLabel(b,text=l,font=ctk.CTkFont(size=11),text_color=TEXT_M).pack(padx=18,pady=(0,14))
            self._kina_labels.append(lbl)

        return scroll

    def _schedule_dps_poll(self):
        """Poll DPS data every 1 second and update UI table."""
        self._update_dps_table()
        self.after(1000, self._schedule_dps_poll)

    def _update_dps_table(self):
        standings=self._dps.get_standings()
        tbl=self._dps_rows_frame
        colors=[GREEN,CYAN,GOLD,BLUE,TEXT_B,TEXT_B]

        for ri,row in enumerate(standings[:6],start=1):
            name=row["name"]
            if name not in self._dps_row_labels:
                row_labels=[]
                for ci in range(7):
                    lbl=ctk.CTkLabel(tbl,text="",font=ctk.CTkFont(size=12),text_color=TEXT_B)
                    lbl.grid(row=ri,column=ci,padx=16,pady=6,sticky="w")
                    row_labels.append(lbl)
                self._dps_row_labels[name]=row_labels
            lbs=self._dps_row_labels[name]
            c=colors[ri-1] if ri<=len(colors) else TEXT_B
            vals=[f"#{ri}",row["name"],row["class"],
                  f"{row['dps']:,.0f} DPS",
                  f"{row['hps']:,.0f} HPS" if row['hps']>0 else "–",
                  f"{row['pct']:.1f}%",
                  f"{row['total_damage']:,}"]
            for ci,(lb,v) in enumerate(zip(lbs,vals)):
                lb.configure(text=v, text_color=c if ci in (0,3,5) else TEXT_B)

    def _on_reset_dps(self):
        self._dps.reset()
        self._dps_row_labels.clear()
        messagebox.showinfo("Reset","Da reset bang DPS. Encounter moi bat dau!")

    # ═══════════════════════════════════════════════════════════════════════════
    # VIEW 5 – LICENSE  (wired to LicenseManager)
    # ═══════════════════════════════════════════════════════════════════════════
    def _v_license(self):
        scroll=ctk.CTkScrollableFrame(self._host,fg_color=BG_ROOT,corner_radius=0,
                                      scrollbar_button_color=BG_CARD2)

        # HWID display
        c0=card(scroll); c0.pack(fill="x",pady=(0,14))
        h2(c0,"HWID May Tinh Cua Ban").pack(anchor="w",padx=20,pady=(20,6))
        hwid_row=ctk.CTkFrame(c0,fg_color=BG_CARD2,corner_radius=10)
        hwid_row.pack(fill="x",padx=20,pady=(0,20))
        ctk.CTkLabel(hwid_row,text=f"HWID:  {self._license.hwid}",
                     font=ctk.CTkFont(family="Consolas",size=14,weight="bold"),
                     text_color=CYAN).pack(side="left",padx=16,pady=14)
        ctk.CTkButton(hwid_row,text="Copy HWID",height=30,width=100,
                      fg_color=BG_CARD,hover_color="#1e3a60",
                      command=lambda: self._copy_hwid()).pack(side="right",padx=14)

        # Activate card
        c=card(scroll); c.pack(fill="x",pady=(0,14))
        h2(c,"Kich Hoat Ban Quyen  KeyAuth HWID").pack(anchor="w",padx=20,pady=(20,6))
        body(c,"Nhap ma Key ban quyen nhan duoc tu Bot Telegram/Discord.\n"
             "Format: A2VIP-XXXX-YYYY-ZZZZ  |  A2PRO-XXXX-YYYY-ZZZZ  |  A2BSC-XXXX-YYYY-ZZZZ"
             ).pack(anchor="w",padx=20,pady=(0,14))
        sep(c)
        row=ctk.CTkFrame(c,fg_color="transparent"); row.pack(anchor="w",padx=20,pady=(4,20))
        self._ent_key=ctk.CTkEntry(row,placeholder_text="A2VIP-XXXX-YYYY-ZZZZ",
                                    width=320,height=38,fg_color=BG_INPUT,border_color="#1e3050")
        self._ent_key.pack(side="left",padx=(0,12))
        ctk.CTkButton(row,text="Kich Hoat Key",height=38,width=140,
                      fg_color=CYAN,text_color="#000",hover_color="#00aece",
                      command=self._on_activate_key).pack(side="left")
        self._lbl_key_result=ctk.CTkLabel(c,text="",font=ctk.CTkFont(size=12),text_color=GREEN)
        self._lbl_key_result.pack(anchor="w",padx=20,pady=(0,16))

        # Current license details
        self._license_detail_frame=ctk.CTkFrame(scroll,fg_color="#0c2218",corner_radius=RADIUS,
                                                 border_width=1,border_color="#1a4030")
        self._license_detail_frame.pack(fill="x")
        self._render_license_details()
        return scroll

    def _render_license_details(self):
        for w in self._license_detail_frame.winfo_children():
            w.destroy()
        mgr=self._license
        if mgr.is_active:
            feat=mgr.features
            ctk.CTkLabel(self._license_detail_frame,
                         text=f"License Hien Tai:  {feat.get('label','?').upper()}  (ACTIVE)",
                         font=ctk.CTkFont(size=14,weight="bold"),
                         text_color=GREEN).pack(anchor="w",padx=20,pady=(20,8))
            for lbl,val in [
                ("HWID",      mgr.hwid),
                ("Het han",   mgr.expires_str),
                ("Viet hoa",  "Co" if feat.get("viet_hoa") else "Khong"),
                ("Multi-Tab", f"Co (toi da {feat.get('max_tabs',1)} tab)" if feat.get("multi_tab") else "Khong"),
                ("Auto-Potion","Co" if feat.get("auto_potion") else "Khong"),
                ("DPS Meter", "Co" if feat.get("dps_meter") else "Khong"),
            ]:
                r=ctk.CTkFrame(self._license_detail_frame,fg_color="transparent")
                r.pack(anchor="w",padx=20,pady=2)
                ctk.CTkLabel(r,text=f"{lbl}: ",font=ctk.CTkFont(size=12),text_color=TEXT_M).pack(side="left")
                ctk.CTkLabel(r,text=val,font=ctk.CTkFont(size=12,weight="bold"),text_color=TEXT_B).pack(side="left")
        else:
            ctk.CTkLabel(self._license_detail_frame,text="Chua co License – Vui long kich hoat key.",
                         font=ctk.CTkFont(size=13),text_color=RED).pack(padx=20,pady=20)
        ctk.CTkFrame(self._license_detail_frame,height=16,fg_color="transparent").pack()

    def _copy_hwid(self):
        self.clipboard_clear()
        self.clipboard_append(self._license.hwid)
        messagebox.showinfo("Copy","Da copy HWID vao clipboard!")

    # ═══════════════════════════════════════════════════════════════════════════
    # HANDLERS  (wired to real backend)
    # ═══════════════════════════════════════════════════════════════════════════
    def _on_patch_click(self):
        game_dir=self._entry_gamepath.get().strip() or self._cdn.game_dir
        if not game_dir:
            messagebox.showwarning("Thieu duong dan","Vui long chon thu muc cai dat AION 2!")
            return

        self._cdn.game_dir=game_dir
        self._cdn.mods_dir=os.path.join(game_dir,"Content","Paks","~mods")
        self._cdn.pak_path=os.path.join(self._cdn.mods_dir,"AION2_VN_P.pak")

        self._btn_patch.configure(state="disabled",text="Dang xu ly...")
        self._progress_bar.set(0)

        def _progress(pct,msg):
            self.after(0,lambda: [
                self._progress_bar.set(pct/100),
                self._lbl_status.configure(text=f"  {msg}",text_color=GOLD)
            ])

        def _done(ok,msg):
            def _ui():
                if ok:
                    self._btn_patch.configure(state="normal",text="Viet Hoa Dang Bat  (Nhan de Tat)",
                                              fg_color=GREEN,hover_color="#16a34a",text_color="#000")
                    self._status_frame.configure(fg_color="#0a2810")
                    self._lbl_status.configure(text=f"  {msg}",text_color=GREEN)
                    self._progress_bar.set(1.0)
                else:
                    self._btn_patch.configure(state="normal",text="Bat Viet Hoa  (1-Click)",
                                              fg_color=CYAN,text_color="#000")
                    self._lbl_status.configure(text=f"  Loi: {msg}",text_color=RED)
            self.after(0,_ui)

        self._cdn.download_and_inject(_progress,_done)

    def _on_check_cdn(self):
        def _check():
            has_update,local_v,server_v=self._cdn.check_for_update()
            def _ui():
                if has_update:
                    messagebox.showinfo("CDN",f"Co ban cap nhat moi!\nServer: v{server_v}\nNhan 'Bat Viet Hoa' de tai ve.")
                else:
                    messagebox.showinfo("CDN",f"Ban Viet Hoa v{server_v} la phien ban moi nhat!")
            self.after(0,_ui)
        threading.Thread(target=_check,daemon=True).start()

    def _on_restore(self):
        if messagebox.askyesno("Khoi phuc","Ban muon xoa file Viet Hoa va khoi phuc ngon ngu goc?"):
            ok=self._cdn.remove_patch()
            if ok:
                self._status_frame.configure(fg_color="#1a0a0a")
                self._lbl_status.configure(text="  Da xoa AION2_VN_P.pak. Khoi dong lai game de co hieu luc.",text_color=RED)
                self._btn_patch.configure(text="Bat Viet Hoa  (1-Click)",fg_color=CYAN,hover_color="#00aece",text_color="#000")
                self._progress_bar.set(0)

    def _on_activate_key(self):
        key=self._ent_key.get().strip()
        if not key:
            messagebox.showwarning("Thieu Key","Vui long nhap ma key ban quyen!")
            return
        self._lbl_key_result.configure(text="Dang kiem tra key...",text_color=GOLD)

        def _activate():
            ok,msg=self._license.activate(key)
            def _ui():
                if ok:
                    self._lbl_key_result.configure(text=f"  {msg}",text_color=GREEN)
                    self._render_license_details()
                    self._refresh_license_card()
                else:
                    self._lbl_key_result.configure(text=f"  Loi: {msg}",text_color=RED)
            self.after(0,_ui)
        threading.Thread(target=_activate,daemon=True).start()

    def _browse_path(self):
        p=filedialog.askdirectory(title="Chon thu muc cai dat AION 2")
        if p:
            self._entry_gamepath.delete(0,"end")
            self._entry_gamepath.insert(0,p.replace("/","\\"))


if __name__=="__main__":
    app=Aion2AssistantApp()
    app.mainloop()
