import { ChevronLeft, ChevronRight, Plus } from "lucide-react";
import {
  formatTime,
  getEventOwner,
  getEventStartDate,
  getMonthGridDays,
  isAllDayEvent,
  toLocalDateKey,
} from "../utils/dateUtils";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

export default function CalendarView({
  events,
  currentUserEmail,
  currentMonth,
  onChangeMonth,
  onSelectDate,
  onSelectEvent,
}) {
  const year = currentMonth.getFullYear();
  const month = currentMonth.getMonth();
  const days = getMonthGridDays(year, month);
  const todayKey = toLocalDateKey(new Date());

  const eventsByDay = new Map();
  for (const event of events) {
    const startDate = getEventStartDate(event);
    if (!startDate) continue;
    const key = toLocalDateKey(startDate);
    if (!eventsByDay.has(key)) {
      eventsByDay.set(key, []);
    }
    eventsByDay.get(key).push(event);
  }

  const monthLabel = currentMonth.toLocaleDateString([], {
    month: "long",
    year: "numeric",
  });

  function goPrevMonth() {
    onChangeMonth(new Date(year, month - 1, 1));
  }

  function goNextMonth() {
    onChangeMonth(new Date(year, month + 1, 1));
  }

  function goToday() {
    const now = new Date();
    onChangeMonth(new Date(now.getFullYear(), now.getMonth(), 1));
  }

  return (
    <section className="card calendar-card">
      <div className="calendar-toolbar">
        <div className="calendar-title-group">
          <h2>{monthLabel}</h2>
          <div className="calendar-legend">
            <span className="legend-item">
              <span className="legend-dot legend-mine" />
              Your events
            </span>
            <span className="legend-item">
              <span className="legend-dot legend-shared" />
              Collaborator events
            </span>
          </div>
        </div>

        <div className="calendar-nav">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={goToday}
          >
            Today
          </button>
          <div className="nav-arrows">
            <button
              type="button"
              className="btn btn-secondary btn-icon"
              onClick={goPrevMonth}
              aria-label="Previous month"
            >
              <ChevronLeft size={16} />
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-icon"
              onClick={goNextMonth}
              aria-label="Next month"
            >
              <ChevronRight size={16} />
            </button>
          </div>
        </div>
      </div>

      <div className="calendar-weekdays">
        {WEEKDAYS.map((day) => (
          <div key={day} className="weekday-label">
            {day}
          </div>
        ))}
      </div>

      <div className="calendar-grid">
        {days.map((dateObj) => {
          const dateKey = toLocalDateKey(dateObj);
          const isCurrentMonth = dateObj.getMonth() === month;
          const isToday = dateKey === todayKey;
          const dayEvents = eventsByDay.get(dateKey) || [];
          const visibleEvents = dayEvents.slice(0, 3);
          const extraCount = dayEvents.length - visibleEvents.length;

          return (
            <div
              key={dateKey}
              className={`calendar-cell ${
                isCurrentMonth ? "" : "cell-outside"
              } ${isToday ? "cell-today" : ""}`}
              onClick={() => onSelectDate(dateKey)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelectDate(dateKey);
                }
              }}
              aria-label={`Schedule event on ${dateKey}`}
            >
              <div className="cell-header">
                <span className={`day-number ${isToday ? "today-badge" : ""}`}>
                  {dateObj.getDate()}
                </span>
                <span className="cell-add-hint" title="Create event on this date">
                  <Plus size={13} />
                </span>
              </div>

              <div className="cell-events">
                {visibleEvents.map((event) => {
                  const owner = getEventOwner(event);
                  const isMine = owner === currentUserEmail;
                  const startDate = getEventStartDate(event);
                  const timePrefix = isAllDayEvent(event)
                    ? "All day"
                    : startDate
                      ? formatTime(startDate)
                      : "";

                  return (
                    <button
                      key={event.id}
                      type="button"
                      className={`event-chip ${
                        isMine ? "chip-mine" : "chip-shared"
                      }`}
                      onClick={(e) => {
                        e.stopPropagation();
                        onSelectEvent(event);
                      }}
                      title={`${event.summary || "Untitled"} (${owner})`}
                    >
                      {timePrefix && (
                        <span className="chip-time">{timePrefix}</span>
                      )}
                      <span className="chip-title">
                        {event.summary || "(Untitled)"}
                      </span>
                    </button>
                  );
                })}
                {extraCount > 0 && (
                  <div className="more-events">+{extraCount} more</div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
