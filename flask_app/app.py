import json
import os

from flask import Flask, request
from flask_login import LoginManager, current_user, login_user
from sqlalchemy.exc import IntegrityError

try:
    from .config import Config
    from .models import Lesson, User, Word, db, migrate_word_columns, parse_word_entry
except ImportError:
    from config import Config
    from models import Lesson, User, Word, db, migrate_word_columns, parse_word_entry

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login = LoginManager(app)
login.login_view = 'login'   # pyright: ignore[reportAttributeAccessIssue]

def ensure_default_user(sync_password=False):
    """Return the default user, creating it when single-user mode is active."""
    username = app.config['DEFAULT_USERNAME']
    password = app.config['DEFAULT_PASSWORD']
    if not username or not password:
        raise RuntimeError(
            'LOGIN=false requires DEFAULT_USERNAME and DEFAULT_PASSWORD to be set in .env.'
        )

    user = User.query.filter_by(username=username).first()
    if user is None:
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            # Another worker created the same user concurrently.
            db.session.rollback()
            user = User.query.filter_by(username=username).first()
    elif sync_password and (not user.password_hash or not user.check_password(password)):
        user.set_password(password)
        db.session.commit()
    return user


with app.app_context():
    db.create_all()
    migrate_word_columns()
    if not app.config['LOGIN']:
        ensure_default_user(sync_password=True)

@login.user_loader
def load_user(id):
    return User.query.get(int(id))

@app.before_request
def auto_login_default_user():
    if app.config['LOGIN'] or request.endpoint == 'static':
        return
    if not current_user.is_authenticated:
        login_user(ensure_default_user())

try:
    from .routes import *
except ImportError:
    from routes import *

if __name__ == '__main__':
    with app.app_context():
        lessons_dir = app.config['LESSONS_DIR']
        index_path = app.config['LESSONS_INDEX']
        if os.path.exists(index_path):
            with open(index_path, 'r', encoding='utf-8') as f:
                lessons_data = json.load(f)
            for lesson_info in lessons_data:
                lesson_path = lesson_info.get('path')
                if not isinstance(lesson_path, str):
                    continue
                lesson_name = os.path.splitext(os.path.basename(lesson_path))[0]
                lesson_file = os.path.join(lessons_dir, lesson_path)
                if os.path.exists(lesson_file):
                    lesson = Lesson.query.filter_by(name=lesson_name).first()
                    if not lesson:
                        lesson = Lesson(name=lesson_name)
                        db.session.add(lesson)
                        db.session.commit()
                    with open(lesson_file, 'r', encoding='utf-8') as f:
                        words_data = json.load(f)
                    for w in words_data:
                        term, translation = parse_word_entry(w)
                        if not term or not translation:
                            continue
                        existing_word = Word.query.filter_by(lesson_id=lesson.id, term=term).first()
                        if not existing_word:
                            new_word = Word(lesson_id=lesson.id, term=term, translation=translation)  # pyright: ignore[reportCallIssue]
                            db.session.add(new_word)
                    db.session.commit()
    app.run(
        host=app.config['FLASK_HOST'],
        port=app.config['FLASK_PORT'],
        debug=app.config['DEBUG'],
    )
