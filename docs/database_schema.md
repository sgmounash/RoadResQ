# RoadResQ MongoDB Database Schema
**Revised design — incorporates Member 1's confirmed reporting and assessment requirements**

## 1. Scope and design principles

RoadResQ is a prototype for accident reporting and emergency coordination. It does not contact 112, 108, hospitals, or ambulance services. Communication records are simulated records only.

The backend uses MongoDB and exactly five collections:

1. `hospitals`
2. `incidents`
3. `ambulances`
4. `communications`
5. `handovers`

Use synchronous PyMongo consistently. Store timestamps as UTC BSON Dates and return ISO 8601 timestamps with offsets. Accident date/time entered by a reporter is separate from the server's report-submission timestamp.

### Data origin

Every record includes:
- `data_type`: `documented`, `simulated`, or `user_entered`
- `source`
- `created_at`
- `updated_at`

The server assigns `data_type` and `source`; clients cannot set them. API responses include computed `is_simulated`. Records that depend on simulated records must be clearly identified as simulated where applicable.

Communications are always simulated and must always display this warning:

> SIMULATED NOTIFICATION. RoadResQ sent no message. Statuses and call records are prototype entries and do not show that any hospital was contacted or replied.

No real victim personal information should be used in demo data.

## 2. Hospitals collection

Collection: `hospitals`

Suggested document:

```json
{
  "hospital_id": "SIM-HOS-001",
  "hospital_name": "SIMULATED Hospital 01",
  "latitude": 11.02,
  "longitude": 76.97,
  "facility_type": "Simulated facility",
  "emergency_department": true,
  "trauma_care": null,
  "icu_available": false,
  "operating_hours": "24x7",
  "capability_data_type": "simulated",
  "data_type": "simulated",
  "source": "roadresq-demo-generator",
  "source_url": null,
  "verified_on": null,
  "capability_sources": null,
  "created_at": "BSON Date",
  "updated_at": "BSON Date"
}
```

Rules:
- Documented hospitals require `source`, `source_url`, and `verified_on`.
- Every non-null documented capability requires a corresponding capability source.
- Unknown capability is `null`. Use `false` only when a source explicitly confirms absence.
- Documented hospitals cannot be given simulated capabilities.
- Simulated hospital names and IDs must be unmistakably synthetic (for example, `SIMULATED Hospital 01`, `SIM-HOS-001`).
- Do not infer current bed availability, staffing, or readiness.
- OpenStreetMap may support name/location with attribution, but not clinical capabilities.

## 3. Incidents collection

Collection: `incidents`

An incident stores the original reporter submission, later dispatcher follow-up, assessment records, and attachment metadata. Keep reporter-provided information distinct from dispatcher-entered information. Preserve conflicting reports rather than overwriting one with another.

### 3.1 Reporter submission

Suggested structure:

```json
{
  "incident_id": "INC-...",
  "reporter_submission": {
    "location": {
      "latitude": null,
      "longitude": null,
      "landmark": null,
      "manual_correction": null,
      "location_status": "provided"
    },
    "accident_datetime": {
      "reported_date": null,
      "reported_time": null,
      "reporting_time": "BSON Date",
      "timezone": "Asia/Kolkata"
    },
    "accident_type": "Unknown",
    "victims_count": null,
    "victims": [
      {
        "victim_ref": "VIC-001",
        "consciousness": "Unknown"
      }
    ],
    "additional_information": null,
    "reporter_contact": {
      "phone_number": "restricted",
      "name": null
    },
    "attachments": [
      {
        "attachment_id": "ATT-...",
        "file_name": "evidence.jpg",
        "file_type": "image/jpeg",
        "file_size": 123456,
        "storage_reference": null,
        "uploaded_at": "BSON Date"
      }
    ],
    "submitted_at": "BSON Date"
  },
  "dispatcher_follow_up": {
    "visible_bleeding": "Unknown",
    "severe_bleeding": "Unknown",
    "trapped_victims": "Unknown",
    "fire_smoke": "Unknown",
    "notes": null,
    "follow_up_history": []
  },
  "verification": {
    "location_verification_required": true,
    "information_verification_required": true,
    "conflicting_reports": false,
    "flags": []
  },
  "incident_status": "Reported",
  "status_history": [],
  "assessment": {
    "status": "not_configured",
    "current_version": null,
    "current_recommendation": null,
    "dispatcher_decision": null,
    "history": []
  },
  "data_type": "user_entered",
  "source": "api",
  "created_at": "BSON Date",
  "updated_at": "BSON Date"
}
```

This is a logical example; exact field names and enums must be implemented consistently with the API contract.

### 3.2 Accident type

Allowed values:
- `Two-wheeler collision`
- `Car collision`
- `Multi-vehicle collision`
- `Pedestrian accident`
- `Vehicle rollover`
- `Other`
- `Unknown`

If `Other` is selected, allow a short description. Do not reject an incomplete report merely because the accident type is unknown.

### 3.3 Accident time and reporting time

- Record the server-generated submission time automatically.
- Allow the reporter to enter or correct the accident date/time.
- Keep the reported accident time separate from `submitted_at`.
- Use `Asia/Kolkata` for the local accident-time interpretation.
- Store system timestamps as UTC BSON Dates.
- Validate individual date/time fields; do not reject an otherwise useful report solely because a non-critical field is missing.

### 3.4 Location

- Accept GPS coordinates, manual correction, and a landmark/description.
- Accept a report with missing coordinates or incomplete location details.
- Set a location-verification flag when location is missing or uncertain.
- Never invent coordinates or silently substitute the reporter's device location.
- Preserve the original location report if a dispatcher later corrects or verifies it.

### 3.5 Victims and consciousness

- `victims_count` is a positive integer or `null` when unknown.
- Store consciousness separately for each victim.
- Allowed `consciousness` values: `Conscious`, `Unconscious`, `Unknown`.
- Do not infer an individual victim's condition from an incident-level total.
- When victim count is unknown, do not fabricate victim entries.
- If the reporter cannot distinguish individual victims, retain the information as an unallocated report and flag it for verification rather than inventing per-victim details.
- The incident assessment may summarize reported victim conditions and highlight the most concerning reported condition.
- Category counts, if later added, must not exceed a known victim count.

### 3.6 Dispatcher follow-up and uncertainty

The reporter's original answers and dispatcher follow-up must be stored separately.

For visible bleeding, severe bleeding, trapped victims, and fire/smoke, use an explicit three-state representation such as `Yes`, `No`, `Unknown`. `Unknown` must remain unknown until verified.

- A bystander report of visible bleeding is not automatically a confirmed report of severe bleeding.
- Severe bleeding may be recorded as a critical indicator only when it is actually reported/verified as severe under the approved process.
- Record who entered a follow-up, when it was entered, and the source of the information.
- Preserve conflicting reports and flag them for verification; do not overwrite either report.

### 3.7 Attachments

For the initial prototype, store attachment metadata and a storage reference only. Actual file upload/storage is out of scope.

Fields:
- `attachment_id`
- `file_name`
- `file_type`
- `file_size`
- `storage_reference`
- `uploaded_at`

Do not store raw photo/video binary data in the incident document. Validate permitted media types and reasonable size limits in the API once agreed. A metadata reference does not mean the file itself has been uploaded or is accessible.

### 3.8 Reporter contact and privacy

- Reporter phone number is required by the reporting form; name is optional.
- Validate and store the phone number carefully.
- Do not expose reporter phone number or name in public hospital endpoints or unrestricted public incident responses.
- Restrict contact details to authorized dispatcher access.
- Do not put real phone numbers in synthetic demo data.

### 3.9 Incident status

Allowed values:
- `Reported`
- `In progress`
- `Closed`
- `Cancelled`

Allowed transitions:
- `Reported` → `In progress` or `Cancelled`
- `In progress` → `Closed` or `Cancelled`
- `Closed` and `Cancelled` are final

Maintain `status_history` with old/new status, timestamp, and actor/source.

## 4. Assessment data within incidents

Assessment logic is separate from the incident report and must not be invented by the backend implementation.

### 4.1 Confirmed assessment principles

Member 1 confirmed:
- Unconscious victim is a critical indicator.
- Severe bleeding is a critical indicator.
- Trapped victim is a critical indicator.
- Multiple concerning conditions are a critical indicator.
- Multiple victims alone create a resource-requirement flag; they do not automatically make an incident Critical.
- Fire/smoke is critical when victims are reported present; otherwise it produces an environmental-hazard warning.
- Dispatcher decides between Moderate and Low.
- The system recommends; the dispatcher confirms or modifies.
- Unknown information remains Unknown and requests verification.
- Conflicting reports are preserved and flagged.
- Assessment history is versioned.
- The assessment output is a complete structured assessment package.

### 4.2 Not yet specified

Do not invent:
- Numeric scores or thresholds.
- A complete rule for every combination of indicators.
- A rule that assigns Moderate versus Low.
- Clinical diagnosis or treatment advice.
- Automatic dispatch or hospital selection decisions.

Until detailed, approved rules are supplied, the assessment service returns `not_configured` while preserving submitted facts, uncertainty flags, and dispatcher-entered decisions.

### 4.3 Assessment record

When approved rules are implemented, each assessment version should record:
- `assessment_version`
- `rule_set_version`
- `created_at`
- `system_recommendation`
- `critical_indicators`
- `resource_requirement_flags`
- `environmental_hazard_warnings`
- `unknown_information`
- `verification_flags`
- `conflicting_reports`
- `dispatcher_decision`
- `dispatcher_notes`
- `confirmed_by`
- `confirmed_at`

Never overwrite a prior assessment version. Store a new version in `assessment.history` when a reassessment occurs.

## 5. Ambulances collection

Collection: `ambulances`

Fields:
- `ambulance_id`
- `ambulance_type`
- `latitude`
- `longitude`
- `availability_status`
- `assigned_incident_id`
- `data_type`
- `source`
- `created_at`
- `updated_at`

Allowed statuses:
- `Available`
- `Assigned`
- `Out of service`

Rules:
- Ambulances are simulated in the prototype.
- `Assigned` requires a valid incident ID.
- `Available` and `Out of service` require `assigned_incident_id: null`.
- Assignment uses one atomic conditional update matching only an Available ambulance with no assigned incident.
- Do not automatically release an ambulance when an incident is closed/cancelled. Dispatcher must explicitly release it.
- If an incident is closed/cancelled while an ambulance remains assigned, return a warning.

## 6. Communications collection

Collection: `communications`

Fields:
- `communication_id`
- `incident_id`
- `hospital_id`
- `delivery_mode` (always `simulated`)
- `notification_status`
- `notification_time`
- `acknowledgement_time`
- `phone_call_required`
- `call_status`
- `call_summary`
- `call_attempts`
- `readiness_status`
- `readiness_updated_at`
- `status_history`
- `data_type`
- `source`
- `created_at`
- `updated_at`

Rules:
- No message, phone call, or external notification is sent by RoadResQ.
- Every communication object and list response must show the mandatory simulation warning.
- Notification statuses: `Pending`, `Sent`, `Acknowledged`, `Failed`.
- Notification transitions: `Pending` → `Sent`/`Failed`; `Sent` → `Acknowledged`/`Failed`. Failed attempts are not retried in-place; create a new record.
- Phone call statuses: `Not required`, `Answered`, `No answer`, `Busy`; null may represent required but not yet attempted if that convention is retained consistently.
- Readiness statuses: `Unknown`, `Confirmed`, `Not confirmed`.
- Notification, phone-call, and readiness changes are independent. Only an explicit dispatcher action changes readiness.
- Answered call sets `phone_call_required` false; No answer/Busy keeps it true.
- Latest call attempt mirrors `call_status`; maximum 20 attempts.
- Acknowledgement/readiness records do not prove real-world contact or hospital readiness.

## 7. Handovers collection

Collection: `handovers`

Fields:
- `handover_id`
- `incident_id`
- `hospital_id`
- `victims_count`
- `unconscious_victims`
- `visible_bleeding`
- `handover_status`
- `handover_time`
- `data_type`
- `source`
- `created_at`
- `updated_at`

Allowed statuses:
- `Pending`
- `Completed`
- `Cancelled`

Rules:
- `Completed` sets `handover_time`.
- `Completed` and `Cancelled` are final.
- Incident cannot be cancelled if prohibited by the agreed incident lifecycle rules.
- Victim totals across non-cancelled handovers cannot exceed a known incident victim count.
- If incident victim count is unknown, do not treat it as zero; apply a clear validation policy and require dispatcher verification where needed.
- Handover does not require a communication acknowledgement or readiness confirmation.
- Handover is a prototype record; no hospital system receives it.

## 8. Relationships and indexes

Relationships:
- incidents 1:N communications; communications N:1 hospitals
- incidents 1:N handovers; handovers N:1 hospitals
- incidents 1:N ambulances by current assignment
- Victims and attachments are embedded in incident documents, not separate collections.

Required indexes:
- Unique business ID on each collection.
- `hospitals`: 2dsphere index on GeoJSON location.
- `incidents`: status/created_at and created_at indexes.
- `ambulances`: availability_status/ambulance_type and assigned_incident_id.
- `communications`: incident_id/created_at and notification_status/notification_time; partial unique index for one live (`Pending`, `Sent`, `Acknowledged`) record per incident/hospital pair.
- `handovers`: incident_id/created_at; partial unique index for one live (`Pending`, `Completed`) record per incident/hospital pair if that remains the approved policy.

MongoDB partial indexes and transactions require a compatible MongoDB deployment. Use Atlas or a local replica set for transaction tests.

## 9. Demo data

The application must run without external datasets. Demo records are synthetic and clearly labelled.

Suggested generator volume:
- 5 simulated hospitals
- 10 simulated incidents
- 6 simulated ambulances
- 8 simulated communications
- 4 simulated handovers

Generator rules:
- Use fixed IDs and a fixed seed.
- Second run inserts only missing records and never overwrites.
- `source` is `roadresq-demo-generator`; IDs begin `SIM-` where applicable.
- Reset may delete only generator-owned simulated records whose IDs are in the generator's fixed allowlist.
- Stop reset if a demo record is referenced by a non-demo record, if a demo ambulance is assigned to a non-demo incident, or if a demo record has been modified through the API unless an explicit, carefully checked override is used.
- Stop the API before reset.
- Never include real reporter phone numbers or real victim data.

## 10. Optional CSV importer

CSV import is optional and is never required at application startup.

- Insert-only; never overwrite existing records.
- Each row must explicitly identify allowed `data_type` and `source`.
- Reject reserved generator source and reserved `SIM-` identifiers.
- Report invalid and duplicate rows clearly.
- Apply the same validation and provenance rules as API-created records.

## 11. Open implementation decisions

The following details still need explicit team agreement before they are hard-coded:
1. Exact per-victim identification method when the total count is known but individual identities are not.
2. Whether a victim-level record should include only consciousness or additional reporter-observed fields.
3. Allowed media MIME types and maximum attachment size metadata.
4. Exact phone-number normalization/format policy.
5. Exact detailed assessment rule set, versioning format, and complete structured output schema.
6. How handover victim totals are handled when incident victim count is unknown.
7. Whether multiple live handovers for the same incident/hospital pair remain prohibited.

Until decisions are made, preserve unknown values and avoid inventing facts or rules.

## Recommendation Data and Limitations

Hospital recommendation results are calculated dynamically and are not
stored as independent clinical decisions.

The prototype uses hospital latitude and longitude for Haversine
straight-line distance ranking.

Existing capability fields:
- emergency_department
- trauma_care
- icu_available

Unknown capability values remain null and are returned as unknown.
Hospital availability and readiness are not inferred.

Recommendations require dispatcher verification. No road-distance,
live availability or clinical suitability integration is implemented.
