# Development Plan

CvSU Bacoor ACS Appointment System

Our three-week plan for building the system, plus the decisions we agreed on before starting.

## Week 1 - Planning, setup and the student side

Planning
- Go through our index.html and style.css prototype.
- List all the pages, features and data fields so we know what to build.
- Agree on the decisions below (display format, student rules, officer rules).

Project setup and database
- Set up the Flask folders: app, routes, models, templates, static.
- requirements.txt with Flask, Flask-SQLAlchemy and Werkzeug.
- Move the CSS and JS into the static folder.
- models.py tables: Users, Students, Schedules, Appointments, Announcements, Activities.
- init_db.py to create the database and the four officer accounts.

Login and accounts
- Login and logout.
- Student sign up, with the middle name field. Save the user and student records together.
- Students and officers can only open their own pages.

Student booking
- Student dashboard and profile.
- Show the open times and book one through a popup.
- Concern dropdown and priority (High, Medium, Low).

## Week 2 - Appointments, the officer side and calendars

My Appointments
- List of the student's appointments with status filters.
- Cancel while Pending or Approved, and free the slot again.
- Show officer remarks.
- Show upcoming appointments on the booking page too, so appointments and schedule are in one view.

Officer appointments
- Officer dashboard with pending requests.
- Approve, reject or complete appointments, with optional remarks.

Officer schedule
- Create, edit and delete time slots.
- Mark a slot or a whole day as unavailable.
- Flag the affected appointments as needing a new time.
- Rescheduling for both students and officers.

Calendars
- Officer calendar with month and week views.
- Activities calendar that officers fill in and students can view.
- Upcoming activities on the student dashboard.

## Week 3 - Finishing, security and testing

Announcements, paging and tables
- Officers post and delete announcements. Students read them.
- Paging and table format for the lists.

UI polish
- Colored status and priority badges.
- Dark and light mode with a sun/moon button.
- Show/hide button on password fields.
- Layout for phones (menu drawer, tables become cards).

Security
- Hash passwords.
- CSRF token on every form.
- Lock login for 5 minutes after 5 wrong passwords.
- Check that users can only touch their own data.
- Random secret key kept outside the code.
- Error pages for 400, 404 and 500.

Testing and presentation prep
- Test every feature as a student and as an officer, on laptop and on phone, in light and dark mode.
- Fix the bugs we find.
- Clear out test data and write the README.
- Practice the demo and prepare the demo accounts and open times.

## Decisions

Display
- Dates are written like Wednesday, December 2, 2026 and times like 8:00 AM - 9:00 AM.
- Officers are shown with their name and position, for example Marcus Aurelius Pacetes · President.
- Priority colors: High is rose, Medium is amber, Low is sky.

Students
- Booking happens in a popup. The concern is chosen from: Pre-Enrollment Advising, Irregular & Shifting Guidance, Enrollment Document Verification, Schedule Conflict Inquiry, Other.
- Only future open times are listed, so nobody can book a time that already passed.
- My Appointments can be filtered by All, Pending, Approved, Completed, Rejected and Cancelled.
- If a pending appointment's date passes and it was never approved, it shows as Expired.
- Students can cancel while it's Pending or Approved, and the slot opens up again.
- No limit on rescheduling, but after a reschedule the appointment goes back to Pending until the officer approves the new time.
- Officer remarks are optional and show up in the appointment details.
- If an officer can't make it, the student sees "Needs a new time" on the appointment and a notice on the dashboard.

Officers
- A slot is made by picking a date, start time and end time. It can be any length.
- When a slot or a day is marked unavailable, the appointments in it get flagged and the officer reschedules each one manually. Nothing is cancelled automatically.
- A slot that still has a student on it can't be set back to Available until that student is moved.
- Officers add the events for the activities calendar.
- Officers can change their username and password on their profile page.
