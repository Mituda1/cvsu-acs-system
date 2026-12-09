# Enrollment/Appointment System - Development Plan

## Step 1: Initialization & Cleanup
- Read `index.html` and `style.css`.
- List all pages, features, and data fields found in the code.
- Save this information here in `PLAN.md`.
- No code changes yet.

## Step 2: Project Scaffold
- Set up the Python/Flask folder structure.
- Create `requirements.txt` and install `Flask`, `Flask-SQLAlchemy`.
- Move CSS/JS assets into the `/static` folder.

## Step 3: Database Setup
- Create `models.py` defining the tables (Users, Students, Appointments, Schedules, Announcements).
- Create `database.db` using an initialization script that includes the officer seed data.

## Step 4: Authentication
- Implement login/logout routes.
- Create the student registration logic (atomic transaction).
- Protect routes based on user role (Student vs. Officer).

## Step 5: Core Features (Student)
- Implement Dashboard and Profile update.
- Implement "View Schedules" (table format) and "Book Appointment".
- Implement "My Appointments" status tracking.

## Step 6: Core Features (Officer)
- Implement Officer Dashboard and Announcement management.
- Implement Appointment management (Approve/Reject/Complete).
- Implement Schedule management (Create/Edit/Delete slots).

## Step 7: Final Polish 
- Add color-coded status badges.
- Implement Dark/Light mode persistence.
- Test responsive layout (Sidebar/Mobile drawer).

## Teacher's required improvements (must be included)
- Middle name field in registration
- One combined appointment/schedule view
- Calendar view for officers
- Officers can mark unexpected unavailability
- Rescheduling appointments
- Calendar of activities
- Paging and table format for all lists
- Priority field with color coding (High/Medium/Low)

## UI polish (do in Step 7, not before)
- Login and signup: add a show/hide password toggle (eye icon) on every password field
- Theme toggle: replace the "Light Mode / Dark Mode" text button with a small icon or emoji button (sun/moon)
- Remove the Sign In / Sign Up tabs at the top of the auth pages (the links inside the forms already cover it)
- System Scope Notice: add a simple arrow flow, e.g. Browse → Schedule → Book → Track
- Login page: make the left info card and the Account Sign In card the same height

## Decisions (confirmed)

### Display
- Dates everywhere: "Wednesday, December 2, 2026"; times: "8:00 AM – 9:00 AM"
- Officer shown as "Full Name · Position" everywhere (e.g. Marcus Aurelius Pacetes · President)
- Priority colors: High rose, Medium amber, Low sky (original palette)

### Student side
- Booking stays a popup; Category is a dropdown: Pre-Enrollment Advising, Irregular & Shifting Guidance, Enrollment Document Verification, Schedule Conflict Inquiry, Other
- My Appointments has filter tabs: All, Pending, Approved, Rejected, Completed, Cancelled
- Students can cancel while Pending or Approved (slot returns to Available)
- Rescheduling is unlimited
- Officer remarks are always optional and shown under each appointment
- Student sees a "Needs rescheduling" notice on the affected appointment, plus a banner on the dashboard
- Students can view the Calendar of Activities and see upcoming events on their dashboard

### Officer side
- Officer creates a slot by choosing date, start time, and end time (any length)
- Unavailability: appointments already booked in a slot or day marked unavailable are flagged "Needs rescheduling" and the officer moves each one by hand (no auto-cancel)
- Officer calendar: month grid and weekly list, with a toggle
- Officers add events to the Calendar of Activities