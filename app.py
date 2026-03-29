from flask import Flask, render_template, request, redirect, session, send_from_directory, flash, url_for
from flask_mysqldb import MySQL
from flask_mail import Mail, Message
import uuid
import bcrypt
from datetime import datetime, timedelta
from datetime import date
from datetime import time
import os
from ai_model import detect_capacity

app = Flask(__name__)
app.secret_key = "secretkey123"

UPLOAD_FOLDER = "static/classroom_images"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

today = date.today()

# ---------------- MYSQL CONFIG ----------------
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Parislove@143'
app.config['MYSQL_DB'] = 'classroom_booking'

mysql = MySQL(app)

# ---------------- MAIL CONFIG ----------------
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'saisriramyasetti@gmail.com'
app.config['MAIL_PASSWORD'] = 'owfi hgam rrax wbic'

mail = Mail(app)

# ---------------- STATIC CSS ----------------
@app.route('/css/<path:filename>')
def send_css(filename):
    return send_from_directory('css', filename)

# ---------------- HOME ----------------
@app.route('/')
def index():
    return render_template('index.html')

# ---------------- ADMIN LOGIN ----------------
@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    ADMIN_USERNAME = "admin"
    ADMIN_PASSWORD = "admin123"

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect('/admin-dashboard')
        else:
            flash("Invalid Admin Credentials")

    return render_template('admin_login.html')

# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin-dashboard')
def admin_dashboard():
    if 'admin_logged_in' not in session:
        return redirect('/admin')

    today = date.today()
    now = datetime.now().time()
    cur = mysql.connection.cursor()

    # ---------------- FETCH BOOKINGS ----------------
    cur.execute("""
        SELECT f.faculty_name, c.room_number, b.booking_date, b.start_time, b.end_time, b.status
        FROM classroom_bookings b
        JOIN classrooms c ON b.classroom_id = c.id
        JOIN faculty f ON b.faculty_id = f.id
        WHERE b.booking_date > %s OR (b.booking_date = %s AND b.end_time > %s)
        ORDER BY b.booking_date, b.start_time
    """, (today, today, now))
    bookings_data = cur.fetchall()
    bookings = [{
        "faculty_name": b[0],
        "room": b[1],
        "date": str(b[2]),
        "start_time": str(b[3]),
        "end_time": str(b[4]),
        "status": b[5]
    } for b in bookings_data]

    # ---------------- TOTAL CLASSROOMS ----------------
    cur.execute("SELECT COUNT(*) FROM classrooms")
    total_classrooms = cur.fetchone()[0]

    # ---------------- TOTAL BOOKINGS ----------------
    cur.execute("SELECT COUNT(*) FROM classroom_bookings")
    total_bookings = cur.fetchone()[0]

    # ---------------- AVAILABLE CLASSROOMS ----------------
    # Only Approved bookings block a classroom
    cur.execute("""
        SELECT COUNT(*) FROM classrooms c
        WHERE id NOT IN (
            SELECT classroom_id
            FROM classroom_bookings
            WHERE status='Approved'
            AND (booking_date > %s OR (booking_date = %s AND start_time <= %s AND end_time > %s))
        )
    """, (today, today, now, now))
    available_classrooms = cur.fetchone()[0]

    # ---------------- BLOCKS ----------------
    cur.execute("SELECT DISTINCT block FROM classrooms ORDER BY block")
    blocks = [row[0] for row in cur.fetchall()]

    # ---------------- ROOMS DATA ----------------
    # Pending bookings are ignored for admin availability
    cur.execute("""
        SELECT c.block, c.floor, c.room_number,
        CASE 
            WHEN b.id IS NOT NULL AND b.booking_date = %s 
                 AND b.start_time <= %s AND b.end_time > %s 
                 AND b.status = 'Approved' THEN 'Booked'
            ELSE 'Available'
        END AS status
        FROM classrooms c
        LEFT JOIN classroom_bookings b
        ON c.id = b.classroom_id
        AND b.booking_date = %s
        AND b.start_time <= %s
        AND b.end_time > %s
        AND b.status = 'Approved'
        ORDER BY c.block, c.floor, c.room_number
    """, (today, now, now, today, now, now))
    data = cur.fetchall()

    rooms_data = {}
    for block, floor, room, status in data:
        rooms_data.setdefault(block, {})
        rooms_data[block].setdefault(str(floor), [])
        rooms_data[block][str(floor)].append({
            "room": room,
            "status": status
        })

    cur.close()

    return render_template(
        "admin_dashboard.html",
        bookings=bookings,
        total_classrooms=total_classrooms,
        total_bookings=total_bookings,
        available_classrooms=available_classrooms,
        blocks=blocks,
        rooms_data=rooms_data
    )
# ---------------- REMAINING CODE (UNCHANGED) ----------------
# (I am not modifying anything below — your faculty dashboard, booking,
# AI detection, login, etc. remain EXACTLY SAME)

# ---------------- ADMIN BLOCKS ----------------
# ---------------- ADMIN BLOCKS ----------------
# ---------------- ADMIN BLOCKS ----------------
@app.route('/admin-blocks', methods=['GET', 'POST'])
def admin_blocks():
    if 'admin_logged_in' not in session:
        return redirect('/admin')

    cur = mysql.connection.cursor()

    # ADD NEW BLOCK (insert a classroom with no other data)
    if request.method == 'POST':
        block_name = request.form.get('block_name').strip()
        if block_name:
            # Check if block already exists
            cur.execute("SELECT DISTINCT block FROM classrooms WHERE block=%s", (block_name,))
            if not cur.fetchone():
                # Insert a dummy classroom to create the block
                cur.execute(
                    "INSERT INTO classrooms (block, floor, room_number, is_available, capacity) VALUES (%s, %s, %s, %s, %s)",
                    (block_name, 1, '000', 1, 0)
                )
                mysql.connection.commit()
                flash(f"Block '{block_name}' added successfully", "success")
            else:
                flash(f"Block '{block_name}' already exists", "error")
        return redirect('/admin-blocks')

    # FETCH DISTINCT BLOCKS
    cur.execute("SELECT DISTINCT block FROM classrooms ORDER BY block")
    blocks = [row[0] for row in cur.fetchall()]

    # COUNT CLASSROOMS IN EACH BLOCK
    cur.execute("SELECT block, COUNT(*) as room_count FROM classrooms  WHERE capacity > 0 GROUP BY block")
    room_counts = {row[0]: row[1] for row in cur.fetchall()}

    cur.close()
    return render_template("admin_blocks.html", blocks=blocks, room_counts=room_counts)
# ---------------- ADMIN BOOKINGS PAGE ----------------
from datetime import date

from flask import Flask, render_template, request, redirect, session, flash
from datetime import datetime


@app.route('/admin-bookings', methods=['GET', 'POST'])
def admin_bookings():
    if 'admin_logged_in' not in session:
        return redirect('/admin')

    cur = mysql.connection.cursor()

    # Handle approve/reject POST
    if request.method == "POST":
        booking_id = request.form.get("booking_id")
        action = request.form.get("action")
        if booking_id and action in ["Approved", "Rejected"]:
            cur.execute("UPDATE classroom_bookings SET status=%s WHERE id=%s", (action, booking_id))
            mysql.connection.commit()
            flash(f"Booking {action.lower()} successfully!", "success")

    # Fetch all bookings
    cur.execute("""
        SELECT b.id, f.faculty_name, c.room_number,
               b.booking_date, b.start_time, b.end_time, b.status, b.purpose
        FROM classroom_bookings b
        JOIN classrooms c ON b.classroom_id = c.id
        JOIN faculty f ON b.faculty_id = f.id
        ORDER BY STR_TO_DATE(b.booking_date, '%Y-%m-%d'), b.start_time
    """)
    data = cur.fetchall()
    cur.close()

    past_bookings = []
    ongoing_bookings = []
    upcoming_bookings = []

    now = datetime.now()

    for b in data:
        booking_id = b[0]
        faculty_name = b[1]
        room = b[2]
        date = b[3]
        start_time = str(b[4])
        end_time = str(b[5])
        status = b[6]
        purpose = b[7] 

        start_dt = datetime.strptime(f"{date} {start_time}", "%Y-%m-%d %H:%M:%S")
        end_dt   = datetime.strptime(f"{date} {end_time}", "%Y-%m-%d %H:%M:%S")

        booking = {
            "id": booking_id,
            "faculty_name": faculty_name,
            "room": room,
            "date": date,
            "start_time": start_time,
            "end_time": end_time,
            "status": status,
            "purpose": purpose
        }

        if now < start_dt:
            upcoming_bookings.append(booking)
        elif start_dt <= now <= end_dt:
            ongoing_bookings.append(booking)
        else:
            past_bookings.append(booking)

    return render_template(
        "admin_bookings.html",
        past_bookings=past_bookings,
        ongoing_bookings=ongoing_bookings,
        upcoming_bookings=upcoming_bookings
    )
@app.route('/admin-users')
def admin_users():

    if 'admin_logged_in' not in session:
        return redirect('/admin')

    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT faculty_name, branch, email, username
        FROM faculty
    """)

    users = cur.fetchall()
    cur.close()

    return render_template("admin_users.html", users=users)



# ---------------- FACULTY LOGIN ----------------
@app.route('/faculty', methods=['GET', 'POST'])
def faculty_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password'].encode()

        cur = mysql.connection.cursor()
        cur.execute("SELECT id, password FROM faculty WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close()

        if user and bcrypt.checkpw(password, user[1].encode()):
            session['faculty_id'] = user[0]
            session['faculty_username'] = username
            return redirect(url_for('faculty_dashboard'))
        else:
            flash("Invalid credentials")
    return render_template('faculty_login.html')

# ---------------- FACULTY REGISTER ----------------
@app.route('/faculty-register', methods=['GET', 'POST'])
def faculty_register():
    if request.method == 'POST':
        faculty_name = request.form['faculty_name']
        branch = request.form['branch']
        username = request.form['username']
        email = request.form['email']
        password = bcrypt.hashpw(request.form['password'].encode(), bcrypt.gensalt()).decode()

        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM faculty WHERE username=%s OR email=%s", (username, email))
        if cur.fetchone():
            cur.close()
            flash("Username or Email already exists")
            return redirect('/faculty-register')

        cur.execute("""
            INSERT INTO faculty (faculty_name, branch, username, email, password)
            VALUES (%s, %s, %s, %s, %s)
        """, (faculty_name, branch, username, email, password))
        mysql.connection.commit()
        cur.close()
        flash("Registration successful! Please login.")
        return redirect('/faculty')

    return render_template('faculty_register.html')




def timedelta_to_time(td):
    if td is None:
        return None
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return time(hours, minutes, seconds)



from datetime import date
# ---------------- FACULTY DASHBOARD ----------------
@app.route('/faculty-dashboard')
def faculty_dashboard():
    if 'faculty_id' not in session:
        return redirect('/faculty')

    selected_date = request.args.get('date', str(date.today()))
    block_filter = request.args.get('block')
    floor_filter = request.args.get('floor')
    room_filter = request.args.get('room')
    capacity_filter = request.args.get('capacity')

    cur = mysql.connection.cursor()
    cur.execute("SELECT id, block, floor, room_number, capacity FROM classrooms ORDER BY block, floor, room_number")
    classrooms = cur.fetchall()
    now_time = datetime.now().time()

    def to_time(val):
        if isinstance(val, time):
            return val
        elif isinstance(val, str):
            return datetime.strptime(val, "%H:%M:%S").time()
        elif isinstance(val, timedelta):
            total_seconds = int(val.total_seconds())
            h = total_seconds // 3600
            m = (total_seconds % 3600) // 60
            s = total_seconds % 60
            return time(h, m, s)
        return None

    blocks = {}
    for room_id, block, floor, room_number, capacity in classrooms:
        if capacity_filter and capacity < int(capacity_filter):
            continue
        if block_filter and block != block_filter:
            continue
        if floor_filter and str(floor) != str(floor_filter):
            continue
        if room_filter and str(room_id) != str(room_filter):
            continue

        status = "Available"
        booked_by = ""
        branch = ""
        year = ""
        section = ""

        cur.execute("""
            SELECT f.username, b.branch, b.year, b.section, b.start_time, b.end_time, b.status, b.faculty_id
            FROM classroom_bookings b
            JOIN faculty f ON b.faculty_id = f.id
            WHERE b.classroom_id=%s AND b.booking_date=%s
        """, (room_id, selected_date))

        for b in cur.fetchall():
            booked_by_name, branch_val, year_val, section_val, booking_start, booking_end, b_status, b_faculty_id = b
            booking_start = to_time(booking_start)
            booking_end = to_time(booking_end)
            if booking_end < now_time:
                continue  # past booking: ignore
            if b_status.lower() == "approved" and booking_start <= now_time <= booking_end:
                status = "Booked"
                booked_by = booked_by_name
                branch = branch_val
                year = year_val
                section = section_val
                break
            elif b_status.lower() == "pending" and b_faculty_id == session['faculty_id']:
                status = "Pending"
                booked_by = booked_by_name
                branch = branch_val
                year = year_val
                section = section_val
                break

        blocks.setdefault(block, {})
        blocks[block].setdefault(floor, [])
        blocks[block][floor].append({
            "id": room_id,
            "room_number": room_number,
            "capacity": capacity,
            "status": status,
            "booked_by_name": booked_by,
            "branch": branch,
            "year": year,
            "section": section,
            "booking_date": selected_date
        })

    cur.close()
    return render_template("faculty_dashboard.html", username=session['faculty_username'], blocks=blocks, selected_date=selected_date, selected_capacity=capacity_filter)

@app.route("/profile")
def profile():
    if 'faculty_id' not in session:
        return redirect('/faculty')

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT faculty_name, branch, email, username
        FROM faculty
        WHERE id = %s
    """, (session['faculty_id'],))

    row = cur.fetchone()
    cur.close()

    user_data = {
        "name": row[0],
        "branch": row[1],
        "email": row[2],
        "username": row[3]
    }

    return render_template("view_profile.html", user=user_data)
@app.route("/edit-profile", methods=["GET", "POST"])
def edit_profile():
    if 'faculty_id' not in session:
        return redirect('/faculty')

    cur = mysql.connection.cursor()

    # ---------- UPDATE PROFILE ----------
    if request.method == "POST":
        faculty_name = request.form.get('faculty_name')
        branch = request.form.get('branch')
        email = request.form.get('email')

        # ✅ Safety check (prevents BadRequestKeyError)
        if not faculty_name or not branch or not email:
            flash("All fields are required")
            return redirect('/edit-profile')

        cur.execute("""
            UPDATE faculty
            SET faculty_name = %s,
                branch = %s,
                email = %s
            WHERE id = %s
        """, (faculty_name, branch, email, session['faculty_id']))

        mysql.connection.commit()
        cur.close()

        flash("Profile updated successfully")
        return redirect('/profile')

    # ---------- FETCH USER DATA (GET REQUEST) ----------
    cur.execute("""
        SELECT faculty_name, branch, email, username
        FROM faculty
        WHERE id = %s
    """, (session['faculty_id'],))

    row = cur.fetchone()
    cur.close()

    user_data = {
        "name": row[0],
        "branch": row[1],
        "email": row[2],
        "username": row[3]
    }

    return render_template("edit_profile.html", user=user_data)

@app.route('/add-classroom-ai', methods=['GET', 'POST'])
def add_classroom_ai():

    if 'admin_logged_in' not in session:
        return redirect('/admin')

    if request.method == 'POST':

        block = request.form['block']
        floor = request.form['floor']
        room_number = request.form['room_number']
        image = request.files['image']

        if image.filename == "":
            flash("Please upload image")
            return redirect(request.url)

        # ✅ SAVE IMAGE
        filename = image.filename
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        image.save(filepath)

        # ✅ CALL AI MODEL
        capacity = detect_capacity(filepath)

        # ✅ DEFAULT VALUES
        is_available = 1      # classroom is free initially
        booked_by = None     # no faculty assigned

        # ✅ SAVE IN DB
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO classrooms 
            (block, floor, room_number, capacity, is_available, booked_by)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (block, floor, room_number, capacity, is_available, booked_by))

        mysql.connection.commit()
        cur.close()

        flash(f"Classroom added with capacity: {capacity}")
        return render_template("add_classroom_ai.html", capacity=capacity)

    return render_template("add_classroom_ai.html")

PURPOSE_PRIORITY = {"Exam": 3, "Bootcamp": 2, "Teaching": 1}

@app.route('/book', methods=['POST'])
def book():
    if 'faculty_id' not in session:
        return redirect('/faculty')

    room_id = request.form['room_id']
    branch = request.form['branch']
    year = request.form['year']
    section = request.form['section']
    date_val = request.form['booking_date']
    start_time = request.form['start_time']
    end_time = request.form['end_time']
    purpose = request.form.get('purpose')

    if not purpose:
        flash("Please select a purpose", "error")
        return redirect(request.referrer)

    cur = mysql.connection.cursor()

    # ✅ Insert booking directly as Pending (no overlap check)
    cur.execute("""
        INSERT INTO classroom_bookings
        (classroom_id, faculty_id, branch, year, section, booking_date, start_time, end_time, status, purpose)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Pending', %s)
    """, (room_id, session['faculty_id'], branch, year, section, date_val, start_time, end_time, purpose))

    mysql.connection.commit()
    cur.close()

    flash("Classroom booked successfully! Pending admin approval.", "success")
    return redirect(url_for('faculty_dashboard', date=date_val))



# @app.route('/book', methods=['POST'])
# def book():
#     if 'faculty_id' not in session:
#         return redirect('/faculty')

#     room_id = request.form['room_id']
#     branch = request.form['branch']
#     year = request.form['year']
#     section = request.form['section']
#     date_val = request.form['booking_date']
#     start_time = request.form['start_time']
#     end_time = request.form['end_time']
#     purpose = request.form.get('purpose')

#     if not purpose:
#         flash("Please select a purpose", "error")
#         return redirect(request.referrer)

#     cur = mysql.connection.cursor()
#     cur.execute("""
#         SELECT id, purpose
#         FROM classroom_bookings
#         WHERE classroom_id=%s AND booking_date=%s
#         AND NOT (end_time <= %s OR start_time >= %s)
#     """, (room_id, date_val, start_time, end_time))
#     existing = cur.fetchone()

#     if existing:
#         existing_id, existing_purpose = existing
#         if PURPOSE_PRIORITY.get(purpose, 1) > PURPOSE_PRIORITY.get(existing_purpose, 1):
#             cur.execute("UPDATE classroom_bookings SET status='Rejected' WHERE id=%s", (existing_id,))
#             mysql.connection.commit()
#             flash(f"Your booking has overridden existing booking ({existing_purpose}) due to higher priority!", "success")
#         else:
#             flash(f"Room already booked for {existing_purpose} (higher or same priority).", "error")
#             cur.close()
#             return redirect(request.referrer)

#     cur.execute("""
#         INSERT INTO classroom_bookings
#         (classroom_id, faculty_id, branch, year, section, booking_date, start_time, end_time, status, purpose)
#         VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Pending', %s)
#     """, (room_id, session['faculty_id'], branch, year, section, date_val, start_time, end_time, purpose))
#     mysql.connection.commit()
#     cur.close()

#     flash("Classroom booked successfully! Pending admin approval.", "success")
#     return redirect(url_for('faculty_dashboard', date=date_val))



@app.route('/my-bookings')
def my_bookings():
    if 'faculty_id' not in session:
        return redirect('/faculty')

    cur = mysql.connection.cursor()

    # Fetch all bookings for this faculty
    cur.execute("""
        SELECT b.id, c.room_number, c.block, c.floor,
               b.booking_date, b.start_time, b.end_time,
               b.status, b.admin_comment
        FROM classroom_bookings b
        JOIN classrooms c ON b.classroom_id = c.id
        WHERE b.faculty_id=%s
        ORDER BY b.booking_date, b.start_time
    """, (session['faculty_id'],))

    data = cur.fetchall()
    cur.close()

    # Separate bookings into past, ongoing, upcoming
    past_bookings = []
    ongoing_bookings = []
    upcoming_bookings = []

    now = datetime.now()

    for b in data:
        booking_id = b[0]
        room = b[1]
        block = b[2]
        floor = b[3]
        date = b[4]
        start_time = str(b[5])
        end_time = str(b[6])
        status = b[7]
        admin_comment = b[8]

        start_dt = datetime.strptime(f"{date} {start_time}", "%Y-%m-%d %H:%M:%S")
        end_dt = datetime.strptime(f"{date} {end_time}", "%Y-%m-%d %H:%M:%S")

        booking = {
            "id": booking_id,
            "room": room,
            "block": block,
            "floor": floor,
            "date": date,
            "start_time": start_time,
            "end_time": end_time,
            "status": status,
            "admin_comment": admin_comment
        }

        if now < start_dt:
            upcoming_bookings.append(booking)
        elif start_dt <= now <= end_dt:
            ongoing_bookings.append(booking)
        else:
            past_bookings.append(booking)

    return render_template(
        'my_bookings.html',
        past_bookings=past_bookings,
        ongoing_bookings=ongoing_bookings,
        upcoming_bookings=upcoming_bookings
    )

# ---------------- CANCEL BOOKING ----------------
@app.route('/cancel-booking', methods=['POST'])
def cancel_booking():
    booking_id = request.form['booking_id']
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM classroom_bookings WHERE id=%s", (booking_id,))
    mysql.connection.commit()
    cur.close()
    flash("Booking cancelled successfully!")
    return redirect('/my-bookings')

# Purpose priority: higher number = higher priority
PURPOSE_PRIORITY = {
    "Exam": 3,
    "Bootcamp": 2,
    "Teaching": 1
}

# ---------------- FACULTY FORGOT PASSWORD ----------------
@app.route('/faculty-forgot-password', methods=['GET', 'POST'])
def faculty_forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        token = str(uuid.uuid4())
        expiry = datetime.now() + timedelta(minutes=15)

        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM faculty WHERE email=%s", (email,))
        user = cur.fetchone()
        if not user:
            cur.close()
            return render_template('faculty_forgot_password.html', error="Email not registered")

        cur.execute("UPDATE faculty SET reset_token=%s, token_expiry=%s WHERE email=%s", (token, expiry, email))
        mysql.connection.commit()
        cur.close()

        reset_link = url_for('reset_password', token=token, _external=True)
        msg = Message(
            subject="Faculty Password Reset",
            sender=app.config['MAIL_USERNAME'],
            recipients=[email]
        )
        msg.body = f"Hello Faculty,\n\nClick the link below to reset your password:\n{reset_link}\n\nThis link will expire in 15 minutes."
        mail.send(msg)

        return render_template('faculty_forgot_password.html', message="Reset link sent to your email")
    return render_template('faculty_forgot_password.html')

# ---------------- RESET PASSWORD ----------------
@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM faculty WHERE reset_token=%s AND token_expiry > %s", (token, datetime.now()))
    user = cur.fetchone()
    if not user:
        cur.close()
        return "Invalid or expired reset link"

    if request.method == 'POST':
        new_password = bcrypt.hashpw(request.form['password'].encode(), bcrypt.gensalt()).decode()
        cur.execute("UPDATE faculty SET password=%s, reset_token=NULL, token_expiry=NULL WHERE id=%s", (new_password, user[0]))
        mysql.connection.commit()
        cur.close()
        flash("Password reset successful")
        return redirect('/faculty')

    cur.close()
    return render_template('reset_password.html')

# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/') 

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
