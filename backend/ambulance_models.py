
from sqlalchemy import Column, Integer, String, Float, Boolean

from backend.database import Base


class Ambulance(Base):
    __tablename__ = "ambulances"

    id = Column(Integer, primary_key=True, index=True)

    vehicle_number = Column(String, unique=True, nullable=False)

    driver_name = Column(String, nullable=True)

    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    status = Column(String, default="available")

    is_simulated = Column(Boolean, default=True)
