"""
Test 2: Concurrent "take to work" — only one request must succeed with HTTP 200,
the other must receive HTTP 409 Conflict.

Strategy:
  - Create and assign a request.
  - Fire two concurrent PATCH /master/requests/{id}/take via ThreadPoolExecutor.
  - Assert exactly one 200 and exactly one 409.
"""
import pytest
from concurrent.futures import ThreadPoolExecutor, as_completed


REQUEST_PAYLOAD = {
    "client_name": "Bob Jones",
    "phone": "+49-987-654321",
    "address": "Bahnhofstr. 5, Berlin",
    "problem_text": "Dishwasher leaking",
}


def test_concurrent_take_to_work(client, dispatcher_headers, master_headers):
    """Exactly one concurrent take succeeds; the other is rejected with 409."""
    # Create a request
    resp = client.post("/dispatcher/requests", json=REQUEST_PAYLOAD, headers=dispatcher_headers)
    assert resp.status_code == 201
    request_id = resp.json()["id"]

    # Determine master1's id from token
    import jwt as pyjwt
    token_resp = client.post("/auth/token", json={"username": "master1", "password": "master123"})
    token = token_resp.json()["access_token"]
    payload = pyjwt.decode(token, options={"verify_signature": False})
    master_id = int(payload["sub"])

    # Assign to master1
    resp = client.patch(
        f"/dispatcher/requests/{request_id}/assign",
        json={"master_id": master_id},
        headers=dispatcher_headers,
    )
    assert resp.status_code == 200

    # Fire two concurrent requests
    def take():
        return client.patch(f"/master/requests/{request_id}/take", headers=master_headers)

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(take) for _ in range(2)]
        results = [f.result() for f in as_completed(futures)]

    status_codes = sorted([r.status_code for r in results])
    assert status_codes == [200, 409], (
        f"Expected [200, 409] but got {status_codes}. "
        "Race condition handling is broken."
    )

    # Verify DB state: request is in_progress
    resp = client.get("/dispatcher/requests", headers=dispatcher_headers)
    db_req = next(r for r in resp.json() if r["id"] == request_id)
    assert db_req["status"] == "in_progress"


def test_concurrent_take_to_work_high_contention(client, dispatcher_headers, master_headers):
    """
    High-contention test: 5 concurrent threads attempt to take the same request.
    Exactly one must succeed; the rest must get 409.
    """
    resp = client.post("/dispatcher/requests", json=REQUEST_PAYLOAD, headers=dispatcher_headers)
    assert resp.status_code == 201
    request_id = resp.json()["id"]

    import jwt as pyjwt
    token_resp = client.post("/auth/token", json={"username": "master1", "password": "master123"})
    token = token_resp.json()["access_token"]
    payload = pyjwt.decode(token, options={"verify_signature": False})
    master_id = int(payload["sub"])

    resp = client.patch(
        f"/dispatcher/requests/{request_id}/assign",
        json={"master_id": master_id},
        headers=dispatcher_headers,
    )
    assert resp.status_code == 200

    def take():
        return client.patch(f"/master/requests/{request_id}/take", headers=master_headers)

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(take) for _ in range(5)]
        results = [f.result() for f in as_completed(futures)]

    status_codes = [r.status_code for r in results]
    successes = status_codes.count(200)
    conflicts = status_codes.count(409)

    assert successes == 1, f"Expected exactly 1 success, got {successes}"
    assert conflicts == 4, f"Expected exactly 4 conflicts, got {conflicts}"
