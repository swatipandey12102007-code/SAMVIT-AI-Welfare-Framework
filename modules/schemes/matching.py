"""
SAMVIT Explainable Benefit Intelligence & Scheme Matching Engine

Deterministic, rule-based matching module that compares citizen applicant profile parameters
against verified government welfare scheme eligibility criteria, structured metadata, and rules.

Outputs:
- Match score (0-100%), documented as an informational matching indicator
  and NOT an approval guarantee.
- Eligibility status: 'Strong Match' (85-100), 'Good Match' (70-84),
  'Potential Match' (50-69), 'Partial Match' (35-49), 'Low Match' (<35),
  'Not Eligible' (a mandatory hard condition conflicts with the scheme),
  'More Information Required' (an important eligibility field is missing).
- Passed conditions (matched criteria with exact applicant values).
- Failed conditions (mandatory criteria conflicts with clear explanations).
- Missing information (fields required to complete evaluation).
- Required application documents.
- Official Source Link & Next Recommended Action.
"""

import re
from datetime import datetime

SCORE_BANDS = [
    (85.0, 'Strong Match', 'success'),
    (70.0, 'Good Match', 'success'),
    (50.0, 'Potential Match', 'warning'),
    (35.0, 'Partial Match', 'warning'),
    (0.0, 'Low Match', 'secondary'),
]


def _status_for_score(score):
    for threshold, label, badge in SCORE_BANDS:
        if score >= threshold:
            return label, badge
    return 'Low Match', 'secondary'


def normalize_category_name(cat_str):
    if not cat_str:
        return 'all'
    c = str(cat_str).strip().lower()
    if 'agri' in c or 'farm' in c:
        return 'agriculture'
    if 'edu' in c or 'scholar' in c:
        return 'education'
    if 'health' in c or 'medic' in c or 'ayushman' in c or 'bima' in c:
        return 'healthcare'
    if 'hous' in c or 'shelter' in c or 'awas' in c:
        return 'housing'
    if 'women' in c or 'child' in c or 'mahila' in c or 'girl' in c:
        return 'women'
    if 'employ' in c or 'livelihood' in c or 'job' in c or 'skill' in c or 'vendor' in c or 'artisan' in c:
        return 'employment'
    if 'pension' in c or 'senior' in c or 'old age' in c:
        return 'pension'
    if 'entrepreneur' in c or 'msme' in c or 'business' in c or 'startup' in c or 'mudra' in c:
        return 'entrepreneurship'
    return c


def match_schemes_for_applicant(applicant_profile, schemes_list, min_score=0.0):
    """
    Evaluates applicant profile parameters against all government schemes.
    Returns sorted list of schemes with deterministic match score, passed/failed
    conditions, missing information, required documents, and recommended actions.
    """
    profile = applicant_profile or {}

    # Extract & normalize applicant fields
    raw_age = profile.get('age') or profile.get('applicant_age')
    try:
        user_age = int(raw_age) if raw_age not in [None, ''] else None
    except (ValueError, TypeError):
        user_age = None

    raw_income = profile.get('income_annual') or profile.get('annual_income') or profile.get('income') or profile.get('household_income')
    try:
        user_income = float(raw_income) if raw_income not in [None, ''] else None
    except (ValueError, TypeError):
        user_income = None

    user_gender = (profile.get('gender') or 'All').strip().capitalize()
    user_caste = (profile.get('category') or profile.get('caste_category') or 'All').strip().upper()
    user_occ = (profile.get('occupation') or 'All').strip().lower()
    user_state = (profile.get('state') or profile.get('state_residence') or 'All').strip()
    user_district = (profile.get('district') or '').strip()
    user_disability = (profile.get('disability') or profile.get('disability_status') or 'No').strip().lower() in ['yes', 'true', '1']
    user_education = (profile.get('education') or '').strip()
    user_pref_cat = normalize_category_name(profile.get('scheme_category') or profile.get('category_filter') or 'All')

    results = []

    for scheme in schemes_list:
        scheme_id = scheme.get('id')
        scheme_code = scheme.get('code') or scheme.get('scheme_code', 'GOV-SCHEME')
        scheme_title = scheme.get('title') or scheme.get('scheme_name', 'Government Scheme')
        scheme_category = scheme.get('category', 'Public Welfare')
        norm_s_cat = normalize_category_name(scheme_category)

        passed_conditions = []
        failed_conditions = []
        missing_information = []
        has_conflict = False

        earned_points = 0.0
        total_possible = 0.0

        # -------------------------------------------------------------
        # 1. Scheme Category / Domain Resonance
        # -------------------------------------------------------------
        total_possible += 15.0
        if user_pref_cat in ['all', '']:
            earned_points += 15.0
            passed_conditions.append(f"Domain '{scheme_category}' included in all-citizen catalog evaluation")
        elif user_pref_cat == norm_s_cat:
            earned_points += 15.0
            passed_conditions.append(f"Direct match with your selected interest domain '{scheme_category}'")
        else:
            # Not a hard conflict unless user strictly wants only one domain
            earned_points += 5.0

        # -------------------------------------------------------------
        # 2. Gender Criteria
        # -------------------------------------------------------------
        total_possible += 20.0
        s_gender_target = (scheme.get('gender_target') or 'All').strip().lower()

        if s_gender_target in ['all', '']:
            earned_points += 20.0
            passed_conditions.append("Universal gender eligibility: Open to all citizens")
        elif s_gender_target == 'female':
            if user_gender.lower() == 'female':
                earned_points += 20.0
                passed_conditions.append("Gender requirement met: Scheme specifically benefits women / female citizens")
            elif user_gender.lower() in ['male']:
                has_conflict = True
                failed_conditions.append("Gender mismatch: This welfare scheme is reserved exclusively for female beneficiaries / girl child")
            else:
                missing_information.append("Gender not confirmed: Scheme requires verification of female applicant / beneficiary status")
        else:
            earned_points += 15.0

        # -------------------------------------------------------------
        # 3. Age Bounds & Pension Rules
        # -------------------------------------------------------------
        total_possible += 20.0
        min_age = scheme.get('eligibility_min_age')
        max_age = scheme.get('eligibility_max_age')
        try:
            min_age = int(min_age) if min_age is not None else 0
        except (ValueError, TypeError):
            min_age = 0
        try:
            max_age = int(max_age) if max_age is not None else 120
        except (ValueError, TypeError):
            max_age = 120

        # Strict Pension Old-Age Rule (IGNOAPS requires age >= 60)
        is_senior_pension = (scheme_code == 'IGNOAPS' or (norm_s_cat == 'pension' and min_age >= 60))

        if user_age is not None:
            if is_senior_pension and user_age < 60:
                has_conflict = True
                failed_conditions.append(f"Old-Age Pension age criteria: Requires age 60+ (applicant is {user_age} years)")
            elif min_age <= user_age <= max_age:
                earned_points += 20.0
                passed_conditions.append(f"Age criteria met: Applicant age {user_age} falls within eligible bracket ({min_age} - {max_age} years)")
            else:
                has_conflict = True
                if user_age < min_age:
                    failed_conditions.append(f"Age requirement not met: Minimum required age is {min_age} years (applicant is {user_age})")
                else:
                    failed_conditions.append(f"Age ceiling exceeded: Maximum permitted age is {max_age} years (applicant is {user_age})")
        else:
            missing_information.append(f"Age not provided: Scheme requires applicant age between {min_age} and {max_age} years")

        # -------------------------------------------------------------
        # 4. Income Ceiling & Economic Category
        # -------------------------------------------------------------
        total_possible += 20.0
        max_inc = scheme.get('eligibility_max_income')
        try:
            max_inc = float(max_inc) if max_inc is not None else 10000000.0
        except (ValueError, TypeError):
            max_inc = 10000000.0

        if user_income is not None:
            if user_income <= max_inc:
                earned_points += 20.0
                passed_conditions.append(f"Income criteria met: Annual income ₹{user_income:,.0f} is within ceiling of ₹{max_inc:,.0f}")
            else:
                has_conflict = True
                failed_conditions.append(f"Income ceiling exceeded: Annual income ₹{user_income:,.0f} exceeds maximum ceiling of ₹{max_inc:,.0f}")
        else:
            if max_inc < 1000000.0:
                missing_information.append(f"Annual household income not provided: Required to confirm eligibility under ₹{max_inc:,.0f} threshold")
            else:
                earned_points += 15.0
                passed_conditions.append("Income limit: Scheme accommodates broad income profiles")

        # -------------------------------------------------------------
        # 5. Social Category / Caste Reservations
        # -------------------------------------------------------------
        total_possible += 15.0
        target_cat = (scheme.get('target_category') or 'All').strip()

        if target_cat.upper() in ['ALL', '']:
            earned_points += 15.0
            passed_conditions.append("Social category: Open to all social categories (General, OBC, SC, ST, EWS)")
        else:
            allowed_cats = [c.strip().upper() for c in target_cat.split(',')]
            if user_caste in ['ALL', '']:
                missing_information.append(f"Social category not specified: Scheme offers targeted assistance for {target_cat}")
            else:
                match_caste = False
                if user_caste in allowed_cats:
                    match_caste = True
                elif user_caste == 'EWS' and any(x in allowed_cats for x in ['EBC', 'EWS', 'DNT']):
                    match_caste = True
                elif 'WOMEN' in allowed_cats and user_gender.lower() == 'female':
                    match_caste = True

                if match_caste:
                    earned_points += 15.0
                    passed_conditions.append(f"Social category matched: Profile category '{user_caste}' qualifies for targeted benefits ({target_cat})")
                else:
                    has_conflict = True
                    failed_conditions.append(f"Category reservation: Reserved for {target_cat} (applicant category: {user_caste})")

        # -------------------------------------------------------------
        # 6. Target Occupation & Livelihood Alignment
        # -------------------------------------------------------------
        total_possible += 15.0
        target_occ = (scheme.get('target_occupation') or 'All').strip().lower()

        if target_occ in ['all', '']:
            earned_points += 15.0
            passed_conditions.append("Occupation: No restriction on occupation (Universal Citizen Access)")
        else:
            if user_occ in ['all', '']:
                missing_information.append(f"Occupation not specified: Scheme targets {scheme.get('target_occupation')}")
            else:
                matched_occ = False
                if target_occ == 'farmer' and any(k in user_occ for k in ['farmer', 'agri', 'cultivator', 'grower', 'kisan']):
                    matched_occ = True
                elif target_occ == 'student' and any(k in user_occ for k in ['student', 'learner', 'scholar', 'education']):
                    matched_occ = True
                elif 'vendor' in target_occ and any(k in user_occ for k in ['vendor', 'hawker', 'thela', 'seller', 'micro']):
                    matched_occ = True
                elif 'artisan' in target_occ and any(k in user_occ for k in ['artisan', 'craft', 'carpenter', 'smith', 'potter', 'tailor', 'weaver']):
                    matched_occ = True
                elif 'laborer' in target_occ and any(k in user_occ for k in ['laborer', 'labour', 'worker', 'mgnrega', 'rural', 'unskilled']):
                    matched_occ = True
                elif 'unorganized' in target_occ and any(k in user_occ for k in ['unorganized', 'informal', 'daily wage', 'driver', 'domestic', 'maid', 'worker']):
                    matched_occ = True
                elif 'entrepreneur' in target_occ and any(k in user_occ for k in ['entrepreneur', 'business', 'self-employed', 'shop', 'founder']):
                    matched_occ = True
                elif 'startup' in target_occ and any(k in user_occ for k in ['startup', 'founder', 'innovator']):
                    matched_occ = True

                if matched_occ:
                    earned_points += 15.0
                    passed_conditions.append(f"Occupation matched: '{scheme.get('target_occupation')}' directly aligns with your profile")
                else:
                    has_conflict = True
                    failed_conditions.append(f"Occupation requirement: Intended specifically for {scheme.get('target_occupation')}")

        # -------------------------------------------------------------
        # 7. State & Jurisdiction Eligibility
        # -------------------------------------------------------------
        total_possible += 5.0
        raw_s_state = (scheme.get('state') or 'All India').strip()
        s_state_clean = raw_s_state.lower()
        s_level_clean = str(scheme.get('level') or '').strip().lower()
        user_state_clean = str(user_state or '').strip().lower()

        universal_states = {'all india', 'pan-india', 'pan india', 'all', 'central', ''}
        is_scheme_universal = (s_state_clean in universal_states) or (s_level_clean == 'central')
        is_user_universal = user_state_clean in universal_states

        if is_scheme_universal:
            earned_points += 5.0
            passed_conditions.append("Jurisdiction: Central / All India scheme valid in all States and Union Territories")
        elif is_user_universal or user_state_clean in s_state_clean or s_state_clean in user_state_clean:
            earned_points += 5.0
            passed_conditions.append(f"State eligibility: Valid in {raw_s_state}")
        else:
            has_conflict = True
            failed_conditions.append(f"State limitation: Scheme is applicable only in {raw_s_state}")

        # -------------------------------------------------------------
        # Compute Deterministic Score & Final Status
        # -------------------------------------------------------------
        final_score = round((earned_points / total_possible) * 100.0, 1) if total_possible > 0 else 50.0

        if has_conflict:
            status = 'Not Eligible'
            status_badge = 'danger'
            recommended_action = 'This scheme has a mandatory eligibility conflict with your profile. Check the conflicting criteria above or explore alternative welfare schemes.'
        elif len(missing_information) >= 2:
            status = 'More Information Required'
            status_badge = 'info'
            recommended_action = 'Provide the missing demographic details listed above to complete this scheme\'s eligibility evaluation.'
        else:
            status, status_badge = _status_for_score(final_score)
            if status == 'Strong Match':
                recommended_action = 'You meet all key eligibility conditions. Prepare the required documents listed below and proceed with your application.'
            elif status == 'Good Match':
                recommended_action = 'A strong overall match. Review the required documents and verify the latest scheme guidelines.'
            elif status == 'Potential Match':
                recommended_action = 'A reasonable fit. Confirm secondary eligibility conditions with the concerned nodal department before applying.'
            else:
                recommended_action = 'Only partial criteria align. Review scheme guidelines or explore related citizen welfare programs.'

        # Parse required documents
        raw_docs = scheme.get('documents_required') or 'Aadhaar Card, Bank Passbook, Passport Photograph'
        non_doc_keywords = {'mobile', 'mobile number', 'email', 'email id', 'otp', 'phone', 'phone number', 'contact number'}
        required_docs = [
            d.strip() for d in raw_docs.split(',')
            if d.strip() and not any(kw in d.strip().lower() for kw in non_doc_keywords)
        ]
        if not required_docs:
            required_docs = ['Aadhaar Card', 'Bank Passbook', 'Passport Photograph']

        benefit_val = scheme.get('benefit_amount') or 0.0
        benefit_type = scheme.get('benefit_type') or 'Direct Benefit Transfer (DBT)'

        results.append({
            'id': scheme_id,
            'scheme_id': scheme_id,
            'code': scheme_code,
            'scheme_code': scheme_code,
            'title': scheme_title,
            'scheme_title': scheme_title,
            'ministry': scheme.get('ministry', 'Government of India'),
            'category': scheme_category,
            'description': scheme.get('description', ''),
            'benefits_summary': scheme.get('benefits_summary', ''),
            'eligibility_summary': scheme.get('benefits_summary', ''),
            'benefit_amount': benefit_val,
            'benefit_type': benefit_type,
            'max_loan_amount': benefit_val,
            'eligibility_min_age': min_age,
            'eligibility_max_age': max_age,
            'eligibility_max_income': max_inc,
            'gender_target': scheme.get('gender_target', 'All'),
            'target_category': scheme.get('target_category', 'All'),
            'target_occupation': scheme.get('target_occupation', 'All'),
            'target_beneficiaries': scheme.get('target_occupation', 'All Citizens'),
            'match_score': final_score,
            'eligibility_status': status,
            'status_badge': status_badge,
            'passed_conditions': passed_conditions,
            'failed_conditions': failed_conditions,
            'missing_information': missing_information,
            'required_documents': required_docs,
            'recommended_action': recommended_action,
            'deadline': scheme.get('deadline', '2026-12-31'),
            'status': scheme.get('status', 'active'),
            'official_source_url': scheme.get('official_url') or scheme.get('official_source_url') or 'https://www.myscheme.gov.in/schemes',
            'official_url': scheme.get('official_url') or scheme.get('official_source_url') or 'https://www.myscheme.gov.in/schemes',
            'disclaimer': (
                'The Match Score is an informational matching indicator computed from verified scheme '
                'guidelines and your demographic profile — it is NOT an approval guarantee. Official '
                'benefit sanction is determined by the concerned government ministry or department upon document verification.'
            )
        })

    # Sort descending by match score
    results.sort(key=lambda x: x['match_score'], reverse=True)
    if min_score > 0.0:
        results = [r for r in results if r['match_score'] >= min_score]

    return results
