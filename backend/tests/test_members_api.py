from fastapi.testclient import TestClient


def _make_member(client: TestClient, **overrides: object) -> dict:
    payload = {
        "name": "Alice",
        "email": "alice@example.com",
        "phone": "+1-555-0000",
    }
    payload.update(overrides)
    r = client.post("/api/v1/members", json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_and_get_member(client: TestClient) -> None:
    member = _make_member(client)
    assert member["id"] > 0
    assert member["email"] == "alice@example.com"
    assert member["status"] == "active"

    r = client.get(f"/api/v1/members/{member['id']}")
    assert r.status_code == 200


def test_duplicate_email_returns_409(client: TestClient) -> None:
    _make_member(client, email="dup@example.com")
    r = client.post(
        "/api/v1/members", json={"name": "X", "email": "dup@example.com"}
    )
    assert r.status_code == 409


def test_update_member_status(client: TestClient) -> None:
    member = _make_member(client, email="suspend@example.com")
    r = client.patch(f"/api/v1/members/{member['id']}", json={"status": "suspended"})
    assert r.status_code == 200
    assert r.json()["status"] == "suspended"


def test_list_members_filter_by_status(client: TestClient) -> None:
    _make_member(client, email="a@example.com")
    b = _make_member(client, email="b@example.com")
    client.patch(f"/api/v1/members/{b['id']}", json={"status": "inactive"})

    r = client.get("/api/v1/members", params={"status": "active"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
