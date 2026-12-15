"""Optional WhatsApp Cloud API channel: same bot, answering on WhatsApp."""

import hashlib
import hmac
import json
import logging
import urllib.request

from .config import settings

log = logging.getLogger(__name__)
GRAPH_URL = "https://graph.facebook.com/v21.0/{phone_id}/messages"


def signature_ok(body: bytes, header: str | None) -> bool:
    """Verify Meta's X-Hub-Signature-256 header when an app secret is configured."""
    if not settings.whatsapp_app_secret:
        return True
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(settings.whatsapp_app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.removeprefix("sha256="))


def extract_text_messages(payload: dict) -> list[tuple[str, str]]:
    """Return (sender, text) pairs from a webhook payload; ignores statuses and media."""
    found = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for msg in change.get("value", {}).get("messages", []) or []:
                if msg.get("type") == "text" and msg.get("from"):
                    found.append((msg["from"], msg.get("text", {}).get("body", "")))
    return found


def send_text(to: str, text: str) -> None:
    body = json.dumps({
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text[:4000]},
    }).encode()
    request = urllib.request.Request(
        GRAPH_URL.format(phone_id=settings.whatsapp_phone_number_id),
        data=body,
        headers={
            "Authorization": f"Bearer {settings.whatsapp_token}",
            "Content-Type": "application/json",
        },
    )
    try:
        urllib.request.urlopen(request, timeout=15).close()
    except Exception:
        log.exception("WhatsApp send failed")
