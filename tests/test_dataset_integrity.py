import pytest
from pathlib import Path
from suproc_agent.tools import _load_data_file

def test_datasets_exist():
    for et in ["supplier", "professional", "opportunity"]:
        data = _load_data_file(et)
        assert isinstance(data, list)
        assert len(data) > 0

def test_missing_dataset_fields():
    # sup_07 does not have a certifications field at all in JSON
    suppliers = _load_data_file("supplier")
    sup_07 = next(s for s in suppliers if s["id"] == "sup_07")
    assert "certifications" not in sup_07

def test_near_duplicates_exist():
    suppliers = _load_data_file("supplier")
    # Deccan Carton Co. and Deccan Cartons Ltd. have similar names and addresses
    sup_02 = next(s for s in suppliers if s["id"] == "sup_02")
    sup_27 = next(s for s in suppliers if s["id"] == "sup_27")
    assert sup_02["name"] == "Deccan Carton Co."
    assert sup_27["name"] == "Deccan Cartons Ltd."
    assert sup_02["address"] == sup_27["address"]
