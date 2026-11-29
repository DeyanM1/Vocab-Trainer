# Vocab Trainer

A Flask web application for learning vocabulary in any language pair with
spaced repetition.

## Configuration

All configuration lives in a single `.env` file in the project root. The
application has no hard-coded secrets, ports, IPs, or database paths.

1. Create the file:

   ```bash
   cp .env.example .env
   ```

2. Generate a secret key:

   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   Put the result in `SECRET_KEY` inside `.env`.

3. Adjust the remaining values. Relative paths are resolved from the project
   root.

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask session signing key |
| `FLASK_HOST` | Bind address (`127.0.0.1` behind nginx, `0.0.0.0` for LAN) |
| `FLASK_PORT` | Bind port |
| `FLASK_DEBUG` | Enable Flask debug mode (`true`/`false`) |
| `LOGIN` | Enable multi-user login (`true`) or auto-login every visitor (`false`) |
| `DEFAULT_USERNAME` | User created and used automatically when `LOGIN=false` |
| `DEFAULT_PASSWORD` | Password for the default user (kept in sync with the database) |
| `DATABASE_URL` | SQLAlchemy database URL |
| `SQLALCHEMY_TRACK_MODIFICATIONS` | SQLAlchemy event tracking |
| `LESSONS_DIR` | Folder containing lesson JSON files |
| `LESSONS_INDEX` | Lesson index file |
| `LIVE_STATS_INTERVAL_MS` | Live stats refresh interval |
| `DEFAULT_THEME` | Initial theme for visitors without a saved preference: `light`, `dark`, or `oled` |
| `LEARNING_POOL_SIZE` | Number of words kept in the active learning pool |
| `STREAK_TO_LEARN` | Correct answers needed to mark a word learned |
| `MASTERY_STREAK` | Streak at which a word counts as mastered |
| `REVIEW_INTERVAL_HOURS` | Hours until a learned word is due again |
| `GUNICORN_WORKERS` | Gunicorn worker count (production) |
| `GUNICORN_TIMEOUT` | Gunicorn timeout in seconds (production) |
| `GUNICORN_BIND` | Gunicorn listen address |
| `DEPLOY_DOMAIN` | Domain name used by nginx |
| `NGINX_LISTEN_PORT` | Port nginx listens on |

`DEFAULT_THEME` is used until a visitor picks a theme; the browser then stores
that choice in `localStorage`.

`.env` is git-ignored. Never commit it.

### Single-user mode (no login)

Set `LOGIN=false` to turn the app into a single-user instance. No login or
registration form is shown, `/login`, `/logout`, and `/register` redirect to the
main page, and every request is automatically authenticated as
`DEFAULT_USERNAME`. That user is created on startup and its password is kept in
sync with `DEFAULT_PASSWORD`.

With `LOGIN=true` (the default in `.env.example`) the app keeps the normal
multi-user login and registration flow.

## Quick Deploy to Linux Server

### Prerequisites

- Ubuntu/Debian Linux server
- Git installed
- sudo access

Clone or upload the repository, then run:

```bash
chmod +x deploy/setup.sh
sudo ./deploy/setup.sh
```

The script installs in place by default. Set `INSTALL_DIR` to install
somewhere else, and `DOMAIN` to set the nginx server name:

```bash
sudo INSTALL_DIR=/var/www/vocab-trainer DOMAIN=yourdomain.com ./deploy/setup.sh
```

It creates `.env` from `.env.example` with a generated `SECRET_KEY` if one does
not exist. Review `.env` before exposing the app.

### Manual Setup

1. Install dependencies:

   ```bash
   sudo apt-get update
   sudo apt-get install python3 python3-pip python3-venv nginx git
   ```

2. Create the Python environment and install packages:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r deploy/requirements-prod.txt
   ```

3. Create `.env`:

   ```bash
   cp .env.example .env
   # Edit SECRET_KEY and any other values
   ```

4. Start Gunicorn through systemd:

   ```bash
   sudo systemctl restart vocab-trainer
   sudo systemctl status vocab-trainer
   ```

   The setup script generates the systemd unit and nginx site automatically.

## Publishing to GitHub

```bash
chmod +x deploy/publish.sh
export GITHUB_USERNAME=yourusername
export GITHUB_TOKEN=your_personal_access_token
./deploy/publish.sh
```

Create a token at <https://github.com/settings/tokens> (scopes: `repo`).

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r deploy/requirements-prod.txt
cd flask_app
python app.py
```

Make sure `.env` exists in the project root first.

## Updating Production Safely

If you deploy updates with `rsync --delete`, preserve runtime files that are not
in git.

```bash
sudo rsync -av --delete \
  --exclude ".git" \
  --exclude "venv" \
  --exclude "flask_app/app.db" \
  --exclude ".env" \
  ~/production/Vocab-Trainer/ /var/www/vocab-trainer/
```

Then restart:

```bash
sudo chown -R www-data:www-data /var/www/vocab-trainer
sudo systemctl restart vocab-trainer
```

## Adding Lessons

1. Put a lesson JSON file in `LESSONS_DIR` (the project root by default).
   The filename should start with `L`, for example `L21.json`.
2. Add the file to `LESSONS_INDEX` (`index.json` by default):

   ```json
   [
     {"path": "L19.json", "title": "Lesson 19"},
     {"path": "L21.json", "title": "Lesson 21"}
   ]
   ```

3. Import the words by starting the app (`python app.py`) or visiting
   `/import_data` while logged in. `/import_data` also picks up any
   `L*.json` files in `LESSONS_DIR` automatically (files containing `LT` are
   skipped).

The `title` field is informational; the lesson name shown in the UI comes from
the filename (`L21.json` becomes `L21`). The startup import in `app.py` only
runs with `python app.py`, so use `/import_data` after a gunicorn deploy.

Lesson format (`L21.json`):

```json
[
  {"term": "aimer", "translation": "lieben"},
  {"term": "la maison", "translation": "das Haus"}
]
```

`term` is the word/phrase being learned and `translation` is its meaning. The
legacy keys `latein` and `deutsch` are still accepted when importing old lesson
files.
