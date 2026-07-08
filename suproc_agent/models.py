from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class StructuredRequirement(BaseModel):
    objective: str = Field(description="The primary objective parsed from the query.")
    entity_type: str = Field(description="Must be 'supplier', 'professional', or 'opportunity'.")
    hard_constraints: Dict[str, Any] = Field(
        default_factory=dict,
        description="Must contain 'locations', 'certifications', 'minimum_capacity', 'maximum_delivery_days' and other keys."
    )
    preferences: Dict[str, Any] = Field(default_factory=dict)
    requested_results: int = Field(default=3, description="Number of results requested.")
    raw_request: str

class ExecutionPlan(BaseModel):
    steps: List[str]

class SupplierRecord(BaseModel):
    id: str
    name: str
    category: str
    location: str
    address: str
    certifications: Optional[List[str]] = None
    capacity: Optional[int] = None
    max_delivery_days: Optional[int] = None
    materials: List[str]
    rating: float
    reviews_count: int
    contact_status: Optional[str] = None
    notes: Optional[str] = None

class ProfessionalRecord(BaseModel):
    id: str
    name: str
    skills: List[str]
    hourly_rate: float
    availability: Optional[str] = None
    location: str
    past_ratings: float
    certifications: Optional[List[str]] = None
    notes: Optional[str] = None

class OpportunityRecord(BaseModel):
    id: str
    title: str
    required_skills: List[str]
    budget: Optional[float] = None
    deadline: str
    status: str
    notes: Optional[str] = None

class FilterResult(BaseModel):
    passed: List[str] = Field(description="List of matching entity IDs")
    rejected: List[Dict[str, Any]] = Field(description="List of dicts: {'id': str, 'reasons': List[str]}")

class MatchScoreBreakdown(BaseModel):
    entity_id: str
    total_score: float
    components: Dict[str, Dict[str, Any]] = Field(
        description="Keys: relevance, location, hard_constraints, capacity_availability, reputation. Val has: weight, raw_value, points, evidence."
    )

class ValidationIssue(BaseModel):
    entity_id: str
    issue_type: str
    description: str

class ValidationResult(BaseModel):
    is_valid: bool
    issues: List[ValidationIssue]
    valid_entity_ids: List[str]

class FinalReport(BaseModel):
    interpreted_requirement: str
    hard_constraints: Dict[str, Any]
    preferences: Dict[str, Any]
    plan_followed: List[str]
    recommended_matches: List[Dict[str, Any]] = Field(description="Entities + scoring details + evidence")
    constraints_checked: List[str]
    missing_information: List[str]
    risks_or_uncertainties: List[str]
    recommended_next_action: str
    draft_outreach_message: str
    validation_status: str
    requires_human_approval: bool = True
    correction_attempts: int
