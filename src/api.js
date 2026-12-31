const API_URL = import.meta.env.VITE_API_URL || "";

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = Array.isArray(body.detail)
      ? body.detail.map((issue) => issue.msg).join(", ")
      : body.detail || "Something went wrong. Please try again.";
    throw new Error(message);
  }
  return body;
}

export function searchTrains({ origin, destination, travelDate, passengerCount }) {
  const params = new URLSearchParams({
    origin,
    destination,
    travel_date: travelDate,
    passenger_count: String(passengerCount),
  });
  return request(`/api/trains?${params}`);
}

export function createBooking(booking) {
  return request("/api/bookings", { method: "POST", body: JSON.stringify(booking) });
}

export function fetchBooking(pnr) {
  return request(`/api/bookings/${encodeURIComponent(pnr)}`);
}

export function cancelBooking(pnr) {
  return request(`/api/bookings/${encodeURIComponent(pnr)}`, { method: "DELETE" });
}
