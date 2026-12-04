const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

async function apiRequest(path, options = {}) {
  const { body, headers = {}, ...rest } = options;

  const config = {
    credentials: "include",
    headers: {
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
      ...headers,
    },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    ...rest,
  };

  const response = await fetch(`${API_BASE_URL}${path}`, config);

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json();
  }

  if (!response.ok) {
    const message =
      data?.detail || data?.message || `Request failed (${response.status})`;
    throw new ApiError(message, response.status, data);
  }

  return data;
}

export function getLoginUrl() {
  return `${API_BASE_URL}/auth/login`;
}

export async function getCurrentUser() {
  try {
    return await apiRequest("/auth/me");
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      return null;
    }
    throw err;
  }
}

export async function logoutUser() {
  return apiRequest("/auth/logout", { method: "POST" });
}

export async function fetchEvents() {
  const data = await apiRequest("/events");
  return data?.events || [];
}

export async function createEvent(payload) {
  return apiRequest("/events", {
    method: "POST",
    body: payload,
  });
}

export async function updateEvent(eventId, payload) {
  return apiRequest(`/events/${encodeURIComponent(eventId)}`, {
    method: "PATCH",
    body: payload,
  });
}

export async function deleteEvent(eventId) {
  return apiRequest(`/events/${encodeURIComponent(eventId)}`, {
    method: "DELETE",
  });
}
