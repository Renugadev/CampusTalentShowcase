from flask import Flask, render_template, request, redirect, session
import sqlite3, os

app = Flask(__name__)
app.secret_key = "secret123"
UPLOAD_FOLDER = "static/uploads"
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# -------- DATABASE HELPER --------
def db():
    return sqlite3.connect("database.db")

# -------- INITIALIZE DATABASE --------
with db() as con:
    cur = con.cursor()
    # Users table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            password TEXT,
            role TEXT
        )
    """)
    # Insert admin if not exists
    cur.execute("SELECT * FROM users WHERE role='admin'")
    if not cur.fetchone():
        cur.execute("INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)",
                    ('Admin','admin@gmail.com','admin123','admin'))

    # Talents table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS talents(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            title TEXT,
            category TEXT,
            file TEXT,
            status TEXT
        )
    """)

    # Ratings table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ratings(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            talent_id INTEGER,
            rating INTEGER
        )
    """)

    # Comments table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS comments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            talent_id INTEGER,
            comment TEXT
        )
    """)
    con.commit()

# -------- ROUTES --------

# Home
@app.route('/')
def index():
    return render_template("index.html")

# Register
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        with db() as con:
            con.execute("INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)",
                        (request.form['name'], request.form['email'],
                         request.form['password'], 'student'))
        return redirect('/login')
    return render_template("register.html")

# Login
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        cur = db().cursor()
        cur.execute("SELECT * FROM users WHERE email=? AND password=?", (email,password))
        user = cur.fetchone()
        if user:
            session['role'] = user[4]
            session['name'] = user[1]
            return redirect('/admin' if user[4]=='admin' else '/upload')
        else:
            return "Invalid Email or Password"
    return render_template("login.html")

# Upload Talent
@app.route('/upload', methods=['GET','POST'])
def upload():
    if request.method == 'POST':
        file = request.files['file']
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], file.filename))
        with db() as con:
            con.execute("INSERT INTO talents (name,title,category,file,status) VALUES (?,?,?,?,?)",
                        (request.form['name'], request.form['title'],
                         request.form['category'], file.filename, 'Pending'))
        return redirect('/view')
    return render_template("upload.html")

# View Talents
@app.route('/view')
def view():
    cur = db().cursor()
    cur.execute("SELECT * FROM talents WHERE status='Approved'")
    talents = cur.fetchall()

    # Ratings
    ratings = {}
    for t in talents:
        cur.execute("SELECT AVG(rating) FROM ratings WHERE talent_id=?", (t[0],))
        ratings[t[0]] = cur.fetchone()[0]

    # Comments
    cur.execute("SELECT * FROM comments")
    comments = cur.fetchall()

    return render_template("view.html", talents=talents, ratings=ratings, comments=comments)

# Add Comment
@app.route('/comment/<int:id>', methods=['POST'])
def comment(id):
    with db() as con:
        con.execute("INSERT INTO comments (talent_id,comment) VALUES (?,?)",
                    (id, request.form['comment']))
    return redirect('/view')

# Add Rating
@app.route('/rate/<int:id>', methods=['POST'])
def rate(id):
    with db() as con:
        con.execute("INSERT INTO ratings (talent_id,rating) VALUES (?,?)",
                    (id, request.form['rating']))
    return redirect('/view')

# Admin Dashboard
@app.route('/admin')
def admin():
    cur = db().cursor()
    cur.execute("SELECT * FROM talents")
    data = cur.fetchall()
    return render_template("admin.html", data=data)

# Approve Talent
@app.route('/approve/<int:id>')
def approve(id):
    with db() as con:
        con.execute("UPDATE talents SET status='Approved' WHERE id=?", (id,))
    return redirect('/admin')

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# Run app
if __name__ == "__main__":
    app.run(debug=True)
