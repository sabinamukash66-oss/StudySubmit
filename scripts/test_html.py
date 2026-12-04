"""Convert the actual JUnit XML into a standalone, browsable test report."""
from html import escape
from pathlib import Path

from defusedxml import ElementTree

REPORTS = Path("reports/lab8")


def main():
    root = ElementTree.parse(REPORTS / "junit.xml").getroot()
    rows = []
    totals = {"PASS": 0, "FAIL": 0, "SKIP": 0}
    for test in root.iter("testcase"):
        failure = test.find("failure")
        if failure is None:
            failure = test.find("error")
        status = "FAIL" if failure is not None else "SKIP" if test.find("skipped") is not None else "PASS"
        totals[status] += 1
        values = [test.get("classname"), test.get("name"), test.get("time"), status]
        rows.append("<tr>" + "".join(f"<td>{escape(value)}</td>" for value in values) + "</tr>")
    totals_text = " / ".join(f"{key} {count}" for key, count in totals.items())
    (REPORTS / "tests.html").write_text(
        '<!doctype html><html lang="kk"><meta charset="utf-8"><title>StudySubmit pytest</title>'
        '<style>body{font:16px system-ui;background:#f7f8fc;color:#151827;margin:5vw}'
        'table{border-collapse:collapse;background:white;width:100%}th,td{text-align:left;padding:.7rem;border:1px solid #ddd}'
        'thead{background:#e9e4ff}</style><h1>StudySubmit pytest нәтижелері</h1>'
        f'<p>{totals_text}</p><table><thead><tr><th>Модуль</th><th>Тест</th><th>Уақыт (с)</th>'
        f'<th>Күй</th></tr></thead><tbody>{"".join(rows)}</tbody></table></html>',
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
