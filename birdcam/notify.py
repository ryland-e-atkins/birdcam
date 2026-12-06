"""Phone notifications through ntfy (https://ntfy.sh).

ntfy is a simple relay: the Pi sends an HTTP request to a "topic", and any
phone subscribed to that topic in the ntfy app gets a push notification.
No account is needed; the random topic name acts as the password.
"""
from __future__ import annotations

import base64
import logging
import urllib.request

log = logging.getLogger(__name__)


def _header(value: str) -> str:
    """HTTP headers are ASCII; encode anything else the way ntfy accepts (RFC 2047)."""
    try:
        value.encode("ascii")
        return value
    except UnicodeEncodeError:
        return "=?UTF-8?B?" + base64.b64encode(value.encode()).decode() + "?="


def send(server: str, topic: str, title: str, message: str,
         image_jpeg: bytes | None = None, click_url: str | None = None,
         tags: str = "bird", timeout: float = 15) -> bool:
    if not topic:
        log.warning("No ntfy topic configured; skipping notification")
        return False
    url = f"{server.rstrip('/')}/{topic}"
    headers = {"Title": _header(title), "Tags": tags}
    if click_url:
        headers["Click"] = click_url
    if image_jpeg:
        # Body is the photo; the text goes in the Message header.
        headers["Message"] = _header(message)
        headers["Filename"] = "bird.jpg"
        req = urllib.request.Request(url, data=image_jpeg, headers=headers, method="PUT")
    else:
        req = urllib.request.Request(url, data=message.encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ok = 200 <= resp.status < 300
    except Exception as e:  # network down, ntfy down, etc. Never crash the camera over it.
        log.warning("Notification failed: %s", e)
        return False
    if not ok:
        log.warning("Notification rejected by %s", server)
    return ok
