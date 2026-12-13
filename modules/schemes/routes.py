import json
from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, flash
from database.db import query_db, execute_db
from modules.schemes.matching import match_schemes_for_applicant

schemes_bp = Blueprint('schemes', __name__, url_prefix='/schemes')


def _safe_int(val, default=None):
    try:
        return int(val) if val is not None and str(val).strip() != '' else default
    except (ValueError, TypeError):
        return default


def _safe_float(val, default=None):
    try:
        return float(val) if val is not None and str(val).strip() != '' else default
    except (ValueError, TypeError):
        return default


@schemes_bp.route('/')
def list_schemes():
    """All-Citizen Welfare Schemes Directory."""
    category_filter = request.args.get('category', 'All').strip()
    state_filter = request.args.get('state', 'All').strip()
    level_filter = request.args.get('level', 'All').strip()
    search_q = request.args.get('q', '').strip()

    page = _safe_int(request.args.get('page'), 1)
    per_page = _safe_int(request.args.get('per_page'), 12)
    page = max(1, page)
    per_page = max(4, min(100, per_page))

    # Safely inspect existing table columns before building queries
    try:
        col_rows = query_db("PRAGMA table_info(schemes)") or []
        table_cols = {c['name'] for c in col_rows}
    except Exception:
        table_cols = set()

    query = "SELECT * FROM schemes WHERE status = 'active'"
    count_query = "SELECT COUNT(*) as total FROM schemes WHERE status = 'active'"
    params = []

    if category_filter and category_filter != 'All':
        query += " AND category LIKE ?"
        count_query += " AND category LIKE ?"
        params.append(f"%{category_filter}%")

    if state_filter and state_filter != 'All' and 'state' in table_cols:
        query += " AND (LOWER(state) = LOWER(?) OR LOWER(state) LIKE ?)"
        count_query += " AND (LOWER(state) = LOWER(?) OR LOWER(state) LIKE ?)"
        params.extend([state_filter, f"%{state_filter}%"])

    if level_filter and level_filter != 'All' and 'level' in table_cols:
        if 'state' in level_filter.lower():
            query += " AND (LOWER(level) = 'state' OR LOWER(level) LIKE '%state%')"
            count_query += " AND (LOWER(level) = 'state' OR LOWER(level) LIKE '%state%')"
        else:
            query += " AND (LOWER(level) = 'central' OR LOWER(level) LIKE '%central%')"
            count_query += " AND (LOWER(level) = 'central' OR LOWER(level) LIKE '%central%')"

    if search_q:
        query += " AND (title LIKE ? OR code LIKE ? OR ministry LIKE ? OR category LIKE ? OR target_occupation LIKE ? OR description LIKE ? OR benefits_summary LIKE ?)"
        count_query += " AND (title LIKE ? OR code LIKE ? OR ministry LIKE ? OR category LIKE ? OR target_occupation LIKE ? OR description LIKE ? OR benefits_summary LIKE ?)"
        params.extend([f"%{search_q}%"] * 7)

    count_res = query_db(count_query, tuple(params), one=True)
    total_schemes = count_res['total'] if count_res else 0
    total_pages = max(1, (total_schemes + per_page - 1) // per_page)
    if page > total_pages:
        page = total_pages

    offset = (page - 1) * per_page
    query += f" ORDER BY id ASC LIMIT {per_page} OFFSET {offset}"

    schemes_rows = query_db(query, tuple(params))

    schemes = []
    for s in schemes_rows:
        sc = dict(s)
        sc['benefit_amount'] = sc.get('benefit_amount') or 0.0
        sc['max_loan_amount'] = sc['benefit_amount']
        sc['target_occupation'] = sc.get('target_occupation') or 'All Citizens'
        schemes.append(sc)

    db_cats = query_db("SELECT DISTINCT category FROM schemes WHERE status = 'active' AND category IS NOT NULL AND category != '' ORDER BY category ASC")
    category_list = [c['category'] for c in db_cats if c.get('category')]

    # Distinct states from users or default Indian states
    state_list = [
        "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat",
        "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
        "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
        "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh",
        "Uttarakhand", "West Bengal", "Delhi (NCT)", "Jammu and Kashmir"
    ]

    return render_template(
        'schemes/index.html',
        schemes=schemes,
        categories=category_list,
        states=state_list,
        selected_category=category_filter,
        selected_state=state_filter,
        selected_level=level_filter,
        search_q=search_q,
        page=page,
        per_page=per_page,
        total_schemes=total_schemes,
        total_pages=total_pages
    )


@schemes_bp.route('/<int:scheme_id>')
def scheme_detail(scheme_id):
    """Detailed Guidelines & Citizen Benefits for a specific scheme."""
    scheme_row = query_db("SELECT * FROM schemes WHERE id = ?", (scheme_id,), one=True)
    if not scheme_row:
        flash("Scheme not found in catalog.", "danger")
        return redirect(url_for('schemes.list_schemes'))

    scheme = dict(scheme_row)
    scheme['benefit_amount'] = scheme.get('benefit_amount') or 0.0
    scheme['max_loan_amount'] = scheme['benefit_amount']
    scheme['benefit_type'] = scheme.get('benefit_type') or 'Direct Benefit Transfer (DBT)'
    scheme['target_occupation'] = scheme.get('target_occupation') or 'All Citizens'
    scheme['official_url'] = scheme.get('official_url') or 'https://www.myscheme.gov.in/schemes'

    user = None
    existing_app = None
    is_eligible = True
    ineligibility_reason = ""

    if 'user_id' in session:
        user_id = session['user_id']
        user = query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)
        existing_app = query_db("SELECT * FROM applications WHERE user_id = ? AND scheme_id = ?", (user_id, scheme_id), one=True)

        if user:
            from services.eligibility_service import check_user_eligibility_with_reason
            is_eligible, ineligibility_reason = check_user_eligibility_with_reason(scheme, user)

    # Check evaluated profile from session
    saved_profile = session.get('evaluated_profile', {})
    eval_result = None
    if saved_profile:
        results = match_schemes_for_applicant(saved_profile, [scheme])
        if results:
            eval_result = results[0]

    return render_template(
        'schemes/detail.html',
        scheme=scheme,
        eval_result=eval_result,
        saved_profile=saved_profile,
        existing_app=existing_app,
        is_eligible=is_eligible,
        ineligibility_reason=ineligibility_reason
    )


@schemes_bp.route('/api/check-scheme-eligibility/<int:scheme_id>', methods=['POST', 'GET'])
def api_check_single_scheme_eligibility(scheme_id):
    """JSON API endpoint evaluating user profile against a single scheme."""
    scheme_row = query_db("SELECT * FROM schemes WHERE id = ?", (scheme_id,), one=True)
    if not scheme_row:
        return jsonify({'success': False, 'error': 'Scheme not found'}), 404

    scheme = dict(scheme_row)
    data = request.get_json(silent=True) or {}
    profile = data.get('profile') or session.get('evaluated_profile', {})

    if not profile:
        return jsonify({
            'success': True,
            'has_profile': False,
            'message': 'No profile data available. Please complete the eligibility checker first.'
        })

    results = match_schemes_for_applicant(profile, [scheme])
    if not results:
        return jsonify({'success': False, 'error': 'Evaluation failed'}), 500

    return jsonify({
        'success': True,
        'has_profile': True,
        'result': results[0]
    })


@schemes_bp.route('/questionnaire')
def questionnaire():
    """Redirects to the 5-step Smart Match Eligibility Checker."""
    return redirect(url_for('schemes.smart_match'))


@schemes_bp.route('/my-recommendations', methods=['GET', 'POST'])
def my_recommendations():
    """Displays citizen's evaluated recommendation matches."""
    user = None
    if 'user_id' in session:
        user = query_db("SELECT * FROM users WHERE id = ?", (session['user_id'],), one=True)

    saved_profile = session.get('evaluated_profile', {})
    is_authenticated = bool(user or session.get('user_id'))
    has_checked = bool(session.get('checked_eligibility') or saved_profile or request.method == 'POST')

    if not is_authenticated and not has_checked and not saved_profile:
        flash("Please complete the eligibility assessment first to view personalized scheme recommendations.", "info")
        return redirect(url_for('schemes.smart_match'))

    profile = saved_profile or {}
    if not profile and user:
        dob_yr = int(str(user['dob']).split('-')[0]) if user.get('dob') else 1996
        profile = {
            'age': 2026 - dob_yr,
            'gender': user.get('gender', 'Female'),
            'category': user.get('category', 'General'),
            'annual_income': float(user.get('income_annual', 180000.0)),
            'occupation': user.get('occupation', 'All'),
            'state': user.get('state', 'Pan-India'),
            'district': user.get('district', '')
        }

    all_schemes = query_db("SELECT * FROM schemes WHERE status = 'active' ORDER BY id ASC")
    results = match_schemes_for_applicant(profile, all_schemes)

    return render_template('schemes/recommendations.html', results=results, profile=profile)


@schemes_bp.route('/explain/<int:scheme_id>')
def explain_scheme(scheme_id):
    """Explainable AI breakdown: Detailed audit of why the citizen qualifies or does not qualify."""
    scheme = query_db("SELECT * FROM schemes WHERE id = ?", (scheme_id,), one=True)
    if not scheme:
        flash("Scheme not found in catalog.", "danger")
        return redirect(url_for('schemes.list_schemes'))

    user = None
    if 'user_id' in session:
        user = query_db("SELECT * FROM users WHERE id = ?", (session['user_id'],), one=True)

    saved_profile = session.get('evaluated_profile', {})
    profile = saved_profile or {}
    if not profile and user:
        dob_yr = int(str(user['dob']).split('-')[0]) if user.get('dob') else 1996
        profile = {
            'age': 2026 - dob_yr,
            'gender': user.get('gender', 'Female'),
            'category': user.get('category', 'General'),
            'annual_income': float(user.get('income_annual', 200000.0)),
            'occupation': user.get('occupation', 'All'),
            'state': user.get('state', 'Pan-India'),
            'district': user.get('district', '')
        }

    all_schemes = query_db("SELECT * FROM schemes WHERE status = 'active' ORDER BY id ASC")
    results = match_schemes_for_applicant(profile, all_schemes)

    eval_result = next((r for r in results if r['id'] == scheme_id), None)
    if not eval_result:
        fallback_eval = match_schemes_for_applicant(profile, [dict(scheme)])
        eval_result = fallback_eval[0] if fallback_eval else {
            'match_score': 0.0,
            'eligibility_status': 'Not Eligible',
            'passed_conditions': [],
            'failed_conditions': ['Scheme evaluation criteria incomplete.'],
            'recommended_action': 'Explore alternative citizen welfare schemes in the catalog.'
        }

    alternatives = [r for r in results if r['id'] != scheme_id][:3]

    return render_template('schemes/explain.html', scheme=scheme, eval_result=eval_result, alternatives=alternatives, profile=profile)


@schemes_bp.route('/smart-match', methods=['GET', 'POST'])
def smart_match():
    """All-Citizen Benefit Intelligence Questionnaire & Deterministic Rule Evaluation."""
    user = None
    if 'user_id' in session:
        user = query_db("SELECT * FROM users WHERE id = ?", (session['user_id'],), one=True)
        if user and user.get('dob'):
            try:
                dob_yr = int(str(user['dob']).split('-')[0])
                user['age'] = 2026 - dob_yr
            except Exception:
                user['age'] = 30

    if request.method == 'POST':
        raw_age = request.form.get('age')
        age = _safe_int(raw_age, 30) if raw_age else 30
        gender = request.form.get('gender', 'All') or 'All'
        category = request.form.get('category', 'General') or 'General'
        annual_income = _safe_float(request.form.get('annual_income') or request.form.get('income'), 200000.0)
        occupation = request.form.get('occupation') or 'All'
        state = request.form.get('state', 'Pan-India') or 'Pan-India'
        district = request.form.get('district', '') or ''
        education = request.form.get('education', '') or ''
        scheme_category = request.form.get('scheme_category') or request.form.get('domain') or 'All'
        disability_status = request.form.get('disability_status') in ['1', 'true', 'Yes', 'yes', True]
        area = request.form.get('area', 'All')

        profile = {
            'age': age,
            'gender': gender,
            'category': category,
            'caste': category,
            'annual_income': annual_income,
            'income': annual_income,
            'occupation': occupation,
            'state': state,
            'district': district,
            'education': education,
            'scheme_category': scheme_category,
            'disability': 'Yes' if disability_status else 'No',
            'disability_status': '1' if disability_status else '0',
            'area': area
        }

        all_schemes = query_db("SELECT * FROM schemes WHERE status = 'active' ORDER BY id ASC")
        results = match_schemes_for_applicant(profile, all_schemes)

        session['checked_eligibility'] = True
        session['evaluated_profile'] = profile
        session.modified = True

        return render_template('schemes/smart_match_results.html', results=results, profile=profile)

    saved_profile = session.get('evaluated_profile', {})
    is_editing = bool(request.args.get('edit'))
    is_reset = bool(request.args.get('reset'))

    if request.args.get('reset'):
        session.pop('evaluated_profile', None)
        session.pop('checked_eligibility', None)
        session.modified = True
        return render_template('schemes/smart_match.html', user=user, saved_profile={}, is_reset=True)

    if saved_profile and not is_editing and not is_reset:
        all_schemes = query_db("SELECT * FROM schemes WHERE status = 'active' ORDER BY id ASC")
        results = match_schemes_for_applicant(saved_profile, all_schemes)
        return render_template('schemes/smart_match_results.html', results=results, profile=saved_profile)

    return render_template('schemes/smart_match.html', user=user, saved_profile=saved_profile, is_editing=is_editing)


@schemes_bp.route('/compare')
def compare_schemes():
    """Side-by-side comparison of up to 3 selected citizen welfare schemes."""
    all_schemes = query_db("SELECT id, title, category FROM schemes WHERE status = 'active' ORDER BY title ASC")

    s1 = request.args.get('s1')
    s2 = request.args.get('s2')
    s3 = request.args.get('s3')

    scheme_ids = [int(x) for x in (s1, s2, s3) if x and str(x).isdigit()]
    compared_schemes = []

    if scheme_ids:
        placeholders = ','.join(['?'] * len(scheme_ids))
        rows = query_db(f"SELECT * FROM schemes WHERE id IN ({placeholders})", tuple(scheme_ids))
        rows_by_id = {s['id']: dict(s) for s in rows}
        for sid in scheme_ids:
            if sid in rows_by_id:
                sc = rows_by_id[sid]
                sc['official_url'] = sc.get('official_url') or 'https://www.myscheme.gov.in/schemes'
                compared_schemes.append(sc)

    return render_template(
        'schemes/compare.html',
        all_schemes=all_schemes,
        compared_schemes=compared_schemes,
        selected_s1=int(s1) if s1 and str(s1).isdigit() else None,
        selected_s2=int(s2) if s2 and str(s2).isdigit() else None,
        selected_s3=int(s3) if s3 and str(s3).isdigit() else None
    )


@schemes_bp.route('/api/search')
def api_search_schemes():
    """Live search suggestions for navbar search input."""
    q = request.args.get('q', '').strip()
    if not q or len(q) < 2:
        return jsonify([])

    schemes = query_db('''
    SELECT id, code, title, ministry, category, benefit_amount, benefit_type 
    FROM schemes 
    WHERE status = 'active' AND (title LIKE ? OR code LIKE ? OR category LIKE ? OR ministry LIKE ? OR target_occupation LIKE ?)
    LIMIT 8
    ''', (f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"))
    return jsonify(schemes)


@schemes_bp.route('/api/check-eligibility', methods=['POST'])
def check_eligibility():
    """JSON API endpoint for citizen demographic matching (matches SAARTHI API)."""
    data = request.get_json() or {}
    raw_age = data.get('age')
    raw_income = data.get('income') or data.get('annual_income')

    profile = {
        'age': _safe_int(raw_age, None) if raw_age not in [None, ''] else None,
        'gender': data.get('gender') or 'All',
        'category': data.get('category') or 'All',
        'annual_income': _safe_float(raw_income, None) if raw_income not in [None, ''] else None,
        'occupation': data.get('occupation') or 'All',
        'state': data.get('state') or 'All',
        'scheme_category': data.get('scheme_category') or 'All',
        'disability': data.get('disability') or 'No'
    }

    all_schemes = query_db("SELECT * FROM schemes WHERE status = 'active' ORDER BY id ASC")
    results = match_schemes_for_applicant(profile, all_schemes)

    # Filter out strict conflicts
    eligible = [r for r in results if r['eligibility_status'] != 'Not Eligible']

    session['checked_eligibility'] = True
    session['evaluated_profile'] = profile

    return jsonify({
        'total_checked': len(all_schemes),
        'matched_count': len(eligible),
        'eligible_schemes': eligible,
        'all_schemes': results
    })
