"""
Utilities for diffing patient data snapshots to identify recent clinical updates.

compute_recent_updates() is the primary entry point for the update_coverage evaluator.
Its implementation depends on the shape of patient data in each repo — see Open Question #2
in the technical spec before filling this in.
"""
from datetime import datetime, timedelta


def compute_recent_updates(patient_data: dict, lookback_hours: int = 48) -> list[dict]:
    """
    Return a list of recent clinical updates from patient_data.

    Each item: {"description": str, "type": "diagnosis|medication|allergy", "timestamp": str}

    Placeholder: walks any top-level list fields looking for items with a
    "updated_at" or "created_at" key within lookback_hours. Replace with
    repo-specific field names once the schema is known.
    """
    cutoff = datetime.utcnow() - timedelta(hours=lookback_hours)
    updates = []

    timestamp_keys = ("updated_at", "created_at", "date", "recorded_at")
    type_hints = {
        "diagnoses": "diagnosis",
        "medications": "medication",
        "allergies": "allergy",
    }

    for field, update_type in type_hints.items():
        items = patient_data.get(field, [])
        if not isinstance(items, list):
            continue
        for item in items:
            for ts_key in timestamp_keys:
                raw = item.get(ts_key)
                if not raw:
                    continue
                try:
                    ts = datetime.fromisoformat(str(raw).replace("Z", "+00:00")).replace(tzinfo=None)
                    if ts >= cutoff:
                        updates.append({
                            "description": item.get("name") or item.get("description") or str(item),
                            "type": update_type,
                            "timestamp": str(raw),
                        })
                except ValueError:
                    pass
                break

    return updates
