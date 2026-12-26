
from sqlalchemy import Column, Integer, String, Float, Boolean
from backend.database import Base


class Hospital(Base):
    __tablename__ = "hospitals"

    id = Column(Integer, primary_key=True, index=True)

    hospital_name = Column(String, nullable=False)

    address = Column(String, nullable=False)

    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    contact_number = Column(String, nullable=True)

    trauma_care = Column(Boolean, default=False)

    emergency_care = Column(Boolean, default=True)

    has_icu = Column(Boolean, default=False)

    availability_status = Column(
        String,
        default="unknown"
    )

    is_simulated = Column(Boolean, default=True)
