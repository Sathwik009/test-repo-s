import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from app.dcim.routers.bulk_update_router import (
    _resolve_entity_id,
    clean_dataframe_row,
    ListingType,
    CSV_COLUMN_MAPPING
)

def test_clean_dataframe_row():
    # Setup
    data = {
        "rack name": "R1",
        "height": "42",
        "status": "active",
        "unknown_col": "value"
    }
    series = pd.Series(data)
    
    # Test
    result = clean_dataframe_row(series)
    
    # Verify
    assert result["name"] == "R1"
    assert result["height"] == 42
    assert result["status"] == "active"
    assert result.get("unknown_col") == "value"

def test_resolve_entity_id_explicit_id():
    # Setup
    db = MagicMock()
    row_data = {"id": 123, "name": "test"}
    
    # Test
    entity_id = _resolve_entity_id(db, ListingType.racks, row_data)
    
    # Verify
    assert entity_id == 123

@patch("app.dcim.routers.bulk_update_router._get_entity_by_name_safe")
def test_resolve_entity_id_location_by_name(mock_get_safe):
    # Setup
    db = MagicMock()
    row_data = {"name": "Test Loc"}
    mock_entity = MagicMock()
    mock_entity.id = 55
    mock_get_safe.return_value = mock_entity
    
    # Test
    entity_id = _resolve_entity_id(db, ListingType.locations, row_data)
    
    # Verify
    assert entity_id == 55
    mock_get_safe.assert_called_once()

@patch("app.dcim.routers.bulk_update_router._get_entity_by_name_safe")
@patch("app.dcim.routers.bulk_update_router._get_scoped_entity_safe")
def test_resolve_entity_id_wing_scoped(mock_scoped, mock_get_safe):
    # Setup
    db = MagicMock()
    row_data = {
        "name": "Wing A",
        "location_name": "Loc 1",
        "building_name": "Bldg 1"
    }
    
    # Mock Lookups
    mock_loc = MagicMock(); mock_loc.id = 1
    mock_bldg = MagicMock(); mock_bldg.id = 2
    mock_wing = MagicMock(); mock_wing.id = 10
    
    def side_effect_get(db, model, name):
        if name == "Loc 1": return mock_loc
        if name == "Bldg 1": return mock_bldg
        return None
    mock_get_safe.side_effect = side_effect_get
    
    mock_scoped.return_value = mock_wing
    
    # Test
    entity_id = _resolve_entity_id(db, ListingType.wings, row_data)
    
    # Verify
    assert entity_id == 10
    mock_scoped.assert_called_once()
