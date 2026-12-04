import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
MCP_DIR = ROOT_DIR / "mcp_server"

for path in (str(BACKEND_DIR), str(MCP_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

import main as backend_main  # noqa: E402
import server as mcp_server  # noqa: E402


class FakeCredentials:
    def to_json(self):
        return '{"token": "fake-token"}'


class FakeUsersCollection:
    def __init__(self, users_by_email):
        self.users_by_email = users_by_email

    async def find_one(self, query):
        return self.users_by_email.get(query.get("email"))

    async def update_one(self, *args, **kwargs):
        return None


class FakeMetadataCollection:
    def __init__(self):
        self.records = {}

    async def find_one(self, query):
        event_id = query.get("event_id")
        return self.records.get(event_id)

    async def insert_one(self, doc):
        self.records[doc["event_id"]] = dict(doc)

    async def update_one(self, query, update):
        event_id = query.get("event_id")
        if event_id in self.records and "$set" in update:
            self.records[event_id].update(update["$set"])


class FakeConflictLogsCollection:
    def __init__(self):
        self.logs = []

    async def insert_one(self, doc):
        self.logs.append(dict(doc))


class FakeDatabase:
    def __init__(self, users_by_email):
        self.users = FakeUsersCollection(users_by_email)
        self.event_metadata = FakeMetadataCollection()
        self.conflict_logs = FakeConflictLogsCollection()


class TestCrossUserSchedulingIntegration(unittest.TestCase):
    def setUp(self):
        self.user_a_email = "usera@example.com"
        self.user_b_email = "userb@example.com"
        self.fake_db = FakeDatabase(
            {
                self.user_a_email: {
                    "google_id": "g_a",
                    "email": self.user_a_email,
                    "name": "User A",
                    "credentials": '{"token": "a"}',
                },
                self.user_b_email: {
                    "google_id": "g_b",
                    "email": self.user_b_email,
                    "name": "User B",
                    "credentials": '{"token": "b"}',
                },
            }
        )
        self.calendar_events = []
        self.event_seq = 0
        self.mcp_token = "unit-test-mcp-token"
        self.client = TestClient(backend_main.app)

    def _fake_get_events(self, credentials_info):
        return [dict(e) for e in self.calendar_events], FakeCredentials()

    def _fake_create_event(self, credentials_info, event_data):
        self.event_seq += 1
        created = {"id": f"evt_{self.event_seq}", **event_data}
        self.calendar_events.append(created)
        return dict(created), FakeCredentials()

    def _fake_update_event(self, credentials_info, event_id, event_data):
        for item in self.calendar_events:
            if item["id"] == event_id:
                item.update(event_data)
                return dict(item), FakeCredentials()
        raise AssertionError(f"Event {event_id} not found")

    def _fake_delete_event(self, credentials_info, event_id):
        self.calendar_events = [
            e for e in self.calendar_events if e["id"] != event_id
        ]
        return {"message": "Event deleted successfully"}, FakeCredentials()

    def test_cross_user_conflict_back_to_back_update_and_mcp_security(self):
        env_overrides = {
            "MCP_API_TOKEN": self.mcp_token,
            "MCP_USER_A_EMAIL": self.user_a_email,
            "MCP_USER_B_EMAIL": self.user_b_email,
        }

        with patch.dict(os.environ, env_overrides), \
             patch.object(backend_main, "get_database", return_value=self.fake_db), \
             patch.object(backend_main, "get_events", side_effect=self._fake_get_events), \
             patch.object(backend_main, "create_event", side_effect=self._fake_create_event), \
             patch.object(backend_main, "update_event", side_effect=self._fake_update_event), \
             patch.object(backend_main, "delete_event", side_effect=self._fake_delete_event):

            # 1. MCP bearer auth rejects missing, invalid, and unregistered users
            self.assertEqual(self.client.get("/mcp/events").status_code, 401)
            self.assertEqual(
                self.client.get(
                    "/mcp/events",
                    headers={"Authorization": "Bearer wrong-token"},
                ).status_code,
                401,
            )
            self.assertEqual(
                self.client.get(
                    "/mcp/events",
                    headers={
                        "Authorization": f"Bearer {self.mcp_token}",
                        "X-User-Email": "unknown@example.com",
                    },
                ).status_code,
                404,
            )

            # 2. Naive datetime & invalid time ranges are rejected with 400
            _, headers_a = mcp_server._get_config("A")
            _, headers_b = mcp_server._get_config("B")

            bad_tz = self.client.post(
                "/mcp/events",
                headers=headers_a,
                json={
                    "summary": "Naive Time",
                    "description": "",
                    "start": "2026-12-05T10:00:00",
                    "end": "2026-12-05T11:00:00",
                },
            )
            self.assertEqual(bad_tz.status_code, 400)

            bad_range = self.client.post(
                "/mcp/events",
                headers=headers_a,
                json={
                    "summary": "Inverted Time",
                    "description": "",
                    "start": "2026-12-05T11:00:00+05:30",
                    "end": "2026-12-05T10:00:00+05:30",
                },
            )
            self.assertEqual(bad_range.status_code, 400)

            # 3. User A creates 10:00 - 11:00 IST
            res_a = self.client.post(
                "/mcp/events",
                headers=headers_a,
                json={
                    "summary": "User A Sync",
                    "description": "",
                    "start": "2026-12-05T10:00:00+05:30",
                    "end": "2026-12-05T11:00:00+05:30",
                },
            )
            self.assertEqual(res_a.status_code, 200)
            self.assertEqual(res_a.json()["status"], "success")
            evt_a_id = res_a.json()["event"]["id"]

            # 4. User B attempts overlapping UTC slot (05:00Z - 06:00Z == 10:30 - 11:30 IST)
            res_b_conflict = self.client.post(
                "/mcp/events",
                headers=headers_b,
                json={
                    "summary": "User B Call",
                    "description": "",
                    "start": "2026-12-05T05:00:00Z",
                    "end": "2026-12-05T06:00:00Z",
                },
            )
            self.assertEqual(res_b_conflict.status_code, 200)
            body = res_b_conflict.json()
            self.assertEqual(body["status"], "conflict")
            self.assertEqual(body["conflicts"][0]["created_by"], self.user_a_email)
            self.assertGreaterEqual(len(body["alternatives"]), 1)
            self.assertEqual(len(self.fake_db.conflict_logs.logs), 1)
            self.assertEqual(
                self.fake_db.conflict_logs.logs[0]["user_email"],
                self.user_b_email,
            )

            # 5. User B books back-to-back 11:00 - 12:00 IST -> should NOT conflict
            res_b_ok = self.client.post(
                "/mcp/events",
                headers=headers_b,
                json={
                    "summary": "User B Back-to-Back",
                    "description": "",
                    "start": "2026-12-05T11:00:00+05:30",
                    "end": "2026-12-05T12:00:00+05:30",
                },
            )
            self.assertEqual(res_b_ok.status_code, 200)
            self.assertEqual(res_b_ok.json()["status"], "success")
            evt_b_id = res_b_ok.json()["event"]["id"]

            # 6. User B updates their event overlapping themselves only -> succeeds
            res_b_self_update = self.client.patch(
                f"/mcp/events/{evt_b_id}",
                headers=headers_b,
                json={
                    "summary": "User B Extended",
                    "description": "Updated",
                    "start": "2026-12-05T11:00:00+05:30",
                    "end": "2026-12-05T12:30:00+05:30",
                },
            )
            self.assertEqual(res_b_self_update.status_code, 200)
            self.assertEqual(res_b_self_update.json()["status"], "success")

            # 7. User B updates their event into User A's 10:00 - 11:00 slot -> conflict
            res_b_update_conflict = self.client.patch(
                f"/mcp/events/{evt_b_id}",
                headers=headers_b,
                json={
                    "summary": "User B Colliding Update",
                    "description": "",
                    "start": "2026-12-05T10:30:00+05:30",
                    "end": "2026-12-05T11:30:00+05:30",
                },
            )
            self.assertEqual(res_b_update_conflict.status_code, 200)
            self.assertEqual(res_b_update_conflict.json()["status"], "conflict")
            self.assertEqual(
                res_b_update_conflict.json()["conflicts"][0]["created_by"],
                self.user_a_email,
            )

            # 8. List shows both users' events with accurate created_by ownership
            res_list = self.client.get("/mcp/events", headers=headers_a)
            self.assertEqual(res_list.status_code, 200)
            owners = {e["id"]: e["created_by"] for e in res_list.json()["events"]}
            self.assertEqual(owners[evt_a_id], self.user_a_email)
            self.assertEqual(owners[evt_b_id], self.user_b_email)

            # 9. Delete succeeds
            res_del = self.client.delete(
                f"/mcp/events/{evt_b_id}",
                headers=headers_b,
            )
            self.assertEqual(res_del.status_code, 200)
            self.assertEqual(
                res_del.json()["message"],
                "Event deleted successfully",
            )


if __name__ == "__main__":
    unittest.main()
