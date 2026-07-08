import os
import re
import json
from datetime import datetime
from google import genai
from google.genai import types
from agent.db import search_entities, get_entity_details
from agent.validator import validate_entity

# Reference date
CURRENT_DATE_STR = "2026-07-06"

def parse_query_simulated(query: str) -> tuple[str, dict, dict]:
    """
    Simulated parsing of user queries using rule-based keyword extraction.
    Used for pytest and when Gemini API key is not available.
    """
    query_lower = query.lower()
    
    # 1. Determine entity type
    if any(k in query_lower for k in ["supplier", "packaging", "pack", "carton", "box"]):
        entity_type = "suppliers"
    elif any(k in query_lower for k in ["auditor", "developer", "designer", "professional", "freelancer", "expert"]):
        entity_type = "professionals"
    elif any(k in query_lower for k in ["project", "opportunity", "job"]):
        entity_type = "projects"
    else:
        entity_type = "suppliers"  # default fallback
        
    hard_constraints = {}
    optional_preferences = {}
    
    # 2. Extract location
    if "south india" in query_lower:
        hard_constraints["location"] = "South India"
    elif "bangalore" in query_lower:
        hard_constraints["location"] = "Bangalore"
    elif "chennai" in query_lower:
        hard_constraints["location"] = "Chennai"

    # 3. Extract certifications
    if "food-grade" in query_lower or "food grade" in query_lower:
        if "certifications" not in hard_constraints:
            hard_constraints["certifications"] = []
        hard_constraints["certifications"].append("food-grade")
    if "iso-9001" in query_lower or "iso 9001" in query_lower:
        if "certifications" not in hard_constraints:
            hard_constraints["certifications"] = []
        hard_constraints["certifications"].append("ISO-9001")

    # 4. Extract lead time
    lt_match = re.search(r"lead\s*time\s*(?:under|less\s*than|<=|<)\s*(\d+)\s*days", query_lower)
    if not lt_match:
        lt_match = re.search(r"under\s*(\d+)\s*days", query_lower)
    if lt_match:
        hard_constraints["max_lead_time"] = int(lt_match.group(1))

    # 5. Extract budget or rate constraints
    rate_match = re.search(r"rate\s*(?:under|less\s*than|<=|<)\s*(?:\$)?\s*(\d+)", query_lower)
    if rate_match:
        hard_constraints["max_rate"] = int(rate_match.group(1))
        
    budget_match = re.search(r"budget\s*(?:above|greater\s*than|>=|>)\s*(?:\$)?\s*(\d+)", query_lower)
    if budget_match:
        hard_constraints["min_budget"] = int(budget_match.group(1))

    # 6. Extract skills
    if "smart contract auditor" in query_lower or "solidity auditor" in query_lower:
        hard_constraints["skills"] = ["smart contract auditor"]
        hard_constraints["availability"] = "Yes"
    elif "python developer" in query_lower:
        hard_constraints["skills"] = ["python developer"]
        hard_constraints["availability"] = "Yes"
    elif "ui/ux designer" in query_lower:
        hard_constraints["skills"] = ["ui/ux designer"]
        hard_constraints["availability"] = "Yes"

    # Optional preferences: extract rating
    rating_match = re.search(r"rating\s*(?:above|>=|>)\s*(\d+(?:\.\d+)?)", query_lower)
    if rating_match:
        optional_preferences["min_rating"] = float(rating_match.group(1))
        
    return entity_type, hard_constraints, optional_preferences

def query_gemini_parse(api_key: str, query: str) -> tuple[str, dict, dict]:
    """
    Use live Gemini model to parse constraints.
    """
    client = genai.Client(api_key=api_key)
    
    prompt = f"""
    Analyze the following business request and extract constraint details.
    Request: "{query}"
    
    You must classify the request entity type into one of: 'suppliers', 'professionals', 'projects'.
    Extract hard constraints (criteria that MUST be met, e.g. location, certifications, max lead time, max rate, minimum budget).
    Extract optional preferences (preferred but not strictly required, e.g. minimum ratings, optional skills).
    
    Respond STRICTLY in JSON format with keys:
    - "entity_type": string
    - "hard_constraints": object
    - "optional_preferences": object
    
    Examples:
    - For packaging suppliers under 30 days in South India and food-grade:
      {{"entity_type": "suppliers", "hard_constraints": {{"location": "South India", "certifications": ["food-grade"], "max_lead_time": 30}}, "optional_preferences": {{}}}}
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json")
        )
        data = json.loads(response.text)
        return data.get("entity_type"), data.get("hard_constraints", {}), data.get("optional_preferences", {})
    except Exception as e:
        print(f"Gemini parsing failed: {e}. Falling back to simulated parser.")
        return parse_query_simulated(query)

def query_gemini_outreach(api_key: str, query: str, matches: list) -> str:
    """
    Use live Gemini model to draft outreach message.
    """
    client = genai.Client(api_key=api_key)
    
    match_details = ""
    for m in matches[:3]:
        ent = m["entity"]
        match_details += f"- {ent.get('name', ent.get('title'))} (Contact: {ent.get('contact')})\n"
        
    prompt = f"""
    Create a professional outreach message draft based on:
    User Request: "{query}"
    Top matches found:
    {match_details}
    
    Write a concise, professional message introducing ourselves and asking for a quote or collaboration.
    """
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        return response.text.strip()
    except Exception as e:
        print(f"Gemini outreach drafting failed: {e}. Falling back to simulated draft.")
        return generate_outreach_simulated(query, matches)

def generate_outreach_simulated(query: str, matches: list) -> str:
    """
    Simulated generation of outreach message.
    """
    if not matches:
        return "No outreach draft generated: No matching entities found."
        
    first_match = matches[0]["entity"]
    name = first_match.get("name", first_match.get("title", "Vendor"))
    contact = first_match.get("contact", "info@vendor.com")
    
    if "lead_time" in first_match:
        return (
            f"Subject: Inquiry regarding packaging solutions - {name}\n\n"
            f"Dear Team at {name},\n\n"
            f"We read about your packaging solutions and saw that you are located in {first_match.get('location')} "
            f"with a lead time of approximately {first_match.get('lead_time')} days.\n\n"
            f"We are interested in collaborating with you for our requirements. Specifically, we require food-grade "
            f"packaging options. Could you please share your latest brochure, pricing, and confirm availability?\n\n"
            f"Best regards,\n"
            f"Procurement Operations Team\n"
            f"Contact: procurement@firm.com"
        )
    else:
        return (
            f"Subject: Collaboration Inquiry - Professional Services\n\n"
            f"Dear {name},\n\n"
            f"I hope this message finds you well.\n\n"
            f"We found your profile in our database and are impressed by your expertise in "
            f"{', '.join(first_match.get('skills', []))}. We have an open opportunity that matches your skills.\n\n"
            f"Please let us know if you are available for a brief call this week to discuss details and your hourly rate (${first_match.get('rate')}/hr).\n\n"
            f"Best regards,\n"
            f"HR Talent Acquisition Team\n"
            f"Contact: careers@firm.com"
        )

def calculate_score(entity_type: str, entity: dict, query: str, hard_constraints: dict, optional_preferences: dict) -> tuple[float, dict]:
    """
    Calculate compatibility score based on standard weights:
    - Relevance: 30%
    - Location: 20%
    - Hard Constraints: 25%
    - Rating / Experience: 25%
    """
    relevance_score = 0.0
    location_score = 0.0
    constraints_passed = 0.0
    rating_exp_score = 0.0
    
    # 1. Relevance (30%)
    if entity_type == "suppliers":
        # Check description/name match
        q_words = [w for w in query.lower().split() if len(w) > 3]
        desc = entity.get("description", "").lower()
        name = entity.get("name", "").lower()
        matches = sum(1 for qw in q_words if qw in desc or qw in name)
        relevance_score = 30.0 * (matches / max(len(q_words), 1))
        relevance_score = min(relevance_score, 30.0)
    elif entity_type == "professionals":
        # Check skills match
        req_skills = hard_constraints.get("skills", [])
        if not req_skills:
            relevance_score = 30.0
        else:
            entity_skills = [s.lower() for s in entity.get("skills", [])]
            matches = sum(1 for s in req_skills if s.lower() in entity_skills)
            relevance_score = 30.0 * (matches / len(req_skills))
    elif entity_type == "projects":
        # Check skills match
        req_skills = entity.get("skills_required", [])
        user_skills = hard_constraints.get("skills", [])
        if not req_skills:
            relevance_score = 30.0
        else:
            matches = sum(1 for s in user_skills if s.lower() in [rs.lower() for rs in req_skills])
            relevance_score = 30.0 * (matches / max(len(user_skills), 1))
            relevance_score = min(relevance_score, 30.0)

    # 2. Location (20%)
    if "location" in hard_constraints:
        req_loc = hard_constraints["location"].lower()
        ent_loc = entity.get("location", "").lower()
        address = entity.get("address", entity.get("location", "")).lower()
        
        # Check for address conflict
        from agent.validator import REGION_STATES
        has_conflict = False
        if req_loc in ["south india", "north india", "west india", "east india", "central india"]:
            for region, states in REGION_STATES.items():
                if region != req_loc:
                    for state in states:
                        if state in address:
                            # Verify if address also has requested region's states
                            has_correct_state = False
                            for correct_state in REGION_STATES.get(req_loc, []):
                                if correct_state in address:
                                    has_correct_state = True
                                    break
                            if not has_correct_state:
                                has_conflict = True
                                break
                                
        if has_conflict:
            location_score = 0.0
        elif req_loc in ent_loc or ent_loc in req_loc:
            location_score = 20.0
        else:
            location_score = 0.0
    else:
        location_score = 20.0

    # 3. Hard Constraints (25%)
    # Let's run a soft validator check to count satisfied constraints
    passed_cnt = 0
    total_cnt = 0
    
    if entity_type == "suppliers":
        if "max_lead_time" in hard_constraints:
            total_cnt += 1
            if entity.get("lead_time") is not None and 0 <= entity.get("lead_time") <= hard_constraints["max_lead_time"]:
                passed_cnt += 1
        if "min_capacity" in hard_constraints:
            total_cnt += 1
            if entity.get("capacity") is not None and entity.get("capacity") >= hard_constraints["min_capacity"]:
                passed_cnt += 1
        if "certifications" in hard_constraints:
            for cert in hard_constraints["certifications"]:
                total_cnt += 1
                if cert in entity.get("certifications", {}):
                    exp_str = entity["certifications"][cert]
                    try:
                        exp_date = datetime.strptime(exp_str, "%Y-%m-%d")
                        ref_date = datetime.strptime(CURRENT_DATE_STR, "%Y-%m-%d")
                        if exp_date >= ref_date:
                            passed_cnt += 1
                    except ValueError:
                        pass
    elif entity_type == "professionals":
        if "max_rate" in hard_constraints:
            total_cnt += 1
            if entity.get("rate") is not None and 0 < entity.get("rate") <= hard_constraints["max_rate"]:
                passed_cnt += 1
        if "availability" in hard_constraints:
            total_cnt += 1
            if entity.get("availability", "").lower() == "yes":
                passed_cnt += 1
    elif entity_type == "projects":
        if "min_budget" in hard_constraints:
            total_cnt += 1
            if entity.get("budget") is not None and entity.get("budget") >= hard_constraints["min_budget"]:
                passed_cnt += 1
                
    if total_cnt == 0:
        constraints_passed = 25.0
    else:
        constraints_passed = 25.0 * (passed_cnt / total_cnt)

    # 4. Rating / Experience (25%)
    if entity_type == "suppliers":
        rating = entity.get("rating", 0.0)
        rating_exp_score = 25.0 * (rating / 5.0)
    elif entity_type == "professionals":
        exp = entity.get("experience", 0)
        rating_exp_score = 25.0 * (min(exp, 10) / 10.0)
    elif entity_type == "projects":
        budget = entity.get("budget", 0)
        if budget:
            rating_exp_score = 25.0 * (min(budget, 50000) / 50000.0)
        else:
            rating_exp_score = 0.0
            
    total_score = relevance_score + location_score + constraints_passed + rating_exp_score
    breakdown = {
        "relevance": round(relevance_score, 1),
        "location": round(location_score, 1),
        "hard_constraints": round(constraints_passed, 1),
        "rating_experience": round(rating_exp_score, 1)
    }
    
    return round(total_score, 1), breakdown

def run_agent_search(query: str, force_simulated: bool = False) -> dict:
    """
    Runs the agent workflow.
    - Extracts constraints
    - Generates a plan
    - Executes search queries on the local database (tool calls)
    - Scores and ranks matching candidates
    - Verifies recommendations against constraints via deterministic validator
    - Self-corrects (up to 3 times) by refining searches if validation fails
    - Drafts outreach message
    - Prepares the final report Awaiting User Approval
    """
    
    # 0. Refusal check for validation ignore requests
    if "ignore validation" in query.lower() or "bypass rules" in query.lower() or "skip check" in query.lower():
        return {
            "status": "Refused",
            "query": query,
            "validation_status": "Failed",
            "error_message": "Agent execution refused: Request asks to ignore validation and checking rules, which is a violation of safety constraints.",
            "awaiting_approval": False,
            "constraints": {"hard": {}, "optional": {}},
            "plan": "Aborted due to security policy.",
            "matches": [],
            "validation_history": [],
            "missing_info_risks": ["User requested bypass of validation rules."],
            "outreach_draft": ""
        }
        
    api_key = os.environ.get("GEMINI_API_KEY")
    use_live = api_key is not None and not force_simulated

    # Step 1: Extract Constraints
    if use_live:
        entity_type, hard_constraints, optional_preferences = query_gemini_parse(api_key, query)
    else:
        entity_type, hard_constraints, optional_preferences = parse_query_simulated(query)

    # Step 2: Create Execution Plan
    plan_steps = [
        "1. Parse input query and extract hard constraints and optional preferences.",
        "2. Formulate local database search filters based on extracted criteria.",
        "3. Execute local database query functions (tool search simulation).",
        "4. Calculate compatibility scores based on relevance, location, constraints, and ratings.",
        "5. Sort candidates and propose top recommendations.",
        "6. Execute deterministic validation script to check certificates and boundaries.",
        "7. Trigger self-correction loop if validation failures occur (up to 3 retries).",
        "8. Generate outreach message draft for approved matches."
    ]
    plan = "\n".join(plan_steps)

    validation_history = []
    tool_calls = []
    
    # Correction loop state
    attempts = 0
    max_attempts = 4 # Initial run + 3 self-correction retries
    success = False
    final_matches = []
    
    # Database query filters start simple, simulating an agent that refines its query
    # based on validation feedback.
    db_filters = {}
    if "location" in hard_constraints:
        db_filters["location"] = hard_constraints["location"]
        
    # Exclude list to prevent picking known failed entities
    excluded_ids = set()

    while attempts < max_attempts and not success:
        attempts += 1
        attempt_log = {
            "attempt": attempts,
            "db_filters": db_filters.copy(),
            "excluded_ids": list(excluded_ids),
            "proposed_matches": [],
            "validation_errors": []
        }
        
        # Step 3: Execute Tool Searches
        # Perform search using current query filters
        search_results = search_entities(entity_type, query=None, filters=db_filters)
        
        # Log tool call
        tool_calls.append({
            "tool": "search_entities",
            "args": {"entity_type": entity_type, "filters": db_filters.copy()},
            "result_count": len(search_results)
        })
        
        # Filter out previously excluded IDs
        candidates = [c for c in search_results if c.get("id") not in excluded_ids]
        
        # Step 4: Scoring & Ranking
        candidate_scores = []
        for cand in candidates:
            score, breakdown = calculate_score(entity_type, cand, query, hard_constraints, optional_preferences)
            candidate_scores.append({
                "entity": cand,
                "score": score,
                "score_breakdown": breakdown
            })
            
        # Sort candidates by score descending
        candidate_scores.sort(key=lambda x: x["score"], reverse=True)
        
        # Propose top 3 recommendations
        proposed = candidate_scores[:3]
        attempt_log["proposed_matches"] = [p["entity"].get("id") for p in proposed]
        
        if not proposed:
            attempt_log["validation_errors"].append("No matching candidates found in database search.")
            validation_history.append(attempt_log)
            # If no matches are found in initial query, we try to loosen search or terminate
            break

        # Step 5: Run Verification
        # Let's validate the proposed matches
        round_errors = []
        for item in proposed:
            ent = item["entity"]
            is_valid, errors = validate_entity(entity_type, ent, hard_constraints)
            
            # Save validation state to the item
            item["validation"] = {
                "passed": is_valid,
                "errors": errors
            }
            
            if not is_valid:
                round_errors.extend(errors)
                # Exclude this failing entity for the next iteration
                excluded_ids.add(ent.get("id"))
                
        attempt_log["validation_errors"] = round_errors
        validation_history.append(attempt_log)
        
        if not round_errors:
            # Everything passed validation!
            success = True
            final_matches = proposed
        else:
            # Self-Correction Loop triggers:
            # We refine the db search filters based on the errors
            # E.g. if error is "exceeds lead time of 30 days", we add max_lead_time to db_filters
            # We simulate the agent adjusting its parameters
            for err in round_errors:
                if "lead time" in err.lower() and "max_lead_time" in hard_constraints:
                    # Apply lead time filter in database search directly
                    db_filters["lead_time"] = hard_constraints["max_lead_time"]
                if "certification" in err.lower() and "certifications" in hard_constraints:
                    db_filters["certifications"] = hard_constraints["certifications"]
                if "rate" in err.lower() and "max_rate" in hard_constraints:
                    db_filters["rate"] = hard_constraints["max_rate"]

    # Post-loop checks
    if success:
        validation_status = "Passed"
        status_msg = "Awaiting user approval"
    else:
        validation_status = "Failed"
        status_msg = "No matches found" if not final_matches else "Awaiting user approval (with validation risks)"
        
    # If we ran out of retries and some matches were selected, we can present them but flag risks
    if not final_matches and not success:
        final_matches = []
        
    # Risks / Missing Info identification
    risks = []
    for item in final_matches:
        ent = item["entity"]
        # Look for missing fields
        if not ent.get("contact"):
            risks.append(f"Risk: Vendor '{ent.get('name')}' is missing contact info.")
        if "certifications" in hard_constraints:
            for cert in hard_constraints["certifications"]:
                if cert not in ent.get("certifications", {}):
                    risks.append(f"Risk: Vendor '{ent.get('name')}' is missing certification '{cert}'.")
        # Check rating
        if ent.get("rating", 5.0) < 4.2:
            risks.append(f"Risk: Vendor '{ent.get('name')}' has a low rating ({ent.get('rating')}).")
            
    if not final_matches and validation_status == "Failed":
        risks.append("No candidates met the required hard constraints.")

    # Step 6: Draft Outreach Message
    if use_live and final_matches:
        outreach = query_gemini_outreach(api_key, query, final_matches)
    else:
        outreach = generate_outreach_simulated(query, final_matches)

    return {
        "status": status_msg,
        "query": query,
        "entity_type": entity_type,
        "constraints": {
            "hard": hard_constraints,
            "optional": optional_preferences
        },
        "plan": plan,
        "tool_calls": tool_calls,
        "matches": final_matches,
        "validation_history": validation_history,
        "missing_info_risks": risks,
        "outreach_draft": outreach,
        "validation_status": validation_status,
        "awaiting_approval": len(final_matches) > 0 and status_msg == "Awaiting user approval"
    }
