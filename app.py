from flask import Flask, render_template, request, redirect, session, send_from_directory, flash, url_for
from flask_mysqldb import MySQL
from flask_mail import Mail, Message
import uuid
import bcrypt
from datetime import datetime, timedelta
from datetime import date



app = Flask(__name__)
app.secret_key = "secretkey123"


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
from datetime import date


# ---------------- ADMIN DASHBOARD ----------------
from datetime import date
@app.route('/admin-dashboard')
def admin_dashboard():

    if 'admin_logged_in' not in session:
        return redirect('/admin')

    today = date.today()
    cur = mysql.connection.cursor()

    # ---------- TODAY BOOKINGS (TABLE) ----------
    cur.execute("""
        SELECT f.faculty_name, c.room_number,
               b.booking_date, b.start_time, b.end_time
        FROM classroom_bookings b
        JOIN classrooms c ON b.classroom_id = c.id
        JOIN faculty f ON b.faculty_id = f.id
        WHERE b.booking_date = %s
        ORDER BY b.start_time
    """, (today,))
    bookings_data = cur.fetchall()

    bookings = [{
        "faculty_name": b[0],
        "room": b[1],
        "date": b[2],
        "start_time": str(b[3]),
        "end_time": str(b[4])
    } for b in bookings_data]

    # ---------- TOTAL CLASSROOMS ----------
    cur.execute("SELECT COUNT(*) FROM classrooms")
    total_classrooms = cur.fetchone()[0]

    # ✅ FIX 1: TOTAL BOOKINGS (ALL BOOKINGS)
    cur.execute("SELECT COUNT(*) FROM classroom_bookings")
    total_bookings = cur.fetchone()[0]

    # ---------- TOTAL AVAILABLE CLASSROOMS (TODAY) ----------
    cur.execute("""
        SELECT COUNT(*)
        FROM classrooms
        WHERE id NOT IN (
            SELECT classroom_id
            FROM classroom_bookings
            WHERE booking_date = %s
        )
    """, (today,))
    available_classrooms = cur.fetchone()[0]

    # ---------- BLOCKS ----------
    cur.execute("SELECT DISTINCT block FROM classrooms")
    blocks = [row[0] for row in cur.fetchall()]

    # ✅ FIX 2: ONLY AVAILABLE ROOMS FOR TODAY
    cur.execute("""
        SELECT block, floor, room_number
        FROM classrooms
        WHERE id NOT IN (
            SELECT classroom_id
            FROM classroom_bookings
            WHERE booking_date = %s
        )
        ORDER BY block, floor, room_number
    """, (today,))
    data = cur.fetchall()

    rooms_data = {}
    for block, floor, room in data:
        rooms_data.setdefault(block, {})
        rooms_data[block].setdefault(str(floor), [])
        rooms_data[block][str(floor)].append(room)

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




# ---------------- ADMIN BOOKINGS PAGE ----------------
from datetime import date

@app.route('/admin-bookings')
def admin_bookings():

    if 'admin_logged_in' not in session:
        return redirect('/admin')

    cur = mysql.connection.cursor()

    cur.execute("""
    SELECT f.faculty_name, c.room_number,
           b.booking_date, b.start_time, b.end_time
    FROM classroom_bookings b
    JOIN classrooms c ON b.classroom_id = c.id
    JOIN faculty f ON b.faculty_id = f.id
    WHERE STR_TO_DATE(b.booking_date, '%Y-%m-%d') >= CURDATE()
    ORDER BY STR_TO_DATE(b.booking_date, '%Y-%m-%d'), b.start_time
""")




    data = cur.fetchall()
    cur.close()

    bookings = []

    for b in data:
        bookings.append({
            "faculty_name": b[0],
            "room": b[1],
            "date": b[2],
            "start_time": str(b[3]),
            "end_time": str(b[4])
        })

    return render_template("admin_bookings.html", bookings=bookings)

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

from datetime import date

# @app.route('/faculty-dashboard')
# def faculty_dashboard():

#     if 'faculty_id' not in session:
#         return redirect('/faculty')

#     selected_date = request.args.get('date')
#     start_time = request.args.get('start')
#     end_time = request.args.get('end')

#     if not selected_date:
#         selected_date = date.today()

#     cur = mysql.connection.cursor()

#     # 👉 If time selected → check overlap
#     if start_time and end_time:

#         cur.execute("""
#             SELECT c.id, c.block, c.floor, c.room_number,
#                    b.start_time, b.end_time, b.booking_date,
#                    f.username, b.branch, b.year, b.section
#             FROM classrooms c
#             LEFT JOIN classroom_bookings b
#                 ON c.id = b.classroom_id
#                 AND b.booking_date = %s
#                 AND b.start_time < %s
#                 AND b.end_time > %s
#             LEFT JOIN faculty f ON b.faculty_id = f.id
#             ORDER BY c.block, c.floor, c.room_number
#         """, (selected_date, end_time, start_time))

#     else:
#         # 👉 Normal date view
#         cur.execute("""
#             SELECT c.id, c.block, c.floor, c.room_number,
#                    b.booking_date, f.username,
#                    b.branch, b.year, b.section
#             FROM classrooms c
#             LEFT JOIN classroom_bookings b
#                 ON c.id = b.classroom_id
#                 AND b.booking_date = %s
#             LEFT JOIN faculty f ON b.faculty_id = f.id
#             ORDER BY c.block, c.floor, c.room_number
#         """, (selected_date,))

#     data = cur.fetchall()
#     cur.close()

#     blocks = {}

#     for row in data:

#         room_id = row[0]
#         block = row[1]
#         floor = row[2]
#         room_number = row[3]

#         booking_exists = row[4]

#         blocks.setdefault(block, {})
#         blocks[block].setdefault(floor, [])

#         status = "Booked" if booking_exists else "Available"

#         blocks[block][floor].append({
#             "id": room_id,
#             "room_number": room_number,
#             "status": status
#         })

#     return render_template(
#         "faculty_dashboard.html",
#         username=session['faculty_username'],
#         blocks=blocks,
#         selected_date=selected_date
#     )
from datetime import date, datetime
from datetime import time

def timedelta_to_time(td):
    if td is None:
        return None
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return time(hours, minutes, seconds)



from datetime import date

@app.route('/faculty-dashboard')
def faculty_dashboard():

    if 'faculty_id' not in session:
        return redirect('/faculty')

    selected_date = request.args.get('date', str(date.today()))
    start_time = request.args.get('start')
    end_time = request.args.get('end')

    # ✅ NEW: read filters from URL
    block_filter = request.args.get('block')
    floor_filter = request.args.get('floor')
    room_filter  = request.args.get('room')

    cur = mysql.connection.cursor()

    # ---------- FETCH ALL CLASSROOMS ----------
    cur.execute("""
        SELECT id, block, floor, room_number
        FROM classrooms
        ORDER BY block, floor, room_number
    """)
    classrooms = cur.fetchall()

    blocks = {}

    for room_id, block, floor, room_number in classrooms:

        # ✅ APPLY FILTERS (IMPORTANT)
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

        # ---------- AVAILABILITY CHECK ----------
        if start_time and end_time:
            cur.execute("""
                SELECT f.username, b.branch, b.year, b.section
                FROM classroom_bookings b
                JOIN faculty f ON b.faculty_id = f.id
                WHERE b.classroom_id = %s
                  AND b.booking_date = %s
                  AND b.start_time < %s
                  AND b.end_time > %s
                LIMIT 1
            """, (room_id, selected_date, end_time, start_time))
        else:
            cur.execute("""
                SELECT f.username, b.branch, b.year, b.section
                FROM classroom_bookings b
                JOIN faculty f ON b.faculty_id = f.id
                WHERE b.classroom_id = %s
                  AND b.booking_date = %s
                LIMIT 1
            """, (room_id, selected_date))

        booking = cur.fetchone()

        if booking:
            status = "Booked"
            booked_by, branch, year, section = booking

        blocks.setdefault(block, {})
        blocks[block].setdefault(floor, [])

        blocks[block][floor].append({
            "id": room_id,
            "room_number": room_number,
            "status": status,
            "booked_by_name": booked_by,
            "branch": branch,
            "year": year,
            "section": section,
            "booking_date": selected_date
        })

    cur.close()

    return render_template(
        "faculty_dashboard.html",
        username=session['faculty_username'],
        blocks=blocks,
        selected_date=selected_date
    )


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


# ---------------- BOOK CLASSROOM ----------------
@app.route('/book', methods=['POST'])
def book():
    if 'faculty_id' not in session:
        return redirect('/faculty')

    room_id = request.form['room_id']
    branch = request.form['branch']
    year = request.form['year']
    section = request.form['section']
    date = request.form['booking_date']
    start_time = request.form['start_time']
    end_time = request.form['end_time']

    cur = mysql.connection.cursor()

    # Check for time conflicts
    cur.execute("""
        SELECT id FROM classroom_bookings
        WHERE classroom_id=%s AND booking_date=%s
        AND (
            (%s BETWEEN start_time AND end_time)
            OR
            (%s BETWEEN start_time AND end_time)
            OR
            (start_time BETWEEN %s AND %s)
        )
    """, (room_id, date, start_time, end_time, start_time, end_time))

    if cur.fetchone():
        cur.close()
        flash("Time slot already booked!")
        return redirect('/faculty-dashboard')

    # Insert booking
    cur.execute("""
        INSERT INTO classroom_bookings
        (classroom_id, faculty_id, branch, year, section, booking_date, start_time, end_time)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (room_id, session['faculty_id'], branch, year, section, date, start_time, end_time))

    mysql.connection.commit()
    cur.close()

    flash("Classroom booked successfully!")
    return redirect('/faculty-dashboard')

# ---------------- MY BOOKINGS ----------------
@app.route('/my-bookings')
def my_bookings():
    if 'faculty_id' not in session:
        return redirect('/faculty')

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT b.id, c.room_number, c.block, c.floor,
               b.booking_date, b.start_time, b.end_time
        FROM classroom_bookings b
        JOIN classrooms c ON b.classroom_id = c.id
        WHERE b.faculty_id=%s
    """, (session['faculty_id'],))
    bookings = cur.fetchall()
    cur.close()
    return render_template('my_bookings.html', bookings=bookings)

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
