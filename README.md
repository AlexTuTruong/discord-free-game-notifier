# Discord Free Game Notifier

This script checks the [GG.deals freebies RSS feed](https://gg.deals/news/freebies/feed/) for articles published today in UTC, including demos and giveaways. It posts one Discord embed per article and includes an `@everyone` alert with the first one.

## Setup

From the repository root, install the dependencies and preview today's articles without contacting Discord.

```sh
python3 -m pip install -r src/requirements.txt
python3 src/main.py --dry-run
```

The preview shows the feed size and latest publication time even when no articles match today. Fetch, parsing and webhook errors result in a nonzero exit status.

Create a [Discord webhook](https://support.discord.com/hc/en-us/articles/228383668-Intro-to-Webhooks) for your channel. If you don't already have a configuration file, copy the template.

```sh
cp -n src/utils/.env.example src/utils/.env
```

Set `WEBHOOK_URL` in `src/utils/.env` or export it in the environment. Keep this URL private. To send the alerts, run

```sh
python3 src/main.py
```

## Scheduling

Run once per day near midnight UTC. This example uses a cron daemon configured for UTC and runs at 23:30. Adjust the time for your scheduler's timezone and use absolute paths to your Python interpreter and script.

```cron
30 23 * * * /path/to/python3 /path/to/free-game-bot/src/main.py
```

Articles published between the run and midnight UTC will be missed. Duplicate links are skipped within a run. Running twice on the same UTC day will resend alerts, including any already delivered before a failure.

## Tests

Run the offline tests from the repository root.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests
```

![Discord alert screenshot](https://github.com/user-attachments/assets/a51fb877-c554-4596-a3b5-8103146fce10)

## License

This project is licensed under the MIT License - see the LICENSE.md file for details
