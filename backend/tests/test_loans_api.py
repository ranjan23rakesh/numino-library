from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _book(client: TestClient, copies: int = 1, isbn: str = "1000000000001") -> dict:
    r = client.post(
        "/api/v1/books",
        json={"title": "Book", "author": "Auth", "isbn": isbn, "total_copies": copies},
    )
    assert r.status_code == 201, r.text
    return r.json()


def _member(client: TestClient, email: str = "m@example.com") -> dict:
    r = client.post("/api/v1/members", json={"name": "M", "email": email})
    assert r.status_code == 201, r.text
    return r.json()


def test_borrow_happy_path(client: TestClient) -> None:
    book = _book(client)
    member = _member(client)

    r = client.post(
        "/api/v1/loans", json={"book_id": book["id"], "member_id": member["id"]}
    )
    assert r.status_code == 201, r.text
    loan = r.json()
    assert loan["status"] == "active"
    assert loan["is_overdue"] is False

    r = client.get(f"/api/v1/books/{book['id']}")
    assert r.json()["available_copies"] == 0


def test_borrow_no_copies_returns_409(client: TestClient) -> None:
    book = _book(client, copies=1)
    m1 = _member(client, email="a@example.com")
    m2 = _member(client, email="b@example.com")

    r = client.post("/api/v1/loans", json={"book_id": book["id"], "member_id": m1["id"]})
    assert r.status_code == 201

    r = client.post("/api/v1/loans", json={"book_id": book["id"], "member_id": m2["id"]})
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "book_unavailable"


def test_borrow_inactive_member_returns_409(client: TestClient) -> None:
    book = _book(client)
    member = _member(client, email="inactive@example.com")
    client.patch(f"/api/v1/members/{member['id']}", json={"status": "suspended"})

    r = client.post("/api/v1/loans", json={"book_id": book["id"], "member_id": member["id"]})
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "member_inactive"


def test_return_happy_path(client: TestClient) -> None:
    book = _book(client)
    member = _member(client)
    r = client.post(
        "/api/v1/loans", json={"book_id": book["id"], "member_id": member["id"]}
    )
    loan = r.json()

    r = client.patch(f"/api/v1/loans/{loan['id']}/return")
    assert r.status_code == 200
    returned = r.json()
    assert returned["status"] == "returned"
    assert returned["returned_at"] is not None

    r = client.get(f"/api/v1/books/{book['id']}")
    assert r.json()["available_copies"] == 1


def test_double_return_returns_409(client: TestClient) -> None:
    book = _book(client)
    member = _member(client)
    loan = client.post(
        "/api/v1/loans", json={"book_id": book["id"], "member_id": member["id"]}
    ).json()
    client.patch(f"/api/v1/loans/{loan['id']}/return")

    r = client.patch(f"/api/v1/loans/{loan['id']}/return")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "loan_already_returned"


def test_overdue_loan_flag_and_filter(client: TestClient) -> None:
    book = _book(client)
    member = _member(client)
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    r = client.post(
        "/api/v1/loans",
        json={"book_id": book["id"], "member_id": member["id"], "due_at": past},
    )
    assert r.status_code == 201
    assert r.json()["is_overdue"] is True

    r = client.get("/api/v1/loans", params={"overdue": True})
    assert r.status_code == 200
    assert r.json()["total"] == 1


def test_member_loans_subresource(client: TestClient) -> None:
    book = _book(client, copies=2)
    member = _member(client)
    client.post("/api/v1/loans", json={"book_id": book["id"], "member_id": member["id"]})

    r = client.get(f"/api/v1/members/{member['id']}/loans", params={"status": "active"})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert body["items"][0]["member_id"] == member["id"]
