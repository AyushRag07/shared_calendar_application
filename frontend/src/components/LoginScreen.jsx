import { Calendar, ShieldAlert, Clock, AlertCircle, RefreshCw } from "lucide-react";
import { getLoginUrl } from "../api/calendarApi";

export default function LoginScreen({ connectionError, onRetry }) {
  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-brand">
          <div className="brand-icon-lg">
            <Calendar size={28} />
          </div>
          <h1>Shared Calendar</h1>
          <p className="login-subtitle">
            Multi-user Google Calendar with real-time conflict detection and
            smart alternative slot suggestions.
          </p>
        </div>

        <div className="login-features">
          <div className="login-feature-item">
            <Calendar size={18} />
            <span>View and manage one shared Google Calendar across users</span>
          </div>
          <div className="login-feature-item">
            <ShieldAlert size={18} />
            <span>Automatic overlap detection before saving events</span>
          </div>
          <div className="login-feature-item">
            <Clock size={18} />
            <span>Instant conflict-free time slot recommendations</span>
          </div>
        </div>

        {connectionError && (
          <div className="alert alert-error" role="alert">
            <AlertCircle size={18} />
            <div className="alert-body">
              <strong>Backend not reachable</strong>
              <span>{connectionError}</span>
            </div>
            {onRetry && (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={onRetry}
              >
                <RefreshCw size={14} />
                Retry
              </button>
            )}
          </div>
        )}

        <a className="btn btn-google" href={getLoginUrl()}>
          <svg
            width="18"
            height="18"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path
              fill="#4285F4"
              d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17Z"
            />
            <path
              fill="#34A853"
              d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24Z"
            />
            <path
              fill="#FBBC05"
              d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14Z"
            />
            <path
              fill="#EA4335"
              d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96Z"
            />
          </svg>
          Sign in with Google
        </a>

        <p className="login-footnote">
          Uses your existing Google OAuth session to sync with the shared
          calendar.
        </p>
      </div>
    </div>
  );
}
