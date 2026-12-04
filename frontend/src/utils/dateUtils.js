export function isAllDayEvent(event) {
  return Boolean(event?.start?.date && !event?.start?.dateTime);
}

export function parseLocalDateOnly(dateStr) {
  const [year, month, day] = dateStr.split("-").map(Number);
  return new Date(year, month - 1, day, 0, 0, 0, 0);
}

export function getEventStartDate(event) {
  if (event?.start?.dateTime) {
    return new Date(event.start.dateTime);
  }
  if (event?.start?.date) {
    return parseLocalDateOnly(event.start.date);
  }
  return null;
}

export function getEventEndDate(event) {
  if (event?.end?.dateTime) {
    return new Date(event.end.dateTime);
  }
  if (event?.end?.date) {
    return parseLocalDateOnly(event.end.date);
  }
  return null;
}

export function toLocalDateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export function formatTime(date) {
  return date.toLocaleTimeString([], {
    hour: "numeric",
    minute: "2-digit",
  });
}

export function formatEventTimeRange(event) {
  if (isAllDayEvent(event)) {
    return "All day";
  }
  const start = getEventStartDate(event);
  const end = getEventEndDate(event);
  if (!start || !end) return "";
  return `${formatTime(start)} – ${formatTime(end)}`;
}

export function formatIsoRange(startIso, endIso) {
  if (!startIso || !endIso) return "";
  const start = new Date(startIso);
  const end = new Date(endIso);
  const dateLabel = start.toLocaleDateString([], {
    weekday: "short",
    month: "short",
    day: "numeric",
  });
  return `${dateLabel} · ${formatTime(start)} – ${formatTime(end)}`;
}

export function formatEventDateHeader(event) {
  const start = getEventStartDate(event);
  if (!start) return "";
  return start.toLocaleDateString([], {
    weekday: "short",
    month: "short",
    day: "numeric",
  });
}

export function toTimeInputValue(date) {
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  return `${hours}:${minutes}`;
}

/**
 * Combines "YYYY-MM-DD" and "HH:MM" into an ISO 8601 string with local timezone
 * offset (e.g. "2026-12-05T10:00:00+05:30") required by the FastAPI backend.
 */
export function buildTimezoneIso(dateStr, timeStr) {
  const [year, month, day] = dateStr.split("-").map(Number);
  const [hours, minutes] = timeStr.split(":").map(Number);
  const localDate = new Date(year, month - 1, day, hours, minutes, 0, 0);

  const offsetMinutes = -localDate.getTimezoneOffset();
  const sign = offsetMinutes >= 0 ? "+" : "-";
  const absMinutes = Math.abs(offsetMinutes);
  const offsetH = String(Math.floor(absMinutes / 60)).padStart(2, "0");
  const offsetM = String(absMinutes % 60).padStart(2, "0");

  return `${dateStr}T${timeStr}:00${sign}${offsetH}:${offsetM}`;
}

export function getMonthGridDays(year, month) {
  const firstOfMonth = new Date(year, month, 1);
  const startDayOfWeek = firstOfMonth.getDay(); // 0 = Sunday
  const gridStart = new Date(year, month, 1 - startDayOfWeek);

  const days = [];
  for (let i = 0; i < 42; i += 1) {
    const day = new Date(gridStart);
    day.setDate(gridStart.getDate() + i);
    days.push(day);
  }
  return days;
}

export function getEventOwner(event) {
  return event?.created_by || event?.creator?.email || "Unknown";
}
