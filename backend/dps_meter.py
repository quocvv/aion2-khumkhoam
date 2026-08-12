"""
MILESTONE 4: DPS Meter & Combat Log Parser
File: backend/dps_meter.py
Chức năng:
  - Theo dõi (FileWatcher) file nhật ký trận đánh (Combat Log) của AION 2
  - Parse từng dòng log để trích xuất: Tên NV, Class, Sát thương, Hồi máu
  - Tính DPS/HPS rolling 10s cho từng người chơi trong Party/Raid
  - Cập nhật bảng xếp hạng thời gian thực qua callback
  - Tự động reset khi phát hiện encounter mới (boss/dungeon mới)
"""

import os
import re
import time
import threading
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Callable


# ─── DATA CLASSES ─────────────────────────────────────────────────────────────
@dataclass
class DamageEvent:
    timestamp: float
    actor: str        # Tên người gây sát thương
    target: str       # Tên mục tiêu
    skill: str        # Tên kỹ năng
    damage: int       # Lượng sát thương
    is_heal: bool     # True nếu là hồi máu (HPS)
    is_crit: bool     # True nếu là Critical hit


@dataclass
class PlayerStats:
    name: str
    player_class: str = "Unknown"
    total_damage: int = 0
    total_healing: int = 0
    hit_count: int = 0
    crit_count: int = 0
    # Buffer sự kiện 10 giây gần nhất để tính DPS rolling
    recent_events: deque = field(default_factory=lambda: deque())

    def dps(self, window_sec: float = 10.0) -> float:
        now = time.time()
        # Xóa sự kiện cũ hơn window
        while self.recent_events and (now - self.recent_events[0][0]) > window_sec:
            self.recent_events.popleft()
        dmg_in_window = sum(d for ts, d, h in self.recent_events if not h)
        return dmg_in_window / window_sec if window_sec > 0 else 0.0

    def hps(self, window_sec: float = 10.0) -> float:
        now = time.time()
        heal_in_window = sum(d for ts, d, h in self.recent_events if h)
        return heal_in_window / window_sec if window_sec > 0 else 0.0

    def add_event(self, damage: int, is_heal: bool):
        now = time.time()
        self.recent_events.append((now, damage, is_heal))
        if is_heal:
            self.total_healing += damage
        else:
            self.total_damage  += damage
        self.hit_count += 1


# ─── LOG PARSER ───────────────────────────────────────────────────────────────
# AION 2 combat log format (dựa theo Aion Classic format):
# [2026-09-30 14:22:31] [DAMAGE] PlayerOne(Assassin) -> BossName: 4521 (Crit) [Shadow Stab]
# [2026-09-30 14:22:32] [HEAL]   Healer(Cleric) -> Ally: 2100 [Holy Regen]
LOG_PATTERN_DAMAGE = re.compile(
    r"\[(?P<time>[\d\-: ]+)\]\s+\[DAMAGE\]\s+(?P<actor>\w+)"
    r"\((?P<cls>\w+)\)\s+->\s+\S+:\s+(?P<dmg>\d+)"
    r"(?:\s+\((?P<crit>Crit)\))?\s+\[(?P<skill>[^\]]+)\]"
)
LOG_PATTERN_HEAL = re.compile(
    r"\[(?P<time>[\d\-: ]+)\]\s+\[HEAL\]\s+(?P<actor>\w+)"
    r"\((?P<cls>\w+)\)\s+->\s+\S+:\s+(?P<heal>\d+)"
    r"\s+\[(?P<skill>[^\]]+)\]"
)


def parse_line(line: str) -> DamageEvent | None:
    """Phân tích 1 dòng combat log, trả về DamageEvent hoặc None."""
    # Thử parse DAMAGE
    m = LOG_PATTERN_DAMAGE.search(line)
    if m:
        return DamageEvent(
            timestamp=time.time(),
            actor=m.group("actor"),
            target="",
            skill=m.group("skill"),
            damage=int(m.group("dmg")),
            is_heal=False,
            is_crit=m.group("crit") == "Crit"
        )

    # Thử parse HEAL
    m = LOG_PATTERN_HEAL.search(line)
    if m:
        return DamageEvent(
            timestamp=time.time(),
            actor=m.group("actor"),
            target="",
            skill=m.group("skill"),
            damage=int(m.group("heal")),
            is_heal=True,
            is_crit=False
        )

    return None


# ─── DPS METER SERVICE ────────────────────────────────────────────────────────
class DpsMeterService:
    """
    Theo dõi file Combat Log và cung cấp bảng xếp hạng DPS/HPS thời gian thực.
    """

    def __init__(self, log_path: str = None):
        self.log_path   = log_path or self._find_combat_log()
        self.players: dict[str, PlayerStats] = {}
        self._running   = False
        self._thread    = None
        self._callbacks: list[Callable] = []   # Gọi khi dữ liệu thay đổi
        self.encounter_start = time.time()
        self.total_damage    = 0

    # ─── PATH ─────────────────────────────────────────────────────────────────
    def _find_combat_log(self) -> str | None:
        """Tìm file combat log tại các vị trí mặc định của AION 2 trên Windows."""
        candidates = [
            os.path.join(os.getenv("LOCALAPPDATA", ""), "NCSoft", "AION2", "CombatLog.txt"),
            r"C:\NCSoft\AION2\logs\CombatLog.txt",
            r"C:\NCSoft\AION2\CombatLog.txt",
        ]
        for p in candidates:
            if os.path.exists(p):
                return p
        return None

    # ─── SUBSCRIBE ────────────────────────────────────────────────────────────
    def on_update(self, callback: Callable):
        """Đăng ký callback được gọi mỗi khi bảng DPS thay đổi."""
        self._callbacks.append(callback)

    def _notify(self):
        standings = self.get_standings()
        for cb in self._callbacks:
            try:
                cb(standings)
            except Exception:
                pass

    # ─── STANDINGS ────────────────────────────────────────────────────────────
    def get_standings(self) -> list[dict]:
        """Trả về bảng xếp hạng DPS đã sắp xếp giảm dần."""
        now = time.time()
        elapsed = max(now - self.encounter_start, 1.0)
        rows = []
        for name, p in self.players.items():
            dps = p.total_damage / elapsed
            hps = p.total_healing / elapsed
            pct = (p.total_damage / self.total_damage * 100) if self.total_damage else 0
            rows.append({
                "name": name,
                "class": p.player_class,
                "dps": dps,
                "hps": hps,
                "total_damage": p.total_damage,
                "total_healing": p.total_healing,
                "pct": pct,
                "hits": p.hit_count,
                "crits": p.crit_count,
            })
        rows.sort(key=lambda x: x["dps"], reverse=True)
        return rows

    # ─── FILE WATCHER ─────────────────────────────────────────────────────────
    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()
        print(f"[DPS Meter] Bat dau theo doi: {self.log_path or 'Khong tim thay log'}")

    def stop(self):
        self._running = False

    def reset(self):
        """Reset bảng DPS (bắt đầu encounter mới)."""
        self.players.clear()
        self.total_damage    = 0
        self.encounter_start = time.time()
        self._notify()

    def _watch_loop(self):
        """Theo dõi file log, đọc dòng mới được thêm vào (tail -f style)."""
        if not self.log_path or not os.path.exists(self.log_path):
            print("[DPS Meter] Khong tim thay file Combat Log. Dang gia lap du lieu demo...")
            self._simulate_demo()
            return

        last_pos = os.path.getsize(self.log_path)
        while self._running:
            try:
                current_size = os.path.getsize(self.log_path)
                if current_size > last_pos:
                    with open(self.log_path, "r", encoding="utf-8", errors="ignore") as f:
                        f.seek(last_pos)
                        new_lines = f.readlines()
                    last_pos = current_size
                    for line in new_lines:
                        event = parse_line(line)
                        if event:
                            self._process_event(event)
            except Exception as e:
                print(f"[DPS Meter] Loi doc log: {e}")
            time.sleep(0.3)

    def _process_event(self, ev: DamageEvent):
        if ev.actor not in self.players:
            self.players[ev.actor] = PlayerStats(name=ev.actor)
        p = self.players[ev.actor]
        p.add_event(ev.damage, ev.is_heal)
        if ev.is_crit:
            p.crit_count += 1
        if not ev.is_heal:
            self.total_damage += ev.damage
        self._notify()

    def _simulate_demo(self):
        """Giả lập dữ liệu combat để demo UI khi chưa có game thật."""
        import random
        demo_players = [
            ("PlayerOne",  "Assassin",  (800, 1400)),
            ("MainMage",   "Sorcerer",  (600, 1100)),
            ("HealGod",    "Cleric",    (100, 300)),
            ("TankMaster", "Gladiator", (200, 500)),
        ]
        for name, cls, _ in demo_players:
            self.players[name] = PlayerStats(name=name, player_class=cls)

        while self._running:
            for name, _, dmg_range in demo_players:
                p = self.players[name]
                is_heal = (name == "HealGod" and random.random() < 0.7)
                dmg = random.randint(*dmg_range)
                p.add_event(dmg, is_heal)
                if not is_heal:
                    self.total_damage += dmg
            self._notify()
            time.sleep(0.8)


# ─── SINGLETON ────────────────────────────────────────────────────────────────
_meter = DpsMeterService()

def get_meter() -> DpsMeterService:
    return _meter


if __name__ == "__main__":
    meter = get_meter()
    meter.on_update(lambda rows: [
        print(f"  #{i+1} {r['name']:12s} | DPS: {r['dps']:8.0f} | {r['pct']:.1f}%")
        for i, r in enumerate(rows)
    ])
    meter.start()
    print("Dang chay 5 giay demo...")
    time.sleep(5)
    meter.stop()
