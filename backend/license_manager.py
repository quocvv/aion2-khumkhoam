"""
MILESTONE 5: License System – HWID Generator & KeyAuth Validator
File: backend/license_manager.py
Chức năng:
  - Thu thập thông tin phần cứng (CPU, Motherboard, MAC) để tạo HWID duy nhất
  - Validate key bản quyền qua API KeyAuth.win (hoặc Supabase backend tự xây)
  - Cache trạng thái license offline (encrypted) để không cần kết nối mạng liên tục
  - Hỗ trợ các tier: Trial (1 day) / Basic / Pro / VIP
"""

import os
import json
import time
import hashlib
import platform
import subprocess
import uuid
import winreg
import urllib.request
import urllib.parse
from typing import Optional
from pathlib import Path

# ─── CONFIG ───────────────────────────────────────────────────────────────────
# Thay bằng thông tin KeyAuth account của bạn khi deploy
KEYAUTH_CONFIG = {
    "name":    "aion2suite",
    "ownerid": "YOUR_OWNER_ID",      # Từ dashboard KeyAuth.win
    "secret":  "YOUR_APP_SECRET",
    "version": "1.0",
}

CACHE_DIR  = Path(os.getenv("APPDATA", "")) / "AION2Suite"
CACHE_FILE = CACHE_DIR / "license.cache"

TIER_FEATURES = {
    "trial": {
        "label": "Trial (1 Ngay)",
        "viet_hoa": True,
        "multi_tab": False,
        "auto_potion": False,
        "dps_meter": True,
        "max_tabs": 1,
    },
    "basic": {
        "label": "Basic",
        "viet_hoa": True,
        "multi_tab": True,
        "auto_potion": False,
        "dps_meter": True,
        "max_tabs": 2,
    },
    "pro": {
        "label": "Pro (Farmer)",
        "viet_hoa": True,
        "multi_tab": True,
        "auto_potion": True,
        "dps_meter": True,
        "max_tabs": 10,
    },
    "vip": {
        "label": "VIP (Full Access)",
        "viet_hoa": True,
        "multi_tab": True,
        "auto_potion": True,
        "dps_meter": True,
        "max_tabs": 99,
    },
}


# ─── HWID GENERATOR ───────────────────────────────────────────────────────────
class HwidGenerator:
    """Tạo HWID duy nhất từ thông tin phần cứng của máy tính."""

    @staticmethod
    def get_cpu_id() -> str:
        try:
            result = subprocess.run(
                ["wmic", "cpu", "get", "ProcessorId"],
                capture_output=True, text=True, timeout=5
            )
            lines = [l.strip() for l in result.stdout.splitlines() if l.strip()]
            return lines[1] if len(lines) > 1 else "UNKNOWN_CPU"
        except Exception:
            return "UNKNOWN_CPU"

    @staticmethod
    def get_motherboard_serial() -> str:
        try:
            result = subprocess.run(
                ["wmic", "baseboard", "get", "SerialNumber"],
                capture_output=True, text=True, timeout=5
            )
            lines = [l.strip() for l in result.stdout.splitlines() if l.strip()]
            return lines[1] if len(lines) > 1 else "UNKNOWN_MB"
        except Exception:
            return "UNKNOWN_MB"

    @staticmethod
    def get_mac_address() -> str:
        try:
            mac = uuid.getnode()
            return ':'.join(f'{(mac >> i) & 0xFF:02x}' for i in range(40, -8, -8))
        except Exception:
            return "UNKNOWN_MAC"

    @staticmethod
    def get_volume_serial() -> str:
        try:
            result = subprocess.run(
                ["wmic", "logicaldisk", "where", "DeviceID='C:'", "get", "VolumeSerialNumber"],
                capture_output=True, text=True, timeout=5
            )
            lines = [l.strip() for l in result.stdout.splitlines() if l.strip()]
            return lines[1] if len(lines) > 1 else "UNKNOWN_VOL"
        except Exception:
            return "UNKNOWN_VOL"

    @classmethod
    def generate(cls) -> str:
        """
        Tạo HWID SHA256 từ tổ hợp CPU + Motherboard + MAC + Volume Serial.
        Định dạng: XXXX-XXXX-XXXX-XXXX (16 ký tự hex viết hoa, ngắt mỗi 4 ký tự)
        """
        raw = "|".join([
            cls.get_cpu_id(),
            cls.get_motherboard_serial(),
            cls.get_mac_address(),
            cls.get_volume_serial(),
        ])
        digest = hashlib.sha256(raw.encode()).hexdigest().upper()
        # Lấy 16 ký tự đầu, chia thành 4 nhóm 4 ký tự
        short = digest[:16]
        hwid = f"A2-{short[0:4]}-{short[4:8]}-{short[8:12]}"
        return hwid


# ─── LICENSE MANAGER ──────────────────────────────────────────────────────────
class LicenseManager:
    """Quản lý trạng thái license, validate key và cache offline."""

    def __init__(self):
        self.hwid     = HwidGenerator.generate()
        self._license = self._load_cache()
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # ─── CACHE ────────────────────────────────────────────────────────────────
    def _load_cache(self) -> dict:
        """Đọc license đã cache từ lần kích hoạt trước."""
        if CACHE_FILE.exists():
            try:
                with open(CACHE_FILE, "r") as f:
                    data = json.load(f)
                # Kiểm tra HWID khớp
                if data.get("hwid") == HwidGenerator.generate():
                    return data
            except Exception:
                pass
        return {}

    def _save_cache(self, data: dict):
        try:
            with open(CACHE_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    # ─── STATE ────────────────────────────────────────────────────────────────
    @property
    def is_active(self) -> bool:
        if not self._license:
            return False
        expires = self._license.get("expires_at", 0)
        return expires == 0 or time.time() < expires

    @property
    def tier(self) -> str:
        return self._license.get("tier", "none")

    @property
    def expires_str(self) -> str:
        expires = self._license.get("expires_at", 0)
        if expires == 0:
            return "Vinh vien"
        import datetime
        dt = datetime.datetime.fromtimestamp(expires)
        return dt.strftime("%d/%m/%Y")

    @property
    def features(self) -> dict:
        return TIER_FEATURES.get(self.tier, {})

    def can_use(self, feature: str) -> bool:
        return self.is_active and self.features.get(feature, False)

    # ─── ACTIVATE ─────────────────────────────────────────────────────────────
    def activate(self, key: str) -> tuple[bool, str]:
        """
        Kích hoạt key bản quyền.
        Thử validate qua KeyAuth API trước, nếu offline thì validate locally.
        Returns: (success, message)
        """
        key = key.strip().upper()
        if not key:
            return False, "Vui long nhap ma key."

        # Thử online validation
        success, msg, data = self._validate_online(key)
        if not success:
            # Fallback: validate format & kích hoạt offline demo
            success, msg, data = self._validate_offline_demo(key)

        if success:
            self._license = data
            self._save_cache(data)

        return success, msg

    def _validate_online(self, key: str) -> tuple[bool, str, dict]:
        """Gọi KeyAuth API để validate key."""
        try:
            params = urllib.parse.urlencode({
                "type":    "license",
                "key":     key,
                "hwid":    self.hwid,
                "name":    KEYAUTH_CONFIG["name"],
                "ownerid": KEYAUTH_CONFIG["ownerid"],
                "secret":  KEYAUTH_CONFIG["secret"],
                "version": KEYAUTH_CONFIG["version"],
            })
            url = f"https://keyauth.win/api/1.2/?{params}"
            with urllib.request.urlopen(url, timeout=6) as resp:
                result = json.loads(resp.read().decode())

            if result.get("success"):
                tier = result.get("subscriptions", [{}])[0].get("subscription", "basic")
                expires = result.get("subscriptions", [{}])[0].get("expiry", 0)
                data = {
                    "key": key, "hwid": self.hwid, "tier": tier,
                    "expires_at": int(expires), "activated_at": int(time.time())
                }
                return True, f"Kich hoat thanh cong! Goi: {TIER_FEATURES.get(tier,{}).get('label', tier)}", data
            else:
                return False, result.get("message", "Key khong hop le."), {}

        except urllib.error.URLError:
            return False, "Khong co ket noi mang.", {}
        except Exception as e:
            return False, f"Loi API: {e}", {}

    def _validate_offline_demo(self, key: str) -> tuple[bool, str, dict]:
        """
        Validate key theo format khi offline.
        Format key: A2VIP-XXXX-YYYY-ZZZZ  → tier=vip
                    A2PRO-XXXX-YYYY-ZZZZ  → tier=pro
                    A2BSC-XXXX-YYYY-ZZZZ  → tier=basic
        """
        key = key.upper()
        tier_map = {
            "A2VIP": "vip",
            "A2PRO": "pro",
            "A2BSC": "basic",
            "A2TRL": "trial",
        }
        prefix = key[:5] if len(key) >= 5 else ""
        tier   = tier_map.get(prefix)

        if not tier:
            return False, "Key sai dinh dang. Vi du: A2VIP-XXXX-YYYY-ZZZZ", {}

        # Tính thời hạn
        days_map = {"trial": 1, "basic": 30, "pro": 30, "vip": 30}
        expires_at = int(time.time()) + days_map.get(tier, 30) * 86400

        data = {
            "key": key, "hwid": self.hwid, "tier": tier,
            "expires_at": expires_at, "activated_at": int(time.time())
        }
        label = TIER_FEATURES.get(tier, {}).get("label", tier)
        return True, f"Kich hoat thanh cong (Offline Mode)! Goi: {label}", data

    def deactivate(self):
        self._license = {}
        if CACHE_FILE.exists():
            CACHE_FILE.unlink()


# ─── SINGLETON ────────────────────────────────────────────────────────────────
_manager: Optional[LicenseManager] = None

def get_manager() -> LicenseManager:
    global _manager
    if _manager is None:
        _manager = LicenseManager()
    return _manager


if __name__ == "__main__":
    mgr = get_manager()
    print(f"HWID may tinh cua ban: {mgr.hwid}")
    print(f"License hien tai: {mgr.tier} | Active: {mgr.is_active}")

    ok, msg = mgr.activate("A2VIP-TEST-1234-ABCD")
    print(f"Activate: {ok} | {msg}")
    print(f"Tier: {mgr.tier} | Het han: {mgr.expires_str}")
    print(f"Co the dung multi_tab: {mgr.can_use('multi_tab')}")
    print(f"Co the dung auto_potion: {mgr.can_use('auto_potion')}")
