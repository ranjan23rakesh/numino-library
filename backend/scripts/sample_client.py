"""End-to-end demo of the Library API using httpx.

Exercises the full flow:
  1. Create a book
  2. Create a member
  3. Borrow the book
  4. List the member's active loans
  5. Return the loan
  6. List the member's returned loans

Run via: `docker compose run --rm backend python -m scripts.sample_client`
       or `make sample-client`

Points at http://backend:8000 when run inside docker-compose, or override
with the API_BASE_URL env var when running from the host.
"""
import os
import sys
import uuid

import httpx

API_BASE_URL = os.getenv("API_BASE_URL", "http://backend:8000/api/v1")


def pp(label: str, obj: object) -> None:
    print(f"\n--- {label} ---")
    print(obj)


def main() -> int:
    with httpx.Client(base_url=API_BASE_URL, timeout=10.0) as client:
        # Unique ISBN / email to avoid collisions on repeated runs
        suffix = uuid.uuid4().hex[:8]

        print(f"Sample client hitting {API_BASE_URL}")

        # 1. Create a book
        r = client.post(
            "/books",
            json={
                "title": f"Demo Book {suffix}",
                "author": "Sample Client",
                "isbn": f"DEMO-{suffix}",
                "published_year": 2024,
                "total_copies": 2,
            },
        )
        r.raise_for_status()
        book = r.json()
        pp("Created book", book)

        # 2. Create a member
        r = client.post(
            "/members",
            json={
                "name": f"Demo User {suffix}",
                "email": f"demo-{suffix}@example.com",
                "phone": "+1-555-0199",
            },
        )
        r.raise_for_status()
        member = r.json()
        pp("Created member", member)

        # 3. Borrow the book
        r = client.post(
            "/loans",
            json={"book_id": book["id"], "member_id": member["id"]},
        )
        r.raise_for_status()
        loan = r.json()
        pp("Borrowed (loan created)", loan)

        # 4. List member's active loans
        r = client.get(f"/members/{member['id']}/loans", params={"status": "active"})
        r.raise_for_status()
        pp("Member's active loans", r.json())

        # 5. Return the loan
        r = client.patch(f"/loans/{loan['id']}/return")
        r.raise_for_status()
        pp("Returned loan", r.json())

        # 6. List member's returned loans
        r = client.get(f"/members/{member['id']}/loans", params={"status": "returned"})
        r.raise_for_status()
        pp("Member's returned loans", r.json())

        # 7. Attempt a double-return (expect 409)
        r = client.patch(f"/loans/{loan['id']}/return")
        print(f"\n--- Double-return attempt (expect 409) ---\nstatus={r.status_code} body={r.json()}")

        print("\nDone.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
