
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from backend.database import Base


class AmbulanceAssignment(Base):
    __tablename__ = "ambulance_assignments"

    id = Column(Integer, primary_key=True, index=True)

    incident_id = Column(
        Integer,
        ForeignKey("incidents.id"),
        nullable=False
    )

    ambulance_id = Column(
        Integer,
        ForeignKey("ambulances.id"),
        nullable=False
    )

    status = Column(String, default="assigned")

    assigned_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
