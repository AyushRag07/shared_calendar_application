import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from conflict_engine import find_conflicts
from suggestions import find_alternative_slots

IST = ZoneInfo("Asia/Kolkata")


class TestSuggestions(unittest.TestCase):
    def test_suggests_max_two_free_ist_slots_excluding_requested(self):
        # Requested: 09:00 - 10:00 IST (occupied); 10:00 - 11:00 also occupied
        existing = [
            {
                "id": "evt_1",
                "summary": "Occupied 9-11",
                "start": {"dateTime": "2026-12-05T09:00:00+05:30"},
                "end": {"dateTime": "2026-12-05T11:00:00+05:30"},
            }
        ]
        requested_start = datetime(2026, 12, 5, 9, 0, tzinfo=IST)
        requested_end = datetime(2026, 12, 5, 10, 0, tzinfo=IST)

        slots = find_alternative_slots(
            requested_start,
            requested_end,
            existing,
            timezone="Asia/Kolkata",
            max_suggestions=2,
        )

        self.assertEqual(len(slots), 2)
        self.assertEqual(slots[0]["start"], "2026-12-05T11:00:00+05:30")
        self.assertEqual(slots[0]["end"], "2026-12-05T12:00:00+05:30")
        self.assertEqual(slots[1]["start"], "2026-12-05T11:30:00+05:30")
        self.assertEqual(slots[1]["end"], "2026-12-05T12:30:00+05:30")

    def test_converts_utc_request_to_ist_working_hours(self):
        # 04:30Z - 05:30Z == 10:00 - 11:00 IST; 09:00 - 10:00 IST is free!
        existing = [
            {
                "id": "evt_utc",
                "summary": "UTC Conflict",
                "start": {"dateTime": "2026-12-05T04:30:00Z"},
                "end": {"dateTime": "2026-12-05T05:30:00Z"},
            }
        ]
        requested_start = datetime(2026, 12, 5, 4, 30, tzinfo=timezone.utc)
        requested_end = datetime(2026, 12, 5, 5, 30, tzinfo=timezone.utc)

        slots = find_alternative_slots(
            requested_start,
            requested_end,
            existing,
            timezone="Asia/Kolkata",
            max_suggestions=2,
        )

        self.assertEqual(len(slots), 2)
        # Back-to-back 09:00 - 10:00 IST is valid and should be first
        self.assertEqual(slots[0]["start"], "2026-12-05T09:00:00+05:30")
        self.assertEqual(slots[0]["end"], "2026-12-05T10:00:00+05:30")
        # Next free 1-hour slot is 11:00 - 12:00 IST
        self.assertEqual(slots[1]["start"], "2026-12-05T11:00:00+05:30")
        self.assertEqual(slots[1]["end"], "2026-12-05T12:00:00+05:30")

        # Verify every suggested slot is truly conflict-free
        for slot in slots:
            self.assertEqual(
                find_conflicts(
                    datetime.fromisoformat(slot["start"]),
                    datetime.fromisoformat(slot["end"]),
                    existing,
                ),
                [],
            )

    def test_returns_empty_when_working_day_is_fully_booked(self):
        existing = [
            {
                "id": "evt_full",
                "summary": "All Day Workday Block",
                "start": {"dateTime": "2026-12-05T09:00:00+05:30"},
                "end": {"dateTime": "2026-12-05T18:00:00+05:30"},
            }
        ]
        slots = find_alternative_slots(
            datetime(2026, 12, 5, 10, 0, tzinfo=IST),
            datetime(2026, 12, 5, 11, 0, tzinfo=IST),
            existing,
            timezone="Asia/Kolkata",
            max_suggestions=2,
        )
        self.assertEqual(slots, [])


if __name__ == "__main__":
    unittest.main()
