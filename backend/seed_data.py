"""
Create sample data for testing
Run this after initializing the database
"""

from app import app, db
from models import Company, Student, PlacementDrive, Application
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta

def create_sample_data():
    """Create sample companies, students, and drives"""
    with app.app_context():
        print("Creating sample data...")
        
        # Create sample companies
        companies_data = [
            {
                'email': 'hr@techcorp.com',
                'password': 'company123',
                'company_name': 'TechCorp Solutions',
                'hr_contact': '+1234567890',
                'website': 'https://techcorp.com',
                'approval_status': 'approved'
            },
            {
                'email': 'hr@innovate.com',
                'password': 'company123',
                'company_name': 'Innovate Labs',
                'hr_contact': '+1234567891',
                'website': 'https://innovatelabs.com',
                'approval_status': 'pending'
            }
        ]
        
        companies = []
        for data in companies_data:
            existing = Company.query.filter_by(email=data['email']).first()
            if not existing:
                company = Company(
                    email=data['email'],
                    password=generate_password_hash(data['password']),
                    role='company',
                    company_name=data['company_name'],
                    hr_contact=data['hr_contact'],
                    website=data['website'],
                    approval_status=data['approval_status']
                )
                db.session.add(company)
                companies.append(company)
                print(f"✓ Created company: {data['company_name']}")
            else:
                companies.append(existing)
                print(f"  Company already exists: {data['company_name']}")
        
        db.session.commit()
        
        # Create sample students
        students_data = [
            {
                'email': 'john@student.com',
                'password': 'student123',
                'name': 'John Doe',
                'roll_number': 'CS2021001',
                'course': 'Computer Science',
                'cgpa': 8.5,
                'phone': '+1234567892'
            },
            {
                'email': 'jane@student.com',
                'password': 'student123',
                'name': 'Jane Smith',
                'roll_number': 'CS2021002',
                'course': 'Computer Science',
                'cgpa': 9.0,
                'phone': '+1234567893'
            },
            {
                'email': 'bob@student.com',
                'password': 'student123',
                'name': 'Bob Johnson',
                'roll_number': 'EE2021001',
                'course': 'Electrical Engineering',
                'cgpa': 7.8,
                'phone': '+1234567894'
            }
        ]
        
        students = []
        for data in students_data:
            existing = Student.query.filter_by(email=data['email']).first()
            if not existing:
                student = Student(
                    email=data['email'],
                    password=generate_password_hash(data['password']),
                    role='student',
                    name=data['name'],
                    roll_number=data['roll_number'],
                    course=data['course'],
                    cgpa=data['cgpa'],
                    phone=data['phone']
                )
                db.session.add(student)
                students.append(student)
                print(f"✓ Created student: {data['name']}")
            else:
                students.append(existing)
                print(f"  Student already exists: {data['name']}")
        
        db.session.commit()
        
        # Create sample placement drives
        if companies:
            approved_company = next((c for c in companies if c.approval_status == 'approved'), None)
            
            if approved_company:
                drives_data = [
                    {
                        'job_title': 'Software Engineer',
                        'job_description': 'Full-stack development position for fresh graduates',
                        'eligibility_criteria': 'CGPA >= 7.0, Computer Science or related field',
                        'application_deadline': datetime.now().date() + timedelta(days=15),
                        'status': 'approved'
                    },
                    {
                        'job_title': 'Data Analyst',
                        'job_description': 'Analyze and interpret complex data sets',
                        'eligibility_criteria': 'CGPA >= 7.5, Any Engineering branch',
                        'application_deadline': datetime.now().date() + timedelta(days=20),
                        'status': 'pending'
                    }
                ]
                
                drives = []
                for data in drives_data:
                    existing = PlacementDrive.query.filter_by(
                        company_id=approved_company.id,
                        job_title=data['job_title']
                    ).first()
                    
                    if not existing:
                        drive = PlacementDrive(
                            company_id=approved_company.id,
                            job_title=data['job_title'],
                            job_description=data['job_description'],
                            eligibility_criteria=data['eligibility_criteria'],
                            application_deadline=data['application_deadline'],
                            status=data['status']
                        )
                        db.session.add(drive)
                        drives.append(drive)
                        print(f"✓ Created drive: {data['job_title']}")
                    else:
                        drives.append(existing)
                        print(f"  Drive already exists: {data['job_title']}")
                
                db.session.commit()
                
                # Create sample applications
                if students and drives:
                    approved_drive = next((d for d in drives if d.status == 'approved'), None)
                    if approved_drive:
                        for i, student in enumerate(students[:2]):  # First 2 students apply
                            existing = Application.query.filter_by(
                                student_id=student.id,
                                drive_id=approved_drive.id
                            ).first()
                            
                            if not existing:
                                status = 'applied' if i == 0 else 'shortlisted'
                                application = Application(
                                    student_id=student.id,
                                    drive_id=approved_drive.id,
                                    status=status
                                )
                                db.session.add(application)
                                print(f"✓ Created application: {student.name} -> {approved_drive.job_title}")
                        
                        db.session.commit()
        
        print("\n" + "=" * 60)
        print("Sample data created successfully!")
        print("=" * 60)
        print("\nSample Credentials:")
        print("\nAdmin:")
        print("  Email: admin@placement.com")
        print("  Password: admin123")
        print("\nCompany (Approved):")
        print("  Email: hr@techcorp.com")
        print("  Password: company123")
        print("\nCompany (Pending):")
        print("  Email: hr@innovate.com")
        print("  Password: company123")
        print("\nStudents:")
        print("  Email: john@student.com")
        print("  Password: student123")
        print("  ---")
        print("  Email: jane@student.com")
        print("  Password: student123")
        print("  ---")
        print("  Email: bob@student.com")
        print("  Password: student123")
        print("=" * 60)

if __name__ == '__main__':
    create_sample_data()
