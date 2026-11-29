"""Dashboard insights computed from the review data.

AI assistance: written with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
import datetime
from collections import defaultdict

CRUNCH_THRESHOLD = 3  # items due in one Monday-Sunday week


def crunch_weeks(events, threshold=CRUNCH_THRESHOLD):
    """Weeks with `threshold`+ items (or 2+ exams), busiest first.

    `events` are flattened event dicts (see models.flatten_events). Returns a list of
    {'start': date, 'end': date, 'count': int, 'exams': int, 'items': [event, ...]}.
    """
    weeks = defaultdict(list)
    for event in events:
        day = datetime.date.fromisoformat(event["date"])
        weeks[day - datetime.timedelta(days=day.weekday())].append(event)
    busy = []
    for start, items in weeks.items():
        exams = sum(1 for i in items if i["kind"] == "exam")
        if len(items) >= threshold or exams >= 2:
            busy.append({"start": start, "end": start + datetime.timedelta(days=6), "count": len(items),
                         "exams": exams, "items": items})
    return sorted(busy, key=lambda w: (-w["count"], w["start"]))
