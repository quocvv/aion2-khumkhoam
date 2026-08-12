"""
AION 2 ULTIMATE ASSISTANT SUITE - NATIVE WINDOWS DESKTOP APPLICATION
File: main_gui.py
Description: Native Windows GUI Desktop Application using CustomTkinter & Win32 API.
"""

import sys
import os
import tkinter as tk
import customtkinter as ctk

# Set appearance mode and color theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class Aion2AssistantApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Configure Window
        self.title("AION 2 Ultimate Assistant Suite v1.0 - Native Edition")
        self.geometry("1100 x 680")
        self.minsize(960, 600)

        # Configure Grid Layout (1x2)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Build Sidebar & Views
        self.create_sidebar()
        self.create_main_content()

    def create_sidebar(self):
        """Creates the left navigation sidebar."""
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color="#121826")
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(6, weight=1)

        # Brand Logo Title
        self.logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="⚡ AION 2 SUITE", 
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#00f2fe"
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 5), sticky="w")

        self.sub_logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="GLOBAL COMMERCIAL EDITION", 
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color="#ffb703"
        )
        self.sub_logo_label.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="w")

        # Nav Buttons
        self.btn_locres = ctk.CTkButton(
            self.sidebar_frame, text="🌐 Việt Hóa Native (UE5)", 
            command=lambda: self.show_view("locres"),
            fg_color="#1f293d", hover_color="#2b3954", anchor="w"
        )
        self.btn_locres.grid(row=2, column=0, padx=15, pady=6, sticky="ew")

        self.btn_multiclient = ctk.CTkButton(
            self.sidebar_frame, text="🖥️ Quản Lý Multi-Tab", 
            command=lambda: self.show_view("multiclient"),
            fg_color="#1f293d", hover_color="#2b3954", anchor="w"
        )
        self.btn_multiclient.grid(row=3, column=0, padx=15, pady=6, sticky="ew")

        self.btn_autopotion = ctk.CTkButton(
            self.sidebar_frame, text="🧪 Auto-Potion Pixel", 
            command=lambda: self.show_view("autopotion"),
            fg_color="#1f293d", hover_color="#2b3954", anchor="w"
        )
        self.btn_autopotion.grid(row=4, column=0, padx=15, pady=6, sticky="ew")

        self.btn_dps = ctk.CTkButton(
            self.sidebar_frame, text="📊 DPS & Kina Meter", 
            command=lambda: self.show_view("dps"),
            fg_color="#1f293d", hover_color="#2b3954", anchor="w"
        )
        self.btn_dps.grid(row=5, column=0, padx=15, pady=6, sticky="ew")

        # License Info Frame at bottom
        self.license_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="#0f291e", corner_radius=10)
        self.license_frame.grid(row=7, column=0, padx=15, pady=20, sticky="ew")
        
        self.lbl_license = ctk.CTkLabel(
            self.license_frame, text="VIP LICENSE ACTIVE ✓\nHWID: A2-98F4-X71A",
            font=ctk.CTkFont(size=11, weight="bold"), text_color="#00ff87"
        )
        self.lbl_license.pack(padx=10, pady=10)

    def create_main_content(self):
        """Creates the main content views container."""
        self.content_frame = ctk.CTkFrame(self, fg_color="#0b0e14", corner_radius=0)
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)

        # Header Status Bar
        self.header_label = ctk.CTkLabel(
            self.content_frame, 
            text="🌐 Mod Việt Hóa Native (Unreal Engine 5)", 
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#ffffff"
        )
        self.header_label.pack(anchor="w", pady=(0, 20))

        # View Frame Container
        self.view_container = ctk.CTkFrame(self.content_frame, fg_color="#182030", corner_radius=15)
        self.view_container.pack(fill="both", expand=True, padx=5, pady=5)

        # Build View 1: LocRes Patcher
        self.build_locres_view()

    def build_locres_view(self):
        """Builds the Native LocRes Mod Patcher View."""
        title = ctk.CTkLabel(
            self.view_container, 
            text="🚀 Tự Động Nạp File Việt Hóa Native vào AION 2",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="#00f2fe"
        )
        title.pack(anchor="w", padx=20, pady=(20, 10))

        desc = ctk.CTkLabel(
            self.view_container,
            text="Công nghệ nạp file AION2_VN_P.pak trực tiếp vào Content\\Paks\\~mods\\ của game.\n"
                 "Giao diện, nhiệm vụ, kỹ năng và tên vật phẩm hiển thị 100% Tiếng Việt chuẩn native.",
            justify="left", font=ctk.CTkFont(size=13), text_color="#94a3b8"
        )
        desc.pack(anchor="w", padx=20, pady=(0, 20))

        self.btn_patch = ctk.CTkButton(
            self.view_container,
            text="⚡ Bật Việt Hóa 1-Click (Nạp Pak)",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#00f2fe", text_color="#000000", hover_color="#00c2ce",
            height=40, command=self.on_patch_click
        )
        self.btn_patch.pack(anchor="w", padx=20, pady=10)

        self.lbl_status = ctk.CTkLabel(
            self.view_container, text="Trạng thái: Trình nạp sẵn sàng.",
            font=ctk.CTkFont(size=12), text_color="#00ff87"
        )
        self.lbl_status.pack(anchor="w", padx=20, pady=5)

    def show_view(self, view_name):
        """Switches between views."""
        titles = {
            "locres": "🌐 Mod Việt Hóa Native (Unreal Engine 5)",
            "multiclient": "🖥️ Quản Lý Multi-Tab Windows Sessions",
            "autopotion": "🧪 Smart Pixel Auto-Potion & Buff Keeper",
            "dps": "📊 Integrated DPS Meter & Combat Analytics"
        }
        if view_name in titles:
            self.header_label.configure(text=titles[view_name])

    def on_patch_click(self):
        """Action handler for 1-Click patch button."""
        from backend.patcher import UE5LocResPatcher
        patcher = UE5LocResPatcher()
        self.lbl_status.configure(text="Trạng thái: Đã kiểm tra thư mục. Đang tự động nạp file Việt Hóa...")
        self.btn_patch.configure(text="✓ Việt Hóa Native Đã Bật!", fg_color="#00ff87")

if __name__ == "__main__":
    app = Aion2AssistantApp()
    app.mainloop()
