from pathlib import Path

from matplotlib import pyplot as plt

fig = plt.figure(figsize=(8, 5), facecolor="#f7f8fc")
fig.text(.12, .72, "StudySubmit", color="#3457ff", fontsize=34, weight="bold")
fig.text(.12, .55, "Demonstration submission", color="#151827", fontsize=18)
fig.savefig(Path(__file__).with_name("sample.pdf"))
