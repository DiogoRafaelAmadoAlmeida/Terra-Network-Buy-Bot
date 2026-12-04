# Terra Network Buy Bot

A legacy Telegram bot for coordinating Terra-related token monitoring and purchase alerts in chats. `Pumpkin.py` contains the Telegram handlers, scheduled jobs, threshold processing, and local state management.

## Features

- Telegram `/start`, `/menu`, and `/help` commands.
- Chat controls for enabling and disabling currency-specific monitoring jobs.
- Threshold configuration and scheduled checks.
- Optional welcome-message and group-activity helpers.

## Configure Telegram bots

`Pumpkin.py` reads bot credentials from environment variables. Set one or more of these variables before starting the program:

```text
TELEGRAM_BOT_TOKEN_TIMETRAVELERS
TELEGRAM_BOT_TOKEN_STARSHIP
TELEGRAM_BOT_TOKEN_DIOALMAPROTOCOL
TELEGRAM_BOT_TOKEN_ULURUTRIBE
TELEGRAM_BOT_TOKEN_DRUIDSGLADE
TELEGRAM_BOT_TOKEN_TRIBUDAMOR
TELEGRAM_BOT_TOKEN_DRAGONSMAGICK
TELEGRAM_BOT_TOKEN_WHITEPEARL_AMG_1
TELEGRAM_BOT_TOKEN_WHITEPEARL_AMG_2
TELEGRAM_BOT_TOKEN_WHITEPEARL_AMG_3
```

For example, export a token issued by BotFather in the shell that will run the bot:

```bash
export TELEGRAM_BOT_TOKEN_TIMETRAVELERS='<token-from-botfather>'
python Pumpkin.py
```

Never commit real tokens or paste them into issues, logs, or chat. Tokens that were previously committed to this repository must be revoked in BotFather; removing them from the current source does not remove them from Git history.

## Dependencies and running

There is no dependency lockfile or `requirements.txt`. The code uses the legacy `python-telegram-bot` API (`Updater` and `Filters`), plus APScheduler and pytz. Current package versions may not be compatible; create and test a pinned environment before deployment.

```bash
python Pumpkin.py
```

## Local state

The bot uses Python `pickle` for persistence. Only load state files created by a trusted copy of this program; untrusted pickle files can execute code when loaded. Runtime state and logs should remain local and should not be committed.
