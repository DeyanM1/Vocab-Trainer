import json
import os

from flask import Flask
from flask_login import LoginManager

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

with app.app_context():
    db.create_all()
    migrate_word_columns()

@login.user_loader
def load_user(id):
    return User.query.get(int(id))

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
