import os
import sqlite3
import datetime

# PostgreSQL is optional.
# If Windows blocks psycopg2, the application will use SQLite.
try:
    import psycopg2
    import psycopg2.extras
except ImportError:
    psycopg2 = None

from config import Config


# Global database connection indicator
DB_TYPE = 'sqlite'

SUPABASE_DISABLED_UNTIL = 0


def get_db_connection():
    """
    Connects to Supabase PostgreSQL if psycopg2 is available
    and a database URL is configured.

    Otherwise, automatically uses the local SQLite database.
    """

    global DB_TYPE, SUPABASE_DISABLED_UNTIL

    now = datetime.datetime.now().timestamp()

    db_url = (
        getattr(Config, 'SUPABASE_DB_URL', '')
        or os.environ.get('SUPABASE_DB_URL', '')
        or os.environ.get('DATABASE_URL', '')
    )

    # Try PostgreSQL only if psycopg2 successfully imported
    if (
        psycopg2 is not None
        and db_url
        and now > SUPABASE_DISABLED_UNTIL
    ):
        try:
            conn = psycopg2.connect(
                db_url,
                connect_timeout=3
            )

            conn.autocommit = True
            DB_TYPE = 'postgres'

            return conn, 'postgres'

        except Exception as e:
            SUPABASE_DISABLED_UNTIL = now + 60

            print(
                f"[WARNING] Supabase PostgreSQL connection failed ({e}). "
                "Falling back to SQLite."
            )

    # -------------------------------------------------
    # LOCAL SQLITE DATABASE
    # -------------------------------------------------

    DB_TYPE = 'sqlite'

    db_path = Config.SQLITE_DB_PATH

    os.makedirs(
        os.path.dirname(db_path),
        exist_ok=True
    )

    conn = sqlite3.connect(db_path)

    conn.row_factory = sqlite3.Row

    return conn, 'sqlite'


def init_db():
    """
    Initializes the SAMVIT database schema and ensures all verified
    Indian government citizen welfare schemes, default users,
    sample applications, notifications, and reminders are seeded.
    """

    conn, db_type = get_db_connection()
    cursor = conn.cursor()

    if db_type == 'sqlite':
        schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
        if os.path.exists(schema_path):
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            import re
            clean_sql = []
            for line in schema_sql.splitlines():
                l_strip = line.strip().upper()
                if l_strip.startswith("CREATE DATABASE") or l_strip.startswith("USE "):
                    continue
                clean_sql.append(line)
            sql_text = "\n".join(clean_sql)
            sql_text = sql_text.replace("ENGINE=InnoDB", "").replace("DEFAULT CHARSET=utf8", "")
            sql_text = re.sub(r"\bINT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY\b", "INTEGER PRIMARY KEY AUTOINCREMENT", sql_text, flags=re.IGNORECASE)
            sql_text = re.sub(r"ENUM\([^)]+\)", "TEXT", sql_text, flags=re.IGNORECASE)
            sql_text = re.sub(r"\bCREATE\s+INDEX\b", "CREATE INDEX IF NOT EXISTS", sql_text, flags=re.IGNORECASE)
            cursor.executescript(sql_text)
            conn.commit()

    conn.close()

    try:
        from database.seed_citizen_schemes import CITIZEN_SCHEMES, DEMO_USERS

        # Ensure official_url, state, and level columns exist in schemes table
        try:
            execute_db("ALTER TABLE schemes ADD COLUMN official_url TEXT")
        except Exception:
            pass
        try:
            execute_db("ALTER TABLE schemes ADD COLUMN state TEXT DEFAULT 'All India'")
        except Exception:
            pass
        try:
            execute_db("ALTER TABLE schemes ADD COLUMN level TEXT DEFAULT 'Central'")
        except Exception:
            pass

        for s in CITIZEN_SCHEMES:
            off_url = s.get('official_url') or 'https://www.myscheme.gov.in/schemes'
            s_state = s.get('state') or 'All India'
            s_level = s.get('level') or 'Central'
            row = query_db("SELECT id FROM schemes WHERE code = ?", (s['code'],), one=True)
            if not row:
                execute_db('''
                INSERT INTO schemes (
                    code, title, ministry, category, benefit_amount, benefit_type,
                    eligibility_min_age, eligibility_max_age, eligibility_max_income,
                    gender_target, target_category, target_occupation,
                    description, benefits_summary, documents_required, deadline, status, official_url,
                    state, level
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    s['code'], s['title'], s['ministry'], s['category'],
                    s['benefit_amount'], s['benefit_type'],
                    s['eligibility_min_age'], s['eligibility_max_age'], s['eligibility_max_income'],
                    s['gender_target'], s['target_category'], s['target_occupation'],
                    s['description'], s['benefits_summary'], s['documents_required'],
                    s['deadline'], s['status'], off_url, s_state, s_level
                ))
            else:
                execute_db('''
                UPDATE schemes SET
                    title = ?, ministry = ?, category = ?, benefit_amount = ?, benefit_type = ?,
                    eligibility_min_age = ?, eligibility_max_age = ?, eligibility_max_income = ?,
                    gender_target = ?, target_category = ?, target_occupation = ?,
                    description = ?, benefits_summary = ?, documents_required = ?, deadline = ?, status = ?,
                    official_url = ?,
                    state = ?, level = ?
                WHERE code = ?
                ''', (
                    s['title'], s['ministry'], s['category'],
                    s['benefit_amount'], s['benefit_type'],
                    s['eligibility_min_age'], s['eligibility_max_age'], s['eligibility_max_income'],
                    s['gender_target'], s['target_category'], s['target_occupation'],
                    s['description'], s['benefits_summary'], s['documents_required'],
                    s['deadline'], s['status'], off_url, s_state, s_level, s['code']
                ))

        u_cnt = query_db("SELECT COUNT(*) as cnt FROM users", one=True)
        if not u_cnt or u_cnt['cnt'] == 0:
            for u in DEMO_USERS:
                try:
                    execute_db('''
                    INSERT INTO users (
                        id, aadhaar_no, full_name, email, mobile, password_hash, role,
                        dob, gender, category, income_annual, occupation, state, district,
                        dbt_bank_account, ifsc_code, bank_name
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', u)
                except Exception:
                    pass

        a_cnt = query_db("SELECT COUNT(*) as cnt FROM applications", one=True)
        if not a_cnt or a_cnt['cnt'] == 0:
            sample_apps = [
                ('SMV-2026-10928', 2, 1, 'disbursed', '2026-01-15 10:30:00', 6000.00),
                ('SMV-2026-28194', 3, 29, 'approved', '2026-02-20 14:15:00', 500000.00),
                ('SMV-2026-37482', 4, 8, 'under_review', '2026-03-01 09:45:00', 0.00),
                ('SMV-2026-45109', 2, 2, 'approved', '2026-03-12 11:20:00', 250000.00),
                ('SMV-2026-52318', 3, 6, 'disbursed', '2026-04-05 16:30:00', 130000.00),
            ]
            for sa in sample_apps:
                try:
                    execute_db('''
                    INSERT INTO applications (application_ref, user_id, scheme_id, status, applied_date, disbursed_amount)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ''', sa)
                except Exception:
                    pass

        n_cnt = query_db("SELECT COUNT(*) as cnt FROM notifications", one=True)
        if not n_cnt or n_cnt['cnt'] == 0:
            sample_notifs = [
                (2, 'DBT Payment Disbursed', 'Rs. 2,000 has been credited to your HDFC Bank account under PM-KISAN. Ref: DBT-RBI-90182746352', 'success', 0),
                (3, 'MUDRA Loan Approved', 'Your application SMV-2026-28194 for PM-MUDRA Yojana has been approved by the Nodal Officer.', 'success', 0),
                (4, 'Application Under Review', 'Your Ayushman Bharat application SMV-2026-37482 is currently under review by District Health Office.', 'info', 0),
                (2, 'Crop Insurance Active', 'Your PMFBY coverage for Kharif Season is active.', 'success', 1),
            ]
            for sn in sample_notifs:
                try:
                    execute_db('''
                    INSERT INTO notifications (user_id, title, message, type, is_read)
                    VALUES (?, ?, ?, ?, ?)
                    ''', sn)
                except Exception:
                    pass

        r_cnt = query_db("SELECT COUNT(*) as cnt FROM reminders", one=True)
        if not r_cnt or r_cnt['cnt'] == 0:
            sample_reminders = [
                (2, 'Next PM-KISAN Installment', '2026-10-01', 'disbursement', 'Expected 2nd installment of Rs. 2,000 for FY 2026-27.'),
                (3, 'Submit Income Renewal Certificate', '2026-08-30', 'document_renewal', 'Upload updated annual family income certificate.'),
                (2, 'PMSBY Annual Renewal', '2026-05-31', 'renewal', 'Renew Pradhan Mantri Suraksha Bima Yojana cover before annual renewal date.'),
                (4, 'Ayushman Card e-KYC Verification', '2026-09-15', 'document_renewal', 'Verify family Aadhaar biometric link for Ayushman Bharat.')
            ]
            for sr in sample_reminders:
                try:
                    execute_db('''
                    INSERT INTO reminders (user_id, title, due_date, reminder_type, description)
                    VALUES (?, ?, ?, ?, ?)
                    ''', sr)
                except Exception:
                    pass

        g_cnt = query_db("SELECT COUNT(*) as cnt FROM grievances", one=True)
        if not g_cnt or g_cnt['cnt'] == 0:
            execute_db('''
            INSERT INTO grievances (ticket_no, user_id, application_id, subject, description, status, response)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', ('GRV-2026-1092', 2, 1, 'Delay in e-KYC status update', 'My land record update was showing pending for 3 days.', 'resolved', 'e-KYC verified manually by District Revenue Inspector on June 4th.'))

        print("[SUCCESS] SAMVIT all-citizen welfare schemes database initialized successfully.")

    except Exception as e:
        print(f"[WARNING] Could not run seed_citizen_schemes: {e}")


def query_db(query, args=(), one=False):
    """
    Executes SELECT queries and returns dictionary records.
    """

    conn, db_type = get_db_connection()

    cursor = conn.cursor()

    # PostgreSQL uses %s instead of ?
    if db_type in ("postgres", "mysql"):
        query = query.replace("?", "%s")

    cursor.execute(query, args)

    if db_type == "sqlite":

        rv = [
            dict(row)
            for row in cursor.fetchall()
        ]

    else:

        columns = (
            [col[0] for col in cursor.description]
            if cursor.description
            else []
        )

        rv = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    conn.close()

    return (
        rv[0] if rv else None
    ) if one else rv


def execute_db(query, args=()):
    """
    Executes INSERT, UPDATE, and DELETE queries.
    """

    conn, db_type = get_db_connection()

    cursor = conn.cursor()

    # PostgreSQL uses %s instead of ?
    if db_type in ("postgres", "mysql"):
        query = query.replace("?", "%s")

    is_insert = query.strip().upper().startswith("INSERT")

    # PostgreSQL needs RETURNING id to obtain inserted ID
    if (
        db_type == "postgres"
        and is_insert
        and "RETURNING" not in query.upper()
    ):
        query += " RETURNING id"

    cursor.execute(query, args)

    last_id = None

    if db_type == "postgres":

        if is_insert:
            try:
                row = cursor.fetchone()

                if row:
                    last_id = row[0]

            except Exception:
                pass

        conn.commit()

    else:

        conn.commit()

        last_id = getattr(
            cursor,
            'lastrowid',
            None
        )

    conn.close()

    return last_id