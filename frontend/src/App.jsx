import { useCallback, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Loader2, X } from "lucide-react";
import {
  ApiError,
  fetchEvents,
  getCurrentUser,
  logoutUser,
} from "./api/calendarApi";
import LoginScreen from "./components/LoginScreen";
import Header from "./components/Header";
import CalendarView from "./components/CalendarView";
import UpcomingList from "./components/UpcomingList";
import EventModal from "./components/EventModal";
import { toLocalDateKey } from "./utils/dateUtils";
import "./App.css";

export default function App() {
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [connectionError, setConnectionError] = useState("");

  const [events, setEvents] = useState([]);
  const [loadingEvents, setLoadingEvents] = useState(false);
  const [eventsError, setEventsError] = useState("");
  const [toastMessage, setToastMessage] = useState("");

  const [currentMonth, setCurrentMonth] = useState(() => {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), 1);
  });

  const [modalState, setModalState] = useState({
    isOpen: false,
    mode: "create",
    initialDate: "",
    event: null,
  });

  const loadEvents = useCallback(async () => {
    setLoadingEvents(true);
    setEventsError("");
    try {
      const items = await fetchEvents();
      setEvents(items);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setUser(null);
      } else {
        setEventsError(err.message || "Failed to load calendar events.");
      }
    } finally {
      setLoadingEvents(false);
    }
  }, []);

  const checkSession = useCallback(async () => {
    setCheckingAuth(true);
    setConnectionError("");
    try {
      const currentUser = await getCurrentUser();
      setUser(currentUser);
    } catch (err) {
      setUser(null);
      setConnectionError(
        err.message || "Could not connect to the FastAPI backend."
      );
    } finally {
      setCheckingAuth(false);
    }
  }, []);

  useEffect(() => {
    checkSession();
  }, [checkSession]);

  useEffect(() => {
    if (user) {
      loadEvents();
    }
  }, [user, loadEvents]);

  useEffect(() => {
    if (!toastMessage) return undefined;
    const timer = setTimeout(() => setToastMessage(""), 4000);
    return () => clearTimeout(timer);
  }, [toastMessage]);

  function openCreateModal(dateKey = toLocalDateKey(new Date())) {
    setModalState({
      isOpen: true,
      mode: "create",
      initialDate: dateKey,
      event: null,
    });
  }

  function openEditModal(event) {
    setModalState({
      isOpen: true,
      mode: "edit",
      initialDate: "",
      event,
    });
  }

  function closeModal() {
    setModalState((prev) => ({ ...prev, isOpen: false }));
  }

  async function handleModalSuccess(message) {
    closeModal();
    setToastMessage(message);
    await loadEvents();
  }

  async function handleLogout() {
    try {
      await logoutUser();
    } finally {
      setUser(null);
      setEvents([]);
      closeModal();
    }
  }

  if (checkingAuth) {
    return (
      <div className="center-screen">
        <Loader2 size={32} className="spin text-primary" />
        <p className="muted-text">Checking your Google session...</p>
      </div>
    );
  }

  if (!user) {
    return (
      <LoginScreen
        connectionError={connectionError}
        onRetry={checkSession}
      />
    );
  }

  return (
    <div className="app-shell">
      <Header
        user={user}
        loadingEvents={loadingEvents}
        onRefresh={loadEvents}
        onNewEvent={() => openCreateModal()}
        onLogout={handleLogout}
      />

      <main className="main-content">
        {toastMessage && (
          <div className="alert alert-success page-banner" role="status">
            <CheckCircle2 size={18} />
            <div className="alert-body">
              <span>{toastMessage}</span>
            </div>
            <button
              type="button"
              className="btn btn-ghost btn-icon"
              onClick={() => setToastMessage("")}
              aria-label="Dismiss notification"
            >
              <X size={15} />
            </button>
          </div>
        )}

        {eventsError && (
          <div className="alert alert-error page-banner" role="alert">
            <AlertCircle size={18} />
            <div className="alert-body">
              <strong>Could not load events</strong>
              <span>{eventsError}</span>
            </div>
          </div>
        )}

        <div className="workspace-grid">
          <CalendarView
            events={events}
            currentUserEmail={user.email}
            currentMonth={currentMonth}
            onChangeMonth={setCurrentMonth}
            onSelectDate={openCreateModal}
            onSelectEvent={openEditModal}
          />

          <UpcomingList
            events={events}
            currentUserEmail={user.email}
            loading={loadingEvents}
            onSelectEvent={openEditModal}
          />
        </div>
      </main>

      <EventModal
        isOpen={modalState.isOpen}
        mode={modalState.mode}
        initialDate={modalState.initialDate}
        event={modalState.event}
        currentUserEmail={user.email}
        onClose={closeModal}
        onSuccess={handleModalSuccess}
        onUnauthorized={() => setUser(null)}
      />
    </div>
  );
}
