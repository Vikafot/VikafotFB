import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
ROOT = '/api/v1/applications'


def headers(role='applicant'):
    return {'X-Role': role, 'X-Actor': 'Tester'}


def create(score=200, complete=True, consent=True):
    response = client.post(ROOT, headers=headers(), json={'full_name': 'Test Student', 'email': 'student@example.org', 'program': 'Business Informatics', 'exam_score': score, 'documents_complete': complete, 'consent': consent})
    assert response.status_code == 201, response.text
    return response.json()


def act(item, action, role='applicant', **data):
    return client.post(f"{ROOT}/{item['id']}/actions/{action}", headers=headers(role), json=data)


def checks(item):
    for action, role in [('submit', 'applicant'), ('start_check', 'secretary'), ('check_documents', 'secretary'), ('check_scores', 'secretary'), ('join_checks', 'system')]:
        response = act(item, action, role)
        assert response.status_code == 200, response.text
    return response.json()


def test_create():
    item = create()
    assert item['status'] == 'draft'
    assert client.get(f"{ROOT}/{item['id']}").json()['id'] == item['id']


def test_submit():
    assert act(create(), 'submit').json()['status'] == 'submitted'


def test_invalid_action():
    assert act(create(), 'admit', 'commission').status_code == 409


def test_wrong_role():
    assert act(create(), 'submit', 'secretary').status_code == 403


def test_condition():
    assert act(create(consent=False), 'submit').status_code == 422


def test_health():
    assert client.get('/health').json() == {'status': 'ok', 'db': 'ok'}


def test_history():
    item = create()
    act(item, 'submit')
    history = client.get(f"{ROOT}/{item['id']}/history").json()
    assert [row['action'] for row in history] == ['create', 'submit']
    assert history[0]['from_status'] is None


def test_admission():
    item = checks(create())
    assert item['status'] == 'commission'
    assert act(item, 'admit', 'commission').json()['status'] == 'admitted'
    assert act(item, 'cancel').status_code == 409


def test_revision():
    item = checks(create(complete=False))
    assert item['status'] == 'revision'
    assert act(item, 'edit', documents_complete=True).status_code == 200
    assert act(item, 'resubmit').json()['status'] == 'submitted'


@pytest.mark.parametrize('score', [100, 160])
def test_rejection(score):
    item = checks(create(score=score))
    if score == 160:
        item = act(item, 'reject', 'commission').json()
    assert item['status'] == 'rejected'


def test_expiration():
    item = checks(create(complete=False))
    assert act(item, 'expire', 'system').json()['status'] == 'expired'


def test_parallel_join():
    item = create()
    act(item, 'submit')
    act(item, 'start_check', 'secretary')
    act(item, 'check_scores', 'secretary')
    assert act(item, 'join_checks', 'system').status_code == 422
    assert act(item, 'check_documents', 'secretary').status_code == 200
    assert act(item, 'join_checks', 'system').json()['status'] == 'commission'


def test_list():
    item = create()
    result = client.get(ROOT, params={'status': 'draft', 'program': item['program'], 'limit': 100}).json()
    assert result['total'] >= 1
    assert all(row['status'] == 'draft' for row in result['items'])


def test_not_found():
    assert client.get(ROOT + '/00000000-0000-0000-0000-000000000000').status_code == 404
