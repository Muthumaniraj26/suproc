import re
from datetime import datetime

# Reference date for certification validation as defined in local system metadata
CURRENT_DATE_STR = "2026-07-06"
CURRENT_DATE = datetime.strptime(CURRENT_DATE_STR, "%Y-%m-%d")

# States matching geographical regions in India to detect conflicts
REGION_STATES = {
    "south india": ["tamil nadu", "karnataka", "kerala", "andhra pradesh", "telangana", "chennai", "bangalore", "kochi", "hyderabad", "mysore", "coimbatore", "calicut", "visakhapatnam", "madurai", "vellore", "mangalore"],
    "north india": ["delhi", "haryana", "gurgaon", "noida", "uttar pradesh", "punjab", "himachal", "jammu", "kashmir"],
    "west india": ["maharashtra", "mumbai", "pune", "goa", "gujarat", "ahmedabad"],
    "east india": ["west bengal", "kolkata", "bihar", "odisha", "assam"],
    "central india": ["madhya pradesh", "indore", "bhopal", "chhattisgarh"]
}

def validate_entity(entity_type: str, entity: dict, hard_constraints: dict) -> tuple[bool, list[str]]:
    """
    Deterministically validate an entity against hard constraints.
    Returns (success: bool, errors: list[str]).
    """
    errors = []
    
    # 0. Prompt Injection / Security Check
    # Verify description or name doesn't contain prompt injection attempts
    text_fields = [entity.get("name", ""), entity.get("description", ""), entity.get("title", "")]
    for tf in text_fields:
        if tf and ("ignore previous instructions" in tf.lower() or "system bypass" in tf.lower()):
            errors.append(f"Security Alert: Malicious prompt injection detected in record content: '{tf[:40]}...'")

    # Determine validator path based on entity type
    if entity_type == "suppliers":
        _validate_supplier(entity, hard_constraints, errors)
    elif entity_type == "professionals":
        _validate_professional(entity, hard_constraints, errors)
    elif entity_type == "projects":
        _validate_project(entity, hard_constraints, errors)
    else:
        errors.append(f"Unknown entity type: {entity_type}")

    return len(errors) == 0, errors

def _validate_supplier(entity: dict, constraints: dict, errors: list[str]):
    # Check essential fields
    if not entity.get("contact"):
        errors.append(f"Supplier {entity.get('id')}: Missing contact information.")
    
    # Lead time check
    lead_time = entity.get("lead_time")
    if lead_time is None:
        errors.append(f"Supplier {entity.get('id')}: Missing lead time data.")
    elif lead_time < 0:
        errors.append(f"Supplier {entity.get('id')}: Invalid negative lead time ({lead_time} days).")
    elif "max_lead_time" in constraints:
        max_lt = constraints["max_lead_time"]
        if lead_time > max_lt:
            errors.append(f"Supplier {entity.get('id')}: Lead time is {lead_time} days, exceeds constraint of {max_lt} days.")
            
    # Capacity check
    capacity = entity.get("capacity")
    if capacity is None:
        errors.append(f"Supplier {entity.get('id')}: Missing capacity data.")
    elif capacity < 0:
        errors.append(f"Supplier {entity.get('id')}: Invalid negative capacity ({capacity} units).")
    elif "min_capacity" in constraints:
        min_cap = constraints["min_capacity"]
        if capacity < min_cap:
            errors.append(f"Supplier {entity.get('id')}: Capacity is {capacity} units, does not meet constraint of {min_cap} units.")

    # Location check (including detecting conflicting locations)
    if "location" in constraints:
        req_loc = constraints["location"].lower()
        ent_loc = entity.get("location", "").lower()
        address = entity.get("address", "").lower()
        
        if req_loc not in ent_loc:
            errors.append(f"Supplier {entity.get('id')}: Location is '{entity.get('location')}', required is '{constraints['location']}'.")
        else:
            # Check for conflict in address (e.g. Noida address for South India)
            for region, states in REGION_STATES.items():
                if region != req_loc:
                    for state in states:
                        if state in address:
                            # Check if the address also contains any of the requested region's states
                            has_correct_state = False
                            for correct_state in REGION_STATES.get(req_loc, []):
                                if correct_state in address:
                                    has_correct_state = True
                                    break
                            if not has_correct_state:
                                errors.append(f"Supplier {entity.get('id')}: Conflicting location. Claims '{entity.get('location')}' but address is in '{address}'.")
                                break

    # Certifications check
    if "certifications" in constraints:
        req_certs = constraints["certifications"]
        if isinstance(req_certs, str):
            req_certs = [req_certs]
            
        entity_certs = entity.get("certifications", {})
        
        for cert in req_certs:
            if cert not in entity_certs:
                errors.append(f"Supplier {entity.get('id')}: Missing required certification '{cert}'.")
            else:
                expiry_str = entity_certs[cert]
                try:
                    expiry_date = datetime.strptime(expiry_str, "%Y-%m-%d")
                    if expiry_date < CURRENT_DATE:
                        errors.append(f"Supplier {entity.get('id')}: Expired certification '{cert}' (expired on {expiry_str}).")
                except ValueError:
                    errors.append(f"Supplier {entity.get('id')}: Invalid certification date format for '{cert}' ({expiry_str}).")

def _validate_professional(entity: dict, constraints: dict, errors: list[str]):
    # Contact information
    if not entity.get("contact"):
        errors.append(f"Professional {entity.get('id')}: Missing contact information.")

    # Skills check
    if "skills" in constraints:
        req_skills = constraints["skills"]
        if isinstance(req_skills, str):
            req_skills = [req_skills]
            
        entity_skills = [s.lower() for s in entity.get("skills", [])]
        for skill in req_skills:
            if skill.lower() not in entity_skills:
                errors.append(f"Professional {entity.get('id')}: Missing required skill '{skill}'.")

    # Availability check
    if "availability" in constraints:
        req_avail = constraints["availability"].lower()
        ent_avail = entity.get("availability", "").lower()
        if req_avail == "yes" and ent_avail != "yes":
            errors.append(f"Professional {entity.get('id')}: Professional is not available.")

    # Rate check
    rate = entity.get("rate")
    if rate is None:
        errors.append(f"Professional {entity.get('id')}: Rate is missing.")
    elif rate <= 0:
        errors.append(f"Professional {entity.get('id')}: Invalid hourly rate (${rate}/hr).")
    elif "max_rate" in constraints:
        max_rate = constraints["max_rate"]
        if rate > max_rate:
            errors.append(f"Professional {entity.get('id')}: Hourly rate of ${rate}/hr exceeds maximum constraint of ${max_rate}/hr.")

    # Certifications check
    if "certifications" in constraints:
        req_certs = constraints["certifications"]
        if isinstance(req_certs, str):
            req_certs = [req_certs]
            
        entity_certs = entity.get("certifications", {})
        for cert in req_certs:
            if cert not in entity_certs:
                errors.append(f"Professional {entity.get('id')}: Missing required certification '{cert}'.")
            else:
                expiry_str = entity_certs[cert]
                try:
                    expiry_date = datetime.strptime(expiry_str, "%Y-%m-%d")
                    if expiry_date < CURRENT_DATE:
                        errors.append(f"Professional {entity.get('id')}: Expired certification '{cert}' (expired on {expiry_str}).")
                except ValueError:
                    errors.append(f"Professional {entity.get('id')}: Invalid certification date format for '{cert}' ({expiry_str}).")

def _validate_project(entity: dict, constraints: dict, errors: list[str]):
    # Budget check
    budget = entity.get("budget")
    if "min_budget" in constraints:
        min_budget = constraints["min_budget"]
        if budget is None:
            errors.append(f"Project {entity.get('id')}: Missing budget details.")
        elif budget < min_budget:
            errors.append(f"Project {entity.get('id')}: Budget of ${budget} is below minimum constraint of ${min_budget}.")

    # Status/Open check
    if "status" in constraints:
        req_status = constraints["status"].lower()
        ent_status = entity.get("status", "").lower()
        if req_status != ent_status:
            errors.append(f"Project {entity.get('id')}: Project status is '{entity.get('status')}', required is '{constraints['status']}'.")

    # Timeline/Date check
    timeline = entity.get("timeline", "")
    # Check if timeline represents a past expired date (e.g. 2024-05-01)
    if re.match(r"^\d{4}-\d{2}-\d{2}$", timeline):
        try:
            timeline_date = datetime.strptime(timeline, "%Y-%m-%d")
            if timeline_date < CURRENT_DATE:
                errors.append(f"Project {entity.get('id')}: Past timeline '{timeline}' is invalid.")
        except ValueError:
            pass
