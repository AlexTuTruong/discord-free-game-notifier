from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

URL = "https://gg.deals/news/freebies/feed/"


def parse_feed(content):
    """Read GG.deals RSS items in feed order, normalizing publication times to UTC."""
    try:
        channel = ElementTree.fromstring(content).find("channel")
    except ElementTree.ParseError as exc:
        raise ValueError("GG.deals returned invalid RSS") from exc
    if channel is None:
        raise ValueError("GG.deals response is missing the RSS channel")

    articles = []
    for item in channel.findall("item"):
        title = item.findtext("title", "").strip()
        link = item.findtext("link", "").strip()
        if not title or not link.startswith("https://gg.deals/"):
            raise ValueError("Missing title or invalid GG.deals article link")
        try:
            published = parsedate_to_datetime(item.findtext("pubDate", ""))
            if published.tzinfo is None:
                raise ValueError("Missing timezone")
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"Invalid publication date for {title}") from exc

        description = BeautifulSoup(item.findtext("description", ""), "html.parser")
        image = description.find("img", src=True)
        articles.append({
            "title": title,
            "sub_text": description.get_text(" ", strip=True),
            "timestamp": published.astimezone(timezone.utc).isoformat(),
            "game_url": link,
            "image_url": image["src"] if image else None,
        })
    return articles


def get_articles():
    try:
        response = requests.get(URL, timeout=15)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to fetch GG.deals RSS: {exc}") from exc
    return parse_feed(response.content)
