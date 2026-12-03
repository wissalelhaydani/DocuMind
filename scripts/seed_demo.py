import argparse
import secrets
from getpass import getpass
from io import BytesIO

from sqlalchemy import select
from werkzeug.security import generate_password_hash

from app import create_app
from app.models import User, db
from evaluation.corpus import ROOT

EMAIL = "demo@documind.example"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--account-only", action="store_true")
    args = parser.parse_args()
    app = create_app()
    with app.app_context():
        user = db.session.scalar(select(User).where(User.email == EMAIL))
        if user:
            if args.account_only:
                print(f"{EMAIL} already exists. The original password is required.")
                return
            password = getpass("Existing demo password: ")
        else:
            password = secrets.token_urlsafe(18)
            db.session.add(User(email=EMAIL, password=generate_password_hash(password), role="ADMIN"))
            db.session.commit()
            print(f"Local demo account: {EMAIL}\nPassword: {password}")
    if args.account_only:
        return
    client = app.test_client()
    token = client.get("/api/v1/auth/session").json["csrf"]
    login = client.post("/api/v1/auth/login", headers={"X-CSRF-Token": token},
                        json={"email": EMAIL, "password": password})
    if login.status_code != 200:
        raise SystemExit("Could not sign in to the demo account.")
    headers = {"X-CSRF-Token": login.json["csrf"]}
    collection = next((c for c in client.get("/api/v1/collections").json if c["name"] == "Northline Systems"), None)
    if collection is None:
        collection = client.post("/api/v1/collections", headers=headers, json={"name": "Northline Systems"}).json
    failures = []
    for path in sorted((ROOT / "data" / "demo_documents").iterdir()):
        if path.suffix not in {".txt", ".md", ".docx", ".pdf"}:
            continue
        response = client.post("/api/v1/documents/upload", headers=headers, data={
            "files": (BytesIO(path.read_bytes()), path.name), "collection_id": str(collection["id"]),
            "category": "Fictional policies", "tags": "demo,Northline",
        })
        result = response.json
        if response.status_code == 201:
            status = result["documents"][0]["status"]
        else:
            status = result.get("error", {}).get("message") or result["errors"][0]["message"]
        print(f"{path.name}: {status}")
        if status not in {"Indexed", "Duplicate document."}:
            failures.append(path.name)
    if failures:
        raise SystemExit(f"Indexing failed for {len(failures)} documents. Inspect the application before retrying.")


if __name__ == "__main__":
    main()
