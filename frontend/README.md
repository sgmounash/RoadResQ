# RoadResQ Frontend

Streamlit dispatcher and incident-reporting interface for the authoritative FastAPI service in `../backend_mongodb/`.

## Run locally

1. Start the backend from the repository root:

   ```powershell
   cd backend_mongodb
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
   ```

2. In another terminal, create the frontend environment:

   ```powershell
   cd frontend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   if (!(Test-Path .env)) { Copy-Item .env.example .env }
   ```

3. Set `ROADRESQ_DISPATCHER_API_KEY` in `frontend/.env` or in Streamlit secrets. Keep the key private and do not commit it. The base URL defaults to `http://127.0.0.1:8001`; override it with `ROADRESQ_API_BASE_URL` if needed. The setup command only creates `.env` when it does not already exist.

4. Launch the app:

   ```powershell
   streamlit run streamlit_app.py
   ```

## Pages and backend integration

| Page | Backend operations |
|---|---|
| Dispatcher Dashboard | Health, incident/ambulance/hospital/communication lists, per-incident handover lists and dispatcher incident detail |
| Report Incident | `POST /api/incidents` |
| Incident Management | `GET /api/incidents`, `GET /api/incidents/{id}`, `PATCH /api/incidents/{id}` |
| Hospitals & Recommendations | Public hospital list/detail/nearby lookups; protected incident recommendations |
| Ambulance Management | Protected ambulance list and status/assignment patch |
| Emergency Communications | Protected list/create/notification status/call-summary operations |
| Hospital Readiness | Protected communication list and readiness status patch |
| Hospital Handover | Protected per-incident list, create and pending-record patch |
| System Health | Public health endpoint and authenticated dispatcher request |

The live frontend only sends fields accepted by the current backend schemas. Unknown values stay visible as `Unknown`. Live map views use backend coordinates; Demo Mode maps use clearly marked sample coordinates. Neither mode shows routes, traffic, tracking or ETAs. Communication and handover records are labelled simulated/prototype records. The backend's dispatcher detail response currently omits most of the original incident submission, and the dashboard does not reconstruct that missing data.

## Offline Demo Mode

Demo Mode lets you show all nine pages without MongoDB, a backend process, or a dispatcher key. It uses only clearly marked `SAMPLE` / `SIMULATED` fixture records. Edits are kept in the current Streamlit session and are discarded when that session ends. The app does not contact FastAPI or MongoDB while Demo Mode is enabled.

After installing the frontend dependencies, start it in a PowerShell window:

```powershell
cd C:\Users\sowmi\RoadResQ\frontend
$env:ROADRESQ_DEMO_MODE = "true"
streamlit run streamlit_app.py
```

You can also set `ROADRESQ_DEMO_MODE=true` in `frontend/.env`. The mode defaults to `false`; with it off, the existing live API client is used. Leave `ROADRESQ_DISPATCHER_API_KEY` empty for the offline demo.

## Frontend checks

From `frontend/`, run `python -m pytest` for API-client, demo-client and page-render checks. These page checks use a lightweight Streamlit UI stub so they can run before Streamlit is installed. Install requirements and open the app in a browser for visual inspection.

## Configuration

Supported configuration sources are environment variables, `frontend/.env`, or Streamlit secrets:

```toml
ROADRESQ_API_BASE_URL = "http://127.0.0.1:8001"
ROADRESQ_DISPATCHER_API_KEY = "your-local-dispatcher-key"
```

Never include a real API key in screenshots, source control, or a public deployment.
