import calendar
import re
from flask import Blueprint, render_template, session, redirect, url_for, request, flash
from functools import wraps
from app.models.models import Schedule, Appointment, User, Student, Announcement, Activity, db
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

officer_bp = Blueprint('officer', __name__)

def officer_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'Officer':
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@officer_bp.route('/dashboard')
@officer_required
def dashboard():
    user = User.query.get(session['user_id'])

    # Get officer's schedule IDs
    officer_schedules = Schedule.query.filter_by(officer_id=user.id).all()
    slot_ids = [s.id for s in officer_schedules]

    pending_count = 0
    approved_count = 0
    todays_count = 0
    needs_rescheduling_count = 0
    latest_pending = []

    if slot_ids:
        # Counts
        pending_count = Appointment.query.filter(Appointment.schedule_id.in_(slot_ids), Appointment.status == 'Pending').count()
        approved_count = Appointment.query.filter(Appointment.schedule_id.in_(slot_ids), Appointment.status == 'Approved').count()
        needs_rescheduling_count = Appointment.query.filter(Appointment.schedule_id.in_(slot_ids), Appointment.needs_rescheduling == True).count()

        # Today's appointments (start_time falls on today's date)
        today_start = datetime.combine(date.today(), datetime.min.time())
        today_end = datetime.combine(date.today(), datetime.max.time())

        today_slot_ids = [s.id for s in officer_schedules if s.start_time and today_start <= s.start_time <= today_end]
        if today_slot_ids:
            todays_count = Appointment.query.filter(Appointment.schedule_id.in_(today_slot_ids), Appointment.status.in_(['Pending', 'Approved'])).count()

        # Latest 5 Pending requests
        latest_pending_appts = Appointment.query.filter(Appointment.schedule_id.in_(slot_ids), Appointment.status == 'Pending')\
            .order_by(Appointment.id.desc()).limit(5).all()

        for appt in latest_pending_appts:
            appt.student = Student.query.get(appt.student_id)
            appt.schedule = Schedule.query.get(appt.schedule_id)
            latest_pending.append(appt)

    display_name = f"{user.full_name} · {user.position}" if user.full_name and user.position else (user.full_name or user.username)

    return render_template('officer/dashboard.html',
                           username=session.get('username'),
                           user=user,
                           display_name=display_name,
                           pending_count=pending_count,
                           approved_count=approved_count,
                           todays_count=todays_count,
                           needs_rescheduling_count=needs_rescheduling_count,
                           latest_pending=latest_pending)

@officer_bp.route('/appointments')
@officer_required
def appointments():
    user = User.query.get(session['user_id'])
    display_name = f"{user.full_name} · {user.position}" if user.full_name and user.position else (user.full_name or user.username)

    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'All')
    per_page = 10

    officer_schedules = Schedule.query.filter_by(officer_id=user.id).all()
    slot_ids = [s.id for s in officer_schedules]

    # Fetch available slots for rescheduling
    officer_available_slots = (
        Schedule.query
        .filter(Schedule.officer_id == user.id, Schedule.status == 'Available', Schedule.start_time > datetime.now())
        .order_by(Schedule.start_time.asc())
        .all()
    )

    appointments_list = []
    pagination = None

    if slot_ids:
        query = Appointment.query.filter(Appointment.schedule_id.in_(slot_ids))
        if status_filter != 'All':
            query = query.filter_by(status=status_filter)

        pagination = query.order_by(Appointment.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
        appointments_items = pagination.items

        for appt in appointments_items:
            appt.student = Student.query.get(appt.student_id)
            appt.schedule = Schedule.query.get(appt.schedule_id)
            appointments_list.append(appt)

    return render_template('officer/appointments.html',
                           username=session.get('username'),
                           user=user,
                           display_name=display_name,
                           pagination=pagination,
                           appointments=appointments_list,
                           officer_available_slots=officer_available_slots,
                           status_filter=status_filter)

@officer_bp.route('/announcements', methods=['GET', 'POST'])
@officer_required
def announcements():
    user = User.query.get(session['user_id'])
    display_name = f"{user.full_name} · {user.position}" if user.full_name and user.position else (user.full_name or user.username)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        if title and content:
            db.session.add(Announcement(title=title, content=content, officer_id=user.id))
            db.session.commit()
            flash('Announcement posted successfully.', 'success')
        else:
            flash('Title and content are required.', 'danger')
        return redirect(url_for('officer.announcements'))

    page = request.args.get('page', 1, type=int)
    pagination = Announcement.query.order_by(
        Announcement.date_posted.desc()
    ).paginate(page=page, per_page=10, error_out=False)
    for ann in pagination.items:
        ann.author = User.query.get(ann.officer_id)

    return render_template('officer/announcements.html',
                           username=session.get('username'),
                           user=user,
                           display_name=display_name,
                           pagination=pagination)

@officer_bp.route('/announcements/delete/<int:id>', methods=['POST'])
@officer_required
def delete_announcement(id):
    ann = Announcement.query.get_or_404(id)
    if ann.officer_id != session['user_id']:
        flash('Unauthorized.', 'danger')
    else:
        db.session.delete(ann)
        db.session.commit()
        flash('Announcement deleted.', 'success')
    return redirect(url_for('officer.announcements'))

@officer_bp.route('/activities', methods=['GET', 'POST'])
@officer_required
def activities():
    user = User.query.get(session['user_id'])
    display_name = f"{user.full_name} · {user.position}" if user.full_name and user.position else (user.full_name or user.username)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        date_str = request.form.get('date', '')
        start_time_str = request.form.get('start_time', '')
        end_time_str = request.form.get('end_time', '')
        description = request.form.get('description', '').strip()

        try:
            act_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            start_t = datetime.strptime(start_time_str, '%H:%M').time()
            end_t = datetime.strptime(end_time_str, '%H:%M').time()

            if not title:
                flash('Title is required.', 'danger')
            elif act_date < date.today():
                flash('Cannot create activities in the past.', 'danger')
            elif end_t <= start_t:
                flash('End time must be after start time.', 'danger')
            else:
                new_act = Activity(
                    title=title,
                    date=act_date,
                    start_time=start_t,
                    end_time=end_t,
                    description=description or None,
                    officer_id=user.id
                )
                db.session.add(new_act)
                db.session.commit()
                flash('Activity added successfully.', 'success')
        except ValueError:
            flash('Invalid date or time format.', 'danger')
        return redirect(url_for('officer.activities'))

    page = request.args.get('page', 1, type=int)
    pagination = Activity.query.order_by(
        Activity.date.desc(),
        Activity.start_time.desc()
    ).paginate(page=page, per_page=10, error_out=False)

    return render_template('officer/activities.html',
                           username=session.get('username'),
                           user=user,
                           display_name=display_name,
                           today=date.today().isoformat(),
                           pagination=pagination)

@officer_bp.route('/activities/edit/<int:id>', methods=['POST'])
@officer_required
def edit_activity(id):
    act = Activity.query.get_or_404(id)
    if act.officer_id != session['user_id']:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('officer.activities'))

    title = request.form.get('title', '').strip()
    date_str = request.form.get('date', '')
    start_time_str = request.form.get('start_time', '')
    end_time_str = request.form.get('end_time', '')
    description = request.form.get('description', '').strip()

    try:
        act_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        start_t = datetime.strptime(start_time_str, '%H:%M').time()
        end_t = datetime.strptime(end_time_str, '%H:%M').time()

        if not title:
            flash('Title is required.', 'danger')
        elif act_date < date.today():
            flash('Cannot set date in the past.', 'danger')
        elif end_t <= start_t:
            flash('End time must be after start time.', 'danger')
        else:
            act.title = title
            act.date = act_date
            act.start_time = start_t
            act.end_time = end_t
            act.description = description or None
            db.session.commit()
            flash('Activity updated successfully.', 'success')
    except ValueError:
        flash('Invalid date or time format.', 'danger')
    return redirect(url_for('officer.activities'))

@officer_bp.route('/activities/delete/<int:id>', methods=['POST'])
@officer_required
def delete_activity(id):
    act = Activity.query.get_or_404(id)
    if act.officer_id != session['user_id']:
        flash('Unauthorized.', 'danger')
    else:
        db.session.delete(act)
        db.session.commit()
        flash('Activity deleted.', 'success')
    return redirect(url_for('officer.activities'))

@officer_bp.route('/calendar')
@officer_required
def calendar_view():
    user = User.query.get(session['user_id'])
    display_name = f"{user.full_name} · {user.position}" if user.full_name and user.position else (user.full_name or user.username)

    view_type = request.args.get('view', 'month')

    # Parse month parameter (?month=YYYY-MM)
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

    # Parse week parameter (?week=YYYY-MM-DD representing any day in that week, or default to current week)
    week_str = request.args.get('week')
    if week_str:
        try:
            week_ref_date = datetime.strptime(week_str, '%Y-%m-%d').date()
        except ValueError:
            week_ref_date = today_date
    else:
        week_ref_date = today_date

    # Fetch all slots for this officer
    officer_schedules = Schedule.query.filter_by(officer_id=user.id).all()

    # Attach associated appointment if any
    for s in officer_schedules:
        s.appointment = Appointment.query.filter_by(schedule_id=s.id).first()
        if s.appointment:
            s.appointment.student = Student.query.get(s.appointment.student_id)

    # Month View calculations
    cal = calendar.Calendar(firstweekday=6) # Sunday start
    month_days_matrix = cal.monthdayscalendar(year, month)

    # Header string e.g. "December 2026"
    month_first_day = date(year, month, 1)
    month_header_str = month_first_day.strftime('%B %Y')
    month_param_str = f"{year}-{month:02d}"

    # Previous and Next month links
    if month == 1:
        prev_month_str = f"{year-1}-12"
        next_month_str = f"{year}-02"
    elif month == 12:
        prev_month_str = f"{year}-11"
        next_month_str = f"{year+1}-01"
    else:
        prev_month_str = f"{year}-{month-1:02d}"
        next_month_str = f"{year}-{month+1:02d}"

    # Week View calculations (Sunday to Saturday)
    # Find Sunday of the week for week_ref_date
    # weekday(): Mon=0, Sun=6. Days since Sunday = (weekday() + 1) % 7
    days_since_sunday = (week_ref_date.weekday() + 1) % 7
    week_start = week_ref_date - timedelta(days=days_since_sunday)
    week_days = [week_start + timedelta(days=i) for i in range(7)]

    week_header_str = f"{week_days[0].strftime('%B %d, %Y')} – {week_days[6].strftime('%B %d, %Y')}"

    prev_week_date = week_start - timedelta(days=7)
    next_week_date = week_start + timedelta(days=7)
    prev_week_str = prev_week_date.strftime('%Y-%m-%d')
    next_week_str = next_week_date.strftime('%Y-%m-%d')

    return render_template('officer/calendar.html',
                           username=session.get('username'),
                           user=user,
                           display_name=display_name,
                           view_type=view_type,
                           year=year,
                           month=month,
                           month_header_str=month_header_str,
                           month_param_str=month_param_str,
                           prev_month_str=prev_month_str,
                           next_month_str=next_month_str,
                           month_days_matrix=month_days_matrix,
                           week_days=week_days,
                           week_header_str=week_header_str,
                           prev_week_str=prev_week_str,
                           next_week_str=next_week_str,
                           today_date=today_date,
                           date=date,
                           officer_schedules=officer_schedules,
                           week_ref_str=week_ref_date.strftime('%Y-%m-%d'))

@officer_bp.route('/schedule', methods=['GET', 'POST'])
@officer_required
def schedule():
    user = User.query.get(session['user_id'])
    display_name = f"{user.full_name} · {user.position}" if user.full_name and user.position else (user.full_name or user.username)

    if request.method == 'POST':
        date_str = request.form.get('date')
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')

        try:
            start_dt = datetime.strptime(f"{date_str} {start_time_str}", '%Y-%m-%d %H:%M')
            end_dt = datetime.strptime(f"{date_str} {end_time_str}", '%Y-%m-%d %H:%M')

            if start_dt < datetime.now():
                flash('Cannot create slots in the past.', 'danger')
            elif end_dt <= start_dt:
                flash('End time must be after start time.', 'danger')
            else:
                # Overlap check
                overlap = Schedule.query.filter(
                    Schedule.officer_id == user.id,
                    Schedule.start_time < end_dt,
                    Schedule.end_time > start_dt
                ).first()

                if overlap:
                    flash('Time slot overlaps with an existing schedule.', 'danger')
                else:
                    new_slot = Schedule(start_time=start_dt, end_time=end_dt, officer_id=user.id, status='Available')
                    db.session.add(new_slot)
                    db.session.commit()
                    flash('Schedule slot created successfully.', 'success')
        except ValueError:
            flash('Invalid date or time format.', 'danger')
        return redirect(url_for('officer.schedule'))

    page = request.args.get('page', 1, type=int)
    pagination = Schedule.query.filter_by(officer_id=user.id).order_by(Schedule.start_time.asc()).paginate(page=page, per_page=10, error_out=False)

    return render_template('officer/schedule.html',
                           username=session.get('username'),
                           user=user,
                           display_name=display_name,
                           pagination=pagination)

@officer_bp.route('/schedule/mark_unavailable/<int:id>', methods=['POST'])
@officer_required
def mark_unavailable(id):
    user = User.query.get(session['user_id'])
    slot = Schedule.query.get_or_404(id)
    if slot.officer_id != user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('officer.schedule'))

    reason = request.form.get('reason', '')

    # Check for appointment
    appt = Appointment.query.filter_by(schedule_id=slot.id).filter(Appointment.status.in_(['Pending', 'Approved'])).first()
    if appt:
        appt.needs_rescheduling = True
        appt.remarks = f"{appt.remarks if appt.remarks else ''} [Unavailable: {reason}]".strip()

    slot.status = 'Unavailable'
    db.session.commit()
    flash('Slot marked as unavailable.', 'success')
    return redirect(url_for('officer.schedule'))

@officer_bp.route('/schedule/mark_available/<int:id>', methods=['POST'])
@officer_required
def mark_available(id):
    user = User.query.get(session['user_id'])
    slot = Schedule.query.get_or_404(id)
    if slot.officer_id != user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('officer.schedule'))

    active = Appointment.query.filter_by(schedule_id=slot.id).filter(Appointment.status.in_(['Pending', 'Approved'])).first()
    if active:
        flash('This slot still has a student appointment. Reschedule the student first.', 'danger')
        return redirect(url_for('officer.schedule'))

    slot.status = 'Available'
    db.session.commit()
    flash('Slot marked as available.', 'success')
    return redirect(url_for('officer.schedule'))

@officer_bp.route('/schedule/<int:id>/delete', methods=['POST'])
@officer_required
def delete_schedule(id):
    user = User.query.get(session['user_id'])
    slot = Schedule.query.get_or_404(id)
    if slot.officer_id != user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('officer.schedule'))

    if slot.status != 'Available':
        flash('Only Available slots can be deleted.', 'danger')
        return redirect(url_for('officer.schedule'))

    db.session.delete(slot)
    db.session.commit()
    flash('Slot deleted successfully.', 'success')
    return redirect(url_for('officer.schedule'))

@officer_bp.route('/schedule/<int:id>/edit', methods=['POST'])
@officer_required
def edit_schedule(id):
    user = User.query.get(session['user_id'])
    slot = Schedule.query.get_or_404(id)
    if slot.officer_id != user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('officer.schedule'))

    if slot.status != 'Available':
        flash('Only Available slots can be edited.', 'danger')
        return redirect(url_for('officer.schedule'))

    date_str = request.form.get('date')
    start_time_str = request.form.get('start_time')
    end_time_str = request.form.get('end_time')

    try:
        start_dt = datetime.strptime(f"{date_str} {start_time_str}", '%Y-%m-%d %H:%M')
        end_dt = datetime.strptime(f"{date_str} {end_time_str}", '%Y-%m-%d %H:%M')

        if start_dt < datetime.now():
            flash('Cannot create slots in the past.', 'danger')
        elif end_dt <= start_dt:
            flash('End time must be after start time.', 'danger')
        else:
            # Overlap check
            overlap = Schedule.query.filter(
                Schedule.officer_id == user.id,
                Schedule.id != slot.id,
                Schedule.start_time < end_dt,
                Schedule.end_time > start_dt
            ).first()

            if overlap:
                flash('Time slot overlaps with an existing schedule.', 'danger')
            else:
                slot.start_time = start_dt
                slot.end_time = end_dt
                db.session.commit()
                flash('Schedule slot updated successfully.', 'success')
    except ValueError:
        flash('Invalid date or time format.', 'danger')
    return redirect(url_for('officer.schedule'))

@officer_bp.route('/schedule/mark_day_unavailable', methods=['POST'])
@officer_required
def mark_day_unavailable():
    user = User.query.get(session['user_id'])
    date_str = request.form.get('date')
    reason = request.form.get('reason', '')
    try:
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        schedules = Schedule.query.filter(
            Schedule.officer_id == user.id,
            db.func.date(Schedule.start_time) == target_date
        ).all()

        for slot in schedules:
            appt = Appointment.query.filter_by(schedule_id=slot.id).filter(Appointment.status.in_(['Pending', 'Approved'])).first()
            if appt:
                appt.needs_rescheduling = True
                appt.remarks = f"{appt.remarks if appt.remarks else ''} [Unavailable: {reason}]".strip()
            slot.status = 'Unavailable'

        db.session.commit()
        flash(f'All slots on {date_str} marked as unavailable.', 'success')
    except ValueError:
        flash('Invalid date.', 'danger')
    return redirect(url_for('officer.schedule'))

@officer_bp.route('/reschedule_appointment', methods=['POST'])
@officer_required
def reschedule_appointment():
    appointment_id = request.form.get('appointment_id')
    new_schedule_id = request.form.get('new_schedule_id')

    appointment = Appointment.query.get(appointment_id)
    new_slot = Schedule.query.get(new_schedule_id)

    user = User.query.get(session['user_id'])
    # Verify officer owns this appointment's current slot
    if not appointment:
        flash('Appointment not found.', 'danger')
        return redirect(url_for('officer.appointments'))

    current_slot = Schedule.query.get(appointment.schedule_id)
    if not current_slot or current_slot.officer_id != user.id:
        flash('Unauthorized: appointment does not belong to your schedule.', 'danger')
        return redirect(url_for('officer.appointments'))

    # Verify officer owns the new slot
    if not new_slot or new_slot.officer_id != user.id:
        flash('Unauthorized: new slot does not belong to your schedule.', 'danger')
        return redirect(url_for('officer.appointments'))

    if new_slot.start_time < datetime.now():
        flash('Cannot reschedule to a slot in the past.', 'danger')
        return redirect(url_for('officer.appointments'))

    # Atomically reserve the new slot
    updated = Schedule.query.filter_by(id=new_slot.id, status='Available').update({'status': 'Reserved'})
    if updated == 0:
        db.session.rollback()
        flash('Selected slot is no longer available.', 'danger')
        return redirect(url_for('officer.appointments'))

    # Old slot becomes Unavailable (intended)
    if current_slot:
        current_slot.status = 'Unavailable'

    appointment.schedule_id = new_slot.id
    appointment.reschedule_count += 1
    appointment.needs_rescheduling = False

    db.session.commit()
    flash('Appointment rescheduled successfully.', 'success')
    return redirect(url_for('officer.appointments'))

@officer_bp.route('/action_appointment', methods=['POST'])
@officer_required
def action_appointment():
    appointment_id = request.form.get('appointment_id')
    action = request.form.get('action') # Approve, Reject, Complete
    remarks = request.form.get('remarks')

    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        flash('Appointment not found.', 'danger')
        return redirect(url_for('officer.appointments'))

    # Verify officer owns this schedule slot
    user = User.query.get(session['user_id'])
    slot = Schedule.query.get(appointment.schedule_id)
    if not slot or slot.officer_id != user.id:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('officer.appointments'))

    if action == 'Approve':
        if appointment.status == 'Pending':
            appointment.status = 'Approved'
            if remarks:
                appointment.remarks = remarks
            slot.status = 'Reserved'
            db.session.commit()
            flash('Appointment approved successfully.', 'success')
        else:
            flash('Appointment is not in Pending status.', 'warning')

    elif action == 'Reject':
        if appointment.status == 'Pending':
            appointment.status = 'Rejected'
            if remarks:
                appointment.remarks = remarks
            if slot.status == 'Reserved':
                slot.status = 'Available'
            db.session.commit()
            flash('Appointment rejected.', 'success')
        else:
            flash('Appointment is not in Pending status.', 'warning')

    elif action == 'Complete':
        if appointment.status == 'Approved':
            appointment.status = 'Completed'
            if remarks:
                appointment.remarks = remarks
            slot.status = 'Reserved' # Leave slot Reserved as requested ("Approving and completing leave the slot Reserved")
            db.session.commit()
            flash('Appointment marked as completed.', 'success')
        else:
            flash('Appointment must be Approved before completion.', 'warning')
    else:
        flash('Invalid action.', 'danger')

    return redirect(url_for('officer.appointments'))


@officer_bp.route('/profile', methods=['GET', 'POST'])
@officer_required
def profile():
    user = User.query.get(session['user_id'])

    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'username':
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
                flash('Username updated. Use it the next time you log in.', 'success')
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
        return redirect(url_for('officer.profile'))

    display_name = f"{user.full_name} · {user.position}" if user.full_name and user.position else (user.full_name or user.username)
    return render_template('officer/profile.html',
                           username=session.get('username'),
                           user=user,
                           display_name=display_name)
