import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from werkzeug.security import generate_password_hash
from app import create_app
from app.models.models import db, User, Schedule, Announcement, Activity
from datetime import datetime, timedelta, date, time

def init_db():
    app = create_app()
    with app.app_context():
        db.create_all()
        # Seed officer accounts
        officers = [
            {'username': 'ofc_pacetes', 'password': 'password123', 'role': 'Officer', 'full_name': 'Marcus Aurelius Pacetes', 'position': 'President'},
            {'username': 'ofc_mallorca', 'password': 'password123', 'role': 'Officer', 'full_name': 'Kate Mallorca', 'position': 'Vice President'},
            {'username': 'ofc_mituda', 'password': 'password123', 'role': 'Officer', 'full_name': 'Jeremy Mituda', 'position': 'Secretary'},
            {'username': 'ofc_quiao', 'password': 'password123', 'role': 'Officer', 'full_name': 'Arianne Mae Quiao', 'position': 'Treasurer'}
        ]
        for off in officers:
            if not User.query.filter_by(username=off['username']).first():
                user = User(username=off['username'], password=generate_password_hash(off['password']), role=off['role'], full_name=off['full_name'], position=off['position'])
                db.session.add(user)

        # Seed 6 available schedule slots
        officer_list = User.query.filter_by(role='Officer').all()
        start_date = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
        for i in range(6):
            start_time = start_date + timedelta(days=i, hours=i)
            end_time = start_time + timedelta(hours=1)
            if not Schedule.query.filter_by(start_time=start_time).first():
                officer = officer_list[i % len(officer_list)] if officer_list else None
                slot = Schedule(start_time=start_time, end_time=end_time, status='Available', officer_id=officer.id if officer else None)
                db.session.add(slot)

        if not Announcement.query.first() and officer_list:
            db.session.add_all([
                Announcement(title='System Maintenance', content='The ACS system will undergo maintenance on Saturday.', officer_id=officer_list[0].id),
                Announcement(title='New Features Added', content='Check out the new announcements and activities section!', officer_id=officer_list[1].id)
            ])

        if not Activity.query.first() and officer_list:
            act1 = Activity(title='Officer Meeting', date=date.today(), start_time=time(13, 0), end_time=time(14, 0), description='Weekly alignment.', officer_id=officer_list[0].id)
            act2 = Activity(title='Student Consultation', date=date.today() + timedelta(days=1), start_time=time(9, 0), end_time=time(11, 0), description='Special consultation session.', officer_id=officer_list[1].id)
            act3 = Activity(title='Project Presentation', date=date.today() + timedelta(days=2), start_time=time(15, 0), end_time=time(16, 30), description='Final presentation.', officer_id=officer_list[2].id)
            db.session.add_all([act1, act2, act3])

        db.session.commit()
        print("Database initialized, officer accounts, 6 schedule slots, 2 announcements, and 3 activities seeded successfully.")

if __name__ == '__main__':
    init_db()
