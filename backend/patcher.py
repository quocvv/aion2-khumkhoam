"""
UNREAL ENGINE 5 NATIVE LOCALIZATION PATCHER SERVICE
Path: backend/patcher.py
Description: Manages UE5 .locres extraction, Vietnamese Pak file injection (~mods folder), and Hash integrity checking.
"""

import os
import shutil
import hashlib
from pathlib import Path

class UE5LocResPatcher:
    def __init__(self, game_dir=None):
        self.game_dir = game_dir or r"C:\NCSoft\AION2"
        self.mods_dir = os.path.join(self.game_dir, "Content", "Paks", "~mods")
        self.patch_filename = "AION2_VN_P.pak"
        self.patch_filepath = os.path.join(self.mods_dir, self.patch_filename)

    def verify_game_directory(self, custom_path=None):
        """Verifies if the target directory contains valid Unreal Engine 5 structure."""
        target = custom_path or self.game_dir
        paks_dir = os.path.join(target, "Content", "Paks")
        return os.path.exists(paks_dir)

    def inject_vietnamese_pak(self, source_pak_path):
        """Injects the Vietnamese Pak patch file into Content/Paks/~mods/ folder."""
        if not os.path.exists(self.mods_dir):
            os.makedirs(self.mods_dir, exist_ok=True)
            print(f"[+] Created mods directory: {self.mods_dir}")

        if os.path.exists(source_pak_path):
            shutil.copy2(source_pak_path, self.patch_filepath)
            print(f"[SUCCESS] Native Vietnamese Pak injected into: {self.patch_filepath}")
            return True
        else:
            print(f"[ERROR] Source pak file not found: {source_pak_path}")
            return False

    def remove_vietnamese_pak(self):
        """Removes the mod pak to restore original game language."""
        if os.path.exists(self.patch_filepath):
            os.remove(self.patch_filepath)
            print(f"[+] Removed native patch file: {self.patch_filepath}")
            return True
        return False

    def calculate_file_hash(self, filepath):
        """Calculates SHA256 hash for CDN version comparison."""
        if not os.path.exists(filepath):
            return None
        sha256_hash = hashlib.sha256()
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

if __name__ == "__main__":
    print("Testing UE5LocResPatcher Service...")
    patcher = UE5LocResPatcher(r"C:\TestGameDir")
    print(f"Mod path target: {patcher.mods_dir}")
