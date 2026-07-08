import json
import os
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "database.json"

def _load_db() -> dict:
    if not DB_PATH.exists():
        return {"suppliers": [], "professionals": [], "projects": []}
    with open(DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def search_entities(entity_type: str, query: str = None, filters: dict = None) -> list:
    """
    Search database for records of entity_type (suppliers, professionals, projects).
    Supports partial text matching on name/description/skills and exact/comparison filtering on attributes.
    """
    db = _load_db()
    entities = db.get(entity_type, [])
    results = []

    for entity in entities:
        # Match search query (text match)
        if query:
            q = query.lower()
            name_match = q in entity.get("name", "").lower() if "name" in entity else False
            title_match = q in entity.get("title", "").lower() if "title" in entity else False
            desc_match = q in entity.get("description", "").lower() if "description" in entity else False
            skills_match = False
            if "skills" in entity:
                skills_match = any(q in skill.lower() for skill in entity["skills"])
            
            if not (name_match or title_match or desc_match or skills_match):
                continue

        # Match filter fields
        match_filters = True
        if filters:
            for field, value in filters.items():
                if field not in entity:
                    match_filters = False
                    break
                
                entity_val = entity[field]

                # Special certification handling
                if field == "certifications":
                    if isinstance(value, str):
                        if value not in entity_val:
                            match_filters = False
                            break
                    elif isinstance(value, list):
                        if not all(c in entity_val for c in value):
                            match_filters = False
                            break
                    elif isinstance(value, dict):
                        for cert_name, required in value.items():
                            if required and cert_name not in entity_val:
                                match_filters = False
                                break

                # Special skills list matching
                elif field in ["skills", "skills_required"]:
                    required_skills = value if isinstance(value, list) else [value]
                    entity_skills = entity_val if isinstance(entity_val, list) else []
                    entity_skills_lower = [s.lower() for s in entity_skills]
                    if not all(rs.lower() in entity_skills_lower for rs in required_skills):
                        match_filters = False
                        break

                # Numeric comparison filtering
                elif field == "lead_time":
                    # For lead time, check if entity_val <= value (since we want lead time <= constraint)
                    if entity_val is None or not isinstance(entity_val, (int, float)) or entity_val > value:
                        match_filters = False
                        break
                elif field == "rate":
                    # For rate, check if entity_val <= value (hourly rate <= constraint)
                    if entity_val is None or not isinstance(entity_val, (int, float)) or entity_val > value:
                        match_filters = False
                        break
                elif field == "capacity":
                    # For capacity, check if entity_val >= value (capacity >= constraint)
                    if entity_val is None or not isinstance(entity_val, (int, float)) or entity_val < value:
                        match_filters = False
                        break
                elif field == "budget":
                    # For budget, check if entity_val >= value (budget >= constraint)
                    if entity_val is None or not isinstance(entity_val, (int, float)) or entity_val < value:
                        match_filters = False
                        break

                # Default exact/substring match
                else:
                    if isinstance(entity_val, str) and isinstance(value, str):
                        if value.lower() not in entity_val.lower():
                            match_filters = False
                            break
                    elif entity_val != value:
                        match_filters = False
                        break

        if match_filters:
            results.append(entity)

    return results

def get_entity_details(entity_type: str, entity_id: str) -> dict:
    """
    Get detailed information about an entity by its unique ID.
    """
    db = _load_db()
    entities = db.get(entity_type, [])
    for entity in entities:
        if entity.get("id") == entity_id:
            return entity
    return None
