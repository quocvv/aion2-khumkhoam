"""
telegram_bot.py
Aion2 Assistant Suite – Telegram integration (pure urllib, no third-party libs)
"""

import io
import json
import logging
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration – set via environment variables or edit defaults here
# ---------------------------------------------------------------------------
import os

_DEFAULT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
_DEFAULT_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "YOUR_CHAT_ID_HERE")

_API_BASE = "https://api.telegram.org/bot{token}/{method}"


# ---------------------------------------------------------------------------
# TelegramNotifier
# ---------------------------------------------------------------------------

class TelegramNotifier:
    """
    Sends Telegram notifications and polls for bot commands.

    Parameters
    ----------
    token   : Bot token from @BotFather
    chat_id : Target chat / user ID
    """

    def __init__(self, token: str = _DEFAULT_TOKEN, chat_id: str = _DEFAULT_CHAT_ID):
        self.token = token
        self.chat_id = str(chat_id)
        self._poll_thread: Optional[threading.Thread] = None
        self._polling = False
        self._last_update_id: int = 0

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _url(self, method: str) -> str:
        return _API_BASE.format(token=self.token, method=method)

    def _request(self, method: str, data: dict = None, files: dict = None,
                 timeout: int = 15) -> dict:
        """POST to Telegram API; returns parsed JSON response dict."""
        url = self._url(method)

        if files:
            # multipart/form-data for photo uploads
            boundary = "----TGBoundary7f3a9c"
            body_parts = []
            for key, value in (data or {}).items():
                body_parts.append(
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{key}"\r\n\r\n'
                    f"{value}\r\n"
                )
            for field_name, (filename, file_bytes, content_type) in files.items():
                body_parts.append(
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{field_name}"; '
                    f'filename="{filename}"\r\n'
                    f"Content-Type: {content_type}\r\n\r\n"
                )
            raw_body = "".join(body_parts).encode("utf-8")
            for field_name, (filename, file_bytes, content_type) in files.items():
                raw_body += file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

            req = urllib.request.Request(
                url,
                data=raw_body,
                headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
                method="POST",
            )
        else:
            payload = json.dumps(data or {}).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            logger.error("Telegram HTTP %s: %s", exc.code, body)
            return {"ok": False, "error_code": exc.code, "description": body}
        except Exception as exc:
            logger.error("Telegram request failed: %s", exc)
            return {"ok": False, "description": str(exc)}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def send_message(self, text: str, parse_mode: str = "HTML") -> dict:
        """Send a plain-text (or HTML-formatted) message."""
        result = self._request("sendMessage", {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": parse_mode,
        })
        if not result.get("ok"):
            logger.warning("send_message failed: %s", result)
        return result

    def send_photo(self, image_bytes: bytes, caption: str = "") -> dict:
        """
        Send a screenshot / image.

        Parameters
        ----------
        image_bytes : Raw PNG/JPEG bytes
        caption     : Optional caption text
        """
        result = self._request(
            "sendPhoto",
            data={"chat_id": self.chat_id, "caption": caption},
            files={"photo": ("screenshot.png", image_bytes, "image/png")},
        )
        if not result.get("ok"):
            logger.warning("send_photo failed: %s", result)
        return result

    def poll_commands(self, callback: Callable[[str, dict], None]) -> None:
        """
        Start a background daemon thread that long-polls the bot for updates.

        The *callback* is called with (command_text, update_dict) for every
        message whose text starts with '/'.

        Built-in commands handled automatically:
          /status  – replies with "Bot is running."
          /pause   – replies and calls callback
          /resume  – replies and calls callback
        """
        if self._polling:
            logger.warning("poll_commands already running.")
            return

        self._polling = True

        def _loop():
            logger.info("Telegram command polling started.")
            while self._polling:
                try:
                    resp = self._request("getUpdates", {
                        "offset": self._last_update_id + 1,
                        "timeout": 20,
                        "allowed_updates": ["message"],
                    }, timeout=25)

                    if not resp.get("ok"):
                        time.sleep(5)
                        continue

                    for update in resp.get("result", []):
                        uid = update.get("update_id", 0)
                        if uid > self._last_update_id:
                            self._last_update_id = uid

                        msg = update.get("message", {})
                        text = msg.get("text", "")

                        if not text.startswith("/"):
                            continue

                        cmd = text.split()[0].lower()
                        logger.info("Received command: %s", cmd)

                        # Built-in auto-replies
                        if cmd == "/status":
                            self.send_message("✅ <b>Bot đang chạy.</b>")
                        elif cmd == "/pause":
                            self.send_message("⏸ <b>Đã tạm dừng.</b>")
                        elif cmd == "/resume":
                            self.send_message("▶️ <b>Đã tiếp tục.</b>")

                        # Forward to caller callback
                        try:
                            callback(cmd, update)
                        except Exception as cb_exc:
                            logger.error("Command callback error: %s", cb_exc)

                except Exception as exc:
                    logger.error("Polling error: %s", exc)
                    time.sleep(5)

            logger.info("Telegram command polling stopped.")

        self._poll_thread = threading.Thread(target=_loop, daemon=True,
                                             name="TelegramPoller")
        self._poll_thread.start()

    def stop_polling(self) -> None:
        """Stop the background polling thread."""
        self._polling = False

    # ------------------------------------------------------------------
    # Convenience alert helpers
    # ------------------------------------------------------------------

    def alert_hp_low(self, percent: float) -> dict:
        """Send HP low alert."""
        emoji = "🩸" if percent < 20 else "⚠️"
        return self.send_message(
            f"{emoji} <b>HP THẤP!</b> Còn <b>{percent:.1f}%</b> HP – hãy uống potion!"
        )

    def alert_mp_low(self, percent: float) -> dict:
        """Send MP low alert."""
        return self.send_message(
            f"💧 <b>MP THẤP!</b> Còn <b>{percent:.1f}%</b> MP."
        )

    def alert_kina_reached(self, amount: int, target: int) -> dict:
        """Send kina goal reached alert."""
        return self.send_message(
            f"💰 <b>Kina đạt mục tiêu!</b>\n"
            f"Hiện có: <b>{amount:,}</b> kina\n"
            f"Mục tiêu: <b>{target:,}</b> kina ✅"
        )

    def send_combat_log_screenshot(self, image_bytes: bytes,
                                   timestamp: str = "") -> dict:
        """Send periodic combat log screenshot."""
        caption = f"📋 Combat Log{' – ' + timestamp if timestamp else ''}"
        return self.send_photo(image_bytes, caption=caption)


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_notifier_instance: Optional[TelegramNotifier] = None
_notifier_lock = threading.Lock()


def get_notifier(token: str = _DEFAULT_TOKEN,
                 chat_id: str = _DEFAULT_CHAT_ID) -> TelegramNotifier:
    """Return the global TelegramNotifier singleton (created on first call)."""
    global _notifier_instance
    with _notifier_lock:
        if _notifier_instance is None:
            _notifier_instance = TelegramNotifier(token=token, chat_id=chat_id)
    return _notifier_instance


# ---------------------------------------------------------------------------
# Periodic screenshot sender
# ---------------------------------------------------------------------------

class PeriodicScreenshotSender:
    """
    Calls *capture_fn* every *interval_seconds* and sends the result via
    *notifier.send_combat_log_screenshot*.

    capture_fn() must return PNG bytes or None.
    """

    def __init__(self, notifier: TelegramNotifier,
                 capture_fn: Callable[[], Optional[bytes]],
                 interval_seconds: float = 60.0):
        self.notifier = notifier
        self.capture_fn = capture_fn
        self.interval = interval_seconds
        self._thread: Optional[threading.Thread] = None
        self._running = False

    def start(self) -> None:
        if self._running:
            return
        self._running = True

        def _loop():
            logger.info("PeriodicScreenshotSender started (interval=%.0fs).",
                        self.interval)
            while self._running:
                time.sleep(self.interval)
                if not self._running:
                    break
                try:
                    data = self.capture_fn()
                    if data:
                        ts = time.strftime("%H:%M:%S")
                        self.notifier.send_combat_log_screenshot(data, timestamp=ts)
                except Exception as exc:
                    logger.error("Screenshot send error: %s", exc)

        self._thread = threading.Thread(target=_loop, daemon=True,
                                        name="ScreenshotSender")
        self._thread.start()

    def stop(self) -> None:
        self._running = False


# ---------------------------------------------------------------------------
# __main__ demo
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # --- Read token / chat_id from CLI args or env ---
    token = sys.argv[1] if len(sys.argv) > 1 else _DEFAULT_TOKEN
    chat_id = sys.argv[2] if len(sys.argv) > 2 else _DEFAULT_CHAT_ID

    if "YOUR_BOT_TOKEN" in token or "YOUR_CHAT_ID" in chat_id:
        print("Usage: python telegram_bot.py <BOT_TOKEN> <CHAT_ID>")
        print("Or set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID env vars.")
        sys.exit(1)

    bot = TelegramNotifier(token=token, chat_id=chat_id)

    print("Sending test message…")
    r = bot.send_message("🤖 <b>Aion2 Bot</b> đã kết nối thành công!")
    print("Response:", r)

    print("Sending HP alert…")
    bot.alert_hp_low(15.5)

    print("Sending kina alert…")
    bot.alert_kina_reached(1_250_000, 1_000_000)

    # Demo: poll for 30 seconds
    def on_command(cmd, update):
        print(f"[DEMO] Received command: {cmd}")

    print("Polling for commands for 30 seconds (try /status in Telegram)…")
    bot.poll_commands(on_command)
    time.sleep(30)
    bot.stop_polling()
    print("Done.")
