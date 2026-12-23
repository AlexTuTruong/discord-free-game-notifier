# Discord Free Game Notifier

This script checks the [GG.deals freebies RSS feed](https://gg.deals/news/freebies/feed/) for new articles, including demos and giveaways. It posts one Discord embed per article and includes an `@everyone` alert with the first one.

## Setup

From the repository root, install the dependencies and preview pending notifications without contacting Discord.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r src/requirements.txt
.venv/bin/python src/main.py --dry-run
```

A dry run leaves notification history unchanged. Fetch, parsing and webhook errors result in a nonzero exit status.

Create a [Discord webhook](https://support.discord.com/hc/en-us/articles/228383668-Intro-to-Webhooks) for your channel. If you don't already have a configuration file, copy the template.

```sh
cp -n src/utils/.env.example src/utils/.env
```

Set `WEBHOOK_URL` in `src/utils/.env` or export it in the environment. Keep this URL private. To send the alerts, run

```sh
.venv/bin/python src/main.py
```

## Scheduling

Use `crontab -e` to replace the old daily job with an hourly check. Use absolute paths for your installation. No timezone adjustments are needed.

```cron
0 * * * * /home/atutru/discord-free-game-notifier/.venv/bin/python /home/atutru/discord-free-game-notifier/src/main.py
```

## Notification history

The first live run considers the previous 24 hours. If you used the daily version, preview first because it kept no history and recent alerts may repeat once. The bot saves this initial cutoff and confirmed article URLs in `notifications.sqlite3` in the repository root. Keep this file across deployments and give the cron user write access to the directory.

Later runs check all unsent articles since that fixed cutoff, even after downtime, while they remain in the RSS feed. A webhook failure stops the run. The next run retries unconfirmed articles and skips confirmed ones. If Discord accepts a message but the response or local database write fails, the bot may send it again.

## Tests

Run the offline tests from the repository root.

```sh
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests
```

![Discord alert screenshot](https://github.com/user-attachments/assets/a51fb877-c554-4596-a3b5-8103146fce10)

## License

This project is licensed under the MIT License - see the LICENSE.md file for details
