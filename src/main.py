import argparse
import sys
import time
from datetime import datetime, timezone

from utils import scraper
from utils.webhook import send_embed


def check_and_notify(*, dry_run=False):
    articles = scraper.get_articles()
    today = datetime.now(timezone.utc).date().isoformat()
    if dry_run:
        print(f"Read {len(articles)} RSS items. Preview for {today} UTC.")
        if articles:
            latest = max(articles, key=lambda item: item["timestamp"])
            print(f'Latest in feed: {latest["timestamp"]} {latest["title"]}')

    seen = set()
    for article in articles:
        url = article["game_url"]
        if not article["timestamp"].startswith(today) or url in seen:
            continue
        if dry_run:
            print(f'Would send: {article["title"]}\n{url}')
        else:
            if seen:
                time.sleep(0.5)
            send_embed(article, ping=not seen)
            print(f'Sent: {article["title"]}')
        seen.add(url)

    if not seen:
        print(f"No freebies published on {today} UTC")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Notify Discord of today's GG.deals freebies")
    parser.add_argument("--dry-run", action="store_true", help="Preview without contacting Discord")
    args = parser.parse_args()
    try:
        check_and_notify(dry_run=args.dry_run)
    except (RuntimeError, ValueError) as exc:
        sys.exit(str(exc))
