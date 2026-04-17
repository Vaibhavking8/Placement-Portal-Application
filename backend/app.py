from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from models import db, User, Admin, Company, Student
from werkzeug.security import generate_password_hash
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(BASE_DIR, "instance", "app.db")
if os.name != "nt":  # Linux / WSL
    db_path = db_path.replace("\\", "/")
    db_path = db_path.replace("Z:/", "/mnt/z/")

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.getenv("JWT_SECRET_KEY")
app.config['broker_url'] = os.getenv("REDIS_URL")
app.config['result_backend'] = os.getenv("REDIS_URL")

CORS(app, 
     supports_credentials=True,
     resources={r"/api/*": {"origins": "*"}},
     allow_headers=["Content-Type", "Authorization"],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

db.init_app(app)
migrate = Migrate(app, db)
jwt = JWTManager(app)

from routes import *

def create_admin():
    with app.app_context():
        db.create_all()
        admin = Admin.query.filter_by(email='admin@placement.com').first()
        if not admin:
            admin = Admin(
                email='admin@placement.com',
                password=generate_password_hash('admin123'),
                role='admin',
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()
            print("Admin user created successfully!")

if __name__ == "__main__":
    create_admin()
    app.run(debug=True)
