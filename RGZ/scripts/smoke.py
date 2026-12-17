import json
import time
from urllib.request import Request, urlopen

BASE = 'http://127.0.0.1:8000'


def request(path, data=None):
    headers = {'Content-Type': 'application/json', 'X-Role': 'applicant', 'X-Actor': 'CI'}
    with urlopen(Request(BASE + path, data=None if data is None else json.dumps(data).encode(), headers=headers), timeout=5) as response:
        return response.status, json.load(response)


def main():
    for _ in range(60):
        try:
            status, health = request('/health')
            if status == 200 and health['db'] == 'ok':
                break
        except OSError:
            time.sleep(2)
    else:
        raise RuntimeError('Health check failed')
    status, item = request('/api/v1/applications', {'full_name': 'CI Student', 'email': 'ci@example.org', 'program': 'BI', 'exam_score': 200, 'documents_complete': True, 'consent': True})
    assert status == 201
    status, item = request(f"/api/v1/applications/{item['id']}/actions/submit", {})
    assert status == 200 and item['status'] == 'submitted'
    print('Smoke test passed')


if __name__ == '__main__':
    main()
