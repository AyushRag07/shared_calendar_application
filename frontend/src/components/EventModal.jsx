import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  Sparkles,
  Trash2,
  User,
  X,
} from "lucide-react";
import {
  ApiError,
  createEvent,
  deleteEvent,
  updateEvent,
} from "../api/calendarApi";
import {
  buildTimezoneIso,
  formatIsoRange,
  getEventEndDate,
  getEventOwner,
  getEventStartDate,
  isAllDayEvent,
  toLocalDateKey,
  toTimeInputValue,
} from "../utils/dateUtils";

export default function EventModal({
  isOpen,
  mode, // "create" | "edit"
  initialDate,
  event,
  currentUserEmail,
  onClose,
  onSuccess,
  onUnauthorized,
}) {
  const [summary, setSummary] = useState("");
  const [description, setDescription] = useState("");
  const [date, setDate] = useState("");
  const [startTime, setStartTime] = useState("10:00");
  const [endTime, setEndTime] = useState("11:00");

  const [submitting, setSubmitting] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [conflictData, setConflictData] = useState(null);

  useEffect(() => {
    if (!isOpen) return;

    setErrorMsg("");
    setConflictData(null);
    setConfirmDelete(false);
    setSubmitting(false);
    setDeleting(false);

    if (mode === "edit" && event) {
      setSummary(event.summary || "");
      setDescription(event.description || "");

      if (isAllDayEvent(event)) {
        setDate(event.start.date);
        setStartTime("09:00");
        setEndTime("10:00");
      } else {
        const startD = getEventStartDate(event);
        const endD = getEventEndDate(event);
        if (startD && endD) {
          setDate(toLocalDateKey(startD));
          setStartTime(toTimeInputValue(startD));
          setEndTime(toTimeInputValue(endD));
        }
      }
    } else {
      const targetDate = initialDate || toLocalDateKey(new Date());
      setSummary("");
      setDescription("");
      setDate(targetDate);
      setStartTime("10:00");
      setEndTime("11:00");
    }
  }, [isOpen, mode, event, initialDate]);

  useEffect(() => {
    if (!isOpen) return undefined;
    function handleKeyDown(e) {
      if (e.key === "Escape") {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  function applyAlternativeSlot(slot) {
    const startD = new Date(slot.start);
    const endD = new Date(slot.end);
    setDate(toLocalDateKey(startD));
    setStartTime(toTimeInputValue(startD));
    setEndTime(toTimeInputValue(endD));
    setConflictData(null);
    setErrorMsg("");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setErrorMsg("");
    setConflictData(null);

    const trimmedSummary = summary.trim();
    if (!trimmedSummary) {
      setErrorMsg("Please enter an event title.");
      return;
    }

    if (!date || !startTime || !endTime) {
      setErrorMsg("Please choose a date, start time, and end time.");
      return;
    }

    if (endTime <= startTime) {
      setErrorMsg("End time must be after start time.");
      return;
    }

    const payload = {
      summary: trimmedSummary,
      description: description.trim(),
      start: buildTimezoneIso(date, startTime),
      end: buildTimezoneIso(date, endTime),
    };

    setSubmitting(true);
    try {
      const result =
        mode === "edit" && event
          ? await updateEvent(event.id, payload)
          : await createEvent(payload);

      if (result?.status === "conflict") {
        setConflictData({
          message: result.message || "This time slot conflicts with another event.",
          conflicts: result.conflicts || [],
          alternatives: result.alternatives || [],
        });
        return;
      }

      onSuccess(
        result?.message ||
          (mode === "edit"
            ? "Event updated successfully."
            : "Event created successfully.")
      );
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setErrorMsg(err.message || "Failed to save event.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete() {
    if (!event) return;
    setErrorMsg("");
    setDeleting(true);
    try {
      const result = await deleteEvent(event.id);
      onSuccess(result?.message || "Event deleted successfully.");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setErrorMsg(err.message || "Failed to delete event.");
    } finally {
      setDeleting(false);
    }
  }

  const eventOwner = mode === "edit" && event ? getEventOwner(event) : null;

  return (
    <div
      className="modal-backdrop"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-labelledby="event-modal-title"
    >
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2 id="event-modal-title">
              {mode === "edit" ? "Edit Event" : "Create New Event"}
            </h2>
            {eventOwner && (
              <span className="modal-owner-hint">
                <User size={13} />
                Created by{" "}
                {eventOwner === currentUserEmail ? "you" : eventOwner}
              </span>
            )}
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-icon"
            onClick={onClose}
            aria-label="Close modal"
          >
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="modal-form">
          {errorMsg && (
            <div className="alert alert-error" role="alert">
              <div className="alert-body">
                <span>{errorMsg}</span>
              </div>
            </div>
          )}

          {conflictData && (
            <div className="conflict-panel" role="alert">
              <div className="conflict-header">
                <AlertTriangle size={18} />
                <div>
                  <strong>Scheduling Conflict Detected</strong>
                  <p>{conflictData.message}</p>
                </div>
              </div>

              {conflictData.conflicts.length > 0 && (
                <div className="conflict-section">
                  <span className="conflict-label">Conflicting events:</span>
                  <ul className="conflict-list">
                    {conflictData.conflicts.map((item) => {
                      const owner = getEventOwner(item);
                      return (
                        <li key={item.id || item.summary} className="conflict-item">
                          <div className="conflict-item-title">
                            {item.summary || "(Untitled Event)"}
                          </div>
                          <div className="conflict-item-meta">
                            <span>
                              <Clock size={12} />
                              {formatIsoRange(
                                item.start?.dateTime,
                                item.end?.dateTime
                              )}
                            </span>
                            <span>
                              <User size={12} />
                              {owner === currentUserEmail ? "You" : owner}
                            </span>
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}

              <div className="conflict-section">
                <span className="conflict-label">
                  <Sparkles size={13} />
                  Suggested conflict-free slots:
                </span>
                {conflictData.alternatives.length > 0 ? (
                  <div className="alternatives-grid">
                    {conflictData.alternatives.map((slot, index) => (
                      <button
                        key={`${slot.start}-${index}`}
                        type="button"
                        className="alternative-btn"
                        onClick={() => applyAlternativeSlot(slot)}
                      >
                        <CheckCircle2 size={15} />
                        <span>{formatIsoRange(slot.start, slot.end)}</span>
                        <span className="alternative-cta">Use slot</span>
                      </button>
                    ))}
                  </div>
                ) : (
                  <p className="no-alternatives">
                    No free 9:00 AM – 6:00 PM slots available on this date. Try
                    selecting a different day or time.
                  </p>
                )}
              </div>
            </div>
          )}

          <div className="form-group">
            <label htmlFor="event-summary">Event Title *</label>
            <input
              id="event-summary"
              type="text"
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              placeholder="e.g., Product Review Sync"
              required
              autoFocus
            />
          </div>

          <div className="form-group">
            <label htmlFor="event-date">Date *</label>
            <input
              id="event-date"
              type="date"
              value={date}
              onChange={(e) => {
                setDate(e.target.value);
                setConflictData(null);
              }}
              required
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="event-start">Start Time *</label>
              <input
                id="event-start"
                type="time"
                value={startTime}
                onChange={(e) => {
                  setStartTime(e.target.value);
                  setConflictData(null);
                }}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="event-end">End Time *</label>
              <input
                id="event-end"
                type="time"
                value={endTime}
                onChange={(e) => {
                  setEndTime(e.target.value);
                  setConflictData(null);
                }}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="event-description">Description</label>
            <textarea
              id="event-description"
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Optional agenda, meeting link, or notes..."
            />
          </div>

          <div className="modal-footer">
            {mode === "edit" && event ? (
              confirmDelete ? (
                <div className="delete-confirm-group">
                  <span className="delete-confirm-text">Delete event?</span>
                  <button
                    type="button"
                    className="btn btn-danger btn-sm"
                    onClick={handleDelete}
                    disabled={deleting || submitting}
                  >
                    {deleting ? (
                      <>
                        <Loader2 size={14} className="spin" />
                        Deleting...
                      </>
                    ) : (
                      "Confirm"
                    )}
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => setConfirmDelete(false)}
                    disabled={deleting}
                  >
                    Cancel
                  </button>
                </div>
              ) : (
                <button
                  type="button"
                  className="btn btn-ghost delete-trigger"
                  onClick={() => setConfirmDelete(true)}
                  disabled={submitting}
                >
                  <Trash2 size={15} />
                  Delete
                </button>
              )
            ) : (
              <span />
            )}

            <div className="modal-footer-right">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={onClose}
                disabled={submitting || deleting}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={submitting || deleting}
              >
                {submitting ? (
                  <>
                    <Loader2 size={15} className="spin" />
                    Checking...
                  </>
                ) : mode === "edit" ? (
                  "Save Changes"
                ) : (
                  "Create Event"
                )}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
