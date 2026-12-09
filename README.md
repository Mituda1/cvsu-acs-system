# CvSU Bacoor ACS Appointment System

A web app for our org, the Association of Computer Studies (ACS) at CvSU Bacoor City Campus. Students can book enrollment advising with ACS officers online instead of lining up or messaging officers one by one, and officers can manage their schedules and appointments in one place.

It only covers pre-enrollment advising, checklist verification and inquiries. It doesn't do official enrollment, tuition or grades.

## What it can do

**Students**
- Create an account and sign in
- See open consultation times and book one (pick a concern, describe it, set how urgent it is)
- Track appointments: Pending, Approved, Rejected, Completed, Cancelled. If a pending appointment's date passes, it shows as Expired.
- Reschedule or cancel an appointment
- Read announcements and see upcoming ACS activities on a calendar
- Edit their profile and change their password

**Officers**
- Dashboard with pending requests and today's appointments
- Approve, reject or complete appointments, with remarks
- Create, edit and delete time slots, or mark a slot or a whole day unavailable
- Reschedule a student when a slot becomes unavailable
- Calendar with month and week views
- Post announcements and manage activities
- Profile page to change username and password

**Other stuff**
- Light and dark mode
- Works on phones (the menu turns into a drawer, tables turn into cards)
- Basic security: hashed passwords, CSRF tokens on every form, login lockout after 5 wrong tries, and checks so users can only touch their own data

## Built with

- Python + Flask
- SQLite with Flask-SQLAlchemy
- Jinja templates, plain CSS and a little JavaScript

## How to run it

You need Python 3.11 or newer.

```
pip install -r requirements.txt
python init_db.py
python run.py
```

Then open http://127.0.0.1:5000 in your browser.

`init_db.py` creates the database and the four demo officer accounts below. Students can sign up on the Create Account page.

| Username | Officer |
|---|---|
| ofc_pacetes | Marcus Aurelius Pacetes, President |
| ofc_mallorca | Kate Mallorca, Vice President |
| ofc_mituda | Jeremy Mituda, Secretary |
| ofc_quiao | Arianne Mae Quiao, Treasurer |

The demo password for all of them is `password123`. Change it from the Profile page if you use this for anything real.

To run in debug mode (auto-reload while editing):

```
$env:FLASK_DEBUG="1"
python run.py
```

## Project structure

```
app/
  __init__.py      app setup, CSRF, error pages
  models/          database tables
  routes/          auth.py, student.py, officer.py
  templates/       pages for auth, student, officer, errors
  static/          style.css, ui.js
init_db.py         creates the database and demo officers
run.py             starts the app
```

## Things I'd add next

- Email or SMS reminders before an appointment
- A real production setup (proper web server, HTTPS, database backups)
- A shared login-attempt limit if it ever runs on more than one server
- An admin page for managing officer accounts

## Notes

I used AI tools (Claude) to help with design ideas, debugging and testing while building this, and checked each change myself.
