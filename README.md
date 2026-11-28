# Syllabus Web App

A web app where students drag and drop their course syllabi (PDF or Word). It reads them with plain rule-based Python (no AI) and produces:

1. An **assignments dashboard** listing everything that is due, plus exam dates.
2. Two separate downloadable **`.ics` calendar files** for Google Calendar: one for **class dates / exams** and one for **assignments only** (optional).

Course project for OPAN 3244 (Georgetown, Fall 2026).

## Status
Investigation phase. See [`investigation/Syllabus_Reader_Investigation.ipynb`](investigation/Syllabus_Reader_Investigation.ipynb) for the prototype, and [`docs/code-floor-plan.png`](docs/code-floor-plan.png) for the planned architecture.

[Open the investigation notebook in Colab](https://colab.research.google.com/github/Philip1575/Sylabus-Web-App/blob/claude/project-thread-p0g76q/investigation/Syllabus_Reader_Investigation.ipynb)
(the link points at the working branch until it is merged into `main`).

## Run the investigation notebook locally
```
pip install -r investigation/requirements.txt jupyter
jupyter notebook investigation/Syllabus_Reader_Investigation.ipynb
```
In the notebook, set `SAMPLE_DIR` to a folder of syllabus files (or upload files when running in Colab).
