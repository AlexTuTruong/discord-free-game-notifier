import os

import requests
from dotenv import load_dotenv

load_dotenv()


def send_embed(article, *, ping=False):
    webhook_url = os.getenv("WEBHOOK_URL")
    if not webhook_url:
        raise RuntimeError("Set WEBHOOK_URL in src/utils/.env or the environment")

    embed = {
        "title": article["title"][:256],
        "url": article["game_url"],
        "color": 2741919,
        "footer": {"text": "Sourced from GG.deals"},
        "timestamp": article["timestamp"],
    }
    if article["sub_text"]:
        embed["description"] = article["sub_text"][:4096]
    if article["image_url"] and article["image_url"].startswith("https://"):
        embed["image"] = {"url": article["image_url"]}

    message = {"username": "Free Games", "embeds": [embed]}
    if ping:
        message["content"] = "@everyone\n# Free game alert!"

    try:
        response = requests.post(
            webhook_url, params={"wait": "true"}, json=message, timeout=15, allow_redirects=False
        )
    except requests.RequestException:
        # Requests exceptions may contain the secret webhook URL.
        raise RuntimeError("Could not connect to the Discord webhook") from None
    if not 200 <= response.status_code < 300:
        raise RuntimeError(f"Discord webhook failed (HTTP {response.status_code})")
