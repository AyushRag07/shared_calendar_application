
from datetime import datetime


def has_conflict(new_start, new_end, existing_start, existing_end):
    """
    Returns True if two events overlap.
    """

    return new_start < existing_end and new_end > existing_start


def find_conflicts(new_start, new_end, existing_events):
    conflicts = []

    for event in existing_events:

        start = event["start"].get("dateTime")
        end = event["end"].get("dateTime")

        if not start or not end:
            continue

        existing_start = datetime.fromisoformat(
            start.replace("Z", "+00:00")
        )

        existing_end = datetime.fromisoformat(
            end.replace("Z", "+00:00")
        )

        if has_conflict(
            new_start,
            new_end,
            existing_start,
            existing_end
        ):
            conflicts.append(event)

    return conflicts
