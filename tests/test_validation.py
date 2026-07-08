import pytest
from suproc_agent.models import StructuredRequirement
from suproc_agent.tools import validate_recommendations

def test_validation_duplicates():
    # Deccan Carton Co (sup_02) and Deccan Cartons Ltd (sup_27) recommended together
    recs = [
        {"entity": {"id": "sup_02", "name": "Deccan Carton Co.", "category": "packaging", "location": "Karnataka", "address": "45 Industrial Area, Bangalore"}},
        {"entity": {"id": "sup_27", "name": "Deccan Cartons Ltd.", "category": "packaging", "location": "Karnataka", "address": "45 Industrial Area, Bangalore"}}
    ]
    
    req = StructuredRequirement(
        objective="Find packaging suppliers in Karnataka",
        entity_type="supplier",
        hard_constraints={"locations": ["Karnataka"]},
        preferences={},
        requested_results=2,
        raw_request="Find packaging suppliers in Karnataka"
    )
    
    res = validate_recommendations(recs, req)
    assert not res.is_valid
    assert any(i.issue_type == "duplicate" for i in res.issues)

def test_validation_conflicting_notes():
    # Matrix Box Industry has max_delivery_days: 15 but notes conflict with 45 days
    recs = [
        {
            "entity": {
                "id": "sup_14", 
                "name": "Matrix Box Industry", 
                "category": "packaging", 
                "location": "Karnataka", 
                "address": "Bannerghatta Road, Bangalore",
                "max_delivery_days": 15,
                "notes": "Guaranteed shipping within 45 days."
            }
        }
    ]
    
    req = StructuredRequirement(
        objective="Find packaging suppliers in Karnataka max 30 days delivery",
        entity_type="supplier",
        hard_constraints={"locations": ["Karnataka"], "maximum_delivery_days": 30},
        preferences={},
        requested_results=1,
        raw_request="Find packaging suppliers in Karnataka max 30 days delivery"
    )
    
    res = validate_recommendations(recs, req)
    assert not res.is_valid
    assert any(i.issue_type == "conflicting_notes" for i in res.issues)
