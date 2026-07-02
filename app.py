import os
from datetime import date
from types import SimpleNamespace
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory, get_flashed_messages
from werkzeug.utils import secure_filename
from models import db, Warden, Room, Student, Fee, Complaint, Notice

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
MEDIA_FOLDER = os.path.join(BASE_DIR, 'media')
UPLOAD_FOLDER = MEDIA_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'replace-with-strong-secret'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'db.sqlite3')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

    db.init_app(app)

    with app.app_context():
        db.create_all()

    def allowed_file(filename):
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

    def save_file(file_storage, subfolder=''):
        if not file_storage:
            return None
        filename = secure_filename(file_storage.filename)
        if filename == '':
            return None
        if not allowed_file(filename):
            return None
        dest_dir = os.path.join(app.config['UPLOAD_FOLDER'], subfolder)
        os.makedirs(dest_dir, exist_ok=True)
        file_path = os.path.join(dest_dir, filename)
        file_storage.save(file_path)
        return os.path.join(subfolder, filename)

    @app.route('/')
    def home():
        return render_template('home.html')

    @app.route('/admin-login/', methods=['GET', 'POST'])
    def admin_login():
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            if username == 'admin' and password == 'admin':
                session['admin_logged_in'] = True
                return redirect(url_for('admin_dashboard'))
            flash('Invalid admin credentials. Use username \'admin\' and password \'admin\'.', 'error')
        elif session.get('admin_logged_in'):
            return redirect(url_for('admin_dashboard'))
        return render_template('admin_login.html')

    @app.route('/admin-logout/')
    def admin_logout():
        session.pop('admin_logged_in', None)
        return redirect(url_for('admin_login'))

    @app.context_processor
    def inject_messages():
        flask_messages = get_flashed_messages(with_categories=True)
        return {'messages': [SimpleNamespace(message=msg, tags=category) for category, msg in flask_messages]}

    @app.route('/admin/dashboard/')
    def admin_dashboard():
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        students_count = Student.query.count()
        rooms_count = Room.query.count()
        fees_pending = Fee.query.filter_by(status='Pending').count()
        complaints_count = Complaint.query.count()
        return render_template('admin_dashboard.html', students=students_count, rooms=rooms_count, fees=fees_pending, complaints=complaints_count)

    @app.route('/warden-login/', methods=['GET', 'POST'])
    def warden_login():
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            warden = Warden.query.filter_by(username=username, password=password).first()
            if warden:
                session['warden_id'] = warden.id
                return redirect(url_for('warden_dashboard'))
            flash('Invalid warden credentials', 'error')
        elif session.get('warden_id'):
            return redirect(url_for('warden_dashboard'))
        return render_template('warden_login.html')

    @app.route('/warden/dashboard/')
    def warden_dashboard():
        warden_id = session.get('warden_id')
        if not warden_id:
            return redirect(url_for('warden_login'))
        warden = Warden.query.get(warden_id)
        students_count = Student.query.count()
        rooms_count = Room.query.count()
        complaints_count = Complaint.query.count()
        return render_template('warden_dashboard.html', warden=warden, students=students_count, rooms=rooms_count, complaints=complaints_count)

    @app.route('/warden-logout/')
    def warden_logout():
        session.pop('warden_id', None)
        return redirect(url_for('warden_login'))

    @app.route('/wardens/add/', methods=['GET', 'POST'])
    def add_warden():
        if request.method == 'POST':
            name = request.form.get('name')
            email = request.form.get('email')
            phone = request.form.get('phone')
            username = request.form.get('username')
            password = request.form.get('password')
            photo_file = request.files.get('photo')
            photo_path = save_file(photo_file, 'warden') if photo_file else None
            warden = Warden(name=name, email=email, phone=phone, username=username, password=password, photo=photo_path)
            db.session.add(warden)
            db.session.commit()
            return redirect(url_for('view_wardens'))
        return render_template('add_warden.html')

    @app.route('/wardens/')
    def view_wardens():
        wardens = Warden.query.all()
        return render_template('view_wardens.html', wardens=wardens)

    @app.route('/wardens/delete/<int:id>/')
    def delete_warden(id):
        warden = Warden.query.get_or_404(id)
        db.session.delete(warden)
        db.session.commit()
        return redirect(url_for('view_wardens'))

    @app.route('/students/add/', methods=['GET', 'POST'])
    def add_student():
        rooms = Room.query.filter(Room.available_beds > 0).all()
        if request.method == 'POST':
            data = request.form
            room = Room.query.get(data.get('room'))
            photo_path = save_file(request.files.get('photo'), 'students')
            id_proof_path = save_file(request.files.get('id_proof'), 'idproof')
            student = Student(
                name=data.get('name'),
                email=data.get('email'),
                phone=data.get('phone'),
                address=data.get('address'),
                college=data.get('college'),
                course=data.get('course'),
                joining_date=data.get('joining_date') or None,
                room=room,
                photo=photo_path,
                id_proof=id_proof_path
            )
            db.session.add(student)
            if room:
                room.available_beds -= 1
            db.session.commit()
            return redirect(url_for('view_students'))
        return render_template('add_student.html', rooms=rooms)

    @app.route('/students/')
    def view_students():
        students = Student.query.all()
        return render_template('view_students.html', students=students)

    @app.route('/students/delete/<int:id>/')
    def delete_student(id):
        student = Student.query.get_or_404(id)
        if student.room:
            student.room.available_beds += 1
        db.session.delete(student)
        db.session.commit()
        return redirect(url_for('view_students'))

    @app.route('/students/register/', methods=['GET', 'POST'])
    def student_register():
        if session.get('student_id'):
            return redirect(url_for('student_dashboard'))
        if request.method == 'POST':
            data = request.form
            if Student.query.filter_by(username=data.get('username')).first():
                flash('Username already exists. Please choose another.', 'error')
                return render_template('student_register.html')
            photo_path = save_file(request.files.get('photo'), 'students')
            id_proof_path = save_file(request.files.get('id_proof'), 'idproof')
            student = Student(
                name=data.get('name'),
                email=data.get('email'),
                phone=data.get('phone'),
                address=data.get('address'),
                college=data.get('college'),
                course=data.get('course'),
                username=data.get('username'),
                password=data.get('password'),
                photo=photo_path,
                id_proof=id_proof_path,
                joining_date=date.today()
            )
            db.session.add(student)
            db.session.commit()
            flash('Registration successful. Please log in.', 'success')
            return redirect(url_for('student_login'))
        return render_template('student_register.html')

    @app.route('/students/login/', methods=['GET', 'POST'])
    def student_login():
        if session.get('student_id'):
            return redirect(url_for('student_dashboard'))
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            student = Student.query.filter_by(username=username, password=password).first()
            if student:
                session['student_id'] = student.id
                return redirect(url_for('student_dashboard'))
            flash('Invalid Credentials', 'error')
        return render_template('student_login.html')

    @app.route('/students/dashboard/')
    def student_dashboard():
        student_id = session.get('student_id')
        if not student_id:
            return redirect(url_for('student_login'))
        student = Student.query.get_or_404(student_id)
        fees = Fee.query.filter_by(student=student, status='Pending').count()
        complaints = Complaint.query.filter_by(student=student).count()
        return render_template('student_dashboard.html', student=student, fees=fees, complaints=complaints)

    @app.route('/students/logout/')
    def student_logout():
        session.pop('student_id', None)
        return redirect(url_for('student_login'))

    @app.route('/students/vacant/')
    def vacant_students():
        students = Student.query.filter_by(room=None).all()
        return render_template('vacant_students.html', students=students)

    @app.route('/students/notices/')
    def student_notices():
        student_id = session.get('student_id')
        if not student_id:
            return redirect(url_for('student_login'))
        notices = Notice.query.order_by(Notice.date.desc()).all()
        return render_template('student_notices.html', notices=notices)

    @app.route('/students/room/')
    def student_room():
        student_id = session.get('student_id')
        if not student_id:
            return redirect(url_for('student_login'))
        student = Student.query.get_or_404(student_id)
        return render_template('student_room.html', student=student)

    @app.route('/rooms/add/', methods=['GET', 'POST'])
    def add_room():
        if request.method == 'POST':
            data = request.form
            room_image = save_file(request.files.get('room_image'), 'rooms')
            room = Room(
                room_number=data.get('room_number'),
                room_type=data.get('room_type'),
                floor=int(data.get('floor')),
                total_beds=int(data.get('total_beds')),
                available_beds=int(data.get('available_beds')),
                rent=int(data.get('rent')),
                room_image=room_image
            )
            db.session.add(room)
            db.session.commit()
            flash('Room added successfully.', 'success')
            return redirect(url_for('view_rooms'))
        return render_template('add_room.html')

    @app.route('/rooms/view/')
    def view_rooms():
        rooms = Room.query.all()
        return render_template('view_rooms.html', rooms=rooms)

    @app.route('/rooms/delete/<int:id>/')
    def delete_room(id):
        room = Room.query.get_or_404(id)
        db.session.delete(room)
        db.session.commit()
        return redirect(url_for('view_rooms'))

    @app.route('/rooms/assign/', methods=['GET', 'POST'])
    def assign_room():
        students = Student.query.filter_by(room=None).all()
        rooms = Room.query.filter(Room.available_beds > 0).all()
        if request.method == 'POST':
            student = Student.query.get_or_404(request.form.get('student'))
            room = Room.query.get_or_404(request.form.get('room'))
            student.room = room
            room.available_beds -= 1
            db.session.commit()
            flash(f'{student.name} has been assigned to room {room.room_number}.', 'success')
            return redirect(url_for('view_rooms'))
        return render_template('assign_room.html', students=students, rooms=rooms)

    @app.route('/rooms/members/<int:id>/')
    def room_members(id):
        students = Student.query.filter_by(room_id=id).all()
        return render_template('room_members.html', students=students)

    @app.route('/rooms/vacate/<int:id>/')
    def vacate_room(id):
        student = Student.query.get_or_404(id)
        if student.room:
            student.room.available_beds += 1
            student.room = None
            db.session.commit()
        return redirect(url_for('view_rooms'))

    @app.route('/fees/add/', methods=['GET', 'POST'])
    def add_fee():
        students = Student.query.all()
        if request.method == 'POST':
            student = Student.query.get_or_404(request.form.get('student'))
            fee = Fee(student=student, month=request.form.get('month'), amount=int(request.form.get('amount')))
            db.session.add(fee)
            db.session.commit()
            return redirect(url_for('view_fees'))
        return render_template('add_fee.html', students=students)

    @app.route('/fees/view/')
    def view_fees():
        fees = Fee.query.all()
        return render_template('view_fees.html', fees=fees)

    @app.route('/fees/mark-paid/<int:id>/')
    def mark_paid(id):
        fee = Fee.query.get_or_404(id)
        fee.status = 'Paid'
        db.session.commit()
        return redirect(url_for('view_fees'))

    @app.route('/fees/student-fees/')
    def student_fees():
        student_id = session.get('student_id')
        if not student_id:
            return render_template('student_error.html', message='You must log in first to access this page.')
        student = Student.query.get_or_404(student_id)
        fees = Fee.query.filter_by(student=student).all()
        return render_template('student_fees.html', fees=fees)

    @app.route('/fees/pay/<int:id>/')
    def pay_fee(id):
        fee = Fee.query.get_or_404(id)
        fee.status = 'Paid'
        fee.payment_date = date.today()
        db.session.commit()
        return redirect(url_for('student_fees'))

    @app.route('/complaints/add/', methods=['GET', 'POST'])
    def add_complaint():
        student_id = session.get('student_id')
        if not student_id:
            return redirect(url_for('student_login'))
        student = Student.query.get_or_404(student_id)
        if request.method == 'POST':
            complaint = Complaint(student=student, title=request.form.get('title'), description=request.form.get('description'))
            db.session.add(complaint)
            db.session.commit()
            flash('Complaint submitted successfully', 'success')
            return redirect(url_for('student_dashboard'))
        return render_template('add_complaint.html', student=student)

    @app.route('/complaints/view/')
    def view_complaints():
        complaints = Complaint.query.order_by(Complaint.date.desc()).all()
        return render_template('view_complaints.html', complaints=complaints)

    @app.route('/complaints/resolve/<int:id>/')
    def resolve_complaint(id):
        complaint = Complaint.query.get_or_404(id)
        complaint.status = 'Resolved'
        db.session.commit()
        return redirect(url_for('view_complaints'))

    @app.route('/notice/add/', methods=['GET', 'POST'])
    def add_notice():
        if request.method == 'POST':
            notice = Notice(title=request.form.get('title'), description=request.form.get('description'))
            db.session.add(notice)
            db.session.commit()
            return redirect(url_for('view_notice'))
        return render_template('add_notice.html')

    @app.route('/notice/view/')
    def view_notice():
        notices = Notice.query.order_by(Notice.id.desc()).all()
        return render_template('view_notice.html', notices=notices)

    @app.route('/notice/delete/<int:id>/')
    def delete_notice(id):
        notice = Notice.query.get_or_404(id)
        db.session.delete(notice)
        db.session.commit()
        return redirect(url_for('view_notice'))

    @app.route('/media/<path:filename>')
    def media(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    return app


if __name__ == '__main__':
    create_app().run(debug=True)
