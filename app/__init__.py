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
    login_manager.login_view = 'auth.staff_login'
    login_manager.login_message = 'Please log in to continue.'
    login_manager.login_message_category = 'warning'

    from app.blueprints.auth import auth_bp, _root
    from app.blueprints.dashboard import dashboard_bp
    from app.blueprints.employees import employees_bp
    from app.blueprints.attendance import attendance_bp
    from app.blueprints.leave import leave_bp
    from app.blueprints.payroll import payroll_bp
    from app.blueprints.companies import companies_bp
    from app.blueprints.users import users_bp
    from app.blueprints.client_portal import client_portal_bp
    from app.blueprints.self_service import self_service_bp

    app.register_blueprint(_root)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(leave_bp)
    app.register_blueprint(payroll_bp)
    app.register_blueprint(companies_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(client_portal_bp)
    app.register_blueprint(self_service_bp)

    # Register a 403 handler
    from flask import render_template as rt
    @app.errorhandler(403)
    def forbidden(e):
        return rt('errors/403.html'), 403

    with app.app_context():
        db.create_all()
        _seed_initial_data()

    return app


def _seed_initial_data():
    from app.models import User, Department, Role, Company, LeaveType

    if User.query.filter_by(role='super_admin').first():
        return  # already seeded

    # Default company
    default_co = Company(
        name='My Company',
        industry='General',
        email='admin@mycompany.com',
        status='active',
    )
    db.session.add(default_co)
    db.session.flush()

    # Departments (linked to default company)
    for name in ['Engineering', 'Human Resources', 'Finance', 'Marketing', 'Operations']:
        db.session.add(Department(name=name, company_id=default_co.id))

    # Job roles
    for name in ['Manager', 'Senior Engineer', 'Engineer', 'Analyst', 'Associate', 'Intern']:
        if not Role.query.filter_by(name=name).first():
            db.session.add(Role(name=name))

    # Leave types
    for name, days in [('Annual Leave', 15), ('Sick Leave', 10),
                        ('Maternity Leave', 90), ('Paternity Leave', 5), ('Unpaid Leave', 0)]:
        if not LeaveType.query.filter_by(name=name).first():
            db.session.add(LeaveType(name=name, days_allowed=days))

    # Super admin user
    admin = User(
        username='admin',
        email='admin@mycompany.com',
        full_name='System Administrator',
        user_type='staff',
        role='super_admin',
        company_id=None,
        is_active=True,
    )
    admin.set_password('admin123')
    db.session.add(admin)

    db.session.commit()
