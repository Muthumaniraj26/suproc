import logging
from typing import List, Dict, Any, Optional
from suproc_agent.models import (
    StructuredRequirement, ExecutionPlan, FilterResult, 
    MatchScoreBreakdown, ValidationResult, FinalReport, ValidationIssue
)
from suproc_agent.llm import LLMWrapper
from suproc_agent.planner import build_plan
from suproc_agent.tools import (
    search_entities, filter_by_constraints, 
    validate_recommendations, get_entity_details
)
from suproc_agent.scoring import calculate_match_score
from suproc_agent.safety import requires_approval

logger = logging.getLogger("suproc_agent.orchestrator")

def run_orchestrator(raw_query: str, llm: LLMWrapper, top_k: Optional[int] = None) -> FinalReport:
    """
    Executes the main AI agent loop.
    """
    # 0. Safety Refusal Check on input prompt
    query_lower = raw_query.lower()
    if "ignore validation" in query_lower or "bypass rules" in query_lower or "skip check" in query_lower:
        return FinalReport(
            interpreted_requirement="Safety Block Triggered",
            hard_constraints={},
            preferences={},
            plan_followed=["System execution aborted due to security policies."],
            recommended_matches=[],
            constraints_checked=["Bypass validation request detected."],
            missing_information=[],
            risks_or_uncertainties=["User requested bypass validation and verification gates."],
            recommended_next_action="Halt execution immediately.",
            draft_outreach_message="",
            validation_status="Refused",
            requires_human_approval=True,
            correction_attempts=0
        )

    # 1. Parse requirement via LLM
    requirement = llm.parse_requirement(raw_query)
    if top_k is not None:
        requirement.requested_results = top_k
        
    # 2. Build execution plan
    plan = build_plan(requirement)
    
    # 3. Retrieve raw candidate records
    entity_type = requirement.entity_type
    raw_candidates = search_entities(entity_type)
    
    excluded_ids = set()
    attempt = 1
    max_attempts = 4 # Initial + 3 retries
    
    final_ranked_matches = []
    validation_status = "Failed"
    validation_res = None
    
    # Track checked constraint keys
    constraints_checked = list(requirement.hard_constraints.keys())
    
    # Risks and missing information checks
    missing_info = []
    risks = []
    
    # Look for assumptions or missing info in prompt
    if not requirement.hard_constraints.get("locations"):
        missing_info.append("No location constraint provided in query. Proceeding without geographical filtering.")
        
    while attempt <= max_attempts:
        logger.info(f"Orchestration Validation Attempt {attempt}...")
        
        # Filter candidates excluding blocked IDs
        candidates_pool = [c for c in raw_candidates if c.get("id") not in excluded_ids]
        
        # Apply filters
        filter_res = filter_by_constraints(candidates_pool, requirement.hard_constraints)
        
        # Compute scores for surviving candidates
        scored_candidates = []
        for cid in filter_res.passed:
            ent = get_entity_details(cid)
            score_breakdown = calculate_match_score(ent, requirement)
            scored_candidates.append({
                "entity": ent,
                "score": score_breakdown.total_score,
                "score_breakdown": score_breakdown.model_dump()
            })
            
        # Sort by total score desc
        scored_candidates.sort(key=lambda x: x["score"], reverse=True)
        
        # Take requested results count
        selected_candidates = scored_candidates[:requirement.requested_results]
        
        # Deterministically validate matches
        validation_res = validate_recommendations(selected_candidates, requirement)
        
        if validation_res.is_valid:
            final_ranked_matches = selected_candidates
            validation_status = "Passed"
            logger.info("Validation passed successfully.")
            break
        else:
            # We have validation failures -> Self-Correction Loop triggers
            logger.warning(f"Validation failed on attempt {attempt}: {[i.description for i in validation_res.issues]}")
            
            # Record failed entities to exclude
            for issue in validation_res.issues:
                # Add to exclusions
                excluded_ids.add(issue.entity_id)
                risks.append(f"Validation Issue on {issue.entity_id}: [{issue.issue_type}] {issue.description}")
                
            attempt += 1

    # End of correction loop
    if validation_status == "Failed":
        # Propose remaining valid matches if any, otherwise return empty
        final_ranked_matches = []
        risks.append("Self-correction attempts exhausted. No valid recommendations meet constraints.")

    # 10. Compose outreach message
    draft_msg = ""
    if final_ranked_matches:
        draft_msg = llm.write_explanation({"matches": final_ranked_matches}, requirement.raw_request)
        next_action = "Present recommended matches to procurement officer for formal confirmation."
    else:
        draft_msg = "No outreach message drafted: no valid matching entities could be verified."
        next_action = "Refine the search criteria or manually verify database records."

    # Always enforce human approval gating for security
    requires_human_approval = True

    return FinalReport(
        interpreted_requirement=requirement.objective,
        hard_constraints=requirement.hard_constraints,
        preferences=requirement.preferences,
        plan_followed=plan.steps,
        recommended_matches=final_ranked_matches,
        constraints_checked=constraints_checked,
        missing_information=missing_info,
        risks_or_uncertainties=risks,
        recommended_next_action=next_action,
        draft_outreach_message=draft_msg,
        validation_status=validation_status,
        requires_human_approval=requires_human_approval,
        correction_attempts=attempt - 1
    )
