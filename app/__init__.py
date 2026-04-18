from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object('config.Config')
    if config:
        app.config.update(config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    from app.blueprints.auth import auth_bp
    from app.blueprints.dashboard import dashboard_bp
    from app.blueprints.employees import employees_bp
    from app.blueprints.attendance import attendance_bp
    from app.blueprints.leave import leave_bp
    from app.blueprints.payroll import payroll_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(leave_bp)
    app.register_blueprint(payroll_bp)

    with app.app_context():
        db.create_all()
        _seed_initial_data()

    return app


def _seed_initial_data():
    from app.models import User, Department, Role
    if User.query.first():
        return

    # Default departments
    depts = ['Engineering', 'Human Resources', 'Finance', 'Marketing', 'Operations']
    for name in depts:
        if not Department.query.filter_by(name=name).first():
            db.session.add(Department(name=name))

    # Default roles
    roles = ['Manager', 'Senior Engineer', 'Engineer', 'Analyst', 'Associate', 'Intern']
    for name in roles:
        if not Role.query.filter_by(name=name).first():
            db.session.add(Role(name=name))

    db.session.flush()

    # Default admin user
    admin = User(
        username='admin',
        email='admin@company.com',
        full_name='System Administrator',
        is_admin=True
    )
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
