
import pytest
from pydantic import ValidationError
from app.schemas.entity_schemas import RackCreate, MakeCreate, RackUpdate, MakeUpdate, DeviceCreate

def test_rack_create_invalid_name():
    with pytest.raises(ValidationError) as excinfo:
        RackCreate(
            name="Invalid Name!", 
            location_name="Loc", 
            building_name="Bldg", 
            wing_name="Wing", 
            floor_name="Floor", 
            datacenter_name="DC", 
            status="active", 
            height=42
        )
    assert "String should match pattern" in str(excinfo.value)

def test_rack_create_valid_name():
    rack = RackCreate(
        name="Valid_Name-123", # Alphanumeric, underscore, hyphen
        location_name="Loc", 
        building_name="Bldg", 
        wing_name="Wing", 
        floor_name="Floor", 
        datacenter_name="DC", 
        status="active", 
        height=42
    )
    assert rack.name == "Valid_Name-123"

def test_rack_create_invalid_height():
    with pytest.raises(ValidationError) as excinfo:
        RackCreate(
            name="R1",
            location_name="L", building_name="B", wing_name="W", floor_name="F", datacenter_name="D",
            status="active",
            height=10 # Too low
        )
    assert "Input should be greater than or equal to 20" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        RackCreate(
            name="R1",
            location_name="L", building_name="B", wing_name="W", floor_name="F", datacenter_name="D",
            status="active",
            height=101 # Too high
        )
    assert "Input should be less than or equal to 100" in str(excinfo.value)

def test_rack_create_empty_power():
    rack = RackCreate(
        name="R1",
        location_name="L", building_name="B", wing_name="W", floor_name="F", datacenter_name="D",
        status="active",
        height=42,
        power_kw_source_a="",  # Empty string should be valid
        power_kw_source_b=""
    )
    assert rack.power_kw_source_a == ""
    assert rack.power_kw_source_b == ""

def test_rack_update_empty_power():
    rack_update = RackUpdate(power_kw_source_a="", power_kw_source_b="")
    assert rack_update.power_kw_source_a == ""
    assert rack_update.power_kw_source_b == ""

def test_rack_create_decimal_power():
    rack = RackCreate(
        name="R1",
        location_name="L", building_name="B", wing_name="W", floor_name="F", datacenter_name="D",
        status="active",
        height=42,
        power_kw_source_a="10.5", 
        power_kw_source_b="09.37"
    )
    assert rack.power_kw_source_a == "10.5"
    assert rack.power_kw_source_b == "09.37"

def test_device_create_po_number_slash():
    device = DeviceCreate(
        name="D1", serial_no="S1", position=1, face="front", status="active",
        devicetype_name="DT", location_name="L", building_name="B", rack_name="R",
        datacenter_name="DC", wing_name="W", floor_name="F", make_name="M", model_name="MOD",
        ip="1.1.1.1", po_number="PO/2024/001", asset_user="user", asset_owner_name="owner",
        application_name="app", warranty_start_date="2024-01-01", warranty_end_date="2025-01-01",
        amc_start_date="2024-01-01", amc_end_date="2025-01-01"
    )
    assert device.po_number == "PO/2024/001"


def test_make_create_invalid_name():
    with pytest.raises(ValidationError) as excinfo:
        MakeCreate(name="Bad@Make!")
    assert "String should match pattern" in str(excinfo.value)

def test_make_create_valid_name():
    make = MakeCreate(name="Good Make / 123.4") # Spaces, slashes, dots allowed
    assert make.name == "Good Make / 123.4"
