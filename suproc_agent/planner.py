from suproc_agent.models import StructuredRequirement, ExecutionPlan

def build_plan(requirement: StructuredRequirement) -> ExecutionPlan:
    """
    Builds a deterministic execution plan based on the requirement parameters.
    """
    entity = requirement.entity_type
    steps = [
        f"1. Extract parameters from user request for {entity} matching.",
        f"2. Search the local database for all active {entity} records.",
        f"3. Apply strict filter checks for location, certifications, and delivery or rate boundaries."
    ]
    
    # Customize steps based on constraints present
    hard = requirement.hard_constraints
    if hard.get("minimum_capacity"):
        steps.append(f"4. Filter out any {entity} with capacity below {hard['minimum_capacity']} units.")
    if hard.get("maximum_delivery_days"):
        steps.append(f"5. Filter out any {entity} exceeding maximum delivery limit of {hard['maximum_delivery_days']} days.")
        
    steps.extend([
        "6. Calculate weighted compatibility scores (Relevance 30%, Location 20%, Constraints 25%, Capacity/Availability 15%, Reputation 10%).",
        "7. Sort matches and recommend the top candidate matches.",
        "8. Run deterministic verification script to audit matched records for expired dates, conflicts, or injection text.",
        "9. Draft outreach message and format final report for human approval."
    ])
    
    return ExecutionPlan(steps=steps)
