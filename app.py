from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user, login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

# --- Flask Setup ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey'

# SQLite DB
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///admissions.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# --- Mail Configuration ---
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv("MAIL_USERNAME", "kumaran2597@gmail.com")
app.config['MAIL_PASSWORD'] = os.getenv("MAIL_PASSWORD", "ximw wmbc iwib imvd")
app.config['MAIL_DEFAULT_SENDER'] = app.config['MAIL_USERNAME']

mail = Mail(app)
db = SQLAlchemy(app)

# --- Login Setup ---
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- MODELS ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True)
    password = db.Column(db.String(150))
    is_admin = db.Column(db.Boolean, default=False)

class Applicant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150))
    email = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    course_applied = db.Column(db.String(100))
    status = db.Column(db.String(50), default="Pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- EMAIL FUNCTIONS ---
def send_approval_email(applicant):
    msg = Message(
        subject="🎉 Admission Approved!",
        recipients=[applicant.email],
        html=render_template(
            "emails/approval_email.html",
            name=applicant.name,
            course=applicant.course_applied,
            portal_link="http://127.0.0.1:5000/login",
            year=datetime.now().year
        )
    )
    mail.send(msg)

def send_rejection_email(applicant):
    msg = Message(
        subject="Admission Status Update",
        recipients=[applicant.email],
        html=render_template(
            "emails/rejection_email.html",
            name=applicant.name,
            course=applicant.course_applied,
            year=datetime.now().year
        )
    )
    mail.send(msg)

# --- ROUTES ---
@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        course = request.form['course']

        # Prevent duplicates
        if Applicant.query.filter_by(email=email).first():
            flash("You have already applied. Please check your status.", "error")
            return redirect(url_for('check_status', email=email))

        new_applicant = Applicant(name=name, email=email, phone=phone, course_applied=course)
        db.session.add(new_applicant)
        db.session.commit()
        flash("Application submitted successfully! You'll be notified once reviewed.", "success")
        return redirect(url_for('check_status', email=email))
    return render_template('register.html', title="Student Registration")

@app.route('/register', methods=['GET', 'POST'])
def register_applicant():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        course = request.form['course']

        # Prevent duplicates
        if Applicant.query.filter_by(email=email).first():
            flash("You have already applied. Please check your status.", "error")
            return redirect(url_for('check_status', email=email))

        new_applicant = Applicant(name=name, email=email, phone=phone, course_applied=course)
        db.session.add(new_applicant)
        db.session.commit()
        flash("Application submitted successfully! You'll be notified once reviewed.", "success")
        return redirect(url_for('check_status', email=email))
    return render_template('register.html')

@app.route('/status')
def check_status():
    email = request.args.get('email')
    applicant = Applicant.query.filter_by(email=email).first()
    if not applicant:
        flash("No application found for this email.", "error")
        return redirect(url_for('register_applicant'))
    return render_template('applicant_status.html', applicant=applicant)

# --- ADMIN AUTH ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid credentials.", "error")
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "info")
    return redirect(url_for('home'))

# --- ADMIN DASHBOARD ---
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash("Access denied.", "error")
        return redirect(url_for('home'))
    applicants = Applicant.query.order_by(Applicant.created_at.desc()).all()
    return render_template('admin_dashboard.html', applicants=applicants)

@app.route('/admin/approve/<int:id>')
@login_required
def approve_applicant(id):
    if not current_user.is_admin:
        flash("Access denied.", "error")
        return redirect(url_for('home'))
    applicant = Applicant.query.get_or_404(id)
    applicant.status = "Approved"
    db.session.commit()
    try:
        send_approval_email(applicant)
    except Exception as e:
        print("Email error:", e)
    flash(f"Approved {applicant.name}'s application.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reject/<int:id>')
@login_required
def reject_applicant(id):
    if not current_user.is_admin:
        flash("Access denied.", "error")
        return redirect(url_for('home'))
    applicant = Applicant.query.get_or_404(id)
    applicant.status = "Rejected"
    db.session.commit()
    try:
        send_rejection_email(applicant)
    except Exception as e:
        print("Email error:", e)
    flash(f"Rejected {applicant.name}'s application.", "info")
    return redirect(url_for('admin_dashboard'))

# --- INITIAL SETUP ---
@app.before_request
def create_tables():
    db.create_all()
    if not User.query.filter_by(email="admin@gmail.com").first():
        admin = User(
            email="admin@gmail.com",
            password=generate_password_hash("admin123", method="pbkdf2:sha256"),
            is_admin=True
        )
        db.session.add(admin)
        db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)
