import { useEffect, useState } from "react";
import { cancelBooking, createBooking, fetchBooking, searchTrains } from "./api.js";

const STATIONS = [
  { code: "MUM", name: "Mumbai Central" },
  { code: "PUN", name: "Pune Junction" },
  { code: "GOA", name: "Panaji Central" },
  { code: "SUR", name: "Surat City" },
  { code: "NAS", name: "Nashik Road" },
  { code: "BLR", name: "Bengaluru South" },
];
const CLASSES = ["SL", "3A", "2A"];
const today = new Date().toISOString().slice(0, 10);
const formatDate = (date) =>
  new Date(`${date}T12:00:00`).toLocaleDateString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
  });

function App() {
  const [form, setForm] = useState({
    origin: "MUM",
    destination: "PUN",
    travelDate: today,
    passengerCount: "1",
  });
  const [trains, setTrains] = useState([]);
  const [searched, setSearched] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [bookingMessage, setBookingMessage] = useState("");
  const [bookingError, setBookingError] = useState("");
  const [busyClass, setBusyClass] = useState("");
  const [bookingForm, setBookingForm] = useState({ passenger_name: "", email: "" });
  const [selected, setSelected] = useState(null);
  const [lookupPnr, setLookupPnr] = useState("");
  const [lookup, setLookup] = useState(null);
  const [lookupBusy, setLookupBusy] = useState(false);
  const [lookupError, setLookupError] = useState("");

  async function runSearch(event) {
    event?.preventDefault();
    setLoading(true);
    setSearched(true);
    setError("");
    setBookingMessage("");
    try {
      const results = await searchTrains(form);
      setTrains(results);
    } catch (issue) {
      setTrains([]);
      setError(issue.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    runSearch();
  }, []);

  function updateForm(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  function swapRoute() {
    setForm((current) => ({
      ...current,
      origin: current.destination,
      destination: current.origin,
    }));
  }

  async function submitBooking(event) {
    event.preventDefault();
    if (!selected) return;
    setBusyClass(`${selected.train.id}-${selected.travelClass}`);
    setBookingMessage("");
    setBookingError("");
    try {
      const booking = await createBooking({
        train_id: selected.train.id,
        travel_date: form.travelDate,
        travel_class: selected.travelClass,
        passenger_count: Number(form.passengerCount),
        passenger_name: bookingForm.passenger_name,
        email: bookingForm.email,
      });
      setBookingMessage(`Booking placed. Your PNR is ${booking.pnr} · ${booking.status}.`);
      setSelected(null);
      setBookingForm({ passenger_name: "", email: "" });
      await runSearch();
    } catch (issue) {
      setBookingError(issue.message);
    } finally {
      setBusyClass("");
    }
  }

  async function manageBooking(event, action = "lookup") {
    event.preventDefault();
    setLookupBusy(true);
    setLookupError("");
    setLookup(null);
    try {
      const result = action === "cancel" ? await cancelBooking(lookupPnr.trim()) : await fetchBooking(lookupPnr.trim());
      setLookup(result);
      if (action === "cancel") setLookupError("Booking cancelled successfully.");
    } catch (issue) {
      setLookupError(issue.message);
    } finally {
      setLookupBusy(false);
    }
  }

  const stationName = (code) => STATIONS.find((station) => station.code === code)?.name || code;

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" aria-label="BERTH GO home">
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 32 32" fill="none">
              <path d="M10 4h12a4 4 0 0 1 4 4v11a5 5 0 0 1-5 5H11a5 5 0 0 1-5-5V8a4 4 0 0 1 4-4Z" />
              <path d="M8 12h16v6H8zM11 8h10M10 22h12M11 27l-2 2m12-2 2 2" />
              <circle cx="11" cy="20" r="1" />
              <circle cx="21" cy="20" r="1" />
            </svg>
          </span>
          <span>BERTH<span className="brand-light">GO</span></span>
        </a>
        <nav className="top-links" aria-label="Main navigation">
          <a className="active" href="#journeys">Find trains</a>
          <a href="#manage">Manage booking</a>
        </nav>
        <div className="top-note"><span className="live-dot" /> Your next stop starts here</div>
      </header>

      <main>
        <section className="hero">
          <div className="hero-copy">
            <p className="eyebrow"><span className="eyebrow-line" /> A BETTER WAY TO GET THERE</p>
            <h1>Make the journey<br />part of the <em>story.</em></h1>
            <p className="hero-description">Thoughtful rail travel, from the first search to the last station.</p>
          </div>
          <div className="hero-stamp" aria-hidden="true">
            <span className="stamp-sun">✳</span>
            <span>GOOD<br />TRIPS<br /><b>BEGIN HERE</b></span>
          </div>
          <div className="hero-track" aria-hidden="true"><span /><span /><span /><span /><span /></div>
        </section>

        <section className="search-wrap" aria-label="Search journeys">
          <form className="search-card" onSubmit={runSearch}>
            <div className="search-heading">
              <div><span className="section-index">01 / PLAN</span><h2>Where to next?</h2></div>
              <span className="search-caption">FIND YOUR RIDE <span>↘</span></span>
            </div>
            <div className="search-fields">
              <label className="field station-field">
                <span>FROM</span>
                <select name="origin" value={form.origin} onChange={updateForm}>
                  {STATIONS.map((station) => <option key={station.code} value={station.code}>{station.name}</option>)}
                </select>
                <small>{form.origin} · DEPARTURE</small>
              </label>
              <button className="swap-button" type="button" onClick={swapRoute} aria-label="Swap origin and destination">⇄</button>
              <label className="field station-field">
                <span>TO</span>
                <select name="destination" value={form.destination} onChange={updateForm}>
                  {STATIONS.map((station) => <option key={station.code} value={station.code}>{station.name}</option>)}
                </select>
                <small>{form.destination} · ARRIVAL</small>
              </label>
              <label className="field date-field">
                <span>TRAVEL DATE</span>
                <input name="travelDate" type="date" value={form.travelDate} min={today} onChange={updateForm} required />
                <small>{formatDate(form.travelDate)}</small>
              </label>
              <label className="field passenger-field">
                <span>TRAVELLERS</span>
                <select name="passengerCount" value={form.passengerCount} onChange={updateForm}>
                  {[1, 2, 3, 4, 5, 6].map((count) => <option key={count} value={count}>{count} {count === 1 ? "traveller" : "travellers"}</option>)}
                </select>
                <small>UP TO 6 PEOPLE</small>
              </label>
              <button className="search-button" type="submit" disabled={loading}>
                {loading ? <span className="button-spinner" /> : <>Search trains <span>↗</span></>}
              </button>
            </div>
          </form>
        </section>

        <section className="journeys" id="journeys">
          <div className="section-heading">
            <div><span className="section-index">02 / YOUR OPTIONS</span><h2>On the right track</h2></div>
            {searched && !loading && !error && <span className="results-count">{trains.length} JOURNEYS <i>·</i> {formatDate(form.travelDate).toUpperCase()}</span>}
          </div>

          {loading && <div className="state-card"><span className="large-spinner" /><p>Finding your way...</p></div>}
          {!loading && error && <div className="state-card state-error"><span>!</span><p>{error}</p><button className="text-button" onClick={runSearch}>Try again ↗</button></div>}
          {!loading && !error && searched && trains.length === 0 && <div className="state-card"><span className="empty-icon">⌁</span><p>No trains on this route just yet.</p><small>Try another pair of stations to find your journey.</small></div>}
          {!loading && !error && trains.length > 0 && (
            <div className="train-list">
              {trains.map((train, index) => (
                <article className="train-card" key={train.id}>
                  <div className="train-topline">
                    <div className="train-identity"><span className="train-number">{train.number}</span><span className="train-dot">·</span><span>{train.name}</span></div>
                    <span className="train-index">0{index + 1} <span>—</span> 0{trains.length}</span>
                  </div>
                  <div className="train-main">
                    <div className="station-time"><strong>{train.departure}</strong><span>{stationName(train.origin)}</span><small>{train.origin}</small></div>
                    <div className="route-duration"><span>{train.duration}</span><div className="route-line"><i /><i /></div><small>DIRECT</small></div>
                    <div className="station-time arrival"><strong>{train.arrival}</strong><span>{stationName(train.destination)}</span><small>{train.destination}</small></div>
                    <div className="journey-date"><span>TRAVEL DATE</span><strong>{formatDate(form.travelDate)}</strong><small>FICTIONAL SCHEDULE</small></div>
                  </div>
                  <div className="class-row">
                    {CLASSES.map((travelClass) => {
                      const availability = train.classes[travelClass];
                      const key = `${train.id}-${travelClass}`;
                      const availabilityText = availability.booking_status === "CONFIRMED"
                        ? `${availability.seats_remaining} seats left`
                        : availability.booking_status === "RAC"
                          ? "RAC available"
                          : availability.waitlist_count
                            ? `WL · ${availability.waitlist_count} waiting`
                            : "Waitlist open";
                      return (
                        <button className={`class-option ${selected?.train.id === train.id && selected?.travelClass === travelClass ? "class-selected" : ""}`} key={travelClass} onClick={() => { setSelected({ train, travelClass }); setBookingError(""); setBookingMessage(""); }}>
                          <span className="class-code">{travelClass}</span>
                          <span className={`availability ${availability.booking_status === "CONFIRMED" ? "available" : "limited"}`}><i />{availabilityText}</span>
                          <strong>₹{availability.fare.toLocaleString("en-IN")} <small>/ person</small></strong>
                          <span className="select-arrow">↗</span>
                        </button>
                      );
                    })}
                  </div>
                  {selected?.train.id === train.id && (
                    <form className="booking-form" onSubmit={submitBooking}>
                      <div className="booking-intro"><span className="section-index">RESERVE {selected.travelClass}</span><strong>Make it yours.</strong><small>{form.passengerCount} traveller{Number(form.passengerCount) > 1 ? "s" : ""} · ₹{(train.classes[selected.travelClass].fare * Number(form.passengerCount)).toLocaleString("en-IN")} total</small></div>
                      <label><span>PASSENGER NAME</span><input required minLength="2" maxLength="80" autoComplete="name" value={bookingForm.passenger_name} onChange={(event) => setBookingForm({ ...bookingForm, passenger_name: event.target.value })} placeholder="Name on the ticket" /></label>
                      <label><span>EMAIL ADDRESS</span><input required type="email" autoComplete="email" value={bookingForm.email} onChange={(event) => setBookingForm({ ...bookingForm, email: event.target.value })} placeholder="you@example.com" /></label>
                      <button className="reserve-button" type="submit" disabled={Boolean(busyClass)}>{busyClass === `${train.id}-${selected.travelClass}` ? "Reserving..." : "Reserve seats ↗"}</button>
                      {bookingError && <p className="inline-error" role="alert">{bookingError}</p>}
                    </form>
                  )}
                </article>
              ))}
            </div>
          )}
          {bookingMessage && <div className="success-banner" role="status"><span>✓</span>{bookingMessage}<button onClick={() => { setLookupPnr(bookingMessage.match(/\d{10}/)?.[0] || ""); document.querySelector("#manage")?.scrollIntoView({ behavior: "smooth" }); }}>Manage booking ↗</button></div>}
        </section>

        <section className="manage-section" id="manage">
          <div className="manage-copy"><span className="section-index">03 / AFTER BOOKING</span><h2>Your plans,<br /><em>in your hands.</em></h2><p>Look up a reservation or cancel it when plans change. Your PNR is all you need.</p></div>
          <form className="manage-card" onSubmit={(event) => manageBooking(event)}>
            <span className="manage-icon">↗</span>
            <h3>Manage a booking</h3>
            <p>Enter the 10-digit PNR from your ticket.</p>
            <label className="pnr-input"><span>BOOKING REFERENCE</span><input value={lookupPnr} onChange={(event) => setLookupPnr(event.target.value.replace(/\D/g, "").slice(0, 10))} inputMode="numeric" pattern="\d{10}" minLength="10" placeholder="e.g. 4829017356" required /></label>
            <button className="lookup-button" type="submit" disabled={lookupBusy}>{lookupBusy ? "Looking up..." : "Find my booking ↗"}</button>
            {lookupError && <p className={lookup ? "inline-success" : "inline-error"} role="status">{lookupError}</p>}
            {lookup && <div className="booking-detail"><strong>{lookup.status}</strong><span>{lookup.passenger_name} · {lookup.passenger_count} traveller{lookup.passenger_count > 1 ? "s" : ""}</span><span>{lookup.travel_class} · {formatDate(lookup.travel_date)}</span>{lookup.status !== "CANCELLED" && <button type="button" className="cancel-button" onClick={(event) => manageBooking(event, "cancel")} disabled={lookupBusy}>Cancel booking</button>}</div>}
          </form>
        </section>
      </main>

      <footer className="footer"><a className="brand" href="#"><span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 32 32" fill="none"><path d="M10 4h12a4 4 0 0 1 4 4v11a5 5 0 0 1-5 5H11a5 5 0 0 1-5-5V8a4 4 0 0 1 4-4Z" /><path d="M8 12h16v6H8zM11 8h10M10 22h12M11 27l-2 2m12-2 2 2" /><circle cx="11" cy="20" r="1" /><circle cx="21" cy="20" r="1" /></svg></span><span>BERTH<span className="brand-light">GO</span></span></a><span>FICTIONAL RAILWAYS · MADE FOR THE JOURNEY</span><a href="#journeys">Back to top ↑</a></footer>
    </div>
  );
}

export default App;
