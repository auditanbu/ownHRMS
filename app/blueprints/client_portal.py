from flask import Blueprint, render_template, redirect, url_for
from app.models import Client, Employee, Attendance, LeaveRequest
from app.utils.decorators import client_required
from app import db
from datetime import date

client_portal_bp = Blueprint('client_portal', __name__, url_prefix='/client')


def _get_client():
    from flask_login import current_user
    return Client.query.filter_by(user_id=current_user.id).first()


@client_portal_bp.route('/')
@client_required
def dashboard():
    cli = _get_client()
    if not cli:
        return render_template('client_portal/no_company.html')

    company = cli.company
    today = date.today()
    emp_count = company.employees.filter_by(status='active').count()
    dept_count = company.departments.count()
    present_today = (
        db.session.query(Attendance)
        .join(Employee)
        .filter(Employee.company_id == company.id,
                Attendance.date == today,
                Attendance.status == 'present')
        .count()
    )
    pending_leaves = (
        db.session.query(LeaveRequest)
        .join(Employee)
        .filter(Employee.company_id == company.id,
                LeaveRequest.status == 'pending')
        .count()
    )
    recent_employees = company.employees.filter_by(status='active').order_by(
        Employee.date_joined.desc()).limit(5).all()

    return render_template('client_portal/dashboard.html',
                           company=company, cli=cli,
                           emp_count=emp_count, dept_count=dept_count,
                           present_today=present_today,
                           pending_leaves=pending_leaves,
                           recent_employees=recent_employees,
                           today=today)


@client_portal_bp.route('/company')
@client_required
def company_profile():
    cli = _get_client()
    if not cli:
        return render_template('client_portal/no_company.html')
    return render_template('client_portal/company.html', company=cli.company, cli=cli)


@client_portal_bp.route('/employees')
@client_required
def employees():
    cli = _get_client()
    if not cli:
        return render_template('client_portal/no_company.html')
    emps = cli.company.employees.filter_by(status='active').order_by(Employee.first_name).all()
    return render_template('client_portal/employees.html', company=cli.company,
                           employees=emps, cli=cli)
