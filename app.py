from flask import Flask, render_template, request, redirect, session, send_from_directory
from flask_mysqldb import MySQL

app = Flask(__name__)
app.secret_key = "secretkey123"

# ---------------- MySQL CONFIG ----------------
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Parislove@143'
app.config['MYSQL_DB'] = 'classroom_booking'

mysql = MySQL(app)

# ---------------- SERVE CSS FROM SEPARATE FOLDER ----------------
@app.route('/css/<path:filename>')
def send_css(filename):
    return send_from_directory('css', filename)

# ---------------- HOME PAGE ----------------
@app.route('/')
def index():
    return render_template('index.html')

# ---------------- ADMIN LOGIN ----------------
@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        user = request.form['username']
        pwd = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT * FROM admin WHERE username=%s AND password=%s",
            (user, pwd)
        )
        admin = cur.fetchone()
        cur.close()

        if admin:
            session['admin'] = user
            return redirect('/admin-dashboard')
        else:
            return "Invalid Admin Credentials"

    return render_template('admin_login.html')

# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin-dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin')
    return render_template('admin_dashboard.html')

# ---------------- FACULTY LOGIN ----------------
@app.route('/faculty', methods=['GET', 'POST'])
def faculty_login():
    if request.method == 'POST':
        user = request.form['username']
        pwd = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT * FROM faculty WHERE username=%s AND password=%s",
            (user, pwd)
        )
        faculty = cur.fetchone()
        cur.close()

        if faculty:
            return "Faculty Login Successful"
        else:
            return "Invalid Faculty Credentials"

    return render_template('faculty_login.html')

# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')
# ---------------- FACULTY REGISTER ----------------
@app.route('/faculty-register', methods=['GET', 'POST'])
def faculty_register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        cur = mysql.connection.cursor()

        # Check if faculty already exists
        cur.execute("SELECT * FROM faculty WHERE username=%s", (username,))
        existing_user = cur.fetchone()

        if existing_user:
            cur.close()
            return render_template(
                'faculty_register.html',
                error="Username already exists"
            )

        # Insert new faculty
        cur.execute(
            "INSERT INTO faculty (username, password) VALUES (%s, %s)",
            (username, password)
        )
        mysql.connection.commit()
        cur.close()

        return redirect('/faculty')

    return render_template('faculty_register.html')


# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)
