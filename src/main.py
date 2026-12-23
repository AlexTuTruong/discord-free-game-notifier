import argparse
import sqlite3
import sys
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from utils import scraper
from utils.webhook import send_embed

DATABASE = Path(__file__).resolve().parents[1] / "notifications.sqlite3"


def open_history(dry_run, now):
    if dry_run and DATABASE.exists():
        return sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True)
    db = sqlite3.connect(":memory:" if dry_run else DATABASE, timeout=30)
    # Keep the original cutoff even after downtime or a failed first delivery.
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY, cutoff TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS sent (url TEXT PRIMARY KEY)")
        db.execute(
            "INSERT OR IGNORE INTO settings VALUES (1, ?)",
            ((now - timedelta(hours=24)).isoformat(),),
        )
    return db


def check_and_notify(*, dry_run=False):
    articles = scraper.get_articles()
    now = datetime.now(timezone.utc)
    with closing(open_history(dry_run, now)) as db:
        row = db.execute("SELECT cutoff FROM settings WHERE id=1").fetchone()
        cutoff = datetime.fromisoformat(row[0]) if row else now - timedelta(hours=24)
        if dry_run:
            print(f"Read {len(articles)} RSS items. Previewing unsent articles since {cutoff.isoformat()}.")
            if articles:
                latest = max(articles, key=lambda item: item["timestamp"])
                print(f'Latest in feed: {latest["timestamp"]} {latest["title"]}')

        delivered = set()
        for article in articles:
            url = article["game_url"]
            published = datetime.fromisoformat(article["timestamp"])
            if url in delivered or not cutoff <= published <= now:
                continue

            with db:
                # Serialize the check and POST across overlapping cron processes.
                # Commit each success separately so a later failure can't undo it.
                if not dry_run:
                    db.execute("BEGIN IMMEDIATE")
                if db.execute("SELECT 1 FROM sent WHERE url = ?", (url,)).fetchone():
                    continue
                if dry_run:
                    print(f'Would send: {article["title"]}\n{url}')
                else:
                    if delivered:
                        time.sleep(0.5)
                    send_embed(article, ping=not delivered)
                    db.execute("INSERT INTO sent VALUES (?)", (url,))
            delivered.add(url)
            if not dry_run:
                print(f'Sent: {article["title"]}')

        if not delivered:
            print("No new freebies")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Notify Discord of new GG.deals freebies")
    parser.add_argument("--dry-run", action="store_true", help="Preview without contacting Discord")
    args = parser.parse_args()
    try:
        check_and_notify(dry_run=args.dry_run)
    except (RuntimeError, ValueError, sqlite3.Error) as exc:
        sys.exit(str(exc))
