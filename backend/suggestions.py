from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

from conflict_engine import find_conflicts


def find_alternative_slots(
    requested_start,
    requested_end,
    existing_events,
    timezone="Asia/Kolkata",
    working_start=9,
    working_end=18,
    max_suggestions=2
):
    tz = ZoneInfo(timezone)

    requested_start = requested_start.astimezone(tz)
    requested_end = requested_end.astimezone(tz)

    duration = requested_end - requested_start
    target_date = requested_start.date()

    day_start = datetime.combine(
        target_date,
        time(working_start),
        tzinfo=tz
    )

    day_end = datetime.combine(
        target_date,
        time(working_end),
        tzinfo=tz
    )

    suggestions = []
    current = day_start

    while current + duration <= day_end:
        candidate_end = current + duration

        # Don't suggest the originally requested slot
        if current != requested_start:
            conflicts = find_conflicts(
                current,
                candidate_end,
                existing_events
            )

            if not conflicts:
                suggestions.append({
                    "start": current.isoformat(),
                    "end": candidate_end.isoformat()
                })

                if len(suggestions) >= max_suggestions:
                    break

        current += timedelta(minutes=30)

    return suggestions