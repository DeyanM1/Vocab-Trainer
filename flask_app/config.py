import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(PROJECT_ROOT, '.env')


def load_env_file(path=ENV_FILE):
    """Load KEY=VALUE pairs from .env without overriding real environment variables."""
    if not os.path.isfile(path):
        raise RuntimeError(
            f"Environment file not found: {path}\n"
            "Copy .env.example to .env and fill in the values."
        )

    with open(path, 'r', encoding='utf-8') as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith('#'):
                continue
            if line.startswith('export '):
                line = line[len('export '):].lstrip()
            if '=' not in line:
                continue

            key, value = line.split('=', 1)
            key = key.strip()
            value = value.strip()

            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]

            os.environ.setdefault(key, value)


def require_env(name):
    value = os.environ.get(name)
    if value is None or value.strip() == '':
        raise RuntimeError(
            f"Missing required environment variable '{name}'. "
            f"Set it in {ENV_FILE}."
        )
    return value


def env_bool(name, default=None):
    value = os.environ.get(name)
    if value is None or value.strip() == '':
        if default is not None:
            return default
        value = require_env(name)
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def env_int(name):
    try:
        return int(require_env(name))
    except ValueError as exc:
        raise RuntimeError(
            f"Environment variable '{name}' must be an integer."
        ) from exc


def env_choice(name, choices, default=None):
    value = os.environ.get(name)
    if value is None or value.strip() == '':
        if default is not None:
            return default
        value = require_env(name)
    value = value.strip().lower()
    if value not in choices:
        raise RuntimeError(
            f"Environment variable '{name}' must be one of: {', '.join(choices)}."
        )
    return value


def resolve_path(value):
    if os.path.isabs(value):
        return os.path.normpath(value)
    return os.path.normpath(os.path.join(PROJECT_ROOT, value))


def resolve_database_url(value):
    prefix = 'sqlite:///'
    if not value.startswith(prefix):
        return value

    path = value[len(prefix):]
    if path == ':memory:' or path.startswith('/'):
        return value
    return prefix + resolve_path(path)


load_env_file()


class Config:
    SECRET_KEY = require_env('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = resolve_database_url(require_env('DATABASE_URL'))
    SQLALCHEMY_TRACK_MODIFICATIONS = env_bool('SQLALCHEMY_TRACK_MODIFICATIONS')

    FLASK_HOST = require_env('FLASK_HOST')
    FLASK_PORT = env_int('FLASK_PORT')
    DEBUG = env_bool('FLASK_DEBUG')

    # When LOGIN is disabled every request is authenticated as the default user.
    LOGIN = env_bool('LOGIN', True)
    DEFAULT_USERNAME = os.environ.get('DEFAULT_USERNAME', '').strip()
    DEFAULT_PASSWORD = os.environ.get('DEFAULT_PASSWORD', '')

    LESSONS_DIR = resolve_path(require_env('LESSONS_DIR'))
    LESSONS_INDEX = resolve_path(require_env('LESSONS_INDEX'))

    LIVE_STATS_INTERVAL_MS = env_int('LIVE_STATS_INTERVAL_MS')
    DEFAULT_THEME = env_choice('DEFAULT_THEME', ('light', 'dark', 'oled'), 'light')

    LEARNING_POOL_SIZE = env_int('LEARNING_POOL_SIZE')
    STREAK_TO_LEARN = env_int('STREAK_TO_LEARN')
    MASTERY_STREAK = env_int('MASTERY_STREAK')
    REVIEW_INTERVAL_HOURS = env_int('REVIEW_INTERVAL_HOURS')
