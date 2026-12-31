# BERTH GO




BERTH GO is a railway booking app with a React/Vite client and a FastAPI service backed by SQLite. It uses fictional routes, stations, train numbers, and schedules.


## Live Links

- [Open BERTH GO](https://berthgot.vercel.app/)
- [Explore the API](https://berthgo-api.onrender.com/docs)


## Run locally

Requirements: Python 3.10+ and Node.js 20+.

```bash
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload --env-file .env
```

In another terminal:

```bash
npm install
npm run dev
```

The frontend is at `http://localhost:5173`; the API and interactive docs are at `http://localhost:8000` and `/docs`.

`DATABASE_PATH` selects the SQLite file (defaults to `./berthgo.db`). In local development, Vite proxies `/api` requests to `http://127.0.0.1:8000`, so the browser only needs the frontend URL. For a separate deployed API, set `VITE_API_URL` to its public base URL when building the frontend. Copy `.env.example` to `.env` to configure either value. Vite loads `VITE_*` variables from the project root; the backend reads `DATABASE_PATH` from its process environment.

## Deploy

The frontend can be hosted on Vercel and the API on Render.

1. In Render, create a Blueprint from this repository and deploy `render.yaml`. The API health check is available at `/health`.
2. In Vercel, import the same repository with the project root set to the repository root (`.`), build command `npm run build`, and output directory `dist`. Set `VITE_API_URL` to the deployed Render API URL, then deploy.
3. Copy the Vercel site origin (for example, `https://berthgo.vercel.app`) into the Render service's `CORS_ORIGINS` environment variable and redeploy the API.

The Render Blueprint uses a free web service and SQLite at `./berthgo.db`. Free service filesystems are ephemeral, so bookings can be lost when the service restarts or redeploys. For persistent bookings, attach a paid Render disk and set `DATABASE_PATH` to a file under its mount path, or migrate the app to PostgreSQL. The SQLite database in your Codespace is local and is not uploaded by deployment.

## Booking and queue behavior

Each booking operation opens a SQLite connection and starts `BEGIN IMMEDIATE`. SQLite obtains the write lock before reading inventory, so simultaneous requests cannot both claim the same confirmed seats. The transaction allocates confirmed seats first, then the two RAC places, then a FIFO waitlist position, and inserts the booking with a unique, randomly generated 10-digit PNR. Inventory and booking updates commit together or roll back together.

When a booking is cancelled, cancellation and reallocation share the same transaction. RAC bookings are prioritized, then the FIFO waitlist; the oldest booking is promoted to confirmed when its passenger group fits. A new booking cannot jump ahead of an existing queue, even if its smaller group could use a partial opening. Newly freed RAC places are then filled from the front of the waitlist. Waitlist positions are calculated from the current queue, so they remain compact after cancellations and promotions.

## Checks

```bash
pytest backend/tests
npm run build
```
