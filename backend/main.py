
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.database import engine, Base, get_db

# Database models
from backend.models import Incident
from backend.ambulance_models import Ambulance
from backend.assignment_models import AmbulanceAssignment
from backend.history_models import IncidentHistory
from backend.hospital_models import Hospital

# Hospital matching algorithm
from backend.hospital_matching import rank_hospitals

# Pydantic schemas
from backend.schemas import (
    IncidentCreate,
    IncidentResponse,
    IncidentStatusUpdate,
    AmbulanceCreate,
    AmbulanceResponse,
    AssignmentCreate,
    AssignmentResponse,
    IncidentHistoryResponse,
    HospitalCreate,
    HospitalResponse
)

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI
app = FastAPI(
    title="RoadResQ API",
    description="Intelligent Crash Response and Emergency Coordination Platform",
    version="1.0.0"
)


# =====================================
# 1. HOME
# =====================================

@app.get("/")
def home():
    return {
        "project": "RoadResQ",
        "message": "RoadResQ Backend is running!",
        "status": "active"
    }


# =====================================
# 2. HEALTH CHECK
# =====================================

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "RoadResQ Backend"
    }


# =====================================
# 3. CREATE INCIDENT
# =====================================

@app.post(
    "/incidents",
    response_model=IncidentResponse,
    status_code=201
)
def create_incident(
    incident: IncidentCreate,
    db: Session = Depends(get_db)
):
    try:
        new_incident = Incident(**incident.model_dump())

        db.add(new_incident)
        db.flush()

        db.add(
            IncidentHistory(
                incident_id=new_incident.id,
                previous_status=None,
                new_status="reported",
                remarks="Incident initially reported."
            )
        )

        db.commit()
        db.refresh(new_incident)

        return new_incident

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save incident."
        )


# =====================================
# 4. GET ALL INCIDENTS
# =====================================

@app.get(
    "/incidents",
    response_model=list[IncidentResponse]
)
def get_incidents(db: Session = Depends(get_db)):
    return (
        db.query(Incident)
        .order_by(Incident.id.desc())
        .all()
    )


# =====================================
# 5. UPDATE INCIDENT STATUS
# =====================================

@app.put(
    "/incidents/{incident_id}/status",
    response_model=IncidentResponse
)
def update_incident_status(
    incident_id: int,
    update: IncidentStatusUpdate,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    previous_status = incident.status

    if previous_status == update.status:
        return incident

    try:
        incident.status = update.status

        db.add(
            IncidentHistory(
                incident_id=incident.id,
                previous_status=previous_status,
                new_status=update.status,
                remarks="Incident status updated."
            )
        )

        db.commit()
        db.refresh(incident)

        return incident

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update incident status."
        )


# =====================================
# 6. REGISTER AMBULANCE
# =====================================

@app.post(
    "/ambulances",
    response_model=AmbulanceResponse,
    status_code=201
)
def register_ambulance(
    ambulance: AmbulanceCreate,
    db: Session = Depends(get_db)
):
    new_ambulance = Ambulance(
        **ambulance.model_dump(),
        is_simulated=True
    )

    db.add(new_ambulance)

    try:
        db.commit()
        db.refresh(new_ambulance)

        return new_ambulance

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This ambulance vehicle number already exists."
        )


# =====================================
# 7. GET ALL AMBULANCES
# =====================================

@app.get(
    "/ambulances",
    response_model=list[AmbulanceResponse]
)
def get_ambulances(db: Session = Depends(get_db)):
    return (
        db.query(Ambulance)
        .order_by(Ambulance.id.desc())
        .all()
    )


# =====================================
# 8. ASSIGN AMBULANCE TO INCIDENT
# =====================================

@app.post(
    "/assignments",
    response_model=AssignmentResponse,
    status_code=201
)
def assign_ambulance(
    assignment: AssignmentCreate,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == assignment.incident_id
    ).first()

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    ambulance = db.query(Ambulance).filter(
        Ambulance.id == assignment.ambulance_id
    ).first()

    if ambulance is None:
        raise HTTPException(
            status_code=404,
            detail="Ambulance not found."
        )

    if ambulance.status != "available":
        raise HTTPException(
            status_code=409,
            detail="Ambulance is not available."
        )

    if incident.status in [
        "dispatched",
        "on_scene",
        "handed_over"
    ]:
        raise HTTPException(
            status_code=409,
            detail="Incident already has an active or completed dispatch."
        )

    try:
        new_assignment = AmbulanceAssignment(
            incident_id=incident.id,
            ambulance_id=ambulance.id,
            status="assigned"
        )

        previous_status = incident.status

        ambulance.status = "assigned"
        incident.status = "dispatched"

        db.add(new_assignment)

        db.add(
            IncidentHistory(
                incident_id=incident.id,
                previous_status=previous_status,
                new_status="dispatched",
                remarks="Ambulance assigned."
            )
        )

        db.commit()
        db.refresh(new_assignment)

        return new_assignment

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to assign ambulance."
        )


# =====================================
# 9. GET INCIDENT HISTORY
# =====================================

@app.get(
    "/incidents/{incident_id}/history",
    response_model=list[IncidentHistoryResponse]
)
def get_incident_history(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    return (
        db.query(IncidentHistory)
        .filter(
            IncidentHistory.incident_id == incident_id
        )
        .order_by(IncidentHistory.id.asc())
        .all()
    )


# =====================================
# 10. REGISTER HOSPITAL
# =====================================

@app.post(
    "/hospitals",
    response_model=HospitalResponse,
    status_code=201
)
def register_hospital(
    hospital: HospitalCreate,
    db: Session = Depends(get_db)
):
    new_hospital = Hospital(
        **hospital.model_dump(),
        is_simulated=True,
        availability_status="unknown"
    )

    db.add(new_hospital)

    try:
        db.commit()
        db.refresh(new_hospital)

        return new_hospital

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to register hospital."
        )


# =====================================
# 11. GET ALL HOSPITALS
# =====================================

@app.get(
    "/hospitals",
    response_model=list[HospitalResponse]
)
def get_hospitals(db: Session = Depends(get_db)):
    return (
        db.query(Hospital)
        .order_by(Hospital.id.desc())
        .all()
    )


# =====================================
# 12. RECOMMENDED HOSPITALS
# =====================================

@app.get(
    "/incidents/{incident_id}/recommended-hospitals"
)
def get_recommended_hospitals(
    incident_id: int,
    require_trauma: bool = False,
    require_icu: bool = False,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    hospitals = db.query(Hospital).all()

    recommendations = rank_hospitals(
        incident_latitude=incident.latitude,
        incident_longitude=incident.longitude,
        hospitals=hospitals,
        require_trauma=require_trauma,
        require_icu=require_icu
    )

    return {
        "incident_id": incident.id,
        "matching_method": (
            "Distance and documented capabilities"
        ),
        "notice": (
            "Decision-support shortlist only. "
            "Availability and suitability must be verified "
            "by emergency personnel."
        ),
        "total_matches": len(recommendations),
        "recommendations": recommendations
    }
