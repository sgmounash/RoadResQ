
import math


def calculate_distance(
    latitude1: float,
    longitude1: float,
    latitude2: float,
    longitude2: float
) -> float:
    """
    Calculate distance between two GPS coordinates
    using the Haversine formula.
    Returns distance in kilometres.
    """

    earth_radius = 6371.0

    lat1 = math.radians(latitude1)
    lat2 = math.radians(latitude2)

    delta_lat = math.radians(latitude2 - latitude1)
    delta_lon = math.radians(longitude2 - longitude1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return earth_radius * c


def rank_hospitals(
    incident_latitude: float,
    incident_longitude: float,
    hospitals: list,
    require_trauma: bool = False,
    require_icu: bool = False
) -> list:
    """
    Rank candidate hospitals by documented capabilities
    and distance.

    This is a dispatcher-support shortlist, not a clinical
    triage decision or confirmation of hospital availability.
    """

    recommendations = []

    for hospital in hospitals:

        # Emergency care is required for this shortlist.
        if not hospital.emergency_care:
            continue

        # Optional capability filters.
        if require_trauma and not hospital.trauma_care:
            continue

        if require_icu and not hospital.has_icu:
            continue

        distance = calculate_distance(
            incident_latitude,
            incident_longitude,
            hospital.latitude,
            hospital.longitude
        )

        score = 0
        reasons = []

        if hospital.emergency_care:
            score += 40
            reasons.append("Documented emergency-care capability")

        if hospital.trauma_care:
            score += 30
            reasons.append("Documented trauma-care capability")

        if hospital.has_icu:
            score += 20
            reasons.append("Documented ICU capability")

        # Distance contributes to ranking.
        score += max(0, 10 - distance)

        reasons.append(
            f"Approximately {distance:.2f} km from incident"
        )

        recommendations.append({
            "hospital_id": hospital.id,
            "hospital_name": hospital.hospital_name,
            "distance_km": round(distance, 2),
            "score": round(score, 2),
            "reasons": reasons,
            "availability_status": hospital.availability_status,
            "is_simulated": hospital.is_simulated
        })

    # Highest score first; nearer hospital breaks ties.
    recommendations.sort(
        key=lambda item: (
            -item["score"],
            item["distance_km"]
        )
    )

    return recommendations
