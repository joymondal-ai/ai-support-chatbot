"""Settings, read from environment variables (or a .env file)."""

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(ROOT / ".env")


def _list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    bot_name: str = os.getenv("BOT_NAME", "Support Assistant")
    business_name: str = os.getenv("BUSINESS_NAME", "Lumen Fitness Studio")
    support_contact: str = os.getenv("SUPPORT_CONTACT", "hello@example.com")
    knowledge_dir: str = os.getenv("KNOWLEDGE_DIR", str(ROOT / "knowledge"))
    top_k: int = int(os.getenv("TOP_K", "5"))

    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
    claude_effort: str = os.getenv("CLAUDE_EFFORT", "low")

    admin_token: str = os.getenv("ADMIN_TOKEN", "")
    unanswered_log: str = os.getenv("UNANSWERED_LOG", "unanswered.jsonl")
    allowed_origins: list[str] = field(default_factory=lambda: _list("ALLOWED_ORIGINS", "*"))

    # WhatsApp Cloud API (optional)
    whatsapp_token: str = os.getenv("WHATSAPP_TOKEN", "")
    whatsapp_phone_number_id: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    whatsapp_verify_token: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
    whatsapp_app_secret: str = os.getenv("WHATSAPP_APP_SECRET", "")

    @property
    def ai_enabled(self) -> bool:
        return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))

    @property
    def whatsapp_enabled(self) -> bool:
        return bool(self.whatsapp_token and self.whatsapp_phone_number_id and self.whatsapp_verify_token)


settings = Settings()
