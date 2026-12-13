import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app
from database.db import init_db

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test-secret-key'
    with app.test_client() as client:
        with app.app_context():
            init_db()
        yield client


def test_chatbot_reset(client):
    """Test chatbot reset endpoint ('Start New Chat')."""
    rv = client.post('/chatbot/reset')
    assert rv.status_code == 200
    data = rv.get_json()
    assert 'reply' in data
    assert 'SAKSHAM Scheme Advisor' in data['reply']
    assert len(data.get('quick_actions', [])) == 6


def test_chatbot_quick_actions(client):
    """Test quick action triggers in chatbot with reset between actions."""
    # Find Scheme quick action
    client.post('/chatbot/reset')
    rv1 = client.post('/chatbot/query', json={'message': 'find_scheme'})
    assert rv1.status_code == 200
    data1 = rv1.get_json()
    assert 'looking for' in data1['reply'].lower()
    assert 'options' in data1

    # Check Eligibility quick action
    client.post('/chatbot/reset')
    rv2 = client.post('/chatbot/query', json={'message': 'check_eligibility'})
    assert rv2.status_code == 200
    data2 = rv2.get_json()
    assert 'eligibility' in data2['reply'].lower()

    # Calculate EMI quick action
    client.post('/chatbot/reset')
    rv3 = client.post('/chatbot/query', json={'message': 'calculate_emi'})
    assert rv3.status_code == 200
    data3 = rv3.get_json()
    assert 'emi' in data3['reply'].lower()

    # Find Channel Partner quick action
    client.post('/chatbot/reset')
    rv4 = client.post('/chatbot/query', json={'message': 'find_partner'})
    assert rv4.status_code == 200
    data4 = rv4.get_json()
    assert 'partner' in data4['reply'].lower() or 'bank' in data4['reply'].lower()


def test_chatbot_wizard_flow(client):
    """Test full step-by-step scheme finding wizard flow (5 steps)."""
    client.post('/chatbot/reset')

    # Step 1: Start find_scheme
    rv1 = client.post('/chatbot/query', json={'message': 'find_scheme'})
    data1 = rv1.get_json()
    assert data1['step'] == 1

    # Step 2: Answer Purpose -> Ask Income
    rv2 = client.post('/chatbot/query', json={'message': 'Business Expansion'})
    data2 = rv2.get_json()
    assert data2['step'] == 2

    # Step 3: Answer Annual Income -> Ask Project Cost
    rv3 = client.post('/chatbot/query', json={'message': '₹2,50,000'})
    data3 = rv3.get_json()
    assert data3['step'] == 3

    # Step 4: Answer Project Cost -> Ask Category
    rv4 = client.post('/chatbot/query', json={'message': '500000'})
    data4 = rv4.get_json()
    assert data4['step'] == 4

    # Step 5: Answer Category -> Ask State
    rv5 = client.post('/chatbot/query', json={'message': 'SC'})
    data5 = rv5.get_json()
    assert data5['step'] == 5

    # Step 5 Completion: Answer State -> Evaluates & Formats Matches
    rv6 = client.post('/chatbot/query', json={'message': 'Maharashtra'})
    data6 = rv6.get_json()
    assert data6.get('flow') is None
    assert 'Match' in data6['reply'] or 'found' in data6['reply'].lower()
    assert 'SAKSHAM provides' in data6['reply'] or 'eligibility' in data6['reply'].lower()


def test_chatbot_financial_tools_query(client):
    """Test querying available financial tools."""
    client.post('/chatbot/reset')
    rv = client.post('/chatbot/query', json={'message': 'what are the financial tools'})
    assert rv.status_code == 200
    data = rv.get_json()
    assert 'Financial Tools' in data['reply'] or 'Calculator' in data['reply'] or 'calculator' in data['reply'].lower() or 'schemes' in data['reply'].lower()
    assert 'buttons' in data
    assert len(data['buttons']) >= 3


def test_chatbot_natural_language_query(client):
    """Test natural language queries (English, Hindi, Hinglish)."""
    client.post('/chatbot/reset')
    rv = client.post('/chatbot/query', json={'message': 'Mujhe 5 lakh ka business loan chahiye SC category for female'})
    assert rv.status_code == 200
    data = rv.get_json()
    assert 'Match' in data['reply'] or 'found' in data['reply'].lower() or 'scheme' in data['reply'].lower() or 'lakh' in data['reply'].lower()


def test_chatbot_document_checklist(client):
    """Test document requirements query and selection."""
    client.post('/chatbot/reset')
    rv1 = client.post('/chatbot/query', json={'message': 'required_docs'})
    assert rv1.status_code == 200
    data1 = rv1.get_json()
    assert 'document' in data1['reply'].lower()
    assert 'options' in data1

    # Select document for scheme docs_1
    rv2 = client.post('/chatbot/query', json={'message': 'docs_1'})
    assert rv2.status_code == 200
    data2 = rv2.get_json()
    assert 'Aadhaar' in data2['reply'] or 'PAN' in data2['reply'] or 'Document' in data2['reply']
