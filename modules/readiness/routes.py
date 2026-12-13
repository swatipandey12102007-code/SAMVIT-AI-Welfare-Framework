import json
from flask import Blueprint, render_template, request, jsonify, session, flash, redirect, url_for
from database.db import query_db, execute_db

readiness_bp = Blueprint('readiness', __name__, url_prefix='/readiness')

@readiness_bp.route('/')
def index():
    if 'user_id' not in session:
        flash("Please log in to view your application readiness checklists.", "warning")
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    user = query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)

    readiness_list = query_db('''
    SELECT ar.*, s.title as scheme_title, s.category as scheme_category, s.max_loan_amount, s.official_source_url
    FROM application_readiness ar
    JOIN schemes s ON ar.scheme_id = s.id
    WHERE ar.user_id = ?
    ORDER BY ar.updated_at DESC
    ''', (user_id,))

    saved_schemes = query_db('''
    SELECT ss.*, s.title as scheme_title, s.category, s.max_loan_amount, s.official_source_url
    FROM saved_schemes ss
    JOIN schemes s ON ss.scheme_id = s.id
    WHERE ss.user_id = ?
    ORDER BY ss.saved_at DESC
    ''', (user_id,))

    return render_template('readiness/index.html', user=user, readiness_list=readiness_list, saved_schemes=saved_schemes)


@readiness_bp.route('/checklist/<int:scheme_id>', methods=['GET', 'POST'])
def checklist(scheme_id):
    if 'user_id' not in session:
        flash("Please log in to access the application readiness workflow.", "warning")
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    user = query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)
    scheme = query_db("SELECT * FROM schemes WHERE id = ?", (scheme_id,), one=True)

    if not scheme:
        flash("Invalid scheme requested.", "danger")
        return redirect(url_for('schemes.list_schemes'))

    required_docs = query_db("SELECT * FROM scheme_documents WHERE scheme_id = ?", (scheme_id,))
    if not required_docs:
        raw_docs = scheme.get('documents_required') or "Identity Proof, PAN Card, Business Address Proof, Project Report"
        required_docs = [{'id': idx, 'document_name': d.strip(), 'is_mandatory': 1, 'description': 'Required document'} 
                         for idx, d in enumerate(raw_docs.split(','), 1) if d.strip()]

    vault_docs = query_db("SELECT * FROM documents WHERE user_id = ?", (user_id,))
    readiness = query_db("SELECT * FROM application_readiness WHERE user_id = ? AND scheme_id = ?", (user_id, scheme_id), one=True)

    checklist_state = {}
    if readiness and readiness.get('checklist_data'):
        try:
            checklist_state = json.loads(readiness['checklist_data']) if isinstance(readiness['checklist_data'], str) else readiness['checklist_data']
        except Exception:
            checklist_state = {}

    if request.method == 'POST':
        status = request.form.get('status', 'Preparing Documents')
        notes = request.form.get('notes', '').strip()

        posted_checklist = {}
        for doc in required_docs:
            doc_key = str(doc['document_name'])
            is_checked = bool(request.form.get(f"doc_{doc_key}"))
            posted_checklist[doc_key] = is_checked
            
        execute_db('''
        INSERT INTO application_readiness (user_id, scheme_id, status, notes, checklist_data, updated_at)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id, scheme_id) DO UPDATE SET
            status = excluded.status,
            notes = excluded.notes,
            checklist_data = excluded.checklist_data,
            updated_at = CURRENT_TIMESTAMP
        ''', (user_id, scheme_id, status, notes, json.dumps(posted_checklist)))

        flash("Application readiness checklist updated successfully!", "success")
        return redirect(url_for('readiness.checklist', scheme_id=scheme_id))

    return render_template('readiness/checklist.html', 
                           user=user, 
                           scheme=scheme, 
                           required_docs=required_docs, 
                           vault_docs=vault_docs, 
                           readiness=readiness, 
                           checklist_state=checklist_state)


@readiness_bp.route('/handoff/<int:scheme_id>')
def handoff(scheme_id):
    """Official application handoff screen."""
    scheme = query_db("SELECT * FROM schemes WHERE id = ?", (scheme_id,), one=True)
    if not scheme:
        scheme = {
            'id': 1,
            'title': 'Prime Minister Employment Generation Programme (PMEGP)',
            'category': 'Micro Enterprise Credit',
            'official_source_name': 'JanSamarth National Credit Portal',
            'official_source_url': 'https://www.jansamarth.in'
        }
    return render_template('readiness/handoff.html', scheme=scheme)


@readiness_bp.route('/save-scheme/<int:scheme_id>', methods=['POST'])
def save_scheme(scheme_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401

    user_id = session['user_id']
    try:
        execute_db("INSERT INTO saved_schemes (user_id, scheme_id) VALUES (?, ?)", (user_id, scheme_id))
        return jsonify({'success': True, 'message': 'Scheme saved to your profile.'})
    except Exception:
        return jsonify({'success': True, 'message': 'Scheme already saved.'})
