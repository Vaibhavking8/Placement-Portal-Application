from flask import request, jsonify, send_file
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from app import app, db
from models import User, Admin, Company, Student, PlacementDrive, Application
from cache import cache_get, cache_set, cache_delete, cache_delete_pattern
from celery_app import celery
from datetime import datetime, timedelta
import os

CACHE_TTL_DASHBOARD = 120   
CACHE_TTL_DRIVES = 300      
CACHE_TTL_SEARCH = 60      

ALLOWED_RESUME_EXTENSIONS = {'pdf', 'doc', 'docx'}

def allowed_resume_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_RESUME_EXTENSIONS


def check_eligibility(student, drive):
    """
    Parse eligibility_criteria free text and validate against student profile.
    Checks:
      - Minimum CGPA  (e.g. "CGPA >= 7.5", "minimum cgpa: 7", "cgpa > 8.0")
      - Allowed courses/branches (e.g. "CSE, ECE", "B.Tech only", "course: Computer Science")
    Returns (True, '') if eligible, (False, reason) otherwise.
    """
    import re

    criteria = (drive.eligibility_criteria or '').strip()
    if not criteria:
        return True, ''

    text = criteria.lower()

    cgpa_match = re.search(
        r'(?:min(?:imum)?\s+)?cgpa\s*[>:=]+\s*(\d+(?:\.\d+)?)',
        text
    )
    if cgpa_match:
        required_cgpa = float(cgpa_match.group(1))
        student_cgpa = student.cgpa or 0.0
        if student_cgpa < required_cgpa:
            return False, f'Minimum CGPA required is {required_cgpa}, your CGPA is {student_cgpa}'

    course_match = re.search(
        r'(?:course|branch|eligible\s+(?:for|branches?|courses?))\s*[:\-]\s*([^\n.]+)',
        text
    )
    if course_match:
        allowed_raw = course_match.group(1)
        allowed_courses = [c.strip() for c in re.split(r'[,/|]', allowed_raw) if c.strip()]
        student_course = (student.course or '').lower()
        if allowed_courses and not any(ac in student_course or student_course in ac for ac in allowed_courses):
            return False, f'Your course ({student.course}) is not eligible. Allowed: {", ".join(allowed_courses)}'

    return True, ''

# ==================== Authentication ====================

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    user = User.query.filter_by(email=email).first()
    
    if not user or not check_password_hash(user.password, password):
        return jsonify({'error': 'Invalid credentials'}), 401
    
    if not user.is_active:
        return jsonify({'error': 'Account is deactivated'}), 403
    
    if user.role == 'company':
        company = Company.query.get(user.id)
        if company.approval_status == 'rejected':
            return jsonify({'error': 'Company registration rejected'}), 403
        if company.approval_status == 'blacklisted':
            return jsonify({'error': 'Company is blacklisted'}), 403
    
    if user.role == 'student':
        student = Student.query.get(user.id)
        if student.is_blacklisted:
            return jsonify({'error': 'Student account is blacklisted'}), 403
    
    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role}
    )
    
    return jsonify({
        'token': access_token,
        'role': user.role,
        'id': user.id
    }), 200

@app.route('/api/register/student', methods=['POST'])
def register_student():
    data = request.json
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email already exists'}), 400
    
    student = Student(
        email=data['email'],
        password=generate_password_hash(data['password']),
        role='student',
        name=data['name'],
        roll_number=data.get('roll_number'),
        course=data.get('course'),
        cgpa=data.get('cgpa'),
        phone=data.get('phone')
    )
    
    db.session.add(student)
    db.session.commit()
    
    return jsonify({'message': 'Student registered successfully'}), 201

@app.route('/api/register/company', methods=['POST'])
def register_company():
    data = request.json
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email already exists'}), 400
    
    company = Company(
        email=data['email'],
        password=generate_password_hash(data['password']),
        role='company',
        company_name=data['company_name'],
        hr_contact=data.get('hr_contact'),
        website=data.get('website'),
        approval_status='pending'
    )
    
    db.session.add(company)
    db.session.commit()
    
    return jsonify({'message': 'Company registered successfully. Awaiting admin approval.'}), 201

# ==================== Admin Routes ====================

@app.route('/api/admin/dashboard', methods=['GET'])
@jwt_required()
def admin_dashboard():
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    cached = cache_get('admin:dashboard')
    if cached:
        return jsonify(cached), 200

    stats = {
        'total_students': Student.query.count(),
        'total_companies': Company.query.count(),
        'total_drives': PlacementDrive.query.count(),
        'pending_companies': Company.query.filter_by(approval_status='pending').count(),
        'pending_drives': PlacementDrive.query.filter_by(status='pending').count(),
        'total_applications': Application.query.count()
    }
    cache_set('admin:dashboard', stats, CACHE_TTL_DASHBOARD)

    return jsonify(stats), 200

@app.route('/api/admin/companies', methods=['GET'])
@jwt_required()
def get_companies():
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    search = request.args.get('search', '')
    cache_key = f'admin:companies:{search}'
    cached = cache_get(cache_key)
    if cached:
        return jsonify(cached), 200

    companies = Company.query.filter(Company.company_name.ilike(f'%{search}%')).all()
    result = [{
        'id': c.id,
        'company_name': c.company_name,
        'email': c.email,
        'hr_contact': c.hr_contact,
        'website': c.website,
        'approval_status': c.approval_status,
        'is_active': c.is_active
    } for c in companies]

    cache_set(cache_key, result, CACHE_TTL_SEARCH)
    return jsonify(result), 200

@app.route('/api/admin/students', methods=['GET'])
@jwt_required()
def get_students():
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    search = request.args.get('search', '')
    cache_key = f'admin:students:{search}'
    cached = cache_get(cache_key)
    if cached:
        return jsonify(cached), 200

    students = Student.query.filter(Student.name.ilike(f'%{search}%')).all()
    result = [{
        'id': s.id,
        'name': s.name,
        'email': s.email,
        'roll_number': s.roll_number,
        'course': s.course,
        'cgpa': s.cgpa,
        'is_blacklisted': s.is_blacklisted,
        'is_active': s.is_active
    } for s in students]

    cache_set(cache_key, result, CACHE_TTL_SEARCH)
    return jsonify(result), 200

@app.route('/api/admin/company/<int:company_id>/approve', methods=['POST'])
@jwt_required()
def approve_company(company_id):
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    company = Company.query.get_or_404(company_id)
    company.approval_status = 'approved'
    db.session.commit()
    cache_delete('admin:dashboard')
    cache_delete_pattern('admin:companies:*')

    return jsonify({'message': 'Company approved'}), 200

@app.route('/api/admin/company/<int:company_id>/reject', methods=['POST'])
@jwt_required()
def reject_company(company_id):
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    company = Company.query.get_or_404(company_id)
    company.approval_status = 'rejected'
    db.session.commit()
    cache_delete('admin:dashboard')
    cache_delete_pattern('admin:companies:*')

    return jsonify({'message': 'Company rejected'}), 200

@app.route('/api/admin/company/<int:company_id>/blacklist', methods=['POST'])
@jwt_required()
def blacklist_company(company_id):
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    company = Company.query.get_or_404(company_id)
    company.approval_status = 'blacklisted'
    company.is_active = False
    db.session.commit()
    cache_delete('admin:dashboard')
    cache_delete_pattern('admin:companies:*')

    return jsonify({'message': 'Company blacklisted'}), 200

@app.route('/api/admin/student/<int:student_id>/blacklist', methods=['POST'])
@jwt_required()
def blacklist_student(student_id):
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    student = Student.query.get_or_404(student_id)
    student.is_blacklisted = True
    student.is_active = False
    db.session.commit()
    cache_delete('admin:dashboard')
    cache_delete_pattern('admin:students:*')

    return jsonify({'message': 'Student blacklisted'}), 200

@app.route('/api/admin/drives', methods=['GET'])
@jwt_required()
def get_all_drives():
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    drives = PlacementDrive.query.all()
    result = [{
        'id': d.id,
        'job_title': d.job_title,
        'company_name': d.company.company_name,
        'status': d.status,
        'application_deadline': d.application_deadline.isoformat() if d.application_deadline else None,
        'applications_count': len(d.applications)
    } for d in drives]
    
    return jsonify(result), 200

@app.route('/api/admin/drive/<int:drive_id>/approve', methods=['POST'])
@jwt_required()
def approve_drive(drive_id):
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = 'approved'
    db.session.commit()
    cache_delete('admin:dashboard')
    cache_delete_pattern('student:drives:*')

    return jsonify({'message': 'Drive approved'}), 200

@app.route('/api/admin/drive/<int:drive_id>/reject', methods=['POST'])
@jwt_required()
def reject_drive(drive_id):
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = 'closed'
    db.session.commit()
    cache_delete('admin:dashboard')
    cache_delete_pattern('student:drives:*')

    return jsonify({'message': 'Drive rejected'}), 200

@app.route('/api/admin/student/<int:student_id>', methods=['GET'])
@jwt_required()
def get_student_detail(student_id):
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    student = Student.query.get_or_404(student_id)
    applications = Application.query.filter_by(student_id=student.id).all()
    return jsonify({
        'id': student.id,
        'name': student.name,
        'email': student.email,
        'roll_number': student.roll_number,
        'course': student.course,
        'cgpa': student.cgpa,
        'phone': student.phone,
        'is_blacklisted': student.is_blacklisted,
        'resume_filename': student.resume_filename,
        'applications': [{
            'id': a.id,
            'job_title': a.drive.job_title,
            'company_name': a.drive.company.company_name,
            'status': a.status,
            'application_date': a.application_date.isoformat()
        } for a in applications]
    }), 200

@app.route('/api/admin/drive/<int:drive_id>/detail', methods=['GET'])
@jwt_required()
def get_drive_detail(drive_id):
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    drive = PlacementDrive.query.get_or_404(drive_id)
    return jsonify({
        'id': drive.id,
        'job_title': drive.job_title,
        'job_description': drive.job_description,
        'eligibility_criteria': drive.eligibility_criteria,
        'application_deadline': drive.application_deadline.isoformat() if drive.application_deadline else None,
        'status': drive.status,
        'company_name': drive.company.company_name,
        'company_website': drive.company.website,
        'applications_count': len(drive.applications),
        'created_at': drive.created_at.isoformat()
    }), 200

@app.route('/api/company/dashboard', methods=['GET'])
@jwt_required()
def company_dashboard():
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'company':
        return jsonify({'error': 'Unauthorized'}), 403
    
    company = Company.query.get(current_user_id)
    drives = PlacementDrive.query.filter_by(company_id=company.id).all()
    
    stats = {
        'company_name': company.company_name,
        'approval_status': company.approval_status,
        'total_drives': len(drives),
        'drives': [{
            'id': d.id,
            'job_title': d.job_title,
            'status': d.status,
            'applications_count': len(d.applications)
        } for d in drives]
    }
    
    return jsonify(stats), 200

@app.route('/api/company/profile', methods=['GET'])
@jwt_required()
def get_company_profile():
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'company':
        return jsonify({'error': 'Unauthorized'}), 403
    
    company = Company.query.get(current_user_id)
    return jsonify({
        'id': company.id,
        'company_name': company.company_name,
        'email': company.email,
        'hr_contact': company.hr_contact,
        'website': company.website,
        'approval_status': company.approval_status
    }), 200

@app.route('/api/company/drives', methods=['POST'])
@jwt_required()
def create_drive():
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'company':
        return jsonify({'error': 'Unauthorized'}), 403
    
    company = Company.query.get(current_user_id)
    if company.approval_status != 'approved':
        return jsonify({'error': 'Company not approved yet'}), 403
    
    data = request.json
    drive = PlacementDrive(
        company_id=company.id,
        job_title=data['job_title'],
        job_description=data.get('job_description'),
        eligibility_criteria=data.get('eligibility_criteria'),
        application_deadline=datetime.fromisoformat(data['application_deadline']) if data.get('application_deadline') else None,
        status='pending'
    )
    
    db.session.add(drive)
    db.session.commit()
    cache_delete('admin:dashboard')
    cache_delete_pattern('student:drives:*')

    return jsonify({'message': 'Drive created successfully. Awaiting admin approval.', 'id': drive.id}), 201

@app.route('/api/company/drive/<int:drive_id>/applications', methods=['GET'])
@jwt_required()
def get_drive_applications(drive_id):
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'company':
        return jsonify({'error': 'Unauthorized'}), 403
    
    drive = PlacementDrive.query.get_or_404(drive_id)
    if drive.company_id != current_user_id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    applications = Application.query.filter_by(drive_id=drive_id).all()
    result = [{
        'id': a.id,
        'student_id': a.student.id,
        'student_name': a.student.name,
        'student_email': a.student.email,
        'roll_number': a.student.roll_number,
        'cgpa': a.student.cgpa,
        'course': a.student.course,
        'phone': a.student.phone,
        'resume_filename': a.student.resume_filename,
        'application_date': a.application_date.isoformat(),
        'status': a.status,
        'remarks': a.remarks
    } for a in applications]
    
    return jsonify(result), 200

@app.route('/api/company/application/<int:app_id>/status', methods=['PUT'])
@jwt_required()
def update_application_status(app_id):
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'company':
        return jsonify({'error': 'Unauthorized'}), 403
    
    application = Application.query.get_or_404(app_id)
    if application.drive.company_id != current_user_id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    application.status = data['status']
    application.remarks = data.get('remarks')
    db.session.commit()
    
    return jsonify({'message': 'Application status updated'}), 200

# ==================== Student Routes ====================

@app.route('/api/student/dashboard', methods=['GET'])
@jwt_required()
def student_dashboard():
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
    
    student = Student.query.get(current_user_id)
    applications = Application.query.filter_by(student_id=student.id).all()
    
    stats = {
        'name': student.name,
        'total_applications': len(applications),
        'applications': [{
            'id': a.id,
            'job_title': a.drive.job_title,
            'company_name': a.drive.company.company_name,
            'status': a.status,
            'application_date': a.application_date.isoformat()
        } for a in applications]
    }
    
    return jsonify(stats), 200

@app.route('/api/student/profile', methods=['GET'])
@jwt_required()
def get_student_profile():
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
    
    student = Student.query.get(current_user_id)
    return jsonify({
        'id': student.id,
        'name': student.name,
        'email': student.email,
        'roll_number': student.roll_number,
        'course': student.course,
        'cgpa': student.cgpa,
        'phone': student.phone,
        'resume_filename': student.resume_filename
    }), 200

@app.route('/api/student/profile', methods=['PUT'])
@jwt_required()
def update_student_profile():
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
    
    student = Student.query.get(current_user_id)
    data = request.json
    
    student.name = data.get('name', student.name)
    student.roll_number = data.get('roll_number', student.roll_number)
    student.course = data.get('course', student.course)
    student.cgpa = data.get('cgpa', student.cgpa)
    student.phone = data.get('phone', student.phone)
    
    db.session.commit()
    return jsonify({'message': 'Profile updated successfully'}), 200

@app.route('/api/student/profile/resume', methods=['POST'])
@jwt_required()
def upload_resume():
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'student':
        return jsonify({'error': 'Unauthorized'}), 403

    if 'resume' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['resume']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_resume_file(file.filename):
        return jsonify({'error': 'Only PDF, DOC, DOCX files are allowed'}), 400

    student = Student.query.get(current_user_id)
    filename = secure_filename(f"resume_{student.id}_{file.filename}")
    resume_dir = os.path.join(app.instance_path, 'resumes')
    os.makedirs(resume_dir, exist_ok=True)
    filepath = os.path.join(resume_dir, filename)
    file.save(filepath)

    student.resume_filename = filename
    db.session.commit()

    return jsonify({'message': 'Resume uploaded successfully', 'resume_filename': filename}), 200

@app.route('/api/student/resume/<filename>', methods=['GET'])
def serve_resume(filename):
    resume_dir = os.path.join(app.instance_path, 'resumes')
    filepath = os.path.join(resume_dir, filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=False)
    return jsonify({'error': 'Resume not found'}), 404

@app.route('/api/student/drives', methods=['GET'])
@jwt_required()
def get_approved_drives():
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'student':
        return jsonify({'error': 'Unauthorized'}), 403

    search = request.args.get('search', '')
    cache_key = f'student:drives:{search}'
    cached_drives = cache_get(cache_key)

    student = Student.query.get(current_user_id)
    applied_drive_ids = [a.drive_id for a in student.applications]

    if cached_drives is not None:
        for d in cached_drives:
            d['has_applied'] = d['id'] in applied_drive_ids
        return jsonify(cached_drives), 200

    query = PlacementDrive.query.filter_by(status='approved')
    if search:
        query = query.filter(PlacementDrive.job_title.ilike(f'%{search}%'))

    drives = query.all()
    result = [{
        'id': d.id,
        'job_title': d.job_title,
        'company_name': d.company.company_name,
        'job_description': d.job_description,
        'eligibility_criteria': d.eligibility_criteria,
        'application_deadline': d.application_deadline.isoformat() if d.application_deadline else None,
        'has_applied': d.id in applied_drive_ids
    } for d in drives]

    cacheable = [{**d, 'has_applied': False} for d in result]
    cache_set(cache_key, cacheable, CACHE_TTL_DRIVES)

    return jsonify(result), 200

@app.route('/api/student/apply/<int:drive_id>', methods=['POST'])
@jwt_required()
def apply_to_drive(drive_id):
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
    
    student = Student.query.get(current_user_id)
    drive = PlacementDrive.query.get_or_404(drive_id)
    
    if drive.status != 'approved':
        return jsonify({'error': 'Drive is not open for applications'}), 400
    
    existing = Application.query.filter_by(student_id=student.id, drive_id=drive_id).first()
    if existing:
        return jsonify({'error': 'Already applied to this drive'}), 400

    eligible, reason = check_eligibility(student, drive)
    if not eligible:
        return jsonify({'error': f'Not eligible: {reason}'}), 403
    
    application = Application(
        student_id=student.id,
        drive_id=drive_id,
        status='applied'
    )
    
    db.session.add(application)
    db.session.commit()
    
    return jsonify({'message': 'Application submitted successfully'}), 201

@app.route('/api/student/export-applications', methods=['POST'])
@jwt_required()
def export_student_applications():
    current_user_id = int(get_jwt_identity())
    current_user = get_jwt()
    if current_user['role'] != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
    
    task = celery.send_task(
        'tasks.export_applications_csv',
        args=[current_user_id]
    )
    return jsonify({'task_id': task.id, 'message': 'Export started. You will be notified when ready.'}), 202

@app.route('/api/student/export-status/<task_id>', methods=['GET'])
@jwt_required()
def check_export_status(task_id):
    task = celery.AsyncResult(task_id)
    if task.ready():
        return jsonify({'status': 'completed', 'file': task.result}), 200
    else:
        return jsonify({'status': 'processing'}), 200

@app.route('/api/student/download/<filename>', methods=['GET'])
@jwt_required()
def download_file(filename):
    current_user = get_jwt()
    if current_user['role'] != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
    
    filepath = os.path.join(app.instance_path, 'exports', filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    return jsonify({'error': 'File not found'}), 404


@app.route('/api/admin/trigger-reminders', methods=['POST'])
@jwt_required()
def trigger_reminders():
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    celery.send_task('tasks.send_daily_reminders')
    return jsonify({'message': 'Daily reminders task triggered'}), 200

@app.route('/api/admin/trigger-report', methods=['POST'])
@jwt_required()
def trigger_report():
    current_user = get_jwt()
    if current_user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    celery.send_task('tasks.generate_monthly_report')
    return jsonify({'message': 'Monthly report generation triggered'}), 200
