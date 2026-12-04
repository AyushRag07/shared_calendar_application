import { Calendar, LogOut, Plus, RefreshCw } from "lucide-react";

function getInitials(user) {
  const source = user?.name || user?.email || "U";
  const parts = source.trim().split(/\s+/);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export default function Header({
  user,
  loadingEvents,
  onRefresh,
  onNewEvent,
  onLogout,
}) {
  return (
    <header className="app-header">
      <div className="header-left">
        <div className="brand-icon-sm">
          <Calendar size={20} />
        </div>
        <div>
          <h1 className="header-title">Shared Calendar</h1>
          <span className="header-subtitle">
            Google Calendar · Real-time conflict check
          </span>
        </div>
      </div>

      <div className="header-actions">
        <button
          type="button"
          className="btn btn-secondary"
          onClick={onRefresh}
          disabled={loadingEvents}
          title="Refresh calendar events"
        >
          <RefreshCw size={16} className={loadingEvents ? "spin" : ""} />
          <span>Refresh</span>
        </button>

        <button
          type="button"
          className="btn btn-primary"
          onClick={onNewEvent}
        >
          <Plus size={16} />
          <span>New Event</span>
        </button>

        <div className="user-pill" title={user.email}>
          <span className="user-avatar">{getInitials(user)}</span>
          <div className="user-meta">
            <span className="user-name">{user.name || user.email}</span>
            {user.name && <span className="user-email">{user.email}</span>}
          </div>
        </div>

        <button
          type="button"
          className="btn btn-ghost"
          onClick={onLogout}
          title="Sign out"
        >
          <LogOut size={16} />
          <span>Logout</span>
        </button>
      </div>
    </header>
  );
}
