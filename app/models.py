from datetime import date, datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager


# ─── Company ─────────────────────────────────────────────────────────────────

class Company(db.Model):
    __tablename__ = 'companies'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, unique=True)
    industry = db.Column(db.String(100))
    registration_no = db.Column(db.String(100))
    tax_id = db.Column(db.String(100))
    email = db.Column(db.String(150))
    phone = db.Column(db.String(30))
    address = db.Column(db.Text)
    website = db.Column(db.String(200))
    status = db.Column(db.String(20), default='active')   # active / inactive
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employees = db.relationship('Employee', back_populates='company', lazy='dynamic')
    clients = db.relationship('Client', back_populates='company', lazy='dynamic')
    departments = db.relationship('Department', back_populates='company', lazy='dynamic')

    def __repr__(self):
        return self.name


# ─── Department / Role ───────────────────────────────────────────────────────

class Department(db.Model):
    __tablename__ = 'departments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=True)

    company = db.relationship('Company', back_populates='departments')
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


# ─── Employee ────────────────────────────────────────────────────────────────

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
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'))
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'))
    salary = db.Column(db.Numeric(12, 2), default=0)
    status = db.Column(db.String(20), default='active')  # active / inactive / terminated
    address = db.Column(db.Text)
    gender = db.Column(db.String(10))

    company = db.relationship('Company', back_populates='employees')
    department = db.relationship('Department', back_populates='employees')
    role = db.relationship('Role', back_populates='employees')
    attendances = db.relationship('Attendance', back_populates='employee', lazy='dynamic', cascade='all, delete-orphan')
    leave_requests = db.relationship('LeaveRequest', back_populates='employee', lazy='dynamic', cascade='all, delete-orphan')
    payroll_records = db.relationship('PayrollRecord', back_populates='employee', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'

    def __repr__(self):
        return f'<Employee {self.employee_id}>'


# ─── User (authentication) ───────────────────────────────────────────────────

# Roles:  super_admin | hr_manager | manager | employee | client
# user_type: staff | client

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    full_name = db.Column(db.String(200), nullable=False)
    password_hash = db.Column(db.String(256))
    user_type = db.Column(db.String(20), default='staff')   # staff | client
    role = db.Column(db.String(30), default='employee')      # see above
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)

    company = db.relationship('Company', foreign_keys=[company_id])
    linked_employee = db.relationship('Employee', foreign_keys=[employee_id])

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    # Convenience helpers
    @property
    def is_super_admin(self):
        return self.role == 'super_admin'

    @property
    def is_hr_manager(self):
        return self.role == 'hr_manager'

    @property
    def is_manager(self):
        return self.role == 'manager'

    @property
    def is_staff_admin(self):
        return self.role in ('super_admin', 'hr_manager')

    @property
    def can_manage_hr(self):
        return self.role in ('super_admin', 'hr_manager')

    @property
    def is_client_user(self):
        return self.user_type == 'client'

    def has_company_access(self, company_id):
        if self.role == 'super_admin':
            return True
        return self.company_id == company_id or self.company_id is None

    def __repr__(self):
        return f'<User {self.username} [{self.role}]>'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ─── Client ──────────────────────────────────────────────────────────────────

class Client(db.Model):
    __tablename__ = 'clients'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    contact_name = db.Column(db.String(200))
    position = db.Column(db.String(100))
    phone = db.Column(db.String(30))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', foreign_keys=[user_id])
    company = db.relationship('Company', back_populates='clients')

    def __repr__(self):
        return f'<Client {self.contact_name}>'


# ─── Attendance ──────────────────────────────────────────────────────────────

class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    check_in = db.Column(db.Time)
    check_out = db.Column(db.Time)
    status = db.Column(db.String(20), default='present')   # present / absent / late / half-day
    notes = db.Column(db.Text)

    employee = db.relationship('Employee', back_populates='attendances')

    @property
    def hours_worked(self):
        if self.check_in and self.check_out:
            cin = datetime.combine(self.date, self.check_in)
            cout = datetime.combine(self.date, self.check_out)
            return round((cout - cin).total_seconds() / 3600, 2)
        return 0


# ─── Leave ───────────────────────────────────────────────────────────────────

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
    status = db.Column(db.String(20), default='pending')   # pending / approved / rejected
    applied_on = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    reviewed_on = db.Column(db.DateTime)
    review_note = db.Column(db.Text)

    employee = db.relationship('Employee', back_populates='leave_requests')
    leave_type = db.relationship('LeaveType', back_populates='requests')
    reviewer = db.relationship('User', foreign_keys=[reviewed_by])

    @property
    def days_requested(self):
        return (self.end_date - self.start_date).days + 1


# ─── Payroll ─────────────────────────────────────────────────────────────────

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
    status = db.Column(db.String(20), default='draft')   # draft / processed / paid
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship('Employee', back_populates='payroll_records')
