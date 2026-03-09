from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config["UPLOAD_FOLDER"] = "static/uploads"

# ---------------- DATABASE ----------------
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            roll TEXT,
            student_class TEXT,
            marks INTEGER,
            attendance INTEGER,
            photo TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------------- GRADE FUNCTION ----------------
def calculate_grade(marks):
    marks = int(marks)
    if marks >= 90:
        return "A+"
    elif marks >= 75:
        return "A"
    elif marks >= 60:
        return "B"
    elif marks >= 50:
        return "C"
    else:
        return "Fail"

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "admin123":
            session["admin"] = True
            return redirect("/dashboard")
        else:
            flash("Invalid Credentials")

    return render_template("login.html")
# ---------------- STUDENT LOGIN ----------------
@app.route("/student-login", methods=["GET","POST"])
def student_login():
    if request.method == "POST":
        roll = request.form["roll"]
        name = request.form["name"]

        conn = get_db()
        student = conn.execute(
            "SELECT * FROM students WHERE roll=? AND name=?",
            (roll, name)
        ).fetchone()
        conn.close()

        if student:
            session["student"] = student["id"]
            return redirect("/student-dashboard")
        else:
            flash("Invalid Student Login")
            return redirect("/student-login")

    return render_template("student_login.html")


# ---------------- STUDENT DASHBOARD ----------------
@app.route("/student-dashboard")
def student_dashboard():

    if "student" not in session:
        return redirect("/student-login")

    conn = get_db()

    student = conn.execute(
        "SELECT * FROM students WHERE id=?",
        (session["student"],)
    ).fetchone()

    conn.close()

    return render_template(
        "student_dashboard.html",
        student=student,
        calculate_grade=calculate_grade
    )

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "admin" not in session:
        return redirect("/")

    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    avg_marks = conn.execute("SELECT AVG(marks) FROM students").fetchone()[0]
    topper = conn.execute("SELECT name, MAX(marks) FROM students").fetchone()
    conn.close()

    return render_template("dashboard.html", total=total, avg=avg_marks, topper=topper)

# ---------------- ADD ----------------
@app.route("/add", methods=["GET","POST"])
def add():
    if request.method == "POST":
        photo = request.files["photo"]
        filename = ""

        if photo and photo.filename != "":
            filename = photo.filename
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        conn = get_db()
        conn.execute("""
            INSERT INTO students (name, roll, student_class, marks, attendance, photo)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            request.form["name"],
            request.form["roll"],
            request.form["student_class"],
            request.form["marks"],
            request.form["attendance"],
            filename
        ))
        conn.commit()
        conn.close()

        flash("Student Added Successfully!")
        return redirect("/view")

    return render_template("add.html")

# ---------------- VIEW ----------------
@app.route("/view")
def view():
    search = request.args.get("search")
    filter_class = request.args.get("class")

    conn = get_db()

    query = "SELECT * FROM students WHERE 1=1"
    params = []

    if search:
        query += " AND (name LIKE ? OR roll LIKE ?)"
        params.extend(['%'+search+'%', '%'+search+'%'])

    if filter_class:
        query += " AND student_class=?"
        params.append(filter_class)

    students = conn.execute(query, params).fetchall()
    conn.close()

    return render_template("view.html", students=students, calculate_grade=calculate_grade)

# ---------------- EDIT ----------------
@app.route("/edit/<int:id>", methods=["GET","POST"])
def edit(id):
    conn = get_db()
    student = conn.execute("SELECT * FROM students WHERE id=?", (id,)).fetchone()

    if request.method == "POST":
        conn.execute("""
            UPDATE students
            SET name=?, roll=?, student_class=?, marks=?, attendance=?
            WHERE id=?
        """, (
            request.form["name"],
            request.form["roll"],
            request.form["student_class"],
            request.form["marks"],
            request.form["attendance"],
            id
        ))
        conn.commit()
        conn.close()
        flash("Student Updated Successfully!")
        return redirect("/view")

    conn.close()
    return render_template("edit.html", student=student)

# ---------------- DELETE ----------------
@app.route("/delete/<int:id>")
def delete(id):
    conn = get_db()
    conn.execute("DELETE FROM students WHERE id=?", (id,))
    conn.commit()
    conn.close()
    flash("Student Deleted Successfully!")
    return redirect("/view")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)