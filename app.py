import datetime
import random
import os
from dotenv import load_dotenv
from flask import Flask, render_template, session, redirect, url_for, flash, request
from werkzeug.utils import secure_filename
from config import Config
from database.db import init_db, query_db, execute_db

# Grievance attachment upload settings
GRIEVANCE_UPLOAD_FOLDER = os.path.join('static', 'uploads', 'grievances')
GRIEVANCE_ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'pdf'}
GRIEVANCE_MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def _is_allowed_grievance_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in GRIEVANCE_ALLOWED_EXTENSIONS

# Import Blueprints
from modules.schemes.routes import schemes_bp
from modules.documents.routes import documents_bp
from modules.notifications.routes import notifications_bp
from modules.analytics.routes import analytics_bp
from modules.chatbot.routes import chatbot_bp
from modules.export.routes import export_bp
from modules.reminders.routes import reminders_bp
from modules.helpdesk.routes import helpdesk_bp


load_dotenv()
app = Flask(__name__)


print("=" * 60)
print("RUNNING PROJECT FROM:", os.path.abspath(os.path.dirname(__file__)))
print("=" * 60)
app.config.from_object(Config)
app.config['PERMANENT_SESSION_LIFETIME'] = datetime.timedelta(days=30)

@app.before_request
def make_session_permanent():
    session.permanent = True

# Register Blueprints
app.register_blueprint(schemes_bp)
app.register_blueprint(documents_bp)
app.register_blueprint(notifications_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(chatbot_bp)
app.register_blueprint(export_bp)
app.register_blueprint(reminders_bp)
app.register_blueprint(helpdesk_bp)

# Context processor for topbar notifications & current user
@app.context_processor
def inject_global_vars():
    return dict(current_user=None, unread_count=0)

# Primary Routes
@app.route("/")
def index():
    featured_schemes = query_db(
        "SELECT * FROM schemes WHERE status='active' ORDER BY id ASC LIMIT 6"
    )

    scheme_count = query_db("SELECT COUNT(*) as count FROM schemes WHERE status='active'", one=True)
    citizen_count = query_db("SELECT COUNT(*) as count FROM users WHERE role='citizen'", one=True)
    application_count = query_db("SELECT COUNT(*) as count FROM applications", one=True)
    disbursed_row = query_db("SELECT SUM(disbursed_amount) as total FROM applications WHERE status='disbursed'", one=True)
    docs_verified = query_db("SELECT COUNT(*) as count FROM documents WHERE verification_status='verified'", one=True)

    sector_count = query_db("SELECT COUNT(DISTINCT category) as count FROM schemes WHERE status='active'", one=True)

    stats = {
        "total_schemes": (scheme_count['count'] if scheme_count else 37),
        "total_sectors": (sector_count['count'] if sector_count else 9),
        "total_documents": (docs_verified['count'] if docs_verified else 12),
        "total_citizens": (citizen_count['count'] if citizen_count else 0),
        "total_applications": (application_count['count'] if application_count else 0),
        "total_disbursed": (disbursed_row['total'] if disbursed_row and disbursed_row['total'] else 0),
        "ai_modules": 3,
        "explainable": "100%"
    }

    # Core Category Metadata matching all 9 citizen welfare categories
    category_meta = {
        "Agriculture": {
            "description": "Direct income support, crop insurance, solar pumps, and input subsidies for farmers and rural cultivators.",
            "icon": "fa-wheat-awn",
            "color": "#16a34a"
        },
        "Disability & Divyangjan Welfare": {
            "description": "Assistive devices, disability pensions, specialized scholarships, and rehabilitation support for Persons with Disabilities.",
            "icon": "fa-wheelchair",
            "color": "#059669"
        },
        "Education": {
            "description": "Scholarships, fee waivers, stipends, and research fellowships for school, higher, and vocational studies.",
            "icon": "fa-graduation-cap",
            "color": "#0284c7"
        },
        "Employment": {
            "description": "Guaranteed wage employment, skill development programs, apprenticeship stipends, and self-employment.",
            "icon": "fa-briefcase",
            "color": "#4f46e5"
        },
        "Entrepreneurship": {
            "description": "Collateral-free micro loans, capital subsidies, and credit guarantee support for micro and small enterprises.",
            "icon": "fa-rocket",
            "color": "#ea580c"
        },
        "Healthcare": {
            "description": "Comprehensive health insurance, cashless hospital care up to ₹5 Lakhs, and affordable medicines.",
            "icon": "fa-heart-pulse",
            "color": "#dc2626"
        },
        "Housing": {
            "description": "Pucca house construction grants, interest subsidies on home loans, and affordable citizen housing.",
            "icon": "fa-house-chimney",
            "color": "#0d9488"
        },
        "Pension": {
            "description": "Guaranteed monthly retirement pensions, disability pensions, and social security coverage for senior citizens.",
            "icon": "fa-shield-halved",
            "color": "#7c3aed"
        },
        "Women & Child": {
            "description": "Maternity benefits, girl child education incentives, nutrition support, and women self-help empowerment.",
            "icon": "fa-hands-holding-child",
            "color": "#db2777"
        }
    }

    # Fetch categories with scheme counts for popularity ordering
    category_rows = query_db(
        "SELECT category, COUNT(*) AS cnt FROM schemes WHERE status='active' GROUP BY category ORDER BY cnt DESC"
    )
    categories = []
    if category_rows:
        for row in category_rows:
            name = row["category"]
            meta = category_meta.get(name, {
                "description": "Government support and financial assistance schemes.",
                "icon": "fa-folder-open",
                "color": "#475569"
            })
            categories.append({
                "name": name,
                "count": row["cnt"],
                "description": meta["description"],
                "icon": meta["icon"],
                "color": meta["color"]
            })

    return render_template(
        "index.html",
        featured_schemes=featured_schemes,
        stats=stats,
        categories=categories
    )

@app.route('/traditional-vs-saksham')
def traditional_vs_saksham():
    """Renders the comparison page between Traditional Loan Applications and SAKSHAM."""
    return render_template('traditional_vs_saksham.html')

@app.route('/how-it-works')
def how_it_works():
    """Renders the comparison page between Traditional Loan Applications and SAKSHAM."""
    return render_template('traditional_vs_saksham.html')
    
@app.route('/citizen/dashboard')
def citizen_dashboard():
    return redirect(url_for('schemes.list_schemes'))

@app.route('/admin/dashboard')
def admin_dashboard():
    return redirect(url_for('schemes.list_schemes'))

@app.route('/grievances')
def grievances():
    return redirect(url_for('helpdesk.helpdesk'))

def get_lan_ip():
    """Detects primary LAN IP for local network testing."""
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return '127.0.0.1'


if __name__ == '__main__':
    # Initialize DB schema & seed data
    init_db()
    port = int(os.environ.get('PORT', 5003))
    lan_ip = get_lan_ip()

    ssl_context = None
    proto = "http"
    try:
        from werkzeug.serving import generate_adhoc_ssl_context
        ssl_context = "adhoc"
        proto = "https"
    except Exception as e:
        print(f"[SSL WARNING] Could not initialize adhoc SSL context ({e}). Falling back to HTTP.")
        ssl_context = None
        proto = "http"

    print("=" * 72)
    print(f"[STARTUP] SAMVIT Explainable & Multilingual Citizen AI Framework")
    print(f"  • Localhost URL:   {proto}://127.0.0.1:{port}")
    print(f"  • LAN Network URL: {proto}://{lan_ip}:{port}")
    print(f"  • Microphone STT:  Requires {proto}:// or localhost for browser mic permissions")
    print("=" * 72)

    try:
        app.run(host='0.0.0.0', port=port, debug=True, ssl_context=ssl_context)
    except Exception as e:
        print(f"[SSL ERROR] Failed to start with ssl_context={ssl_context}: {e}")
        print(f"[FALLBACK] Starting on plain HTTP on port {port}...")
        app.run(host='0.0.0.0', port=port, debug=True, ssl_context=None)