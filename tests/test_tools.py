import pytest
from suproc_agent.tools import (
    search_entities, get_entity_details, 
    filter_by_constraints, check_availability
)

def test_search_entities_location():
    # Searching with location 'South India' should match records in Karnataka, Tamil Nadu, Kerala, etc.
    res = search_entities("supplier", {"location": ["South India"]})
    assert len(res) > 0
    locations = {r["location"] for r in res}
    assert "Karnataka" in locations or "Tamil Nadu" in locations

def test_get_entity_details_invalid():
    # Invalid ID lookup must raise KeyError
    with pytest.raises(KeyError):
        get_entity_details("sup_invalid_99")

def test_filter_by_constraints_rejections():
    # Verify that a supplier exceeding max delivery days is rejected with a clear reason
    suppliers = [
        {
            "id": "sup_test",
            "location": "Tamil Nadu",
            "certifications": ["food-grade"],
            "capacity": 100000,
            "max_delivery_days": 45
        }
    ]
    constraints = {
        "locations": ["Tamil Nadu"],
        "certifications": ["food-grade"],
        "minimum_capacity": 50000,
        "maximum_delivery_days": 30
    }
    res = filter_by_constraints(suppliers, constraints)
    assert "sup_test" in [item["id"] for item in res.rejected]
    reasons = next(item["reasons"] for item in res.rejected if item["id"] == "sup_test")
    assert any("Delivery too slow" in r for r in reasons)

def test_check_availability():
    # Sneha Patil (prof_04) is marked unavailable
    assert not check_availability("prof_04")
    # Arun Kumar (prof_01) is available
    assert check_availability("prof_01")
