"""Detect the weekly class meeting pattern ('Tuesdays and Thursdays, 2:00-3:15 PM').

AI assistance: written with help from Claude Code (Anthropic),
https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
"""
import datetime
import re

DAY_CODES = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
_DAY_WORD = r"(?:Mon|Tues?|Wed(?:nes)?|Thur?s?|Fri|Sat|Sun)(?:day)?s?"
DAYS = re.compile(rf"\b{_DAY_WORD}\b(?:\s*(?:,|/|&|and|\+)\s*{_DAY_WORD}\b)*", re.I)
_TIME = r"(\d{1,2})(?::(\d{2}))?\s*([ap]\.?m\.?)?"
TIME_RANGE = re.compile(rf"{_TIME}\s*(?:-|–|—|to)\s*(\d{{1,2}})(?::(\d{{2}}))?\s*([ap]\.?m\.?)", re.I)

# Rough semester bounds used as editable defaults on the review screen: (start month/day, end month/day)
TERM_BOUNDS = {"fall": ((8, 25), (12, 12)), "spring": ((1, 13), (5, 1)),
               "summer": ((6, 1), (8, 1)), "winter": ((1, 2), (1, 20))}


def _day_code(word):
    return DAY_CODES[["mo", "tu", "we", "th", "fr", "sa", "su"].index(word[:2].lower())]


def _to_24h(hour, minute, meridiem):
    hour = int(hour) % 12 + (12 if meridiem.lower().startswith("p") else 0)
    return f"{hour:02d}:{minute or '00'}"


def extract_meeting(text):
    """Return {'days': ['TU','TH'], 'start': '14:00', 'end': '15:15'} or None if not found."""
    for line in text[:4000].splitlines():
        days, times = DAYS.search(line), TIME_RANGE.search(line)
        if not (days and times):
            continue
        h1, m1, mer1, h2, m2, mer2 = times.groups()
        codes = sorted({_day_code(w) for w in re.findall(_DAY_WORD, days.group(0), re.I)},
                       key=DAY_CODES.index)
        end = _to_24h(h2, m2, mer2)
        start = _to_24h(h1, m1, mer1 or mer2)
        if start < end:  # sanity check, e.g. rejects "11-12 am" parsed as 23:00-00:00
            return {"days": codes, "start": start, "end": end}
    return None


def term_dates(term, year):
    """Default (first_day, last_day) ISO strings for a term such as 'Fall' in `year`, or ('', '')."""
    bounds = TERM_BOUNDS.get((term or "").split(" ")[0].lower())
    if not bounds or not year:
        return "", ""
    (m1, d1), (m2, d2) = bounds
    return datetime.date(year, m1, d1).isoformat(), datetime.date(year, m2, d2).isoformat()
