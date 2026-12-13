import os
import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from config import Config
from database.db import query_db, execute_db
from ai.document_ai import (
    extract_document_fields,
    verify_scheme_documents_consistency,
    verify_document,
    is_document_verified
)

documents_bp = Blueprint('documents', __name__, url_prefix='/documents')

NON_DOCUMENT_KEYWORDS = {'mobile', 'mobile number', 'email', 'email id', 'otp', 'phone', 'phone number', 'contact number'}

def is_valid_document_item(item_name):
    if not item_name or not isinstance(item_name, str):
        return False
    clean = item_name.strip().lower()
    for kw in NON_DOCUMENT_KEYWORDS:
        if kw in clean:
            return False
    return True

def parse_and_filter_docs(raw_docs_str):
    raw = raw_docs_str or 'Aadhaar Card, Bank Passbook, Passport Photograph'
    items = [d.strip() for d in raw.split(',') if d.strip()]
    filtered = [d for d in items if is_valid_document_item(d)]
    return filtered if filtered else ['Aadhaar Card', 'Bank Passbook', 'Passport Photograph']


@documents_bp.route('/')
@documents_bp.route('/checker')
def checker():
    """
    Open-Access Document Checker (Module 2: Document Intelligence).
    Requires zero login. Allows any citizen to:
    1. Select a verified target government welfare scheme.
    2. Upload one or more documents to run OCR verification and detect cross-document inconsistencies.
    """
    schemes = query_db(
        "SELECT id, code, title, category, ministry, benefit_amount, benefit_type, documents_required, "
        "eligibility_min_age, eligibility_max_age, eligibility_max_income, target_occupation "
        "FROM schemes WHERE status = 'active' ORDER BY title ASC"
    )

    selected_scheme_id = request.args.get('scheme_id', type=int)
    selected_scheme = None

    if selected_scheme_id:
        scheme_row = query_db(
            "SELECT * FROM schemes WHERE id = ? AND status = 'active'",
            (selected_scheme_id,),
            one=True
        )
        if scheme_row:
            selected_scheme = dict(scheme_row)
            selected_scheme['docs_list'] = parse_and_filter_docs(selected_scheme.get('documents_required'))
            selected_scheme['documents_required'] = ", ".join(selected_scheme['docs_list'])

    # Format scheme docs list for each scheme
    formatted_schemes = []
    for s in schemes:
        sd = dict(s)
        sd['docs_list'] = parse_and_filter_docs(sd.get('documents_required'))
        sd['documents_required'] = ", ".join(sd['docs_list'])
        formatted_schemes.append(sd)

    return render_template(
        'documents/checker.html',
        schemes=formatted_schemes,
        selected_scheme=selected_scheme,
        report=None
    )


@documents_bp.route('/vault')
def vault():
    """Legacy redirect to Document Checker (100% open access)."""
    return redirect(url_for('documents.checker'))


@documents_bp.route('/api/scheme/<int:scheme_id>')
def api_scheme_details(scheme_id):
    """Returns scheme document checklist and eligibility criteria for Step 1."""
    scheme = query_db("SELECT * FROM schemes WHERE id = ?", (scheme_id,), one=True)
    if not scheme:
        return jsonify({'success': False, 'error': 'Scheme not found'}), 404

    sd = dict(scheme)
    docs_list = parse_and_filter_docs(sd.get('documents_required'))

    return jsonify({
        'success': True,
        'scheme': {
            'id': sd['id'],
            'title': sd['title'],
            'code': sd['code'],
            'category': sd['category'],
            'ministry': sd['ministry'],
            'benefit_amount': sd.get('benefit_amount', 0),
            'benefit_type': sd.get('benefit_type', 'Direct Benefit Transfer (DBT)'),
            'eligibility_min_age': sd.get('eligibility_min_age', 0),
            'eligibility_max_age': sd.get('eligibility_max_age', 120),
            'eligibility_max_income': sd.get('eligibility_max_income', 0),
            'target_occupation': sd.get('target_occupation', 'All Citizens'),
            'documents': docs_list,
            'official_url': sd.get('official_url') or 'https://www.myscheme.gov.in/schemes'
        }
    })


@documents_bp.route('/verify', methods=['POST'])
def verify_documents():
    """
    Processes citizen uploaded documents via OCR and performs:
    1. Mandatory document checklist coverage against selected scheme
    2. Cross-document inconsistency detection (Name, DOB, Income ceiling)
    3. Explainable readiness audit report
    """
    scheme_id = request.form.get('scheme_id', type=int)
    if not scheme_id:
        flash("Please select a target welfare scheme in Step 1 before uploading documents.", "warning")
        return redirect(url_for('documents.checker'))

    scheme = query_db("SELECT * FROM schemes WHERE id = ?", (scheme_id,), one=True)
    if not scheme:
        flash("Selected scheme could not be found.", "danger")
        return redirect(url_for('documents.checker'))

    upload_pairs = []

    # 1. Structured Checklist Slots (slot_types + slot_files)
    slot_types = request.form.getlist('slot_types')
    slot_files = request.files.getlist('slot_files')
    for i, s_type in enumerate(slot_types):
        if i < len(slot_files):
            f = slot_files[i]
            if f and f.filename != '':
                upload_pairs.append((s_type, f))

    # 2. Additional Supporting Document Slots (additional_types + additional_files)
    add_types = request.form.getlist('additional_types')
    add_files = request.files.getlist('additional_files')
    for i, a_type in enumerate(add_types):
        if i < len(add_files):
            f = add_files[i]
            if f and f.filename != '':
                upload_pairs.append((a_type, f))

    # 3. Fallback generic multi-file input
    fallback_files = request.files.getlist('documents')
    for f in fallback_files:
        if f and f.filename != '':
            upload_pairs.append(('Auto-Detect', f))

    if not upload_pairs:
        flash("Please upload at least one document in the dedicated slots to run OCR verification.", "warning")
        return redirect(url_for('documents.checker', scheme_id=scheme_id))

    upload_dir = os.path.join(Config.UPLOAD_FOLDER, 'verification')
    os.makedirs(upload_dir, exist_ok=True)

    extracted_docs = []
    supported_extensions = {'.png', '.jpg', '.jpeg', '.pdf'}

    for slot_name, file in upload_pairs:
        filename = secure_filename(file.filename)
        ext = os.path.splitext(filename)[1].lower()

        if ext not in supported_extensions:
            continue

        ts = int(datetime.datetime.now().timestamp())
        unique_name = f"verify_{ts}_{filename}"
        save_path = os.path.join(upload_dir, unique_name)
        file.save(save_path)

        try:
            doc_fields = extract_document_fields(save_path, slot_type=slot_name)
            extracted_docs.append(doc_fields)
        except Exception as e:
            print(f"[OCR Error] Failed to process {filename}: {e}")
            extracted_docs.append({
                'doc_type': slot_name,
                'slot_doc_type': slot_name,
                'id_number': None,
                'name': None,
                'dob': None,
                'gender': None,
                'income': None,
                'extracted_text_preview': 'Could not extract readable text via OCR.',
                'full_text': '',
                'confidence': 0,
                'is_valid': False,
                'validation_status': 'Failed / Unauthenticated Document',
                'validation_remarks': f'OCR processing failure: {str(e)}',
                'filename': filename
            })

    if not extracted_docs:
        flash("No valid image or PDF documents could be processed.", "danger")
        return redirect(url_for('documents.checker', scheme_id=scheme_id))

    # Run Cross-Document Verification & Checklist Matching
    report = verify_scheme_documents_consistency(dict(scheme), extracted_docs)

    # If AJAX request, return JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.args.get('format') == 'json':
        return jsonify({
            'success': True,
            'report': report
        })

    # Render template with verification report
    schemes = query_db(
        "SELECT id, code, title, category, ministry, benefit_amount, benefit_type, documents_required, "
        "eligibility_min_age, eligibility_max_age, eligibility_max_income, target_occupation "
        "FROM schemes WHERE status = 'active' ORDER BY title ASC"
    )

    formatted_schemes = []
    for s in schemes:
        sd = dict(s)
        sd['docs_list'] = parse_and_filter_docs(sd.get('documents_required'))
        sd['documents_required'] = ", ".join(sd['docs_list'])
        formatted_schemes.append(sd)

    selected_scheme = dict(scheme) if scheme else None
    if selected_scheme:
        selected_scheme['docs_list'] = parse_and_filter_docs(selected_scheme.get('documents_required'))
        selected_scheme['documents_required'] = ", ".join(selected_scheme['docs_list'])

    return render_template(
        'documents/checker.html',
        schemes=formatted_schemes,
        selected_scheme=selected_scheme,
        report=report
    )
