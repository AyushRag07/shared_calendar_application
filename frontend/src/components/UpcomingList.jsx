import { useState } from "react";
import { CalendarDays, Clock, User } from "lucide-react";
import {
  formatEventDateHeader,
  formatEventTimeRange,
  getEventOwner,
  getEventStartDate,
} from "../utils/dateUtils";

export default function UpcomingList({
  events,
  currentUserEmail,
  loading,
  onSelectEvent,
}) {
  const [showPast, setShowPast] = useState(false);

  const startOfToday = new Date();
  startOfToday.setHours(0, 0, 0, 0);

  const filteredEvents = events.filter((event) => {
    if (showPast) return true;
    const start = getEventStartDate(event);
    return start ? start >= startOfToday : true;
  });

  return (
    <aside className="card upcoming-card">
      <div className="upcoming-header">
        <div>
          <h3>{showPast ? "All Events" : "Upcoming Events"}</h3>
          <span className="upcoming-count">
            {filteredEvents.length}{" "}
            {filteredEvents.length === 1 ? "event" : "events"}
          </span>
        </div>

        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => setShowPast((prev) => !prev)}
        >
          {showPast ? "Upcoming only" : "Show all"}
        </button>
      </div>

      {loading ? (
        <div className="upcoming-empty">Loading shared events...</div>
      ) : filteredEvents.length === 0 ? (
        <div className="upcoming-empty">
          <CalendarDays size={28} />
          <p>
            {showPast
              ? "No events found on the shared calendar."
              : "No upcoming events scheduled."}
          </p>
        </div>
      ) : (
        <div className="upcoming-list">
          {filteredEvents.map((event) => {
            const owner = getEventOwner(event);
            const isMine = owner === currentUserEmail;

            return (
              <button
                key={event.id}
                type="button"
                className="upcoming-item"
                onClick={() => onSelectEvent(event)}
              >
                <div className="upcoming-item-top">
                  <span className="upcoming-date">
                    {formatEventDateHeader(event)}
                  </span>
                  <span
                    className={`owner-badge ${
                      isMine ? "owner-mine" : "owner-shared"
                    }`}
                  >
                    <User size={11} />
                    {isMine ? "You" : owner}
                  </span>
                </div>

                <div className="upcoming-title">
                  {event.summary || "(Untitled Event)"}
                </div>

                <div className="upcoming-time">
                  <Clock size={13} />
                  <span>{formatEventTimeRange(event)}</span>
                </div>

                {event.description && (
                  <p className="upcoming-desc">{event.description}</p>
                )}
              </button>
            );
          })}
        </div>
      )}
    </aside>
  );
}
