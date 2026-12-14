import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str = os.environ["BOT_TOKEN"]
    admin_id: int = int(os.environ["ADMIN_ID"])
    channel_id: int = int(os.getenv("CHANNEL_ID") or 0)
    log_channel_id: int = int(os.getenv("LOG_CHANNEL_ID") or 0)
    tz: ZoneInfo = ZoneInfo(os.getenv("TIMEZONE") or "Asia/Dhaka")
    allowed_domains: tuple = tuple(
        d.strip().lower() for d in os.getenv("ALLOWED_DOMAINS", "").split(",") if d.strip())
    mute_after: int = int(os.getenv("MUTE_AFTER") or 3)
    ban_after: int = int(os.getenv("BAN_AFTER") or 5)

    api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    ai_model: str = os.getenv("AI_MODEL") or "claude-haiku-5-5"
    ai_limit: int = int(os.getenv("AI_DAILY_LIMIT") or 10)
    stars: int = int(os.getenv("PREMIUM_STARS") or 100)
    days: int = int(os.getenv("PREMIUM_DAYS") or 30)

    vip_id: int = int(os.getenv("VIP_CHANNEL_ID") or 0)
    auto_approve: bool = os.getenv("AUTO_APPROVE") == "1"
    report_hour: int = int(os.getenv("REPORT_HOUR") or 23)


config = Config()
