# RoadResQ
## Intelligent Crash Response and Emergency Coordination Platform

RoadResQ is a prototype platform designed to support faster, better-coordinated responses to road traffic accidents.

It provides a centralized interface for incident reporting, hospital recommendations, ambulance coordination, emergency communication records, hospital readiness tracking, and victim handover management.

## Problem Statement

After a road accident, delays in reporting, locating appropriate hospitals, coordinating ambulances, and communicating victim information can affect emergency response.

RoadResQ aims to organize these activities through a unified digital platform.

## Key Features

- Road accident incident reporting and management
- Hospital records and nearby hospital recommendations
- Ambulance availability and assignment management
- Emergency communication record management
- Hospital readiness tracking
- Victim handover management and validation
- Dispatcher API-key authentication
- Live API mode and isolated demonstration mode
- System health and integration monitoring

## Technology Stack

### Backend
- Python
- FastAPI
- MongoDB
- PyMongo
- Pydantic

### Frontend
- Streamlit
- Python
- Requests
- Pandas

## Project Structure

```text
RoadResQ/
├── backend/
├── backend_mongodb/
│   ├── app/
│   ├── scripts/
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── docs/
├── frontend/
│   ├── roadresq/
│   ├── pages/
│   ├── tests/
│   ├── streamlit_app.py
│   ├── .env.example
│   └── requirements.txt
├── README.md
└── requirements.txt
```

## Setup Instructions

### 1. Backend setup

Open PowerShell:

```powershell
cd backend_mongodb

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Create a `.env` file using `.env.example` and configure the required MongoDB connection and dispatcher API-key settings.

Never commit `.env` files or credentials.

Start the backend:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Backend API:
http://127.0.0.1:8001

Interactive API documentation:
http://127.0.0.1:8001/docs

### 2. Frontend setup

Open another PowerShell terminal:

```powershell
cd frontend

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Create a `.env` file using `.env.example`.

Configure:

- ROADRESQ_API_BASE_URL
- ROADRESQ_DISPATCHER_API_KEY
- ROADRESQ_DEMO_MODE

For live mode, set ROADRESQ_DEMO_MODE=false.

Start Streamlit:

```powershell
streamlit run streamlit_app.py
```

Open:
http://localhost:8501

### 3. Demonstration mode

Set:

```powershell
$env:ROADRESQ_DEMO_MODE = "true"
streamlit run streamlit_app.py --server.port 8502
```

Demonstration mode uses sample data and does not send requests to FastAPI or MongoDB. Changes are session-only.

## Testing

Backend tests:

```powershell
cd backend_mongodb
python -m pytest -q
```

Frontend tests:

```powershell
cd frontend
python -m pytest -q
```

Latest verified results:

- Backend: 46 tests passed
- Frontend: 35 tests passed

## Important Prototype Limitations

RoadResQ is an innovation prototype, not a replacement for official emergency services.

- No direct integration with emergency number 112.
- No real 108 ambulance dispatch integration.
- No real SMS, phone calls, or automatic hospital notifications.
- No automatic diagnosis or clinical severity prediction.
- No live ambulance GPS tracking.
- Hospital recommendations use straight-line distance rather than traffic-aware road distance.
- Hospital and ambulance availability may be unknown or simulated.
- Hospital readiness depends on manually entered information.

Real emergencies must be reported through official emergency services.

## Team Contributions

The project is developed collaboratively:

- Backend development and database management
- Frontend development and user interface
- Research, data science, and supporting analysis

## Project Purpose

RoadResQ demonstrates how digital coordination can support road accident response, improve information organization, and assist emergency dispatch workflows.

---
**RoadResQ | Road Safety Innovation Challenge 2027**
