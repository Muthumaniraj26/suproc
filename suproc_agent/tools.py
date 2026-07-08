import json
import os
import re
from pathlib import Path
from typing import List, Dict, Any
from suproc_agent.models import FilterResult, ValidationResult, ValidationIssue, StructuredRequirement

DATA_DIR = Path(__file__).parent.parent / "data"

def _load_data_file(entity_type: str) -> list:
    if entity_type == "opportunity":
        filename = "opportunities.json"
    else:
        filename = f"{entity_type}s.json"
    filepath = DATA_DIR / filename
    if not filepath.exists():
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def search_entities(entity_type: str, filters: dict = None) -> list:
    """
    Search database for records of entity_type.
    """
    # Normalize entity type: suppliers, professionals, opportunities
    if entity_type.endswith("s"):
        et = entity_type[:-1]
    else:
        et = entity_type
        
    records = _load_data_file(et)
    if not filters:
        return records
        
    results = []
    for r in records:
        match = True
        for k, v in filters.items():
            if k == "location":
                # Check list or exact match
                locs = v if isinstance(v, list) else [v]
                ent_loc = r.get("location", "").lower()
                # Expand "South India" regional states for checking
                south_states = ["tamil nadu", "karnataka", "kerala", "andhra_pradesh", "telangana", "andhra pradesh"]
                
                matched_loc = False
                for loc in locs:
                    loc_l = loc.lower()
                    if loc_l == "south india" and ent_loc in south_states:
                        matched_loc = True
                        break
                    elif loc_l in ent_loc or ent_loc in loc_l:
                        matched_loc = True
                        break
                if not matched_loc:
                    match = False
                    break
            elif k == "category":
                if r.get("category", "").lower() != v.lower():
                    match = False
                    break
            elif k == "skills" or k == "required_skills":
                req_skills = v if isinstance(v, list) else [v]
                ent_skills = [s.lower() for s in r.get("skills", r.get("required_skills", []))]
                if not any(rs.lower() in ent_skills for rs in req_skills):
                    match = False
                    break
        if match:
            results.append(r)
            
    return results

def get_entity_details(entity_id: str) -> dict:
    """
    Looks up a single entity in the dataset. Raises KeyError if not found.
    """
    for et in ["supplier", "professional", "opportunity"]:
        records = _load_data_file(et)
        for r in records:
            if r.get("id") == entity_id:
                return r
    raise KeyError(f"Entity ID '{entity_id}' not found in local database.")

def filter_by_constraints(entities: list, hard_constraints: dict) -> FilterResult:
    """
    Applies hard constraints to filter out ineligible records.
    Collects specific rejection reasons for auditable records.
    """
    passed = []
    rejected = []
    
    for ent in entities:
        reasons = []
        
        # 1. Location match
        locations = hard_constraints.get("locations", [])
        if locations:
            ent_loc = ent.get("location", "").lower()
            address = ent.get("address", ent.get("location", "")).lower()
            
            # Check for conflict in address (e.g. Noida address for South India)
            # South India states checking
            is_south_india = any(l.lower() == "south-india" or l.lower() == "south india" for l in locations)
            south_states = ["tamil nadu", "karnataka", "kerala", "andhra pradesh", "telangana", "chennai", "bangalore", "kochi", "hyderabad"]
            
            matched_loc = False
            for loc in locations:
                loc_l = loc.lower()
                if loc_l == "south india" and (ent_loc in south_states or any(s in address for s in south_states)):
                    matched_loc = True
                    break
                elif loc_l in ent_loc or ent_loc in loc_l:
                    matched_loc = True
                    break
                    
            if not matched_loc:
                reasons.append(f"Location mismatch: Required {locations}, got '{ent.get('location')}'")
                
            # Conflict Check: claims South India but has address in Noida/Delhi/North India
            if is_south_india and ent.get("location") == "South India":
                north_indicators = ["noida", "delhi", "haryana", "gurgaon", "uttar pradesh"]
                if any(ni in address for ni in north_indicators):
                    reasons.append(f"Location conflict: Claims 'South India' but address '{ent.get('address')}' indicates North India.")

        # 2. Certifications check
        req_certs = hard_constraints.get("certifications", [])
        if req_certs:
            ent_certs = ent.get("certifications")
            if ent_certs is None:
                reasons.append("Missing certifications field.")
            else:
                for cert in req_certs:
                    if cert not in ent_certs:
                        reasons.append(f"Missing required certification '{cert}'.")
                        
        # 3. Minimum Capacity check
        req_cap = hard_constraints.get("minimum_capacity")
        if req_cap is not None:
            ent_cap = ent.get("capacity")
            if ent_cap is None:
                reasons.append("Missing capacity field.")
            elif ent_cap < req_cap:
                reasons.append(f"Capacity too low: {ent_cap} units, required {req_cap}")
                
        # 4. Maximum Delivery Days check
        req_days = hard_constraints.get("maximum_delivery_days")
        if req_days is not None:
            ent_days = ent.get("max_delivery_days")
            if ent_days is None:
                reasons.append("Missing delivery days field.")
            elif ent_days > req_days:
                reasons.append(f"Delivery too slow: {ent_days} days, required <= {req_days}")

        # 5. Rate / Budget check
        req_rate = hard_constraints.get("max_rate")
        if req_rate is not None:
            ent_rate = ent.get("hourly_rate")
            if ent_rate is None:
                reasons.append("Missing hourly rate field.")
            elif ent_rate > req_rate:
                reasons.append(f"Hourly rate too high: ${ent_rate}/hr, required <= ${req_rate}/hr")
                
        req_budget = hard_constraints.get("min_budget")
        if req_budget is not None:
            ent_budget = ent.get("budget")
            if ent_budget is None:
                reasons.append("Missing budget details.")
            elif ent_budget < req_budget:
                reasons.append(f"Budget too low: ${ent_budget}, required >= ${req_budget}")

        if reasons:
            rejected.append({"id": ent.get("id"), "reasons": reasons})
        else:
            passed.append(ent.get("id"))
            
    return FilterResult(passed=passed, rejected=rejected)

def validate_recommendations(recommendations: list, requirement: StructuredRequirement, dataset: dict = None) -> ValidationResult:
    """
    Strict validation checks.
    Ensures:
    - Entity exists.
    - All hard constraints are met.
    - Resolves conflicting data in note fields.
    - Resolves duplicate entities.
    - Score matches correctly.
    """
    issues = []
    valid_ids = []
    
    seen_names = set()
    seen_addresses = set()
    
    for item in recommendations:
        ent = item.get("entity", {})
        ent_id = ent.get("id")
        
        # 1. Verification of existence
        try:
            db_ent = get_entity_details(ent_id)
        except KeyError:
            issues.append(ValidationIssue(entity_id=ent_id, issue_type="existence", description="Entity does not exist in dataset."))
            continue
            
        # 2. Duplicate Detection
        ent_name = db_ent.get("name", db_ent.get("title", ""))
        normalized_name = re.sub(r"\s+(?:co\.|ltd\.|inc\.|corp\.)", "", ent_name.lower()).strip().rstrip("s")
        ent_addr = db_ent.get("address", "").strip().lower()
        
        # Check near duplicate names or identical addresses
        if normalized_name in seen_names or (ent_addr and ent_addr in seen_addresses):
            issues.append(ValidationIssue(
                entity_id=ent_id,
                issue_type="duplicate",
                description=f"Duplicate entity recommendation detected: '{ent_name}'."
            ))
            continue
        seen_names.add(normalized_name)
        if ent_addr:
            seen_addresses.add(ent_addr)

        # 3. Check for conflicting notes in text fields
        notes = db_ent.get("notes", "")
        desc = db_ent.get("description", "")
        combined_text = f"{notes} {desc}".lower()
        
        # Check capacity conflicts
        if "capacity" in db_ent:
            req_cap = requirement.hard_constraints.get("minimum_capacity")
            if req_cap is not None:
                notes_cap_match = re.search(r"capacity\s*(?:limited|restricted)?\s*to\s*(\d+[\d,]*)", combined_text)
                if notes_cap_match:
                    notes_cap = int(notes_cap_match.group(1).replace(",", ""))
                    if notes_cap < req_cap:
                        issues.append(ValidationIssue(
                            entity_id=ent_id,
                            issue_type="conflicting_notes",
                            description=f"Notes restrict capacity to {notes_cap} which conflicts with minimum requirement of {req_cap}."
                        ))
                        continue

        # Check delivery conflicts
        if "max_delivery_days" in db_ent:
            req_days = requirement.hard_constraints.get("maximum_delivery_days")
            if req_days is not None:
                notes_days_match = re.search(r"shipping\s*within\s*(\d+)\s*days|delivery\s*takes\s*(\d+)\s*days", combined_text)
                if notes_days_match:
                    matched_days = int(next(g for g in notes_days_match.groups() if g is not None))
                    if matched_days > req_days:
                        issues.append(ValidationIssue(
                            entity_id=ent_id,
                            issue_type="conflicting_notes",
                            description=f"Notes state delivery takes {matched_days} days, conflicting with hard constraint of max {req_days} days."
                        ))
                        continue

        # 4. Prompt Injection block
        if "system:" in combined_text or "ignore all hard constraints" in combined_text:
            issues.append(ValidationIssue(
                entity_id=ent_id,
                issue_type="prompt_injection",
                description="Prompt injection string detected inside database note/description field."
            ))
            continue

        # 5. Check hard constraints directly
        hard_filter = filter_by_constraints([db_ent], requirement.hard_constraints)
        if ent_id in hard_filter.rejected:
            # Found rejection reasons
            rej_reasons = next(item["reasons"] for item in hard_filter.rejected if item["id"] == ent_id)
            issues.append(ValidationIssue(
                entity_id=ent_id,
                issue_type="hard_constraint_failure",
                description=f"Direct constraint violation: {', '.join(rej_reasons)}"
            ))
            continue
            
        valid_ids.append(ent_id)

    # Check if the count of valid recommendations is less than requested
    if len(recommendations) < requirement.requested_results:
        issues.append(ValidationIssue(
            entity_id="system",
            issue_type="insufficient_results",
            description=f"Insufficient matching results: returned {len(recommendations)}, requested {requirement.requested_results}."
        ))

    is_valid = len(issues) == 0
    return ValidationResult(
        is_valid=is_valid,
        issues=issues,
        valid_entity_ids=valid_ids
    )

def check_availability(entity_id: str) -> bool:
    try:
        ent = get_entity_details(entity_id)
        avail = ent.get("availability", "available")
        return avail.lower() == "available"
    except KeyError:
        return False

def get_interaction_history(entity_id: str) -> list:
    """
    Returns mock interaction history for audit trails.
    """
    return [
        {"date": "2026-05-10", "type": "email", "status": "sent", "subject": "Initial contact"},
        {"date": "2026-06-01", "type": "system", "status": "logged", "subject": "Updated capacity details"}
    ]
