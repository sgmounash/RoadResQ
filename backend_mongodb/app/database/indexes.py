def create_indexes(db):
    # Hospitals
    db.hospitals.create_index("hospital_id", unique=True)
    db.hospitals.create_index([("latitude", 1), ("longitude", 1)])

    # Incidents
    db.incidents.create_index("incident_id", unique=True)
    db.incidents.create_index([("incident_status", 1), ("created_at", -1)])
    db.incidents.create_index([("created_at", -1)])

    # Ambulances
    db.ambulances.create_index("ambulance_id", unique=True)
    db.ambulances.create_index(
        [("availability_status", 1), ("ambulance_type", 1)]
    )
    db.ambulances.create_index("assigned_incident_id")

    # Communications
    db.communications.create_index("communication_id", unique=True)
    db.communications.create_index([("incident_id", 1), ("created_at", -1)])
    db.communications.create_index(
        [("notification_status", 1), ("notification_time", -1)]
    )

    # Handovers
    db.handovers.create_index("handover_id", unique=True)
    db.handovers.create_index([("incident_id", 1), ("created_at", -1)])

    return {
        "hospitals": db.hospitals.index_information(),
        "incidents": db.incidents.index_information(),
        "ambulances": db.ambulances.index_information(),
        "communications": db.communications.index_information(),
        "handovers": db.handovers.index_information(),
    }
