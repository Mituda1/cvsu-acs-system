import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from werkzeug.security import generate_password_hash
from app import create_app
from app.models.models import db, User


def init_db():
    app = create_app()
    with app.app_context():
        db.create_all()

        # Officer accounts (demo password only)
        officers = [
            {'username': 'ofc_pacetes', 'password': 'password123', 'full_name': 'Marcus Aurelius Pacetes', 'position': 'President'},
            {'username': 'ofc_mallorca', 'password': 'password123', 'full_name': 'Kate Mallorca', 'position': 'Vice President'},
            {'username': 'ofc_mituda', 'password': 'password123', 'full_name': 'Jeremy Mituda', 'position': 'Secretary'},
            {'username': 'ofc_quiao', 'password': 'password123', 'full_name': 'Arianne Mae Quiao', 'position': 'Treasurer'},
        ]
        for off in officers:
            if not User.query.filter_by(username=off['username']).first():
                db.session.add(User(
                    username=off['username'],
                    password=generate_password_hash(off['password']),
                    role='Officer',
                    full_name=off['full_name'],
                    position=off['position'],
                ))

        db.session.commit()
        print("Database ready. Officer accounts created.")


if __name__ == '__main__':
    init_db()
