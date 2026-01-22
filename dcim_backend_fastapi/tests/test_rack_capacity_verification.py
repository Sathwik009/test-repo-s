
import pytest
from unittest.mock import MagicMock
from app.helpers.rack_capacity_helper import ensure_continuous_space
from app.models.entity_models import Rack
from fastapi import HTTPException

# Mock app_logger to avoid import errors during test if not set up
import sys
from unittest.mock import Mock
sys.modules['app.core.logger'] = Mock()
sys.modules['app.core.logger'].app_logger = Mock()

def test_rack_capacity_exceeded():
    """Test that placing a device that exceeds rack height raises 400."""
    # Scene: Rack height 42
    rack = Rack(name="TestRack", height=42)
    db = MagicMock()
    
    # Attempt: Position 42, Height 2 -> Ends at 43
    position = 42
    space_required = 2
    
    with pytest.raises(HTTPException) as excinfo:
        ensure_continuous_space(db, rack, position, space_required)
    
    assert excinfo.value.status_code == 400
    assert "exceeds rack height" in str(excinfo.value.detail)

def test_rack_capacity_boundary_success():
    """Test that placing a device exactly at the top works."""
    # Scene: Rack height 42
    rack = Rack(name="TestRack", height=42)
    db_mock = MagicMock()
    
    # We need to mock the device query to return no existing devices
    # query(Device).filter(...).filter(...).all() -> []
    db_mock.query.return_value.filter.return_value.filter.return_value.filter.return_value.all.return_value = []
    
    # Attempt: Position 42, Height 1 -> Ends at 42 (Valid)
    position = 42
    space_required = 1
    
    # Should not raise
    ensure_continuous_space(db_mock, rack, position, space_required)

def test_invalid_types_handled():
    """Test that string inputs are correctly handled (casted/validated)."""
    rack = Rack(name="TestRack", height=42)
    db = MagicMock()
    
    # String inputs that are valid integers
    ensure_continuous_space(db, rack, "1", "1")
    
    # Invalid string input
    with pytest.raises(HTTPException) as excinfo:
        ensure_continuous_space(db, rack, "invalid", 1)
    assert excinfo.value.status_code == 400
    assert "Invalid values" in str(excinfo.value.detail)
