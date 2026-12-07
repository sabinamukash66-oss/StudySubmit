import csv
import json
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from scripts.load import ROOT, SCENARIOS


def collect(folder):
    rows = []
    for users, duration in SCENARIOS:
        if not (folder / f"{users}.html").is_file():
            continue
        with (folder / f"{users}_stats.csv").open(encoding="utf-8", newline="") as file:
            aggregate = next(row for row in csv.DictReader(file) if row["Name"] == "Aggregated")
        with (folder / f"{users}.resources.csv").open(encoding="utf-8", newline="") as file:
            resources = list(csv.DictReader(file))
        total, failures = int(aggregate["Request Count"]), int(aggregate["Failure Count"])
        rows.append({
            "Users": users, "Duration (s)": duration, "Average (ms)": round(float(aggregate["Average Response Time"]), 2),
            "Median (ms)": int(aggregate["Median Response Time"]), "P95 (ms)": int(aggregate["95%"]),
            "Throughput (success/s)": round(float(aggregate["Requests/s"]) - float(aggregate["Failures/s"]), 2),
            "RPS": round(float(aggregate["Requests/s"]), 2), "Requests": total, "Failures": failures,
            "Error (%)": round(100 * failures / total, 4) if total else None,
            "CPU avg (%)": round(mean(float(row["cpu_percent"]) for row in resources), 2),
            "RAM max (MiB)": round(max(float(row["rss_mib"]) for row in resources), 2),
        })
    return rows


def save_summary(folder, rows):
    (folder / "summary.json").write_text(json.dumps(rows, indent=2))
    with (folder / "summary.csv").open("w") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def build():
    rows = collect(ROOT)
    if not rows:
        raise RuntimeError("No completed Locust scenarios")
    save_summary(ROOT, rows)
    if repeated := collect(ROOT / "retest"):
        save_summary(ROOT / "retest", repeated)
    for name, title, fields in [
        ("response-time", "Locust · жауап уақыты", ["Average (ms)", "Median (ms)", "P95 (ms)"]),
        ("throughput", "Locust · өткізу қабілеті", ["RPS", "Throughput (success/s)"]),
        ("error-rate", "Locust · сұрау қателері", ["Error (%)"]),
        ("cpu", "Uvicorn · CPU пайдаланымы", ["CPU avg (%)"]),
        ("ram", "Uvicorn · жедел жад", ["RAM max (MiB)"]),
    ]:
        figure, axis = plt.subplots(figsize=(8, 4.1), facecolor="#f7f8fc")
        for field, color in zip(fields, ["#3457ff", "#7950f2", "#14846a"]):
            axis.plot([row["Users"] for row in rows], [row[field] for row in rows], "o-", color=color, lw=2, label=field)
        axis.set(title=title, xlabel="Виртуалды студенттер", xticks=[row["Users"] for row in rows])
        axis.grid(alpha=.24)
        axis.legend()
        figure.tight_layout()
        figure.savefig(ROOT.parents[1] / "graphs" / f"{name}.png", dpi=145)
        plt.close(figure)
    return rows


if __name__ == "__main__":
    build()
