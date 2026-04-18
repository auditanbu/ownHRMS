from datetime import date, datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager


class Department(db.Model):
    __tablename__ = 'departments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    employees = db.relationship('Employee', back_populates='department', lazy='dynamic')

    def __repr__(self):
        return self.name


class Role(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    employees = db.relationship('Employee', back_populates='role', lazy='dynamic')

    def __repr__(self):
        return self.name


class Employee(db.Model):
    __tablename__ = 'employees'
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(20), unique=True, nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    date_of_birth = db.Column(db.Date)
    date_joined = db.Column(db.Date, default=date.today)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'))
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'))
    salary = db.Column(db.Numeric(12, 2), default=0)
    status = db.Column(db.String(20), default='active')  # active, inactive, terminated
    address = db.Column(db.Text)
    gender = db.Column(db.String(10))
    photo = db.Column(db.String(200))

    department = db.relationship('Department', back_populates='employees')
    role = db.relationship('Role', back_populates='employees')
    attendances = db.relationship('Attendance', back_populates='employee', lazy='dynamic')
    leave_requests = db.relationship('LeaveRequest', back_populates='employee', lazy='dynamic')
    payroll_records = db.relationship('PayrollRecord', back_populates='employee', lazy='dynamic')

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'

    def __repr__(self):
        return f'<Employee {self.employee_id} {self.full_name}>'


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    full_name = db.Column(db.String(200), nullable=False)
    password_hash = db.Column(db.String(256))
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    check_in = db.Column(db.Time)
    check_out = db.Column(db.Time)
    status = db.Column(db.String(20), default='present')  # present, absent, late, half-day
    notes = db.Column(db.Text)

    employee = db.relationship('Employee', back_populates='attendances')

    @property
    def hours_worked(self):
        if self.check_in and self.check_out:
            cin = datetime.combine(self.date, self.check_in)
            cout = datetime.combine(self.date, self.check_out)
            delta = cout - cin
            return round(delta.total_seconds() / 3600, 2)
        return 0

    def __repr__(self):
        return f'<Attendance {self.employee_id} {self.date}>'


class LeaveType(db.Model):
    __tablename__ = 'leave_types'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    days_allowed = db.Column(db.Integer, default=0)
    requests = db.relationship('LeaveRequest', back_populates='leave_type', lazy='dynamic')

    def __repr__(self):
        return self.name


class LeaveRequest(db.Model):
    __tablename__ = 'leave_requests'
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=False)
    leave_type_id = db.Column(db.Integer, db.ForeignKey('leave_types.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    applied_on = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    reviewed_on = db.Column(db.DateTime)
    review_note = db.Column(db.Text)

    employee = db.relationship('Employee', back_populates='leave_requests')
    leave_type = db.relationship('LeaveType', back_populates='requests')
    reviewer = db.relationship('User', foreign_keys=[reviewed_by])

    @property
    def days_requested(self):
        delta = self.end_date - self.start_date
        return delta.days + 1

    def __repr__(self):
        return f'<LeaveRequest {self.employee_id} {self.start_date}>'


class PayrollRecord(db.Model):
    __tablename__ = 'payroll_records'
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=False)
    month = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, nullable=False)
    basic_salary = db.Column(db.Numeric(12, 2), default=0)
    allowances = db.Column(db.Numeric(12, 2), default=0)
    deductions = db.Column(db.Numeric(12, 2), default=0)
    tax = db.Column(db.Numeric(12, 2), default=0)
    net_salary = db.Column(db.Numeric(12, 2), default=0)
    status = db.Column(db.String(20), default='draft')  # draft, processed, paid
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship('Employee', back_populates='payroll_records')

    def __repr__(self):
        return f'<PayrollRecord {self.employee_id} {self.month}/{self.year}>'
