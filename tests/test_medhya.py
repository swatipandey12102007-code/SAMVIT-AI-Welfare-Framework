import pytest
import math
from app import app as flask_app
from modules.schemes.matching import evaluate_rule, match_schemes_for_applicant
from modules.calculator.routes import calculate_emi_and_amortization


@pytest.fixture
def client():
    flask_app.config['TESTING'] = True
    flask_app.config['SECRET_KEY'] = 'test-secret'
    with flask_app.test_client() as client:
        yield client


def test_evaluate_rule_operators():
    assert evaluate_rule('<=', '500000', 200000) is True
    assert evaluate_rule('<=', '500000', 600000) is False
    assert evaluate_rule('>=', '18', 25) is True
    assert evaluate_rule('>=', '18', 16) is False
    assert evaluate_rule('==', 'New', 'New') is True
    assert evaluate_rule('==', 'New', 'Existing') is False
    assert evaluate_rule('IN', 'SC, ST, Women', 'SC') is True
    assert evaluate_rule('IN', 'SC, ST, Women', 'General') is False
    assert evaluate_rule('CONTAINS', 'Street Vendor', 'Street Vendor Trader') is True


def test_calculate_emi_and_amortization():
    result = calculate_emi_and_amortization(200000, 9.5, 36, 0)
    assert result is not None
    assert result['principal'] == 200000.0
    assert result['tenure_months'] == 36
    assert result['monthly_emi'] > 6000.0
    assert result['total_payment'] > result['principal']
    assert len(result['schedule']) == 36

    res_moratorium = calculate_emi_and_amortization(200000, 9.5, 36, 6)
    assert res_moratorium is not None
    assert len(res_moratorium['schedule']) == 42
    assert res_moratorium['schedule'][0]['phase'] == 'Moratorium (Interest-Only)'


def test_matching_engine():
    mock_scheme = {
        'id': 1,
        'code': 'TEST-MUDRA',
        'title': 'Test MUDRA Loan',
        'ministry': 'Ministry of Finance',
        'category': 'Micro Enterprise Credit',
        'description': 'Test scheme description',
        'purpose': 'Testing purpose',
        'eligibility_summary': 'Testing eligibility summary',
        'eligibility_max_income': 500000.0,
        'max_loan_amount': 50000.0,
        'interest_rate_min': 8.5,
        'interest_rate_max': 10.5,
        'repayment_period_months': 36,
        'moratorium_period_months': 6,
        'subsidy_percentage': 0.0,
        'target_beneficiaries': 'Micro Enterprises',
        'official_source_url': 'https://example.gov.in',
        'official_source_name': 'Test Official Portal',
        'last_verified_date': '2026-03-01',
        'is_demo': False
    }

    mock_rules = {
        1: [
            {'rule_type': 'min_age', 'operator': '>=', 'rule_value': '18', 'explanation': 'Applicant age must be >= 18.'},
            {'rule_type': 'max_income', 'operator': '<=', 'rule_value': '500000', 'explanation': 'Annual income <= 5 Lakhs.'}
        ]
    }

    profile_eligible = {
        'age': 28,
        'annual_income': 200000.0,
        'required_loan_amount': 40000.0
    }

    match_results = match_schemes_for_applicant(profile_eligible, [mock_scheme], mock_rules)
    assert len(match_results) == 1
    assert match_results[0]['eligibility_status'] in ('Eligible', 'Likely Eligible')
    assert match_results[0]['match_score'] == 100.0


def test_new_routes_health(client):
    """Verifies that all newly added SAKSHAM routes render properly with HTTP 200."""
    routes_to_test = [
        '/',
        '/schemes/',
        '/schemes/questionnaire',
        '/schemes/my-recommendations',
        '/schemes/explain/1',
        '/calculator/',
        '/calculator/affordability',
        '/calculator/project-cost',
        '/calculator/action-plan',
        '/partners/locator',
        '/partners/routing',
        '/readiness/handoff/1'
    ]

    for route in routes_to_test:
        response = client.get(route, follow_redirects=True)
        assert response.status_code == 200, f"Route {route} failed with status {response.status_code}"


def test_my_matches_gating(client):
    """Verifies that /schemes/my-recommendations redirects guests who haven't checked eligibility, and renders for eligible/checked sessions."""
    # 1. Unauthenticated and unchecked guest -> redirects to questionnaire
    rv_guest = client.get('/schemes/my-recommendations')
    assert rv_guest.status_code == 302
    assert '/schemes/questionnaire' in rv_guest.location

    # 2. After checking eligibility via POST -> renders recommendation page HTTP 200
    rv_checked = client.post('/schemes/my-recommendations', data={
        'age': 28,
        'gender': 'Female',
        'category': 'OBC',
        'annual_income': 240000.0,
        'state': 'Uttar Pradesh',
        'business_type': 'Micro Enterprise',
        'required_loan_amount': 425000.0
    })
    assert rv_checked.status_code == 200
    assert b"My Scheme Recommendations" in rv_checked.data or b"Match" in rv_checked.data


def test_multilingual_selector_present(client):
    """Verifies that all 13 supported languages are present in the language selector dropdown."""
    response = client.get('/')
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    expected_languages = [
        ('en', 'English'),
        ('hi', 'हिंदी (Hindi)'),
        ('mr', 'मराठी (Marathi)'),
        ('gu', 'ગુજરાતી (Gujarati)'),
        ('bn', 'বাংলা (Bengali)'),
        ('ta', 'தமிழ் (Tamil)'),
        ('te', 'తెలుగు (Telugu)'),
        ('kn', 'ಕನ್ನಡ (Kannada)'),
        ('ml', 'മലയാളം (Malayalam)'),
        ('pa', 'ਪੰਜਾਬੀ (Punjabi)'),
        ('or', 'ଓଡ଼ିଆ (Odia)'),
        ('as', 'অসমীয়া (Assamese)'),
        ('ur', 'اردو (Urdu)')
    ]
    for code, label in expected_languages:
        assert f"switchLang('{code}'" in html, f"switchLang call for {code} missing"
        assert label in html, f"Label for {label} missing in dropdown"
    assert "includedLanguages: 'en,hi,mr,gu,bn,ta,te,kn,ml,pa,or,as,ur'" in html


def test_scheme_matching_criteria_scoring():
    """Verifies criteria-driven scoring: 100% only on full match; reductions on mismatch or missing info."""
    scheme = {
        'id': 101,
        'code': 'GJ-ST-BIZ',
        'title': 'Gujarat ST Micro Enterprise Assistance Scheme',
        'level': 'State',
        'state': 'Gujarat',
        'category': 'Business & Entrepreneurship',
        'target_beneficiaries': 'Scheduled Tribe',
        'eligibility': 'Applicant must reside in Gujarat.; Belong to Scheduled Tribe (ST).; Age 18-50 years.; Loan up to ₹5 Lakhs.',
        'eligibility_summary': 'Gujarat ST resident, 18-50 years, micro business.',
        'max_loan_amount': 500000.0,
        'loan_min': 50000.0
    }

    # 1. Full Match: Gujarat ST resident, 28 years old, Micro Enterprise, 2L loan -> 100%
    full_match_profile = {
        'state': 'Gujarat',
        'category': 'ST',
        'gender': 'Female',
        'age': 28,
        'business_type': 'Micro Enterprise',
        'loan_purpose': 'Working Capital',
        'required_loan_amount': 200000.0,
        'previous_loan_status': 'No Active Outstanding Loans'
    }
    res_full = match_schemes_for_applicant(full_match_profile, [scheme], {})
    assert len(res_full) == 1
    assert res_full[0]['match_score'] == 100.0
    assert res_full[0]['eligibility_status'] == 'Eligible'
    assert len(res_full[0]['failed_conditions']) == 0

    # 2. State Mismatch: Maharashtra resident -> Score drastically reduced, Not Eligible
    wrong_state_profile = dict(full_match_profile, state='Maharashtra')
    res_wrong_state = match_schemes_for_applicant(wrong_state_profile, [scheme], {})
    assert res_wrong_state[0]['match_score'] < 45.0
    assert res_wrong_state[0]['eligibility_status'] == 'Not Eligible'
    assert any('State mismatch' in f for f in res_wrong_state[0]['failed_conditions'])

    # 3. Caste Mismatch: General category -> Score drastically reduced, Not Eligible
    wrong_caste_profile = dict(full_match_profile, category='General')
    res_wrong_caste = match_schemes_for_applicant(wrong_caste_profile, [scheme], {})
    assert res_wrong_caste[0]['match_score'] < 45.0
    assert res_wrong_caste[0]['eligibility_status'] == 'Not Eligible'
    assert any('Category mismatch' in f for f in res_wrong_caste[0]['failed_conditions'])

    # 4. Sector Mismatch: Education loan -> Score reduced
    wrong_sector_profile = dict(full_match_profile, business_type='Education', loan_purpose='Education')
    res_wrong_sector = match_schemes_for_applicant(wrong_sector_profile, [scheme], {})
    assert res_wrong_sector[0]['match_score'] < 100.0

    # 5. Loan Amount Exceeded -> Score reduced
    excess_loan_profile = dict(full_match_profile, required_loan_amount=1000000.0)
    res_excess = match_schemes_for_applicant(excess_loan_profile, [scheme], {})
    assert res_excess[0]['match_score'] < 45.0
    assert any('exceeds maximum' in f for f in res_excess[0]['failed_conditions'])


def test_real_database_schemes_no_blanket_100_percent():
    """Verifies that running matching on the real 1,110 schemes produces realistic score diversity, not 100% everywhere."""
    from database.db import get_db_connection
    conn, db_type = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM schemes WHERE status = 'active'")
    all_schemes = [dict(r) for r in cur.fetchall()]
    conn.close()

    profile = {
        'state': 'Maharashtra',
        'category': 'SC',
        'gender': 'Female',
        'age': 28,
        'business_type': 'Micro Enterprise',
        'loan_purpose': 'Working Capital',
        'required_loan_amount': 200000.0,
        'previous_loan_status': 'No Active Outstanding Loans'
    }

    results = match_schemes_for_applicant(profile, all_schemes, {})
    assert len(results) > 0

    scores = [r['match_score'] for r in results]
    count_100 = sum(1 for s in scores if s == 100.0)
    count_non_100 = sum(1 for s in scores if s < 100.0)

    assert count_non_100 > count_100, "Blanket 100% scores detected!"
    assert min(scores) <= 25.0
    assert max(scores) == 100.0

