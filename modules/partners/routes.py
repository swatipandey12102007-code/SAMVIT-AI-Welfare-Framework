from flask import Blueprint, render_template, request, jsonify, session
from database.db import query_db
from services.partnerDataService import (
    get_parsed_partners,
    resolve_location_by_pin,
    resolve_location_by_coords,
    resolve_location_by_district_and_state
)

partners_bp = Blueprint('partners', __name__, url_prefix='/partners')

# Complete list of Maharashtra regional partner touchpoints extracted from PDF dataset
MAHARASHTRA_ALL_TOUCHPOINTS = [
    {
        'id': 'SCA_MPBCDC_MUMBAI',
        'title': 'Mahatma Phule BCs Development Corporation Ltd. (MPBCDC) - Head Office',
        'type': 'SCA',
        'type_label': 'State Channelising Agency (SCA)',
        'address': '1-N, Supreme Shopping Centre, Gulmohar Cross Road No.9, J.V.P.D. Scheme, Juhu, Mumbai - 400049',
        'state': 'Maharashtra',
        'city': 'Mumbai',
        'pincode': '400049',
        'lat': 19.1110,
        'lon': 72.8254,
        'is_matched_state': True
    },
    {
        'id': 'SCA_SLASDC_MUMBAI',
        'title': 'Sahityaratna Lokshahir Annabhau Sathe Development Corporation Ltd. (SLASDC)',
        'type': 'SCA',
        'type_label': 'State Channelising Agency (SCA)',
        'address': 'New Administration Building No.2, 3rd Floor, Chembur (E), Mumbai - 400071',
        'state': 'Maharashtra',
        'city': 'Mumbai',
        'pincode': '400071',
        'lat': 19.0567,
        'lon': 72.8982,
        'is_matched_state': True
    },
    {
        'id': 'SCA_LIDCOM_MUMBAI',
        'title': 'Sant Rohidas Leather Industries & Charmakar Development Corp (LIDCOM)',
        'type': 'SCA',
        'type_label': 'State Channelising Agency (SCA)',
        'address': 'Bombay Life Building, 5th Floor, 45 Veer Nariman Road, Fort, Mumbai - 400001',
        'state': 'Maharashtra',
        'city': 'Mumbai',
        'pincode': '400001',
        'lat': 18.9361,
        'lon': 72.8378,
        'is_matched_state': True
    },
    {
        'id': 'SCA_MPBCDC_PUNE',
        'title': 'Mahatma Phule BCs Development Corp (MPBCDC) - Pune District Office',
        'type': 'SCA',
        'type_label': 'State Channelising Agency (SCA)',
        'address': 'Collectorate Campus, Dr. Ambedkar Road, Pune - 411001',
        'state': 'Maharashtra',
        'city': 'Pune',
        'pincode': '411001',
        'lat': 18.5204,
        'lon': 73.8567,
        'is_matched_state': True
    },
    {
        'id': 'SCA_MPBCDC_LATUR',
        'title': 'Mahatma Phule BCs Development Corp (MPBCDC) - Latur District Office',
        'type': 'SCA',
        'type_label': 'State Channelising Agency (SCA)',
        'address': 'District Social Welfare Office, Collectorate Complex, Latur - 413512',
        'state': 'Maharashtra',
        'city': 'Latur',
        'pincode': '413512',
        'lat': 18.4088,
        'lon': 76.5604,
        'is_matched_state': True
    },
    {
        'id': 'PSB_BOM_PUNE',
        'title': 'Bank of Maharashtra - Central Head Office "Lok Mangal"',
        'type': 'PSB',
        'type_label': 'Public Sector Bank (PSB)',
        'address': '1501, Shivajinagar, Pune, Maharashtra - 411005',
        'state': 'Maharashtra',
        'city': 'Pune',
        'pincode': '411005',
        'lat': 18.5232,
        'lon': 73.8537,
        'is_matched_state': True
    },
    {
        'id': 'PSB_BOI_BKC',
        'title': 'Bank of India - Head & Zonal Office (BKC Mumbai)',
        'type': 'PSB',
        'type_label': 'Public Sector Bank (PSB)',
        'address': 'Bandra Kurla Complex, Bandra (East), Mumbai - 400051',
        'state': 'Maharashtra',
        'city': 'Mumbai',
        'pincode': '400051',
        'lat': 19.0664,
        'lon': 72.8687,
        'is_matched_state': True
    },
    {
        'id': 'PSB_UBI_NARIMAN',
        'title': 'Union Bank of India - Central Office (Nariman Point)',
        'type': 'PSB',
        'type_label': 'Public Sector Bank (PSB)',
        'address': 'Union Bank Bhavan, Nariman Point, Mumbai - 400021',
        'state': 'Maharashtra',
        'city': 'Mumbai',
        'pincode': '400021',
        'lat': 18.9238,
        'lon': 72.8270,
        'is_matched_state': True
    },
    {
        'id': 'PSB_CBI_NARIMAN',
        'title': 'Central Bank of India - Central Office (Mumbai)',
        'type': 'PSB',
        'type_label': 'Public Sector Bank (PSB)',
        'address': 'Chandermukhi Bldg., Nariman Point, Mumbai - 400021',
        'state': 'Maharashtra',
        'city': 'Mumbai',
        'pincode': '400021',
        'lat': 18.9242,
        'lon': 72.8272,
        'is_matched_state': True
    },
    {
        'id': 'PSB_SBI_MUMBAI',
        'title': 'State Bank of India (SBI) - Central Office',
        'type': 'PSB',
        'type_label': 'Public Sector Bank (PSB)',
        'address': 'State Bank Bhavan, Madame Cama Road, Nariman Point, Mumbai - 400021',
        'state': 'Maharashtra',
        'city': 'Mumbai',
        'pincode': '400021',
        'lat': 18.9235,
        'lon': 72.8268,
        'is_matched_state': True
    },
    {
        'id': 'PSB_CANARA_THANE',
        'title': 'Canara Bank - Thane Lead Branch & PSL Desk',
        'type': 'PSB',
        'type_label': 'Public Sector Bank (PSB)',
        'address': 'Station Road, Naupada, Thane West - 400601',
        'state': 'Maharashtra',
        'city': 'Thane',
        'pincode': '400601',
        'lat': 19.1865,
        'lon': 72.9754,
        'is_matched_state': True
    },
    {
        'id': 'PSB_PNB_THANE',
        'title': 'Punjab National Bank - Thane Circle Office',
        'type': 'PSB',
        'type_label': 'Public Sector Bank (PSB)',
        'address': 'Road No.16, Wagle Industrial Estate, Thane West - 400604',
        'state': 'Maharashtra',
        'city': 'Thane',
        'pincode': '400604',
        'lat': 19.1912,
        'lon': 72.9535,
        'is_matched_state': True
    },
    {
        'id': 'MFI_ANIK_LATUR',
        'title': 'Anik Financial Services Pvt. Ltd. - Regd. Head Office (Latur)',
        'type': 'MFI_COOP',
        'type_label': 'NBFC-MFI',
        'address': 'Sahyadri Building, Behind Amitesh Hotel, Ambajogai Road, Sai Naka, Latur - 413512',
        'state': 'Maharashtra',
        'city': 'Latur',
        'pincode': '413512',
        'lat': 18.4088,
        'lon': 76.5604,
        'is_matched_state': True
    },
    {
        'id': 'MFI_SATIN_THANE',
        'title': 'Satin Creditcare Network Ltd. - Maharashtra Regional Office',
        'type': 'MFI_COOP',
        'type_label': 'NBFC-MFI',
        'address': 'Wagle Estate, Thane West, Maharashtra - 400604',
        'state': 'Maharashtra',
        'city': 'Thane',
        'pincode': '400604',
        'lat': 19.1908,
        'lon': 72.9528,
        'is_matched_state': True
    },
    {
        'id': 'MFI_PAHAL_THANE',
        'title': 'Pahal Financial Services Pvt. Ltd. - Thane Branch',
        'type': 'MFI_COOP',
        'type_label': 'NBFC-MFI',
        'address': 'Gokhale Road, Naupada, Thane West - 400602',
        'state': 'Maharashtra',
        'city': 'Thane',
        'pincode': '400602',
        'lat': 19.1872,
        'lon': 72.9740,
        'is_matched_state': True
    },
    {
        'id': 'COOP_SEWA_MUMBAI',
        'title': 'Shri Mahila Sewa Sahakari Bank - Mumbai Extension Desk',
        'type': 'MFI_COOP',
        'type_label': 'Cooperative Bank',
        'address': 'Chembur Naka, Chembur, Mumbai - 400071',
        'state': 'Maharashtra',
        'city': 'Mumbai',
        'pincode': '400071',
        'lat': 19.0600,
        'lon': 72.8990,
        'is_matched_state': True
    },
    {
        'id': 'MFI_VECTOR_NAVI_MUMBAI',
        'title': 'Vector Finance Pvt. Ltd. - Maharashtra Regional Office',
        'type': 'MFI_COOP',
        'type_label': 'NBFC-MFI',
        'address': 'Sector 17, Vashi, Navi Mumbai, Maharashtra - 400703',
        'state': 'Maharashtra',
        'city': 'Navi Mumbai',
        'pincode': '400703',
        'lat': 19.0770,
        'lon': 72.9980,
        'is_matched_state': True
    },
    {
        'id': 'MFI_GRAMEEN_NAGPUR',
        'title': 'Grameen Development & Finance - Nagpur Operations Desk',
        'type': 'MFI_COOP',
        'type_label': 'NBFC-MFI',
        'address': 'Civil Lines, Nagpur, Maharashtra - 440001',
        'state': 'Maharashtra',
        'city': 'Nagpur',
        'pincode': '440001',
        'lat': 21.1458,
        'lon': 79.0882,
        'is_matched_state': True
    },
    {
        'id': 'MFI_MIDLAND_SAMBHAJINAGAR',
        'title': 'Midland Microfin Ltd. - Chhatrapati Sambhajinagar Branch',
        'type': 'MFI_COOP',
        'type_label': 'NBFC-MFI',
        'address': 'Kranti Chowk, Chhatrapati Sambhajinagar (Aurangabad), Maharashtra - 431001',
        'state': 'Maharashtra',
        'city': 'Chhatrapati Sambhajinagar',
        'pincode': '431001',
        'lat': 19.8762,
        'lon': 75.3433,
        'is_matched_state': True
    }
]

SCHEME_CHANNEL_MAPPING = {
    "Term Loan": ["SCA", "PSB"],
    "Mahila Samriddhi Yojana": ["MFI_COOP", "PSB"],
    "Micro Credit Finance": ["MFI_COOP", "SCA"],
    "Stand-Up India Concession": ["PSB"],
    "Stand-Up India": ["PSB"],
    "PM-DAKSH": ["SCA", "CSC"]
}

import math

def calculate_distance_km(lat1, lon1, lat2, lon2):
    """Calculates Haversine distance between two GPS coordinates in kilometers."""
    try:
        if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
            return 999.0
        lat1, lon1, lat2, lon2 = float(lat1), float(lon1), float(lat2), float(lon2)
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2.0) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             (math.sin(dlon / 2.0) ** 2))
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        return round(R * c, 1)
    except Exception:
        return 999.0

def get_allowed_channels(scheme):
    """
    Dynamically determines optimal disbursement channels and AI routing explanation
    based on scheme title, code, category, and max loan limit.
    """
    if isinstance(scheme, str):
        title = scheme.lower()
        code = ""
        category = ""
        max_loan = 500000.0
    elif isinstance(scheme, dict):
        title = (scheme.get('title') or '').lower()
        code = (scheme.get('code') or '').lower()
        category = (scheme.get('category') or '').lower()
        max_loan = float(scheme.get('max_loan_amount') or 500000)
    else:
        return ["SCA", "PSB"], "AI Routing: Standard channel allocation via Designated State Channelising Agencies & Lead Banks."

    # 1. Skill Development & Vocational (PM-DAKSH, Skill Loan)
    if 'daksh' in title or 'skill' in title or 'training' in title or 'vocational' in title or 'pmkvy' in title:
        return ["SCA", "CSC"], "AI Routing: Vocational training assistance is disbursed via State Channelising Agencies (SCA) & CSC Desks."

    # 2. Women Empowerment & Micro-Finance (Mahila Samriddhi, Micro Credit, Swarnima, SHG)
    if 'mahila' in title or 'samriddhi' in title or 'swarnima' in title or 'women' in title or 'micro credit' in title or 'shg' in title or 'micro' in category:
        return ["MFI_COOP", "POSTAL", "SCA"], "AI Routing: Women & micro credit loans are routed via NBFC-MFIs, Cooperative Credit Desks & India Post (IPPB)."

    # 3. Education Loans & Studies (ELS, Vidyasaarathi, Higher Studies)
    if 'education' in title or 'els' in title or 'study' in title or 'student' in title or 'vidya' in title:
        return ["PSB", "POSTAL"], "AI Routing: Educational loans & concessions are processed through Public Sector Lead Banks (PSB) & Postal Desks."

    # 4. Sanitation / Artisans / Special Welfare (NSKFDC, Swachhta, Artisans, Shilp Sampada, Commercial Vehicle)
    if 'nskfdc' in title or 'sanitation' in title or 'swachhta' in title or 'artisan' in title or 'shilp' in title or 'vehicle' in title:
        return ["SCA", "PSB"], "AI Routing: Target group equipment & welfare loans are disbursed via State Channelising Agencies (SCA) & Lead PSB Banks."

    # 5. Commercial & High-Value Enterprise Credit (>= 5 Lakhs, Stand-Up India, Venture Capital)
    if max_loan >= 500000 or 'standup' in code or 'stand-up' in title or 'venture' in title:
        return ["PSB"], "AI Routing: High-value enterprise credit (> ₹5 Lakhs) is processed through Public Sector Bank (PSB) Priority Sector Desks."

    # 6. General Term Loans
    if 'term loan' in title or 'business' in title:
        return ["SCA", "PSB"], "AI Routing: Business term loan requirements are disbursed via State Channelising Agencies & Lead PSB Banks."

    return ["SCA", "MFI_COOP", "PSB"], "AI Routing: Standard loan assistance disbursed via SCAs and MFI/Cooperative Banks."

@partners_bp.route('/')
@partners_bp.route('/locator')
@partners_bp.route('/tab')
@partners_bp.route('/routing')
def index():
    """Renders the interactive PartnersTab with dynamic matching & zoomable Leaflet map."""
    saved_profile = session.get('evaluated_profile', {})
    active_schemes = query_db("SELECT id, title, code, category, max_loan_amount FROM schemes WHERE status = 'active' ORDER BY id ASC")
    
    user_state = saved_profile.get('state', 'Maharashtra')
    user_district = saved_profile.get('district', 'Thane')
    user_pin = saved_profile.get('pincode', '')

    res_loc = None
    if user_pin and str(user_pin).isdigit() and len(str(user_pin).strip()) == 6:
        res_loc = resolve_location_by_pin(user_pin)
        if res_loc:
            user_district = res_loc.get('district') or user_district
            user_state = res_loc.get('state') or user_state
    elif user_district and user_state:
        res_loc = resolve_location_by_district_and_state(user_district, user_state)
        if res_loc and res_loc.get('pincode'):
            user_pin = res_loc['pincode']

    if not user_pin:
        user_pin = '400601' if user_district == 'Thane' else '221001'

    # Evaluate match scores for user profile against active schemes
    all_rules = query_db("SELECT * FROM scheme_rules WHERE is_active = 1")
    all_docs = query_db("SELECT * FROM scheme_documents")
    rules_dict = {}
    for r in all_rules:
        rules_dict.setdefault(r['scheme_id'], []).append(r)
    docs_dict = {}
    for d in all_docs:
        docs_dict.setdefault(d['scheme_id'], []).append(d['document_name'])

    eval_profile = dict(saved_profile) if saved_profile else {
        'age': 28, 'gender': 'Female', 'category': 'OBC', 'annual_income': 240000.0,
        'state': user_state, 'district': user_district, 'business_type': 'Micro Enterprise', 'required_loan_amount': 425000.0
    }

    from modules.schemes.matching import match_schemes_for_applicant
    matched_results = match_schemes_for_applicant(eval_profile, active_schemes, rules_dict, docs_dict)
    
    score_map = {r['id']: r['match_score'] for r in matched_results}
    best_match = matched_results[0] if matched_results else None

    schemes_with_scores = []
    for s in active_schemes:
        s_dict = dict(s)
        s_dict['match_score'] = score_map.get(s['id'], 0.0)
        schemes_with_scores.append(s_dict)

    selected_scheme_id = request.args.get('scheme_id')
    selected_scheme = None
    if selected_scheme_id and str(selected_scheme_id).isdigit():
        s_row = query_db("SELECT id, title, code, category, max_loan_amount FROM schemes WHERE id = ?", (int(selected_scheme_id),), one=True)
        if s_row:
            selected_scheme = dict(s_row)
            selected_scheme['match_score'] = score_map.get(selected_scheme['id'], 94.0)

    return render_template(
        'partners/index.html',
        active_schemes=schemes_with_scores,
        best_match=best_match,
        selected_scheme=selected_scheme,
        user_state=user_state,
        user_district=user_district,
        user_pin=user_pin,
        saved_profile=saved_profile
    )

@partners_bp.route('/locator-alias')
def locator():
    return index()

@partners_bp.route('/routing-alias')
def routing():
    return index()

@partners_bp.route('/api/resolve-location', methods=['GET', 'POST'])
def resolve_location():
    """API endpoint to resolve GPS coords or 6-digit PIN code to district and state."""
    data = request.get_json(silent=True) or request.args
    lat = data.get('lat')
    lon = data.get('lon')
    pincode = data.get('pincode')

    result = None
    if lat and lon:
        result = resolve_location_by_coords(lat, lon)
    elif pincode:
        result = resolve_location_by_pin(pincode)

    if result:
        return jsonify({
            'success': True,
            'pincode': result.get('pincode'),
            'district': result.get('district'),
            'state': result.get('state'),
            'lat': result.get('lat', 20.5937),
            'lon': result.get('lon', 78.9629)
        })

    return jsonify({
        'success': False,
        'message': 'Invalid location coordinates or PIN code.'
    }), 400


@partners_bp.route('/api/match', methods=['GET', 'POST'])
def match_partners():
    """API endpoint returning scheme-driven matched touchpoints & ALL partner pins."""
    req_data = request.get_json(silent=True) or request.args
    raw_pin = (req_data.get('pincode') or session.get('evaluated_profile', {}).get('pincode') or '').strip()
    req_dist = req_data.get('district') or session.get('evaluated_profile', {}).get('district')
    req_state = req_data.get('state') or session.get('evaluated_profile', {}).get('state')
    scheme_id = req_data.get('scheme_id')

    loc_info = None
    if raw_pin and str(raw_pin).isdigit() and len(str(raw_pin)) == 6:
        loc_info = resolve_location_by_pin(raw_pin)

    if not loc_info and req_dist and req_state:
        loc_info = resolve_location_by_district_and_state(req_dist, req_state)

    if not loc_info:
        loc_info = {
            'pincode': raw_pin if (raw_pin and str(raw_pin).isdigit() and len(str(raw_pin)) == 6) else '221001',
            'district': req_dist or 'Varanasi',
            'state': req_state or 'Uttar Pradesh',
            'lat': 25.3176,
            'lon': 82.9739
        }

    district = loc_info.get('district') or req_dist or 'Varanasi'
    state = loc_info.get('state') or req_state or 'Uttar Pradesh'
    pincode = loc_info.get('pincode') or raw_pin or '221001'
    base_lat = loc_info.get('lat') or 25.3176
    base_lon = loc_info.get('lon') or 82.9739

    target_scheme = None
    if scheme_id and str(scheme_id).isdigit():
        target_scheme = query_db("SELECT * FROM schemes WHERE id = ?", (int(scheme_id),), one=True)
    
    if target_scheme:
        scheme_title = target_scheme['title']
        scheme_code = target_scheme['code']
        max_loan = target_scheme['max_loan_amount']
        scheme_category = (target_scheme['category'] or '').lower()

        is_skill = 'skill' in scheme_title.lower() or 'daksh' in scheme_title.lower() or 'pmkvy' in scheme_title.lower()
        is_micro = max_loan < 100000 or 'micro' in scheme_category or 'samriddhi' in scheme_title.lower() or 'shishu' in scheme_title.lower()
        
        if is_skill:
            routing_case = 'CASE_C'
        elif is_micro:
            routing_case = 'CASE_B'
        else:
            routing_case = 'CASE_A'
    else:
        scheme_title = ""
        scheme_code = "ALL"
        max_loan = 500000.0
        routing_case = "ALL"

    partners_db = get_parsed_partners()
    scas = partners_db.get('scas', [])
    psbs = partners_db.get('psbs', [])
    mfi_coops = partners_db.get('mfi_coop', [])
    postal_partners = partners_db.get('postal_partners', [])

    matched_sca = None
    for sca in scas:
        if sca['state'].strip().lower() in state.lower() or state.lower() in sca['state'].strip().lower():
            matched_sca = sca
            break
    if not matched_sca and scas:
        matched_sca = scas[0]

    sca_touchpoint = {
        'id': matched_sca.get('id', 'SCA_TOP'),
        'title': matched_sca['sca_name'] if matched_sca else f"{state} State SC/ST Financial Development Corporation",
        'address': matched_sca['address'] if matched_sca else f"Main Secretariat Complex, Capital City, {state}",
        'pincode': matched_sca.get('pincode', pincode) if matched_sca else pincode,
        'ground_instruction': f"Visit the District Social Welfare Officer at Collectorate Campus, {district}",
        'lat': matched_sca.get('lat', base_lat + 0.008),
        'lon': matched_sca.get('lon', base_lon + 0.008),
        'channel_type': 'Designated SCA',
        'is_top_match': True
    }

    lead_bank_name = f"State Bank of India (Lead Bank - {district})"
    psb_address = f"Main Nodal Priority Sector Branch, Civil Lines / Chowk, {district}, {state} - {pincode}"
    
    matched_psb = None
    for p in psbs:
        if 'state bank' in p['bank_name'].lower() or 'punjab national' in p['bank_name'].lower() or 'baroda' in p['bank_name'].lower():
            matched_psb = p
            break
    if matched_psb:
        lead_bank_name = f"{matched_psb['bank_name']} ({district} Lead Nodal Branch)"

    banking_touchpoint = {
        'id': matched_psb.get('id', 'PSB_TOP') if matched_psb else 'PSB_TOP',
        'bank_name': lead_bank_name,
        'address': psb_address,
        'instruction': f"Visit the Priority Sector Lending (PSL) & District Lead Bank Desk in {district}",
        'maps_query_url': f"https://www.google.com/maps/search/?api=1&query={lead_bank_name.replace(' ', '+')}+{district.replace(' ', '+')}",
        'lat': base_lat - 0.006,
        'lon': base_lon + 0.005,
        'channel_type': 'Authorized PSB Bank',
        'is_top_match': True
    }

    mfi_touchpoint = None
    for m in mfi_coops:
        if m.get('state') and m['state'].lower() in state.lower():
            mfi_touchpoint = m
            break
    if not mfi_touchpoint and mfi_coops:
        mfi_touchpoint = mfi_coops[0]

    digital_desk = {
        'id': mfi_touchpoint.get('id', 'MFI_TOP') if mfi_touchpoint else 'MFI_TOP',
        'institution_name': mfi_touchpoint['institution_name'] if mfi_touchpoint else "Authorized NBFC-MFI / Cooperative Credit Touchpoint",
        'sub_type': mfi_touchpoint.get('sub_type', 'NBFC-MFI / CSC Desk') if mfi_touchpoint else 'CSC / VLE Network',
        'address': mfi_touchpoint['address'] if mfi_touchpoint else f"Common Service Center (CSC / Digital Seva Kendra), Block Office, {district}",
        'csc_note': f"Digital application upload desk at Common Service Center (CSC / VLE Network) in {district}",
        'lat': mfi_touchpoint.get('lat', base_lat + 0.004) if mfi_touchpoint else base_lat + 0.004,
        'lon': mfi_touchpoint.get('lon', base_lon - 0.007) if mfi_touchpoint else base_lon - 0.007,
        'channel_type': 'Micro-Finance & Digital Support Desk',
        'is_top_match': True
    }

    # Compile ALL partners list including Maharashtra regional touchpoints
    all_partners = []
    all_partners.extend(MAHARASHTRA_ALL_TOUCHPOINTS)

    # Add SCAs (38)
    for sca in scas:
        if not any(p['id'] == sca['id'] or p['title'] == sca['sca_name'] for p in all_partners):
            all_partners.append({
                'id': sca['id'],
                'title': sca['sca_name'],
                'type': 'SCA',
                'type_label': 'State Channelising Agency (SCA)',
                'address': sca['address'],
                'state': sca['state'],
                'pincode': sca['pincode'],
                'lat': sca['lat'],
                'lon': sca['lon'],
                'is_matched_state': sca['state'].strip().lower() in state.lower()
            })
            
    # Add PSBs (13)
    for idx, psb in enumerate(psbs):
        if not any(p['id'] == psb['id'] or p['title'] == psb['bank_name'] for p in all_partners):
            all_partners.append({
                'id': psb['id'],
                'title': psb['bank_name'],
                'type': 'PSB',
                'type_label': 'Public Sector Bank (PSB)',
                'address': psb['head_office_address'],
                'state': state,
                'pincode': psb['pincode'],
                'lat': psb.get('lat') or (base_lat + (idx * 0.02 - 0.1)),
                'lon': psb.get('lon') or (base_lon + (idx * 0.02 - 0.1)),
                'is_matched_state': True
            })

    # Add MFI / Coop (9)
    for idx, mfi in enumerate(mfi_coops):
        if not any(p['id'] == mfi['id'] or p['title'] == mfi['institution_name'] for p in all_partners):
            all_partners.append({
                'id': mfi['id'],
                'title': mfi['institution_name'],
                'type': 'MFI_COOP',
                'type_label': mfi.get('sub_type', 'NBFC-MFI / Coop Bank'),
                'address': mfi['address'],
                'state': mfi.get('state') or state,
                'city': mfi.get('city') or district,
                'pincode': mfi['pincode'],
                'lat': mfi.get('lat') or (base_lat + (idx * 0.03 - 0.15)),
                'lon': mfi.get('lon') or (base_lon - (idx * 0.03 - 0.15)),
                'is_matched_state': mfi.get('state', '').lower() in state.lower() if mfi.get('state') else False
            })

    # Add ALL Maharashtra Postal HOs (59) + 1 Subsampled Postal HO per State/UT outside MH (35)
    mh_postal_added = set()
    non_mh_postal_added = set()

    for post in postal_partners:
        post_state = (post.get('state') or '').strip()
        is_mh = post_state.lower() == 'maharashtra'

        if is_mh:
            all_partners.append({
                'id': post['id'],
                'title': post['title'],
                'type': 'POSTAL',
                'type_label': 'India Post Financial Desk (IPPB / HO)',
                'address': post['address'],
                'state': post['state'],
                'district': post['district'],
                'pincode': post['pincode'],
                'lat': post['lat'],
                'lon': post['lon'],
                'is_matched_state': True
            })
        elif post_state not in non_mh_postal_added:
            non_mh_postal_added.add(post_state)
            all_partners.append({
                'id': post['id'],
                'title': post['title'],
                'type': 'POSTAL',
                'type_label': 'India Post Financial Desk (IPPB / HO)',
                'address': post['address'],
                'state': post['state'],
                'district': post['district'],
                'pincode': post['pincode'],
                'lat': post['lat'],
                'lon': post['lon'],
                'is_matched_state': post_state.lower() in state.lower()
            })

    doc_rows = query_db("SELECT document_name FROM scheme_documents WHERE scheme_id = ?", (target_scheme['id'],)) if target_scheme else []
    documents_checklist = [d['document_name'] for d in doc_rows] if doc_rows else [
        "Aadhaar Card (Linked with Mobile Number)",
        "PAN Card / Form 60",
        "Proof of Identity & Residence (Voter ID / Ration Card / Electricity Bill)",
        "Caste / Category Certificate (Issued by Tehsildar / Competent Authority)",
        "Income Certificate / Income Tax Return",
        "Detailed Project Report (DPR) / Business Quotation",
        "Passport size Photographs (4 Copies)",
        "Bank Account Passbook / Cancelled Cheque (6 Months Statement)"
    ]

    # Calculate distance and sort nearest partners for target scheme
    allowed_channels, ai_routing_reason = get_allowed_channels(target_scheme if target_scheme else scheme_title)
    
    for p in all_partners:
        p_lat = p.get('lat')
        p_lon = p.get('lon')
        p['distance_km'] = calculate_distance_km(base_lat, base_lon, p_lat, p_lon)

    def is_allowed_type(ptype, allowed):
        if ptype in allowed:
            return True
        if ptype == 'MFI_COOP' and 'CSC' in allowed:
            return True
        if ptype == 'POSTAL' and ('CSC' in allowed or 'POSTAL' in allowed):
            return True
        return False

    scheme_filtered_partners = [p for p in all_partners if is_allowed_type(p.get('type'), allowed_channels)]
    scheme_filtered_partners.sort(key=lambda x: x.get('distance_km', 999.0))
    nearest_partners = scheme_filtered_partners[:6]

    # Calculate match score for target_scheme
    all_rules = query_db("SELECT * FROM scheme_rules WHERE is_active = 1")
    all_docs = query_db("SELECT * FROM scheme_documents")
    rules_dict = {}
    for r in all_rules:
        rules_dict.setdefault(r['scheme_id'], []).append(r)
    docs_dict = {}
    for d in all_docs:
        docs_dict.setdefault(d['scheme_id'], []).append(d['document_name'])

    eval_profile = session.get('evaluated_profile', {})
    if not eval_profile:
        eval_profile = {
            'age': 28, 'gender': 'Female', 'category': 'OBC', 'annual_income': 240000.0,
            'state': state, 'district': district, 'business_type': 'Micro Enterprise', 'required_loan_amount': 425000.0
        }

    from modules.schemes.matching import match_schemes_for_applicant
    matched_eval = match_schemes_for_applicant(eval_profile, [target_scheme] if target_scheme else [], rules_dict, docs_dict)
    scheme_match_score = matched_eval[0]['match_score'] if matched_eval else 0.0

    return jsonify({
        'success': True,
        'location': {
            'district': district,
            'state': state,
            'pincode': pincode,
            'lat': base_lat,
            'lon': base_lon
        },
        'scheme': {
            'id': target_scheme['id'] if target_scheme else None,
            'title': scheme_title,
            'code': scheme_code,
            'match_score': round(scheme_match_score, 1),
            'routing_case': routing_case,
            'allowed_channels': allowed_channels,
            'ai_routing_reason': ai_routing_reason
        },
        'cards': {
            'sca': sca_touchpoint,
            'banking': banking_touchpoint,
            'digital_support': digital_desk,
            'nearest_partners': nearest_partners
        },
        'nearest_partners': nearest_partners,
        'all_partners': all_partners,
        'documents_checklist': documents_checklist
    })
