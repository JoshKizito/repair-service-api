"""
Test 1: Full happy-path workflow from creation to completion.
Covers: create → assign → take → complete, plus filtering.
"""
import pytest


REQUEST_PAYLOAD = {
    "client_name": "Alice Smith",
    "phone": "+49-123-456789",
    "address": "Hauptstr. 1, Frankfurt",
    "problem_text": "Washing machine not spinning",
}


def test_full_workflow(client, dispatcher_headers, master_headers):
    # --- Dispatcher creates a request ---
    resp = client.post("/dispatcher/requests", json=REQUEST_PAYLOAD, headers=dispatcher_headers)
    assert resp.status_code == 201
    req = resp.json()
    assert req["status"] == "new"
    assert req["assigned_to"] is None
    request_id = req["id"]

    # --- Dispatcher lists requests ---
    resp = client.get("/dispatcher/requests", headers=dispatcher_headers)
    assert resp.status_code == 200
    ids = [r["id"] for r in resp.json()]
    assert request_id in ids

    # --- Dispatcher filters by status=new ---
    resp = client.get("/dispatcher/requests?status=new", headers=dispatcher_headers)
    assert resp.status_code == 200
    assert all(r["status"] == "new" for r in resp.json())

    # --- Determine master1's user id ---
    token_resp = client.post("/auth/token", json={"username": "master1", "password": "master123"})
    # We need the master's id; fetch from the token payload
    import jwt as pyjwt
    token = token_resp.json()["access_token"]
    payload = pyjwt.decode(token, options={"verify_signature": False})
    master_id = int(payload["sub"])

    # --- Dispatcher assigns master ---
    resp = client.patch(
        f"/dispatcher/requests/{request_id}/assign",
        json={"master_id": master_id},
        headers=dispatcher_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "assigned"
    assert resp.json()["assigned_to"] == master_id

    # --- Master sees their requests ---
    resp = client.get("/master/requests", headers=master_headers)
    assert resp.status_code == 200
    assert any(r["id"] == request_id for r in resp.json())

    # --- Master takes to work ---
    resp = client.patch(f"/master/requests/{request_id}/take", headers=master_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "in_progress"

    # --- Master completes ---
    resp = client.patch(f"/master/requests/{request_id}/complete", headers=master_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"


def test_cancel_request(client, dispatcher_headers):
    resp = client.post("/dispatcher/requests", json=REQUEST_PAYLOAD, headers=dispatcher_headers)
    request_id = resp.json()["id"]

    resp = client.patch(f"/dispatcher/requests/{request_id}/cancel", headers=dispatcher_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "canceled"

    # Cannot cancel again
    resp = client.patch(f"/dispatcher/requests/{request_id}/cancel", headers=dispatcher_headers)
    assert resp.status_code == 409


def test_unauthorized_access(client):
    resp = client.get("/dispatcher/requests")
    assert resp.status_code == 401


def test_wrong_role(client, master_headers):
    resp = client.post("/dispatcher/requests", json=REQUEST_PAYLOAD, headers=master_headers)
    assert resp.status_code == 403
