from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path("reports/graphs")


def canvas(title, caption, height):
    figure, axis = plt.subplots(figsize=(12, height), facecolor="#f7f8fc")
    axis.set(xlim=(0, 12), ylim=(0, height), aspect="equal")
    axis.axis("off")
    axis.text(.45, height - .55, title, fontsize=27, color="#151827", weight="bold", va="top")
    axis.text(.46, height - 1.06, caption, fontsize=11.5, color="#464c75", va="top")
    figure.subplots_adjust(0, 0, 1, 1)
    return figure, axis


def box(axis, x, y, w, h, title, detail, color="#e9e4ff"):
    axis.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15",
                                 fc=color, ec="#d4d1f4", lw=1.2, zorder=2))
    axis.text(x + .16, y + h - .19, title, color="#2d2471", fontsize=12, weight="bold", va="top", zorder=3)
    axis.text(x + .16, y + h - .53, detail, color="#333858", fontsize=9, va="top", linespacing=1.34, zorder=3)


def arrow(axis, source, target, curve=0, dashed=False):
    axis.add_patch(FancyArrowPatch(source, target, arrowstyle="-|>", mutation_scale=13,
                                 connectionstyle=f"arc3,rad={curve}", lw=1.4, color="#6357c3",
                                 linestyle="--" if dashed else "-", zorder=1))


def save(figure, name):
    ROOT.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "svg"):
        figure.savefig(ROOT / f"{name}.{extension}", dpi=160)
    plt.close(figure)


def architecture():
    figure, axis = canvas("StudySubmit · жүйе архитектурасы", "Қолданба, деректер және сапа бақылауы", 5.6)
    nodes = [
        ("Браузер", "Рөлдік кабинеттер"), ("Streamlit", "Интерфейс және күй"), ("REST API", "HTTP / JSON / файл"),
        ("FastAPI", "Рөлдер және сервис"), ("SQLModel", "ORM / транзакция"), ("SQLite", "FK / WAL / дерек"),
    ]
    for i, (title, detail) in enumerate(nodes):
        x = .45 + i * 1.89
        box(axis, x, 3.0, 1.65, .9, title, detail, "#ffffff" if i % 2 == 0 else "#e9e4ff")
        if i:
            arrow(axis, (x - .24, 3.45), (x, 3.45))
    for i, (title, detail) in enumerate([
        ("Кіру және рөлдер", "Argon2id / bearer / ауқым"), ("Қауіпсіздік және аудит", "Тексеру / файл / AuditLog"),
        ("Docker Compose", "2 контейнер / DB volume"), ("Тестілеу және CI/CD", "pytest / Locust / Bandit / Actions"),
    ]):
        x = .45 + i * 2.82
        box(axis, x, 1.26, 2.61, 1.02, title, detail, "#f0f9e4" if i == 3 else "#e9e4ff")
        arrow(axis, (x + 1.3, 2.29), (6.94 if i < 2 else x + 1.3, 3), curve=.09, dashed=True)
    axis.text(.48, .61, "Тұтас сызық — жұмыс ағыны     Үзік сызық — инфрақұрылым және сапа бақылауы", color="#464c75", fontsize=10)
    save(figure, "architecture")


def er():
    figure, axis = canvas("StudySubmit · ER диаграммасы", "Көрсеткі сыртқы кілттен сілтеме жасалған кестеге бағытталады", 8.6)
    entries = {
        "Group": (.45, 5.5, "PK id\nUQ name"),
        "User": (3.3, 5.5, "PK id · UQ email\nFK group_id · role · active"),
        "Assignment": (6.15, 5.5, "PK id · deadline\nFK teacher_id, group_id, subject_id"),
        "Subject": (9.0, 5.5, "PK id\nUQ name"),
        "LoginSession": (.45, 3.45, "PK digest\nFK user_id · expires"),
        "Submission": (3.3, 3.45, "PK id · FK assignment_id, student_id\nUQ assignment_id + student_id"),
        "Grade": (6.15, 3.45, "PK/FK submission_id\nFK teacher_id · score · comment"),
        "AuditLog": (9.0, 3.45, "PK id · actor_id\nevent · timestamp"),
        "SubmissionReview": (3.3, 1.48, "PK/FK submission_id · status · updated\ncomment · төрт критерий балы"),
    }
    for key, (x, y, detail) in entries.items():
        color = "#f0f9e4" if key == "SubmissionReview" else "#e9e4ff"
        if key in {"AuditLog", "LoginSession"}:
            color = "#ffffff"
        box(axis, x, y, 2.55, 1.24, key, detail, color)
    edges = [
        ((3.3, 6.10), (3, 6.10), 0), ((6.15, 6.12), (5.85, 6.12), 0),
        ((8.7, 6.12), (9, 6.12), 0), ((6.34, 6.74), (2.7, 6.74), .15),
        ((2.16, 4.69), (3.63, 5.5), -.12), ((4.23, 4.69), (4.23, 5.5), 0),
        ((5.35, 4.69), (6.75, 5.5), -.10), ((6.15, 4.04), (5.85, 4.04), 0),
        ((6.35, 4.69), (5.23, 5.5), .10), ((4.57, 2.72), (4.57, 3.45), 0),
    ]
    for source, target, curve in edges:
        arrow(axis, source, target, curve)
    axis.text(.48, .97, "PK — бастапқы кілт   FK — сыртқы кілт   UQ — бірегейлік шектеуі", fontsize=10, color="#464c75")
    axis.text(.48, .59, "Рөл User.role мәнімен сақталады. SubmissionReview тексеру күйін және төрт критерийді сақтайды.", fontsize=10, color="#464c75")
    save(figure, "er")


if __name__ == "__main__":
    architecture()
    er()
