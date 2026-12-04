---
name: calendar-scheduler
description: Schedule, inspect, reschedule, and delete events on the multi-user shared Google Calendar using Asia/Kolkata (IST) times, real-time conflict explanation, and alternative slot booking.
---

# Shared Calendar Scheduler Skill

Use this skill whenever the user asks (by text or voice dictation) to check availability, schedule a meeting, edit/reschedule an event, or cancel/delete an event on the shared Google Calendar.

## Available MCP Tools

- `list_events(user, start_date?, end_date?)` — Lists events from the shared Google Calendar (`id`, `summary`, `description`, `start`, `end`, `created_by`). `user` must be `"A"` or `"B"`.
- `create_event(user, summary, start, end, description?)` — Attempts to create an event after checking for overlaps on the backend. `user` must be `"A"` or `"B"`.
- `update_event(user, event_id, summary, start, end, description?)` — Updates an existing event after checking for overlaps against all other events. `user` must be `"A"` or `"B"`.
- `delete_event(user, event_id)` — Deletes an event by `event_id`. `user` must be `"A"` or `"B"`.

## Core Rules

### 0. Identify User A or User B First (Mandatory)
- Before running the **first** calendar operation in a conversation, check if the user has already stated whether they are **User A** or **User B**.
- If not yet specified, **never guess or assume** — ask exactly:
  **"Are you User A or User B?"**
  and wait for their answer (they may reply via text or Windows Voice Typing `Win + H`).
- Once answered, remember that selection (`"A"` or `"B"`) for the entire conversation and pass `user="A"` or `user="B"` consistently on every `list_events`, `create_event`, `update_event`, and `delete_event` call.
- If the user asks to switch identity mid-conversation (e.g., *"I'm User B now"* or *"Switch to User A"*), explicitly confirm the new identity (for example, *"Confirmed — switched to User B."*) before executing the next tool call.
- Never accept or pass arbitrary email addresses to MCP tools; only `"A"` or `"B"` is allowed.

### 1. Understand Natural-Language & Voice Requests
- Voice-dictated or casual requests (for example, *"book a design sync tomorrow at 3 for an hour"* or *"move Friday's standup to 4 PM"*) may omit exact dates, end times, or punctuation.
- If the user gives a start time and duration (e.g., *"at 2 PM for 30 minutes"*), compute the end time automatically.
- If the user omits duration completely for a meeting, default to **1 hour** (or ask if ambiguous) and clearly state the assumed end time.
- If the title (`summary`) or date/time is missing or unclear, ask a concise clarifying question before calling `create_event`.

### 2. Always Convert Times to `Asia/Kolkata` (`+05:30`)
- Treat all user-mentioned times as **`Asia/Kolkata` (IST, UTC+05:30)** unless the user explicitly names another timezone.
- If the user specifies another timezone (e.g., *"10 AM EST"* or *"2 PM UTC"*), convert it to `Asia/Kolkata` first.
- Always pass ISO-8601 timestamps with `+05:30` to `create_event` and `update_event`, for example:
  `2026-12-05T14:30:00+05:30`
- Ensure `end` is strictly after `start`.

### 3. Creating Calendar Events
- Call `create_event` with `summary`, `start`, `end`, and optional `description`.
- If the backend returns `status: "success"`, confirm the created event title, date, and `Asia/Kolkata` time range.

### 4. Finding and Editing Existing Events
- Never guess an `event_id`. Always call `list_events` first to locate the matching event.
- If `list_events` returns multiple plausible matches (e.g., two meetings with similar names), list the candidates with their date, time, and owner (`created_by`) and ask the user which one to update.
- When calling `update_event`, include all required fields (`event_id`, `summary`, `start`, `end`, `description`), keeping unchanged fields intact unless the user asked to change them.

### 5. Deleting Events Safely (Confirm Identity First)
- Never call `delete_event` blindly on the first request without verifying the exact event.
- First call `list_events` to find the target event and inspect its `id`, `summary`, date/time, and `created_by`.
- Present the exact event details (title, date, time in IST, and who booked it) to the user and ask for explicit confirmation before calling `delete_event` — unless the user already confirmed that exact event ID/slot in the immediately preceding turn.

### 6. Handling Conflicts & Presenting Alternatives
When `create_event` or `update_event` returns `status: "conflict"`:
1. **Do NOT retry or override the conflict automatically.**
2. **Explain the conflict clearly:** Name the conflicting event(s), their start–end time in `Asia/Kolkata`, and **explicitly identify who booked each conflicting event** using `created_by` (e.g., *"That slot overlaps with 'Client Sync' (2:00 PM – 3:00 PM IST), booked by alice@gmail.com."*).
3. **Present the backend's `alternatives`:** Display every alternative slot returned in `alternatives` in human-readable IST format (e.g., Option 1, Option 2).
   - If `alternatives` is empty, inform the user that no free 9:00 AM – 6:00 PM IST slots were available on that day and ask what other date or time they prefer.
4. **Wait for the user's choice:** Do not book any alternative until the user selects or approves one.
5. **Book the selected alternative:** Once the user chooses an option (e.g., *"book option 1"* or *"yes, go with 4:00 PM"*), call `create_event` (or `update_event` if rescheduling) using that exact alternative slot's `start` and `end`, keeping the original `summary` and `description`.
