import pytest
from suproc_agent.models import StructuredRequirement
from suproc_agent.scoring import calculate_match_score

def test_scoring_weights():
    # Construct a supplier record and a requirement
    supplier = {
        "id": "sup_01",
        "category": "packaging",
        "location": "Tamil Nadu",
        "certifications": ["food-grade"],
        "capacity": 150000,
        "max_delivery_days": 15,
        "materials": ["cardboard", "biodegradable plastics"],
        "rating": 5.0
    }
    
    req = StructuredRequirement(
        objective="Find packaging suppliers in South India under 30 days lead time and food-grade",
        entity_type="supplier",
        hard_constraints={
            "locations": ["South India"],
            "certifications": ["food-grade"],
            "minimum_capacity": 50000,
            "maximum_delivery_days": 30
        },
        preferences={"material": "biodegradable"},
        requested_results=1,
        raw_request="Find packaging suppliers in South India under 30 days lead time and food-grade"
    )
    
    score = calculate_match_score(supplier, req)
    
    # Verify weights are tracked in components
    assert "relevance" in score.components
    assert score.components["relevance"]["weight"] == 30.0
    assert "location" in score.components
    assert score.components["location"]["weight"] == 20.0
    
    # Rating 5.0 should get full 10.0 points in reputation
    assert score.components["reputation"]["points"] == 10.0
