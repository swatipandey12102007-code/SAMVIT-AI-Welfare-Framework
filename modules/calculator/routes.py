import math
from flask import Blueprint, render_template, request, jsonify, session, flash, redirect, url_for
from database.db import query_db, execute_db

calculator_bp = Blueprint('calculator', __name__, url_prefix='/calculator')

def calculate_emi_and_amortization(principal, annual_interest_rate, tenure_months, moratorium_months=0):
    """
    Calculates monthly EMI, total interest, total repayment, and month-by-month repayment schedule.
    Formula: E = P * r * (1+r)^n / ((1+r)^n - 1)
    """
    p = float(principal)
    annual_r = float(annual_interest_rate)
    r = annual_r / (12.0 * 100.0)
    n = int(tenure_months)
    m = int(moratorium_months)

    if n <= 0 or p <= 0:
        return None

    if r > 0:
        emi = p * r * (math.pow(1 + r, n)) / (math.pow(1 + r, n) - 1.0)
    else:
        emi = p / float(n)

    schedule = []
    current_balance = p
    total_interest = 0.0

    for month in range(1, m + 1):
        interest_payment = current_balance * r if r > 0 else 0.0
        total_interest += interest_payment
        schedule.append({
            'month': month,
            'phase': 'Moratorium (Interest-Only)',
            'emi': round(interest_payment, 2),
            'principal_paid': 0.0,
            'interest_paid': round(interest_payment, 2),
            'remaining_balance': round(current_balance, 2)
        })

    for month in range(m + 1, m + n + 1):
        interest_payment = current_balance * r if r > 0 else 0.0
        principal_payment = emi - interest_payment

        if current_balance - principal_payment < 0 or month == m + n:
            principal_payment = current_balance
            emi_actual = principal_payment + interest_payment
        else:
            emi_actual = emi

        current_balance -= principal_payment
        total_interest += interest_payment

        schedule.append({
            'month': month,
            'phase': 'Active Repayment',
            'emi': round(emi_actual, 2),
            'principal_paid': round(principal_payment, 2),
            'interest_paid': round(interest_payment, 2),
            'remaining_balance': round(max(0.0, current_balance), 2)
        })

    total_payment = p + total_interest

    return {
        'principal': round(p, 2),
        'annual_interest_rate': round(annual_r, 2),
        'tenure_months': n,
        'moratorium_months': m,
        'monthly_emi': round(emi, 2),
        'total_interest': round(total_interest, 2),
        'total_payment': round(total_payment, 2),
        'schedule': schedule,
        'disclaimer': 'This calculation uses standard amortization formula for informational guidance.'
    }


@calculator_bp.route('/')
def index():
    scheme_id = request.args.get('scheme_id')
    selected_scheme = None
    default_loan = 200000.0
    default_rate = 9.5
    default_tenure = 36
    default_moratorium = 0

    if scheme_id and str(scheme_id).isdigit():
        selected_scheme = query_db("SELECT * FROM schemes WHERE id = ?", (int(scheme_id),), one=True)
        if selected_scheme:
            default_loan = selected_scheme.get('max_loan_amount') or 200000.0
            default_rate = selected_scheme.get('interest_rate_min') or 9.5
            default_tenure = selected_scheme.get('repayment_period_months') or 36
            default_moratorium = selected_scheme.get('moratorium_period_months') or 0

    loan_amount = float(request.args.get('loan_amount', default_loan))
    interest_rate = float(request.args.get('interest_rate', default_rate))
    tenure_months = int(request.args.get('tenure_months', default_tenure))
    moratorium_months = int(request.args.get('moratorium_months', default_moratorium))

    calc_result = calculate_emi_and_amortization(loan_amount, interest_rate, tenure_months, moratorium_months)

    user_id = session.get('user_id')
    if user_id and calc_result:
        try:
            execute_db('''
            INSERT INTO calculator_history (user_id, scheme_id, loan_amount, interest_rate, tenure_months, moratorium_months, monthly_emi, total_interest, total_payment)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, int(scheme_id) if scheme_id and str(scheme_id).isdigit() else None,
                  calc_result['principal'], calc_result['annual_interest_rate'], calc_result['tenure_months'],
                  calc_result['moratorium_months'], calc_result['monthly_emi'], calc_result['total_interest'],
                  calc_result['total_payment']))
        except Exception:
            pass

    history = []
    if user_id:
        history = query_db('''
        SELECT ch.*, s.title as scheme_title 
        FROM calculator_history ch 
        LEFT JOIN schemes s ON ch.scheme_id = s.id 
        WHERE ch.user_id = ? 
        ORDER BY ch.id DESC LIMIT 5
        ''', (user_id,))

    return render_template('calculator/index.html',
                           selected_scheme=selected_scheme,
                           calc=calc_result,
                           history=history,
                           loan_amount=loan_amount,
                           interest_rate=interest_rate,
                           tenure_months=tenure_months,
                           moratorium_months=moratorium_months)


@calculator_bp.route('/affordability')
def affordability():
    """Loan Affordability Calculator based on net monthly cash flows and DTI standards."""
    monthly_income = float(request.args.get('monthly_income', 45000))
    monthly_expenses = float(request.args.get('monthly_expenses', 18000))
    existing_emis = float(request.args.get('existing_emis', 2000))
    interest_rate = float(request.args.get('interest_rate', 9.5))
    tenure_months = int(request.args.get('tenure_months', 36))

    net_surplus = max(0.0, monthly_income - monthly_expenses - existing_emis)
    # FOIR standard = 50% of gross monthly income minus existing EMIs
    max_affordable_emi = max(0.0, (monthly_income * 0.50) - existing_emis)

    r = (interest_rate / 100.0) / 12.0
    n = tenure_months

    if r > 0 and n > 0:
        max_loan_capacity = max_affordable_emi * ((math.pow(1 + r, n) - 1.0) / (r * math.pow(1 + r, n)))
    else:
        max_loan_capacity = max_affordable_emi * n

    affordability_data = {
        'net_surplus': round(net_surplus, 2),
        'max_affordable_emi': round(max_affordable_emi, 2),
        'max_loan_capacity': round(max_loan_capacity, 2)
    }

    return render_template('calculator/affordability.html',
                           monthly_income=monthly_income,
                           monthly_expenses=monthly_expenses,
                           existing_emis=existing_emis,
                           interest_rate=interest_rate,
                           tenure_months=tenure_months,
                           affordability=affordability_data)


@calculator_bp.route('/project-cost')
def project_cost():
    """Project Cost vs Loan Eligibility Analyzer."""
    total_project_cost = float(request.args.get('total_project_cost', 500000))
    promoter_margin_percent = float(request.args.get('promoter_margin_percent', 5))
    subsidy_percent = float(request.args.get('subsidy_percent', 35))

    promoter_margin_amount = total_project_cost * (promoter_margin_percent / 100.0)
    subsidy_amount = total_project_cost * (subsidy_percent / 100.0)
    bank_loan_amount = total_project_cost - promoter_margin_amount
    bank_loan_percent = 100.0 - promoter_margin_percent

    result = {
        'total_project_cost': round(total_project_cost, 2),
        'promoter_margin_percent': round(promoter_margin_percent, 1),
        'promoter_margin_amount': round(promoter_margin_amount, 2),
        'subsidy_percent': round(subsidy_percent, 1),
        'subsidy_amount': round(subsidy_amount, 2),
        'bank_loan_amount': round(bank_loan_amount, 2),
        'bank_loan_percent': round(bank_loan_percent, 1)
    }

    return render_template('calculator/project_cost.html',
                           total_project_cost=total_project_cost,
                           promoter_margin_percent=promoter_margin_percent,
                           subsidy_percent=subsidy_percent,
                           result=result)


@calculator_bp.route('/action-plan')
def action_plan():
    """Personalized Loan Action Plan."""
    return render_template('calculator/action_plan.html')


@calculator_bp.route('/api/calculate', methods=['POST'])
def api_calculate():
    """JSON API endpoint for real-time client-side EMI calculation."""
    data = request.get_json() or {}
    loan_amount = float(data.get('loan_amount', 200000))
    interest_rate = float(data.get('interest_rate', 9.5))
    tenure_months = int(data.get('tenure_months', 36))
    moratorium_months = int(data.get('moratorium_months', 0))

    calc_result = calculate_emi_and_amortization(loan_amount, interest_rate, tenure_months, moratorium_months)
    if not calc_result:
        return jsonify({'error': 'Invalid input parameters'}), 400

    return jsonify(calc_result)
