import calendar
import re
from flask import Blueprint, render_template, session, redirect, url_for, request, flash
from functools import wraps
from app.models.models import Schedule, Appointment, User, Student, Announcement, Activity, db
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

student_bp = Blueprint('student', __name__)

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'Student':
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@student_bp.route('/dashboard')
@student_required
def dashboard():
    student = Student.query.filter_by(user_id=session['user_id']).first()
    now = datetime.now()
    needs_rescheduling_count = 0
    next_appointment = None
    if student:
        needs_rescheduling_count = Appointment.query.filter_by(student_id=student.id, needs_rescheduling=True).count()
        next_appointment = (
            Appointment.query
            .join(Schedule, Appointment.schedule_id == Schedule.id)
            .filter(Appointment.student_id == student.id)
            .filter(Appointment.status.in_(['Pending', 'Approved']))
            .filter(Schedule.start_time >= now)
            .order_by(Schedule.start_time.asc())
            .first()
        )
        if next_appointment:
            next_appointment.schedule = Schedule.query.get(next_appointment.schedule_id)
            next_appointment.officer = User.query.get(next_appointment.schedule.officer_id) if next_appointment.schedule.officer_id else None
    upcoming_activities = Activity.query.filter(
        Activity.date >= date.today()
    ).order_by(Activity.date.asc(), Activity.start_time.asc()).limit(4).all()
    latest_announcement = Announcement.query.order_by(Announcement.date_posted.desc()).first()
    if latest_announcement:
        latest_announcement.author = User.query.get(latest_announcement.officer_id)
    first_name = (student.first_name if student and student.first_name else session.get('username'))
    if now.hour < 12:
        greeting = 'Good morning'
    elif now.hour < 18:
        greeting = 'Good afternoon'
    else:
        greeting = 'Good evening'
    return render_template('student/dashboard.html',
                           username=session.get('username'),
                           first_name=first_name,
                           greeting=greeting,
                           needs_rescheduling_count=needs_rescheduling_count,
                           next_appointment=next_appointment,
                           upcoming_activities=upcoming_activities,
                           latest_announcement=latest_announcement)

@student_bp.route('/appointments')
@student_required
def appointments():
    student = Student.query.filter_by(user_id=session['user_id']).first()
    if not student:
        flash('Student record not found.', 'danger')
        return redirect(url_for('student.dashboard'))

    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'All')
    per_page = 10

    query = Appointment.query.filter_by(student_id=student.id)
    if status_filter != 'All':
        query = query.filter_by(status=status_filter)

    pagination = query.order_by(Appointment.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    appointments = pagination.items

    # Enrich appointments with officer names and schedule details
    for appt in appointments:
        slot = Schedule.query.get(appt.schedule_id)
        appt.schedule = slot
        if slot and slot.officer_id:
            appt.officer = User.query.get(slot.officer_id)
        else:
            appt.officer = None

    # Fetch available future slots for rescheduling
    available_slots = (
        Schedule.query
        .filter(Schedule.status == 'Available', Schedule.start_time > datetime.now())
        .order_by(Schedule.start_time.asc())
        .all()
    )
    for slot in available_slots:
        if slot.officer_id:
            slot.officer = User.query.get(slot.officer_id)
        else:
            slot.officer = None

    return render_template('student/appointments.html', username=session.get('username'), pagination=pagination, appointments=appointments, available_slots=available_slots, status_filter=status_filter, now=datetime.now())

@student_bp.route('/reschedule_appointment', methods=['POST'])
@student_required
def reschedule_appointment():
    appointment_id = request.form.get('appointment_id')
    new_schedule_id = request.form.get('new_schedule_id')

    if not appointment_id or not new_schedule_id:
        flash('Invalid request.', 'danger')
        return redirect(url_for('student.appointments'))

    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        flash('Appointment not found.', 'danger')
        return redirect(url_for('student.appointments'))

    # Verify student owns this appointment
    student = Student.query.filter_by(user_id=session['user_id']).first()
    if not student or appointment.student_id != student.id:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('student.appointments'))

    if appointment.status not in ['Pending', 'Approved']:
        flash('Only Pending or Approved appointments can be rescheduled.', 'danger')
        return redirect(url_for('student.appointments'))

    new_slot = Schedule.query.get(new_schedule_id)
    if not new_slot:
        flash('Slot not found.', 'danger')
        return redirect(url_for('student.appointments'))

    # Refuse slots whose start_time is in the past
    if new_slot.start_time < datetime.now():
        flash('Cannot reschedule to a slot in the past.', 'danger')
        return redirect(url_for('student.appointments'))

    # Atomically reserve the new slot
    updated = Schedule.query.filter_by(id=new_slot.id, status='Available').update({'status': 'Reserved'})
    if updated == 0:
        db.session.rollback()
        flash('Selected slot is no longer available.', 'danger')
        return redirect(url_for('student.appointments'))

    # Old slot - restore to Available only if it is Reserved
    old_slot = Schedule.query.get(appointment.schedule_id)
    if old_slot and old_slot.status == 'Reserved':
        old_slot.status = 'Available'

    # Update appointment (a new time needs a new approval)
    appointment.schedule_id = new_slot.id
    appointment.reschedule_count += 1
    appointment.needs_rescheduling = False
    was_approved = appointment.status == 'Approved'
    appointment.status = 'Pending'

    db.session.commit()
    if was_approved:
        flash('Appointment rescheduled. It is Pending again until the officer approves the new time.', 'success')
    else:
        flash('Appointment rescheduled successfully!', 'success')
    return redirect(url_for('student.appointments'))

@student_bp.route('/cancel_appointment', methods=['POST'])
@student_required
def cancel_appointment():
    appointment_id = request.form.get('appointment_id')
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        flash('Appointment not found.', 'danger')
        return redirect(url_for('student.appointments'))

    # Verify student owns this appointment
    student = Student.query.filter_by(user_id=session['user_id']).first()
    if not student or appointment.student_id != student.id:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('student.appointments'))

    if appointment.status not in ['Pending', 'Approved']:
        flash('Only Pending or Approved appointments can be cancelled.', 'danger')
        return redirect(url_for('student.appointments'))

    # Free up slot
    slot = Schedule.query.get(appointment.schedule_id)
    if slot and slot.status == 'Reserved':
        slot.status = 'Available'

    appointment.status = 'Cancelled'
    appointment.needs_rescheduling = False
    db.session.commit()
    flash('Appointment cancelled successfully!', 'success')
    return redirect(url_for('student.appointments'))

@student_bp.route('/schedule', methods=['GET', 'POST'])
@student_required
def schedule():
    student = Student.query.filter_by(user_id=session['user_id']).first()

    if request.method == 'POST':
        schedule_id = request.form.get('schedule_id')
        category = request.form.get('category')
        concern_details = request.form.get('concern_details')
        priority = request.form.get('priority')

        # Validate category
        valid_categories = [
            'Pre-Enrollment Advising',
            'Irregular & Shifting Guidance',
            'Enrollment Document Verification',
            'Schedule Conflict Inquiry',
            'Other'
        ]
        if category not in valid_categories:
            flash('Invalid category.', 'danger')
            return redirect(url_for('student.schedule'))

        # Validate priority
        valid_priorities = ['High', 'Medium', 'Low']
        if priority not in valid_priorities:
            flash('Invalid priority.', 'danger')
            return redirect(url_for('student.schedule'))

        # Validate concern_details
        if not concern_details or not concern_details.strip():
            flash('Concern details are required.', 'danger')
            return redirect(url_for('student.schedule'))
        concern_details = concern_details.strip()
        if len(concern_details) > 1000:
            flash('Concern details must be at most 1000 characters.', 'danger')
            return redirect(url_for('student.schedule'))

        slot = Schedule.query.get(schedule_id)
        if not slot:
            flash('Slot not found.', 'danger')
            return redirect(url_for('student.schedule'))

        # Refuse slots whose start_time is in the past
        if slot.start_time < datetime.now():
            flash('Cannot book a slot in the past.', 'danger')
            return redirect(url_for('student.schedule'))

        if slot.status != 'Available':
            flash('Slot not available.', 'danger')
            return redirect(url_for('student.schedule'))

        # Atomically reserve the slot
        updated = Schedule.query.filter_by(id=slot.id, status='Available').update({'status': 'Reserved'})
        if updated == 0:
            db.session.rollback()
            flash('Slot is no longer available.', 'danger')
            return redirect(url_for('student.schedule'))

        # Create Appointment only if reservation succeeded
        if student:
            new_app = Appointment(
                student_id=student.id,
                schedule_id=slot.id,
                category=category,
                concern_details=concern_details,
                priority=priority,
                status='Pending'
            )
            db.session.add(new_app)
            db.session.commit()
            flash('Appointment booked successfully!', 'success')
        else:
            flash('Student record not found.', 'danger')
        return redirect(url_for('student.schedule'))

    now = datetime.now()
    open_slots = (
        Schedule.query
        .filter(Schedule.status == 'Available', Schedule.start_time > now)
        .order_by(Schedule.start_time.asc())
        .limit(60)
        .all()
    )
    slot_days = []
    for slot in open_slots:
        slot.officer = User.query.get(slot.officer_id) if slot.officer_id else None
        if not slot_days or slot_days[-1][0] != slot.start_time.date():
            slot_days.append((slot.start_time.date(), []))
        slot_days[-1][1].append(slot)

    # Fetch student's next 5 active appointments (Pending or Approved), ordered by slot start time
    active_appointments = []
    if student:
        active_appointments = (
            Appointment.query
            .join(Schedule, Appointment.schedule_id == Schedule.id)
            .filter(Appointment.student_id == student.id)
            .filter(Appointment.status.in_(['Pending', 'Approved']))
            .order_by(Schedule.start_time.asc())
            .limit(3)
            .all()
        )
        # Enrich with officer and schedule
        for appt in active_appointments:
            appt.schedule = Schedule.query.get(appt.schedule_id)
            if appt.schedule and appt.schedule.officer_id:
                appt.officer = User.query.get(appt.schedule.officer_id)
            else:
                appt.officer = None

    return render_template('student/schedule.html', username=session.get('username'), slot_days=slot_days, active_appointments=active_appointments, now=now)

@student_bp.route('/announcements')
@student_required
def announcements():
    page = request.args.get('page', 1, type=int)
    pagination = Announcement.query.order_by(
        Announcement.date_posted.desc()
    ).paginate(page=page, per_page=10, error_out=False)
    for ann in pagination.items:
        ann.author = User.query.get(ann.officer_id)

    return render_template('student/announcements.html',
                           username=session.get('username'),
                           pagination=pagination,
                           now=datetime.utcnow())

@student_bp.route('/activities')
@student_required
def activities():
    month_str = request.args.get('month')
    today_date = date.today()

    if month_str:
        try:
            parsed_date = datetime.strptime(month_str, '%Y-%m').date()
            year = parsed_date.year
            month = parsed_date.month
        except ValueError:
            year = today_date.year
            month = today_date.month
    else:
        year = today_date.year
        month = today_date.month

    cal = calendar.Calendar(firstweekday=6)
    month_days_matrix = cal.monthdayscalendar(year, month)
    month_first_day = date(year, month, 1)
    month_header_str = month_first_day.strftime('%B %Y')
    month_param_str = f"{year}-{month:02d}"

    if month == 1:
        prev_month_str = f"{year-1}-12"
        next_month_str = f"{year}-02"
    elif month == 12:
        prev_month_str = f"{year}-11"
        next_month_str = f"{year+1}-01"
    else:
        prev_month_str = f"{year}-{month-1:02d}"
        next_month_str = f"{year}-{month+1:02d}"

    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)

    activities_this_month = Activity.query.filter(
        Activity.date >= start_date,
        Activity.date <= end_date
    ).all()

    activities_by_day = {}
    for act in activities_this_month:
        activities_by_day.setdefault(act.date.day, []).append({
            'id': act.id,
            'title': act.title,
            'date': act.date.strftime('%Y-%m-%d'),
            'time': f"{act.start_time.strftime('%I:%M %p')} – {act.end_time.strftime('%I:%M %p')}",
            'description': act.description or ''
        })

    upcoming_activities = Activity.query.filter(
        Activity.date >= today_date
    ).order_by(Activity.date.asc(), Activity.start_time.asc()).limit(10).all()

    return render_template('student/activities.html',
                           username=session.get('username'),
                           year=year,
                           month=month,
                           month_header_str=month_header_str,
                           month_param_str=month_param_str,
                           prev_month_str=prev_month_str,
                           next_month_str=next_month_str,
                           month_days_matrix=month_days_matrix,
                           today_date=today_date,
                           activities_by_day=activities_by_day,
                           upcoming_activities=upcoming_activities)

@student_bp.route('/profile', methods=['GET', 'POST'])
@student_required
def profile():
    user = User.query.get(session['user_id'])
    student = Student.query.filter_by(user_id=session['user_id']).first()

    if request.method == 'POST' and student:
        action = request.form.get('action')
        if action == 'name':
            first_name = request.form.get('first_name', '').strip()
            middle_name = request.form.get('middle_name', '').strip()
            last_name = request.form.get('last_name', '').strip()
            if not first_name or not last_name or len(first_name) > 80 or len(last_name) > 80 or len(middle_name) > 50:
                flash('First and last name are required (80 characters max).', 'danger')
            else:
                student.first_name = first_name
                student.last_name = last_name
                user.middle_name = middle_name or None
                db.session.commit()
                flash('Name updated.', 'success')
        elif action == 'email':
            email = request.form.get('email', '').strip().lower()
            if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email) or len(email) > 120:
                flash('Please enter a valid email address.', 'danger')
            elif Student.query.filter(Student.email == email, Student.id != student.id).first():
                flash('That email is already used by another account.', 'danger')
            else:
                student.email = email
                db.session.commit()
                flash('Email updated.', 'success')
        elif action == 'username':
            new_username = request.form.get('username', '').strip()
            if not re.fullmatch(r'[A-Za-z0-9._-]{3,80}', new_username):
                flash('Username must be 3-80 characters: letters, numbers, dot, dash or underscore.', 'danger')
            elif new_username == user.username:
                flash('That is already your username.', 'danger')
            elif User.query.filter(User.username == new_username, User.id != user.id).first():
                flash('That username is already taken.', 'danger')
            else:
                user.username = new_username
                db.session.commit()
                session['username'] = new_username
                flash('Username updated. Use it the next time you sign in.', 'success')
        elif action == 'password':
            current = request.form.get('current_password', '')
            new = request.form.get('new_password', '')
            confirm = request.form.get('confirm_password', '')
            if not check_password_hash(user.password, current):
                flash('Current password is incorrect.', 'danger')
            elif len(new) < 8:
                flash('New password must be at least 8 characters.', 'danger')
            elif new != confirm:
                flash('New passwords do not match.', 'danger')
            else:
                user.password = generate_password_hash(new)
                db.session.commit()
                flash('Password changed successfully.', 'success')
        return redirect(url_for('student.profile'))

    return render_template('student/profile.html',
                           username=session.get('username'),
                           user=user,
                           student=student)
