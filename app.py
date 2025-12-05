from flask import Flask, render_template, redirect, url_for, request, flash, Response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Length, ValidationError
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date
from io import StringIO
import csv

app = Flask(__name__)
app.config['SECRET_KEY'] = 'thisissecret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///attendance.db'
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# ------------------ MODELS -------------------
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    password = db.Column(db.String(80), nullable=False)

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    roll_no = db.Column(db.String(20), unique=True, nullable=False)

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    date = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(10), nullable=False)

# ------------------ LOGIN -------------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ------------------ FORMS -------------------
class RegisterForm(FlaskForm):
    username = StringField(validators=[InputRequired(), Length(min=4, max=20)], render_kw={"placeholder": "Username"})
    password = PasswordField(validators=[InputRequired(), Length(min=4, max=20)], render_kw={"placeholder": "Password"})
    submit = SubmitField("Register")

    def validate_username(self, username):
        existing_user = User.query.filter_by(username=username.data).first()
        if existing_user:
            raise ValidationError("Username already exists!")

class LoginForm(FlaskForm):
    username = StringField(validators=[InputRequired(), Length(min=4, max=20)], render_kw={"placeholder": "Username"})
    password = PasswordField(validators=[InputRequired(), Length(min=4, max=20)], render_kw={"placeholder": "Password"})
    submit = SubmitField("Login")

# ------------------ ROUTES -------------------
@app.route("/")
@login_required
def home():
    return render_template("home.html", name=current_user.username)

@app.route("/register", methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        hashed_password = generate_password_hash(form.password.data, method='sha256')
        new_user = User(username=form.username.data, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful! You can now log in.", "success")
        return redirect(url_for('login'))
    return render_template("register.html", form=form)

@app.route("/login", methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('home'))
        else:
            flash("Invalid username or password!", "danger")
    return render_template("login.html", form=form)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))

# ------------------ STUDENT CRUD -------------------
@app.route("/add_student", methods=['GET', 'POST'])
@login_required
def add_student():
    if request.method == 'POST':
        name = request.form.get('name')
        roll_no = request.form.get('roll_no')
        if name and roll_no:
            existing = Student.query.filter_by(roll_no=roll_no).first()
            if existing:
                flash("Roll number already exists!", "danger")
            else:
                student = Student(name=name, roll_no=roll_no)
                db.session.add(student)
                db.session.commit()
                flash("Student added successfully!", "success")
    students = Student.query.all()
    return render_template("add_student.html", students=students)

@app.route("/edit_student/<int:id>", methods=['GET', 'POST'])
@login_required
def edit_student(id):
    student = Student.query.get_or_404(id)
    if request.method == 'POST':
        student.name = request.form.get('name')
        student.roll_no = request.form.get('roll_no')
        db.session.commit()
        flash("Student updated successfully!", "success")
        return redirect(url_for('add_student'))
    return render_template("edit_student.html", student=student)

@app.route("/delete_student/<int:id>")
@login_required
def delete_student(id):
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash("Student deleted successfully!", "success")
    return redirect(url_for('add_student'))

# ------------------ ATTENDANCE -------------------
@app.route("/mark_attendance", methods=['GET', 'POST'])
@login_required
def mark_attendance():
    students = Student.query.all()
    today = date.today().strftime("%Y-%m-%d")
    if request.method == 'POST':
        for student in students:
            status = request.form.get(str(student.id))
            if status:
                # Prevent duplicate attendance for same student & date
                existing = Attendance.query.filter_by(student_id=student.id, date=today).first()
                if not existing:
                    attendance = Attendance(student_id=student.id, date=today, status=status)
                    db.session.add(attendance)
        db.session.commit()
        flash("Attendance marked successfully!", "success")
        return redirect(url_for('home'))
    return render_template("mark_attendance.html", students=students, date=today)

# ------------------ REPORT -------------------
@app.route("/report")
@login_required
def report():
    # Fetch all attendance with student data
    records = db.session.query(Attendance, Student).join(Student, Attendance.student_id == Student.id).all()
    attendance_data = {}
    for attendance, student in records:
        if student not in attendance_data:
            attendance_data[student] = []
        attendance_data[student].append(attendance)
    return render_template("report.html", attendance_data=attendance_data)

# ------------------ CSV DOWNLOAD -------------------
@app.route("/download_report")
@login_required
def download_report():
    # Fetch all attendance with student info
    records = db.session.query(Attendance, Student).join(Student, Attendance.student_id == Student.id).all()

    # In-memory CSV
    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(["Roll No", "Name", "Date", "Status"])
    for attendance, student in records:
        writer.writerow([student.roll_no, student.name, attendance.date, attendance.status])

    output = si.getvalue()
    si.close()
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=attendance_report.csv"}
    )

# ------------------ MAIN -------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
