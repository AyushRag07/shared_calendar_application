import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from conflict_engine import find_conflicts, has_conflict

IST = ZoneInfo("Asia/Kolkata")


class TestConflictEngine(unittest.TestCase):
    def test_partial_and_full_overlaps(self):
        existing = [
            {
                "id": "evt_1",
                "summary": "Morning Sync",
                "start": {"dateTime": "2026-12-05T10:00:00+05:30"},
                "end": {"dateTime": "2026-12-05T11:00:00+05:30"},
            }
        ]

        # Overlaps end of existing
        self.assertEqual(
            len(
                find_conflicts(
                    datetime(2026, 12, 5, 10, 30, tzinfo=IST),
                    datetime(2026, 12, 5, 11, 30, tzinfo=IST),
                    existing,
                )
            ),
            1,
        )
        # Overlaps start of existing
        self.assertEqual(
            len(
                find_conflicts(
                    datetime(2026, 12, 5, 9, 30, tzinfo=IST),
                    datetime(2026, 12, 5, 10, 15, tzinfo=IST),
                    existing,
                )
            ),
            1,
        )
        # Contained inside existing
        self.assertEqual(
            len(
                find_conflicts(
                    datetime(2026, 12, 5, 10, 15, tzinfo=IST),
                    datetime(2026, 12, 5, 10, 45, tzinfo=IST),
                    existing,
                )
            ),
            1,
        )
        # Encloses existing
        self.assertEqual(
            len(
                find_conflicts(
                    datetime(2026, 12, 5, 9, 0, tzinfo=IST),
                    datetime(2026, 12, 5, 12, 0, tzinfo=IST),
                    existing,
                )
            ),
            1,
        )

    def test_non_overlapping_events(self):
        existing = [
            {
                "id": "evt_1",
                "summary": "Morning Sync",
                "start": {"dateTime": "2026-12-05T10:00:00+05:30"},
                "end": {"dateTime": "2026-12-05T11:00:00+05:30"},
            }
        ]

        # Completely earlier same day: 08:00 - 09:00
        self.assertEqual(
            find_conflicts(
                datetime(2026, 12, 5, 8, 0, tzinfo=IST),
                datetime(2026, 12, 5, 9, 0, tzinfo=IST),
                existing,
            ),
            [],
        )
        # Completely later same day: 14:00 - 15:00
        self.assertEqual(
            find_conflicts(
                datetime(2026, 12, 5, 14, 0, tzinfo=IST),
                datetime(2026, 12, 5, 15, 0, tzinfo=IST),
                existing,
            ),
            [],
        )
        # Different day: Dec 6
        self.assertEqual(
            find_conflicts(
                datetime(2026, 12, 6, 10, 0, tzinfo=IST),
                datetime(2026, 12, 6, 11, 0, tzinfo=IST),
                existing,
            ),
            [],
        )

    def test_back_to_back_events_do_not_conflict(self):
        existing = [
            {
                "id": "evt_1",
                "summary": "10-11 Block",
                "start": {"dateTime": "2026-12-05T10:00:00+05:30"},
                "end": {"dateTime": "2026-12-05T11:00:00+05:30"},
            }
        ]

        # Immediately before: 09:00 - 10:00
        self.assertEqual(
            find_conflicts(
                datetime(2026, 12, 5, 9, 0, tzinfo=IST),
                datetime(2026, 12, 5, 10, 0, tzinfo=IST),
                existing,
            ),
            [],
        )
        # Immediately after: 11:00 - 12:00
        self.assertEqual(
            find_conflicts(
                datetime(2026, 12, 5, 11, 0, tzinfo=IST),
                datetime(2026, 12, 5, 12, 0, tzinfo=IST),
                existing,
            ),
            [],
        )
        self.assertFalse(
            has_conflict(
                datetime(2026, 12, 5, 11, 0, tzinfo=IST),
                datetime(2026, 12, 5, 12, 0, tzinfo=IST),
                datetime(2026, 12, 5, 10, 0, tzinfo=IST),
                datetime(2026, 12, 5, 11, 0, tzinfo=IST),
            )
        )

    def test_mixed_timezones_utc_vs_ist(self):
        # 04:30Z - 05:30Z == 10:00 - 11:00 IST
        existing_utc = [
            {
                "id": "evt_utc",
                "summary": "UTC Event",
                "start": {"dateTime": "2026-12-05T04:30:00Z"},
                "end": {"dateTime": "2026-12-05T05:30:00Z"},
            }
        ]

        # 10:30 - 11:30 IST should conflict with 04:30Z - 05:30Z
        conflicts = find_conflicts(
            datetime(2026, 12, 5, 10, 30, tzinfo=IST),
            datetime(2026, 12, 5, 11, 30, tzinfo=IST),
            existing_utc,
        )
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]["id"], "evt_utc")

        # 05:30Z - 06:30Z (11:00 - 12:00 IST) is back-to-back and should NOT conflict
        no_conflict = find_conflicts(
            datetime(2026, 12, 5, 5, 30, tzinfo=timezone.utc),
            datetime(2026, 12, 5, 6, 30, tzinfo=timezone.utc),
            existing_utc,
        )
        self.assertEqual(no_conflict, [])

    def test_all_day_events_without_datetime_are_skipped(self):
        existing = [
            {
                "id": "evt_all_day",
                "summary": "Company Holiday",
                "start": {"date": "2026-12-05"},
                "end": {"date": "2026-12-06"},
            }
        ]
        conflicts = find_conflicts(
            datetime(2026, 12, 5, 10, 0, tzinfo=IST),
            datetime(2026, 12, 5, 11, 0, tzinfo=IST),
            existing,
        )
        self.assertEqual(conflicts, [])


if __name__ == "__main__":
    unittest.main()
