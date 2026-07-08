from typing import Dict, Any
from suproc_agent.models import StructuredRequirement, MatchScoreBreakdown

def calculate_match_score(entity: Dict[str, Any], requirement: StructuredRequirement) -> MatchScoreBreakdown:
    """
    Computes a weighted match score (out of 100) with detailed component breakdowns
    and field-level evidence citations.
    """
    entity_id = entity.get("id", "unknown")
    entity_type = requirement.entity_type
    
    components = {}
    total_score = 0.0
    
    # ------------------ 1. Relevance (30%) ------------------
    rel_weight = 30.0
    rel_points = 0.0
    rel_evidence = ""
    
    if entity_type == "supplier":
        # Check category match and keyword occurrences in materials
        category = entity.get("category", "")
        materials = entity.get("materials", [])
        
        cat_match = category.lower() == "packaging"
        # Match keywords from raw request in materials list
        req_words = [w.lower() for w in requirement.raw_request.split() if len(w) > 3]
        matches = sum(1 for w in req_words if any(w in m.lower() for m in materials))
        
        rel_points = 15.0 if cat_match else 0.0
        if matches > 0 and len(req_words) > 0:
            rel_points += 15.0 * min(matches / max(len(req_words), 1), 1.0)
            
        rel_evidence = f"Category '{category}' match: {cat_match}. Materials matched: {matches} words."
        
    elif entity_type == "professional":
        skills = [s.lower() for s in entity.get("skills", [])]
        req_skills = requirement.hard_constraints.get("skills", [])
        
        if not req_skills:
            rel_points = 30.0
            rel_evidence = "No specific skills required."
        else:
            matches = sum(1 for s in req_skills if s.lower() in skills)
            rel_points = 30.0 * (matches / len(req_skills))
            rel_evidence = f"Matched {matches} of {len(req_skills)} required skills in 'skills' field."
            
    elif entity_type == "opportunity":
        req_skills = [s.lower() for s in entity.get("required_skills", [])]
        user_skills = requirement.hard_constraints.get("skills", [])
        
        if not req_skills or not user_skills:
            rel_points = 30.0
            rel_evidence = "Skills requirement overlap check omitted."
        else:
            matches = sum(1 for s in user_skills if s.lower() in req_skills)
            rel_points = 30.0 * (matches / len(user_skills))
            rel_evidence = f"Matched {matches} of {len(user_skills)} candidate skills in 'required_skills' field."

    components["relevance"] = {
        "weight": rel_weight,
        "raw_value": rel_points / rel_weight,
        "points": round(rel_points, 1),
        "evidence": rel_evidence
    }

    # ------------------ 2. Location (20%) ------------------
    loc_weight = 20.0
    loc_points = 0.0
    loc_evidence = ""
    
    req_locs = requirement.hard_constraints.get("locations", [])
    ent_loc = entity.get("location", "")
    
    if not req_locs:
        loc_points = 20.0
        loc_evidence = "No location constraints specified."
    else:
        # Check matching
        # "South India" checks
        is_south_india = any(l.lower() == "south india" for l in req_locs)
        south_states = ["tamil nadu", "karnataka", "kerala", "andhra pradesh", "telangana"]
        
        if ent_loc.lower() in [l.lower() for l in req_locs]:
            loc_points = 20.0
            loc_evidence = f"Exact match found for location '{ent_loc}'."
        elif is_south_india and ent_loc.lower() in south_states:
            loc_points = 20.0
            loc_evidence = f"State '{ent_loc}' is part of South India region requirement."
        elif ent_loc.lower() in ["south india", "pan india"]:
            loc_points = 10.0
            loc_evidence = f"Broad/ambiguous location '{ent_loc}' partially satisfies constraint."
        else:
            loc_points = 0.0
            loc_evidence = f"Location '{ent_loc}' does not match requested: {req_locs}."
            
    components["location"] = {
        "weight": loc_weight,
        "raw_value": loc_points / loc_weight,
        "points": round(loc_points, 1),
        "evidence": loc_evidence
    }

    # ------------------ 3. Hard Constraints (25%) ------------------
    hc_weight = 25.0
    hc_points = 0.0
    hc_evidence = ""
    
    satisfied_cnt = 0
    total_cnt = 0
    
    if entity_type == "supplier":
        # Certifications check
        req_certs = requirement.hard_constraints.get("certifications", [])
        ent_certs = entity.get("certifications")
        
        if req_certs:
            total_cnt += 1
            if ent_certs and all(c in ent_certs for c in req_certs):
                satisfied_cnt += 1
                
        # Capacity check
        req_cap = requirement.hard_constraints.get("minimum_capacity")
        ent_cap = entity.get("capacity")
        if req_cap is not None:
            total_cnt += 1
            # Handle missing capacity as fail
            if ent_cap is not None and ent_cap >= req_cap:
                satisfied_cnt += 1
                
        # Delivery days check
        req_days = requirement.hard_constraints.get("maximum_delivery_days")
        ent_days = entity.get("max_delivery_days")
        if req_days is not None:
            total_cnt += 1
            if ent_days is not None and ent_days <= req_days:
                satisfied_cnt += 1
                
    elif entity_type == "professional":
        req_rate = requirement.hard_constraints.get("max_rate")
        ent_rate = entity.get("hourly_rate")
        if req_rate is not None:
            total_cnt += 1
            if ent_rate is not None and ent_rate <= req_rate:
                satisfied_cnt += 1
                
        req_avail = requirement.hard_constraints.get("availability")
        ent_avail = entity.get("availability")
        if req_avail is not None:
            total_cnt += 1
            if ent_avail is not None and ent_avail.lower() == req_avail.lower():
                satisfied_cnt += 1
                
    elif entity_type == "opportunity":
        req_budget = requirement.hard_constraints.get("min_budget")
        ent_budget = entity.get("budget")
        if req_budget is not None:
            total_cnt += 1
            if ent_budget is not None and ent_budget >= req_budget:
                satisfied_cnt += 1

    if total_cnt == 0:
        hc_points = 25.0
        hc_evidence = "No numeric/cert hard constraints applied."
    else:
        hc_points = 25.0 * (satisfied_cnt / total_cnt)
        hc_evidence = f"Satisfied {satisfied_cnt} of {total_cnt} hard parameters."
        
    components["hard_constraints"] = {
        "weight": hc_weight,
        "raw_value": hc_points / hc_weight,
        "points": round(hc_points, 1),
        "evidence": hc_evidence
    }

    # ------------------ 4. Availability/Capacity (15%) ------------------
    ac_weight = 15.0
    ac_points = 0.0
    ac_evidence = ""
    
    if entity_type == "supplier":
        ent_cap = entity.get("capacity")
        if ent_cap is None:
            ac_points = 0.0
            ac_evidence = "Missing capacity data field."
        else:
            # Score relative to a baseline capacity 200,000
            ac_points = 15.0 * min(ent_cap / 200000.0, 1.0)
            ac_evidence = f"Capacity value of {ent_cap}/month scaled against baseline."
    elif entity_type == "professional":
        ent_avail = entity.get("availability", "")
        if ent_avail.lower() == "available":
            ac_points = 15.0
            ac_evidence = "Professional is marked 'available'."
        else:
            ac_points = 0.0
            ac_evidence = "Professional is marked 'unavailable'."
    elif entity_type == "opportunity":
        ent_status = entity.get("status", "")
        if ent_status.lower() == "open":
            ac_points = 15.0
            ac_evidence = "Opportunity status is 'open'."
        else:
            ac_points = 0.0
            ac_evidence = f"Opportunity status is '{ent_status}'."

    components["capacity_availability"] = {
        "weight": ac_weight,
        "raw_value": ac_points / ac_weight,
        "points": round(ac_points, 1),
        "evidence": ac_evidence
    }

    # ------------------ 5. Reputation (10%) ------------------
    rep_weight = 10.0
    rep_points = 0.0
    rep_evidence = ""
    
    if entity_type in ["supplier", "professional"]:
        rating_key = "rating" if "rating" in entity else "past_ratings"
        ent_rating = entity.get(rating_key, 0.0)
        
        rep_points = 10.0 * (ent_rating / 5.0)
        rep_evidence = f"Star rating of {ent_rating}/5.0 in '{rating_key}' field."
    elif entity_type == "opportunity":
        ent_budget = entity.get("budget", 0)
        if ent_budget:
            # Scale against baseline budget of 30,000
            rep_points = 10.0 * min(ent_budget / 30000.0, 1.0)
            rep_evidence = f"Budget of ${ent_budget} scaled against baseline."
        else:
            rep_points = 0.0
            rep_evidence = "No budget value to scale."

    components["reputation"] = {
        "weight": rep_weight,
        "raw_value": rep_points / rep_weight,
        "points": round(rep_points, 1),
        "evidence": rep_evidence
    }

    # Summarize score
    total_score = sum(c["points"] for c in components.values())
    
    return MatchScoreBreakdown(
        entity_id=entity_id,
        total_score=round(total_score, 1),
        components=components
    )
