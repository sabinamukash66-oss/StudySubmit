"""Record real HTTP responses from a local seeded instance and isolated DB operations."""
import argparse
import json
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import requests
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.database.db import make_engine
from app.database.models import Group, now
from scripts.seed import DEMO_PASSWORD, seed

P = Path("reports/lab8")


def api_checks(host):
    http = requests.Session()
    response = http.post(host + "/auth/login", json={"email": "teacher@study.local", "password": DEMO_PASSWORD}, timeout=10)
    response.raise_for_status()
    http.headers["Authorization"] = "Bearer " + response.json()["access_token"]
    rows = []

    def check(method, endpoint, expected, request=None, *, authorized=True, malformed=False):
        sender = http if authorized else requests
        extra = {"data": request, "headers": {"Content-Type": "application/json"}} if malformed else {"json": request}
        response = sender.request(method, host + endpoint, timeout=10, **extra)
        actual = response.status_code
        body = response.json() if response.content else None
        rows.append({"method": method, "endpoint": endpoint, "request": request, "expected": expected,
                     "actual": actual, "response": body, "result": "PASS" if expected == actual else "FAIL",
                     "conclusion": "Келісімшарт сақталды" if expected == actual else "Күй коды келісімшартқа сәйкес емес"})
        return body

    check("GET", "/items", 200)
    title = f"HTTP integration {uuid4().hex[:8]}"
    payload = {"title": title, "description": "Integration test of assignment CRUD", "group_id": 1,
               "subject_id": 1, "deadline": (now() + timedelta(days=15)).isoformat()}
    created = check("POST", "/items", 201, payload)
    if isinstance(created, dict) and "id" in created:
        path = f"/assignments/{created['id']}"
        updated = check("PUT", path, 200, {**payload, "title": f"{title} updated"})
        if not isinstance(updated, dict) or updated.get("title") != f"{title} updated":
            rows[-1].update(result="FAIL", conclusion="Өзгертілген атау жауапта жоқ")
        check("DELETE", path, 204)
        check("GET", path, 404)
    check("POST", "/items", 422, {**payload, "title": ""})
    check("POST", "/items", 422, {})
    check("POST", "/items", 400, '{"title":', malformed=True)
    check("GET", "/items", 401, authorized=False)
    http.delete(host + "/auth/session", timeout=10).raise_for_status()
    return rows


def db_checks(path):
    seed(path)
    engine = make_engine(path)
    rows = []
    with Session(engine) as session:
        def group_names():
            return session.exec(select(Group.name).order_by(Group.name)).all()

        def log(operation, before, after, success):
            rows.append({"operation": operation, "before": before, "after": after, "result": "PASS" if success else "FAIL"})

        connection = session.exec(text("SELECT 1")).scalar()
        log("CONNECT", None, connection, connection == 1)
        original = group_names()
        entry = Group(name="Integration")
        session.add(entry)
        session.flush()
        inserted = group_names()
        log("INSERT", original, inserted, "Integration" in inserted)
        session.commit()
        committed = group_names()
        log("COMMIT", inserted, committed, committed == inserted)
        log("SELECT", None, committed, len(committed) == len(original) + 1)
        entry.name = "Integration updated"
        session.commit()
        updated = group_names()
        log("UPDATE", committed, updated, "Integration updated" in updated and "Integration" not in updated)
        session.delete(entry)
        session.commit()
        before = group_names()
        log("DELETE", updated, before, before == original)
        session.add(Group(name="Pending"))
        session.flush()
        during = group_names()
        session.add(Group())
        try:
            session.flush()
        except IntegrityError:
            session.rollback()
            after = group_names()
            log("NOT NULL / ROLLBACK", {"original": before, "pending": during}, after, before == after)
        else:
            session.rollback()
            log("NOT NULL / ROLLBACK", before, group_names(), False)
    engine.dispose()
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="http://127.0.0.1:8000", choices=["http://127.0.0.1:8000", "http://127.0.0.1:18000"])
    parser.add_argument("--api-report", default=str(P / "api.json"))
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        database = db_checks(Path(temp) / "integration.sqlite")
    Path(P / "database.json").write_text(json.dumps(database, indent=2, ensure_ascii=False))
    api = api_checks(args.host)
    Path(args.api_report).write_text(json.dumps(api, indent=2, ensure_ascii=False))
    for name, rows in (("HTTP", api), ("Database", database)):
        print(f"{name}: {sum(row['result'] == 'PASS' for row in rows)}/{len(rows)} PASS")
    raise SystemExit(int(any(row["result"] != "PASS" for row in api + database)))


if __name__ == "__main__":
    main()
