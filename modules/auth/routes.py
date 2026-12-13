from flask import Blueprint, redirect, url_for, flash, session

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    flash("Public access is enabled for SAKSHAM. No login required.", "info")
    return redirect(url_for('index'))

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    flash("Public access is enabled for SAKSHAM. Registration is not required.", "info")
    return redirect(url_for('index'))

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for('index'))