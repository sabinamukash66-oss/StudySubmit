"""Create evidence using the local synthetic teaching database."""
import json
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import requests

from scripts.integration import api_checks, db_checks
from scripts.seed import DEMO_PASSWORD

OUT = Path("reports/final")
HOST = "http://127.0.0.1:18000"


def save(filename, rows):
    (OUT / filename).write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
    print(f"{filename}: {sum(row['result'] == 'PASS' for row in rows)}/{len(rows)} PASS")
    return all(row["result"] == "PASS" for row in rows)


def security_checks():
    rows = []

    def check(title, method, path, expected, client=requests, **kwargs):
        response = client.request(method, HOST + path, timeout=12, **kwargs)
        body = response.json() if response.content else None
        rows.append({"Сценарий": title, "Күтілген HTTP": expected, "Нақты HTTP": response.status_code,
                     "response": body, "result": "PASS" if response.status_code == expected else "FAIL"})
        return response

    with requests.Session() as student:
        login = student.post(HOST + "/auth/login", json={"email": "student@study.local", "password": DEMO_PASSWORD}, timeout=10)
        login.raise_for_status()
        token = login.json()["access_token"]
        student.headers["Authorization"] = "Bearer " + token
        check("Бос құпиясөз", "POST", "/auth/login", 422, json={"email": "student@study.local", "password": ""})
        check("Қате логин", "POST", "/auth/login", 401, json={"email": "absent@study.local", "password": DEMO_PASSWORD})
        check("Токен жоқ", "GET", "/submissions", 401)
        check("Жарамсыз JSON", "POST", "/auth/login", 400, data="{", headers={"Content-Type": "application/json"})
        check("Студентке әкімші тізімі жабық", "GET", "/users", 403, student)
        check("Студент жұмысты тексере алмайды", "PUT", "/submissions/1/review", 403, student,
              json={"status": "in_review", "comment": ""})
        check("Жоқ жұмыс файлы", "GET", "/submissions/999999/file", 404, student)
        check("Сәйкес емес файл форматы", "POST", "/submissions/4", 400, student,
              files={"file": ("invalid.pdf", b"Not a PDF", "application/pdf")})
        check("Бос тіркелу деректері", "POST", "/auth/register", 422, json={})
        check("Қайталанған email", "POST", "/auth/register", 409,
              json={"name": "Оқу тексерісі", "email": "student@study.local", "password": DEMO_PASSWORD, "group_id": 1})
        student.delete(HOST + "/auth/session", timeout=10).raise_for_status()
        check("Жабылған сессия", "GET", "/auth/me", 401, student)
        hidden = all(secret not in json.dumps(rows, ensure_ascii=False) for secret in (token, DEMO_PASSWORD))
        rows.append({"Сценарий": "Қате жауаптарда құпиясөз бен токен жоқ", "Күтілген HTTP": None,
                     "Нақты HTTP": None, "response": None, "result": "PASS" if hidden else "FAIL"})
        if not hidden:
            for row in rows:
                row["response"] = "[redacted]"
    return rows


def main():
    global HOST
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    HOST = args.host.rstrip("/")
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temporary:
        database = db_checks(Path(temporary) / f"{uuid4().hex}.sqlite")
    results = [save("api.json", api_checks(HOST)), save("database.json", database), save("security.json", security_checks())]
    raise SystemExit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
