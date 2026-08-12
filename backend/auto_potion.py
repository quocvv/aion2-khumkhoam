"""
SMART PIXEL AUTO-POTION & BUFF ENGINE
Path: backend/auto_potion.py
Description: Reads screen pixels at HP/MP bar coordinates and simulates humanized keypresses (50-150ms delay) when thresholds are crossed.
"""

import time
import random

class PixelAutoPotionEngine:
    def __init__(self):
        self.enabled = False
        self.hp_threshold = 0.50 # 50%
        self.mp_threshold = 0.30 # 30%
        self.hp_key = '1'
        self.mp_key = '2'

    def read_pixel_color(self, x, y):
        """Reads RGB pixel color at target screen coordinate."""
        # Native Win32 GetPixel or Fast Memory Bitmap Processing
        return (255, 0, 0) # Red HP bar example

    def trigger_humanized_keypress(self, key):
        """Simulates key press with randomized human delay to prevent bot behavior detection."""
        delay = random.uniform(0.05, 0.15) # 50ms - 150ms
        time.sleep(delay)
        print(f"[ACTION] Triggered Key '{key}' after humanized delay {delay:.3f}s")
        return True

    def run_check_cycle(self, current_hp_percent, current_mp_percent):
        """Executes a single check cycle for HP and MP levels."""
        if not self.enabled:
            return

        if current_hp_percent < self.hp_threshold:
            print(f"[ALERT] HP Level Low ({current_hp_percent*100}% < {self.hp_threshold*100}%). Bơm máu!")
            self.trigger_humanized_keypress(self.hp_key)

        if current_mp_percent < self.mp_threshold:
            print(f"[ALERT] MP Level Low ({current_mp_percent*100}% < {self.mp_threshold*100}%). Bơm mana!")
            self.trigger_humanized_keypress(self.mp_key)

if __name__ == "__main__":
    print("Testing PixelAutoPotionEngine Service...")
    engine = PixelAutoPotionEngine()
    engine.enabled = True
    engine.run_check_cycle(0.40, 0.25)
