"""
Database initialization script
Creates all tables and default admin user
"""

from app import app, db
from models import Admin
from werkzeug.security import generate_password_hash

def init_database():
    """Initialize database with tables and admin user"""
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("✓ Tables created successfully")
        
        admin = Admin.query.filter_by(email='admin@placement.com').first()
        
        if admin:
            print("✓ Admin user already exists")
        else:
            print("Creating admin user...")
            admin = Admin(
                email='admin@placement.com',
                password=generate_password_hash('admin123'),
                role='admin',
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()
            print("✓ Admin user created successfully")
        
        print("\nDatabase initialization complete!")
        print("\nDefault admin credentials:")
        print("  Email: admin@placement.com")
        print("  Password: admin123")
        print("\nYou can now start the Flask server with: python app.py")

if __name__ == '__main__':
    init_database()
