"""Festival calendar: departure datetime -> Festival_Peak label used in training.
Dates are APPROXIMATE (moon-based festivals move yearly). VERIFY before demo; edit EVENTS freely.
Window = [date - before, date + after] days. Nearest event wins on overlap."""
from __future__ import annotations
from datetime import date, datetime

EVENTS = {  # name: (before, after, [dates])
    "Holi": (7, 3, [date(2026, 3, 4), date(2027, 3, 22), date(2028, 3, 11)]),
    "Eid-ul-Fitr": (7, 3, [date(2026, 3, 20), date(2027, 3, 10), date(2028, 2, 27)]),
    "Independence Day Sale": (5, 1, [date(y, 8, 15) for y in (2026, 2027, 2028)]),
    "Durga Puja / Dussehra": (9, 1, [date(2026, 10, 20), date(2027, 10, 9), date(2028, 9, 28)]),
    "Diwali Peak": (10, 3, [date(2026, 11, 8), date(2027, 10, 29), date(2028, 11, 16)]),
    "New Year Carnival": (5, 2, [date(y, 12, 28) for y in (2025, 2026, 2027, 2028)]),
}


def festival_for(when) -> str:
    """when: date | datetime | ISO string. Returns festival name or 'None'."""
    if isinstance(when, str):
        when = datetime.fromisoformat(when.replace("Z", "+00:00"))
    d = when.date() if isinstance(when, datetime) else when
    best, best_gap = "None", 10**6
    for name, (before, after, dates) in EVENTS.items():
        for ev in dates:
            gap = (d - ev).days
            if -before <= gap <= after and abs(gap) < best_gap:
                best, best_gap = name, abs(gap)
    return best
