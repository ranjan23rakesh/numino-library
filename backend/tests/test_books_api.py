from fastapi.testclient import TestClient


def _make_book(client: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Test Book",
        "author": "Test Author",
        "isbn": "9999999999999",
        "published_year": 2020,
        "total_copies": 2,
    }
    payload.update(overrides)
    r = client.post("/api/v1/books", json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_and_get_book(client: TestClient) -> None:
    book = _make_book(client)
    assert book["id"] > 0
    assert book["title"] == "Test Book"
    assert book["available_copies"] == 2

    r = client.get(f"/api/v1/books/{book['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == book["id"]


def test_list_books_and_search(client: TestClient) -> None:
    _make_book(client, title="Alpha", isbn="1111111111111")
    _make_book(client, title="Beta", isbn="2222222222222")

    r = client.get("/api/v1/books")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2

    r = client.get("/api/v1/books", params={"q": "Alpha"})
    assert r.status_code == 200
    assert r.json()["total"] == 1


def test_update_book(client: TestClient) -> None:
    book = _make_book(client, total_copies=1)
    r = client.patch(f"/api/v1/books/{book['id']}", json={"title": "Updated", "total_copies": 5})
    assert r.status_code == 200
    body = r.json()
    assert body["title"] == "Updated"
    assert body["total_copies"] == 5
    assert body["available_copies"] == 5


def test_get_missing_book_returns_404(client: TestClient) -> None:
    r = client.get("/api/v1/books/999999")
    assert r.status_code == 404


def test_duplicate_isbn_returns_409(client: TestClient) -> None:
    _make_book(client, isbn="5555555555555")
    r = client.post(
        "/api/v1/books",
        json={"title": "Dup", "author": "X", "isbn": "5555555555555", "total_copies": 1},
    )
    assert r.status_code == 409


def test_delete_book(client: TestClient) -> None:
    book = _make_book(client)
    r = client.delete(f"/api/v1/books/{book['id']}")
    assert r.status_code == 204
    r = client.get(f"/api/v1/books/{book['id']}")
    assert r.status_code == 404
