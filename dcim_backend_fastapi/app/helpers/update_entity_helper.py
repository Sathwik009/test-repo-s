# app/helpers/update_entity_helper.py
"""
Helper functions for updating DCIM entities.
Contains all entity-specific update logic with validation.
Updated to match Alembic migrations.
Optimized: Uses utility functions, proper exception handling, reduced redundant queries.
"""
from typing import Any, Dict, Callable, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, exc
from sqlalchemy.orm import Session

from app.helpers.listing_types import ListingType
from app.helpers.db_utils import (
    get_entity_by_name,
    check_entity_exists,
    db_operation,
    get_scoped_entity,
)
from app.helpers.rack_capacity_helper import (
    ensure_continuous_space,
    reserve_rack_capacity,
    release_rack_capacity,
    sync_rack_usage,
)

from app.models.entity_models import (
    Rack,
    Device,
    DeviceType,
    Location,
    Building,
    Wing,
    Floor,
    Datacenter,
    AssetOwner,
    Make,
    Model,
    ApplicationMapped,
)


# =============================================================================
# Entity-specific update functions
# =============================================================================

def update_location(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing location by ID with proper exception handling."""
    with db_operation(db, "update location"):
        location = db.query(Location).filter(Location.id == entity_id).first()
        if not location:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Location with ID '{entity_id}' not found",
            )
        
        # Check if new name conflicts with existing location (case-insensitive)
        if "name" in data and data["name"].upper() != location.name.upper():
            if check_entity_exists(db, Location, data["name"], exclude_id=location.id):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Location with name '{data['name']}' already exists",
                )
            location.name = data["name"]
        
        # Update all updatable fields
        updatable_fields = ["description", "build_image"]
        for field in updatable_fields:
            if field in data:
                setattr(location, field, data[field])
        
        db.commit()
        db.refresh(location)
        
        return {
            "id": location.id,
            "name": location.name,
            "description": location.description,
            "build_image": location.build_image,
        }


def update_building(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing building by ID."""
    building = db.query(Building).filter(Building.id == entity_id).first()
    if not building:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Building with ID '{entity_id}' not found",
        )
    
    # Verify location exists if updating (name-based lookup)
    # Buildings are unique, so no scoping needed
    if "location_name" in data:
        location = get_entity_by_name(db, Location, data["location_name"])
        building.location_id = location.id
    
    # Check if new name conflicts with existing building (case-insensitive)
    if "name" in data and data["name"].upper() != building.name.upper():
        existing = db.query(Building).filter(func.upper(Building.name) == func.upper(data["name"])).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Building with name '{data['name']}' already exists",
            )
        building.name = data["name"]
    
    # Update all other updatable fields
    updatable_fields = ["status", "description", "address", "latitude", "longitude"]
    for field in updatable_fields:
        if field in data:
            setattr(building, field, data[field])
    
    db.commit()
    db.refresh(building)
    
    return {
        "id": building.id,
        "name": building.name,
        "status": building.status,
        "location_id": building.location_id,
        "address": building.address,
        "description": building.description,
        "latitude": float(building.latitude) if building.latitude is not None else None,
        "longitude": float(building.longitude) if building.longitude is not None else None,
    }


def update_wing(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing wing by ID."""
    wing = db.query(Wing).filter(Wing.id == entity_id).first()
    if not wing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Wing with ID '{entity_id}' not found",
        )
    
    # Handle location and building updates with proper hierarchical validation
    # The order matters: location -> building -> wing
    
    # Step 1: Update location if provided
    location_id = wing.location_id  # Keep current location_id as default
    if "location_name" in data:
        location = get_entity_by_name(db, Location, data["location_name"])
        location_id = location.id
        wing.location_id = location.id
    
    # Step 2: Update building if provided (buildings are unique, no scoping needed)
    building_id = wing.building_id  # Keep current building_id as default
    if "building_name" in data:
        building = get_entity_by_name(db, Building, data["building_name"])
        building_id = building.id
        wing.building_id = building.id
    elif location_id and wing.building_id:
        # If location was updated but building wasn't, validate that current building still belongs to new location
        current_building = db.query(Building).filter(Building.id == wing.building_id).first()
        if current_building and current_building.location_id != location_id:
            # Building doesn't belong to the new location, clear it
            wing.building_id = None
            building_id = None
    
    # Update name
    if "name" in data:
        wing.name = data["name"]
    
    # Update description
    if "description" in data:
        wing.description = data["description"]
    
    db.commit()
    db.refresh(wing)
    
    return {
        "id": wing.id,
        "name": wing.name,
        "location_id": wing.location_id,
        "building_id": wing.building_id,
        "description": wing.description,
    }


def update_floor(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing floor by ID."""
    floor = db.query(Floor).filter(Floor.id == entity_id).first()
    if not floor:
        raise HTTPException(status_code=404, detail=f"Floor with ID '{entity_id}' not found")
    
    # Handle location, building, and wing updates with proper hierarchical validation
    # The order matters: location -> building -> wing -> floor
    
    # Step 1: Update location if provided
    location_id = floor.location_id  # Keep current location_id as default
    if "location_name" in data:
        location = get_entity_by_name(db, Location, data["location_name"])
        location_id = location.id
        floor.location_id = location.id
    
    # Step 2: Update building if provided, scoped to location
    building_id = floor.building_id  # Keep current building_id as default
    if "building_name" in data:
        # Use scoped lookup: building must belong to the location (either new or existing)
        building = get_entity_by_name(db, Building, data["building_name"])
        building_id = building.id
        floor.building_id = building.id
    elif location_id and floor.building_id:
        # If location was updated but building wasn't, validate that current building still belongs to new location
        current_building = db.query(Building).filter(Building.id == floor.building_id).first()
        if current_building and current_building.location_id != location_id:
            # Building doesn't belong to the new location, clear it
            floor.building_id = None
            building_id = None
    
    # Step 3: Update wing if provided, scoped to location and building
    wing_id = floor.wing_id  # Keep current wing_id as default
    if "wing_name" in data:
        # Use scoped lookup: wing must belong to the location and building (either new or existing)
        wing = get_scoped_entity(
            db,
            Wing,
            data["wing_name"],
            {"location_id": location_id, "building_id": building_id},
        )
        wing_id = wing.id
        floor.wing_id = wing.id
    elif (location_id and floor.wing_id) or (building_id and floor.wing_id):
        # If location or building was updated but wing wasn't, validate that current wing still matches
        current_wing = db.query(Wing).filter(Wing.id == floor.wing_id).first()
        if current_wing:
            if location_id and current_wing.location_id != location_id:
                # Wing doesn't belong to the new location, clear it
                floor.wing_id = None
                wing_id = None
            elif building_id and current_wing.building_id != building_id:
                # Wing doesn't belong to the new building, clear it
                floor.wing_id = None
                wing_id = None
    
    # Update name
    if "name" in data:
        floor.name = data["name"]
    
    # Update description
    if "description" in data:
        floor.description = data["description"]
    
    db.commit()
    db.refresh(floor)
    
    return {
        "id": floor.id,
        "name": floor.name,
        "location_id": floor.location_id,
        "building_id": floor.building_id,
        "wing_id": floor.wing_id,
        "description": floor.description,
    }


def update_datacenter(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing datacenter by ID."""
    datacenter = db.query(Datacenter).filter(Datacenter.id == entity_id).first()
    if not datacenter:
        raise HTTPException(status_code=404, detail=f"Datacenter with ID '{entity_id}' not found")
    
    # Handle location, building, wing, and floor updates with proper hierarchical validation
    # The order matters: location -> building -> wing -> floor -> datacenter
    
    # Step 1: Update location if provided
    location_id = datacenter.location_id  # Keep current location_id as default
    if "location_name" in data:
        location = get_entity_by_name(db, Location, data["location_name"])
        location_id = location.id
        datacenter.location_id = location.id
    
    # Step 2: Update building if provided, scoped to location
    building_id = datacenter.building_id  # Keep current building_id as default
    if "building_name" in data:
        # Use scoped lookup: building must belong to the location (either new or existing)
        building = get_entity_by_name(db, Building, data["building_name"])
        building_id = building.id
        datacenter.building_id = building.id
    elif location_id and datacenter.building_id:
        # If location was updated but building wasn't, validate that current building still belongs to new location
        current_building = db.query(Building).filter(Building.id == datacenter.building_id).first()
        if current_building and current_building.location_id != location_id:
            # Building doesn't belong to the new location, clear it
            datacenter.building_id = None
            building_id = None
    
    # Step 3: Update wing if provided, scoped to location and building
    wing_id = datacenter.wing_id  # Keep current wing_id as default
    if "wing_name" in data:
        # Use scoped lookup: wing must belong to the location and building (either new or existing)
        wing = get_scoped_entity(
            db,
            Wing,
            data["wing_name"],
            {"location_id": location_id, "building_id": building_id},
        )
        wing_id = wing.id
        datacenter.wing_id = wing.id
    elif (location_id and datacenter.wing_id) or (building_id and datacenter.wing_id):
        # If location or building was updated but wing wasn't, validate that current wing still matches
        current_wing = db.query(Wing).filter(Wing.id == datacenter.wing_id).first()
        if current_wing:
            if location_id and current_wing.location_id != location_id:
                # Wing doesn't belong to the new location, clear it
                datacenter.wing_id = None
                wing_id = None
            elif building_id and current_wing.building_id != building_id:
                # Wing doesn't belong to the new building, clear it
                datacenter.wing_id = None
                wing_id = None
    
    # Step 4: Update floor if provided, scoped to location, building, and wing
    floor_id = datacenter.floor_id  # Keep current floor_id as default
    if "floor_name" in data:
        # Use scoped lookup: floor must belong to the location, building, and wing (either new or existing)
        floor = get_scoped_entity(
            db,
            Floor,
            data["floor_name"],
            {
                "location_id": location_id,
                "building_id": building_id,
                "wing_id": wing_id,
            },
        )
        floor_id = floor.id
        datacenter.floor_id = floor.id
    elif (location_id and datacenter.floor_id) or (building_id and datacenter.floor_id) or (wing_id and datacenter.floor_id):
        # If location, building, or wing was updated but floor wasn't, validate that current floor still matches
        current_floor = db.query(Floor).filter(Floor.id == datacenter.floor_id).first()
        if current_floor:
            if location_id and current_floor.location_id != location_id:
                # Floor doesn't belong to the new location, clear it
                datacenter.floor_id = None
                floor_id = None
            elif building_id and current_floor.building_id != building_id:
                # Floor doesn't belong to the new building, clear it
                datacenter.floor_id = None
                floor_id = None
            elif wing_id and current_floor.wing_id != wing_id:
                # Floor doesn't belong to the new wing, clear it
                datacenter.floor_id = None
                floor_id = None
    
    # Update name
    if "name" in data:
        datacenter.name = data["name"]
    
    # Update description
    if "description" in data:
        datacenter.description = data["description"]
    
    db.commit()
    db.refresh(datacenter)
    
    return {
        "id": datacenter.id,
        "name": datacenter.name,
        "location_id": datacenter.location_id,
        "building_id": datacenter.building_id,
        "wing_id": datacenter.wing_id,
        "floor_id": datacenter.floor_id,
        "description": datacenter.description,
    }


def update_rack(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing rack by ID."""
    rack = db.query(Rack).filter(Rack.id == entity_id).first()
    if not rack:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rack with ID '{entity_id}' not found",
        )
    
    # Handle location, building, wing, floor, and datacenter updates with proper hierarchical validation
    # The order matters: location -> building -> wing -> floor -> datacenter -> rack
    
    # Step 1: Update location if provided
    location_id = rack.location_id  # Keep current location_id as default
    if "location_name" in data:
        location = get_entity_by_name(db, Location, data["location_name"])
        location_id = location.id
        rack.location_id = location.id
    
    # Step 2: Update building if provided, scoped to location
    building_id = rack.building_id  # Keep current building_id as default
    if "building_name" in data:
        # Use scoped lookup: building must belong to the location (either new or existing)
        building = get_entity_by_name(db, Building, data["building_name"])
        building_id = building.id
        rack.building_id = building.id
    elif location_id and rack.building_id:
        # If location was updated but building wasn't, validate that current building still belongs to new location
        current_building = db.query(Building).filter(Building.id == rack.building_id).first()
        if current_building and current_building.location_id != location_id:
            # Building doesn't belong to the new location, clear it
            rack.building_id = None
            building_id = None
    
    # Step 3: Update wing if provided, scoped to location and building
    wing_id = rack.wing_id  # Keep current wing_id as default
    if "wing_name" in data:
        # Use scoped lookup: wing must belong to the location and building (either new or existing)
        wing = get_scoped_entity(
            db,
            Wing,
            data["wing_name"],
            {"location_id": location_id, "building_id": building_id},
        )
        wing_id = wing.id
        rack.wing_id = wing.id
    elif (location_id and rack.wing_id) or (building_id and rack.wing_id):
        # If location or building was updated but wing wasn't, validate that current wing still matches
        current_wing = db.query(Wing).filter(Wing.id == rack.wing_id).first()
        if current_wing:
            if location_id and current_wing.location_id != location_id:
                # Wing doesn't belong to the new location, clear it
                rack.wing_id = None
                wing_id = None
            elif building_id and current_wing.building_id != building_id:
                # Wing doesn't belong to the new building, clear it
                rack.wing_id = None
                wing_id = None
    
    # Step 4: Update floor if provided, scoped to location, building, and wing
    floor_id = rack.floor_id  # Keep current floor_id as default
    if "floor_name" in data:
        # Use scoped lookup: floor must belong to the location, building, and wing (either new or existing)
        floor = get_scoped_entity(
            db,
            Floor,
            data["floor_name"],
            {
                "location_id": location_id,
                "building_id": building_id,
                "wing_id": wing_id,
            },
        )
        floor_id = floor.id
        rack.floor_id = floor.id
    elif (location_id and rack.floor_id) or (building_id and rack.floor_id) or (wing_id and rack.floor_id):
        # If location, building, or wing was updated but floor wasn't, validate that current floor still matches
        current_floor = db.query(Floor).filter(Floor.id == rack.floor_id).first()
        if current_floor:
            if location_id and current_floor.location_id != location_id:
                # Floor doesn't belong to the new location, clear it
                rack.floor_id = None
                floor_id = None
            elif building_id and current_floor.building_id != building_id:
                # Floor doesn't belong to the new building, clear it
                rack.floor_id = None
                floor_id = None
            elif wing_id and current_floor.wing_id != wing_id:
                # Floor doesn't belong to the new wing, clear it
                rack.floor_id = None
                floor_id = None
    
    # Step 5: Update datacenter if provided, scoped to location, building, wing, and floor
    datacenter_id = rack.datacenter_id  # Keep current datacenter_id as default
    if "datacenter_name" in data:
        # Use scoped lookup: datacenter must belong to the location, building, wing, and floor (either new or existing)
        datacenter = get_scoped_entity(
            db,
            Datacenter,
            data["datacenter_name"],
            {
                "location_id": location_id,
                "building_id": building_id,
                "wing_id": wing_id,
                "floor_id": floor_id,
            },
        )
        datacenter_id = datacenter.id
        rack.datacenter_id = datacenter.id
    elif (location_id and rack.datacenter_id) or (building_id and rack.datacenter_id) or (wing_id and rack.datacenter_id) or (floor_id and rack.datacenter_id):
        # If location, building, wing, or floor was updated but datacenter wasn't, validate that current datacenter still matches
        current_datacenter = db.query(Datacenter).filter(Datacenter.id == rack.datacenter_id).first()
        if current_datacenter:
            if location_id and current_datacenter.location_id != location_id:
                # Datacenter doesn't belong to the new location, clear it
                rack.datacenter_id = None
                datacenter_id = None
            elif building_id and current_datacenter.building_id != building_id:
                # Datacenter doesn't belong to the new building, clear it
                rack.datacenter_id = None
                datacenter_id = None
            elif wing_id and current_datacenter.wing_id != wing_id:
                # Datacenter doesn't belong to the new wing, clear it
                rack.datacenter_id = None
                datacenter_id = None
            elif floor_id and current_datacenter.floor_id != floor_id:
                # Datacenter doesn't belong to the new floor, clear it
                rack.datacenter_id = None
                datacenter_id = None
    
    # Update all other updatable fields
    updatable_fields = [
        "name", "status", "description"
    ]
    for field in updatable_fields:
        if field in data:
            setattr(rack, field, data[field])
            
    # Update power details and calculate total utilization
    if "power_kw_source_a" in data:
        rack.power_kw_source_a = str(data["power_kw_source_a"]) if data["power_kw_source_a"] is not None else None
    
    if "power_kw_source_b" in data:
        rack.power_kw_source_b = str(data["power_kw_source_b"]) if data["power_kw_source_b"] is not None else None
        
    # Recalculate total utilization if any power source is present or updated
    # We always ensure consistency between sources and total
    if "power_kw_source_a" in data or "power_kw_source_b" in data:
         val_a = float(rack.power_kw_source_a or 0)
         val_b = float(rack.power_kw_source_b or 0)
         if rack.power_kw_source_a is None and rack.power_kw_source_b is None:
             rack.total_utilisation = None
         else:
             rack.total_utilisation = str(val_a + val_b)

    if "height" in data:
        new_height = data["height"]
        if new_height is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rack height cannot be null",
            )
        if new_height < (rack.space_used or 0):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot reduce rack height below the used space "
                    f"({rack.space_used or 0}U)"
                ),
            )
        rack.height = new_height
        rack.space_available = max(new_height - (rack.space_used or 0), 0)
    
    db.commit()
    db.refresh(rack)
    
    return {
        "id": rack.id,
        "name": rack.name,
        "building_id": rack.building_id,
        "location_id": rack.location_id,
        "status": rack.status,
        "height": rack.height,
        "space_used": rack.space_used,
        "space_available": rack.space_available,
        "last_updated": rack.last_updated,
        "power_kw_source_a": rack.power_kw_source_a,
        "power_kw_source_b": rack.power_kw_source_b,
        "total_utilisation": rack.total_utilisation,
    }





def update_device(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing device by ID with proper exception handling."""
    with db_operation(db, "update device"):
        device = db.query(Device).filter(Device.id == entity_id).first()
        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Device with ID '{entity_id}' not found",
            )
        
        # Verify building exists if updating
        if "building_name" in data:
            building = get_entity_by_name(db, Building, data["building_name"])
            device.building_id = building.id
    
        original_rack = device.rack
        target_rack = device.rack
        
        # Handle make, device type, and model updates with proper hierarchical validation
        # The order matters: make -> device_type -> model
        
        # Step 1: Update make if provided
        make_id = device.make_id  # Keep current make_id as default
        if "make_name" in data:
            make = get_entity_by_name(db, Make, data["make_name"])
            make_id = make.id
            device.make_id = make.id
        
        # Step 2: Update device type if provided, scoped to make
        device_type_id = device.devicetype_id  # Keep current device_type_id as default
        if "devicetype_name" in data:
            # Use scoped lookup: device_type must belong to the make (either new or existing)
            device_type = get_scoped_entity(
                db,
                DeviceType,
                data["devicetype_name"],
                {"make_id": make_id},
            )
            device_type_id = device_type.id
            device.devicetype_id = device_type.id
        elif make_id and device.devicetype_id:
            # If make was updated but device_type wasn't, validate that current device_type still belongs to new make
            current_device_type = db.query(DeviceType).filter(DeviceType.id == device.devicetype_id).first()
            if current_device_type and current_device_type.make_id != make_id:
                # Device type doesn't belong to the new make, clear it
                device.devicetype_id = None
                device_type_id = None
        
        # Step 3: Update model if provided, scoped to make and device_type
        if "model_name" in data:
            # Use scoped lookup: model must belong to the make and device_type (if device_type is set)
            model_scope = {"make_id": make_id}
            if device_type_id:
                  model_scope["device_type_id"] = device_type_id
            
            model = get_scoped_entity(
                db,
                Model,
                data["model_name"],
                model_scope,
            )
            device.model_id = model.id
        elif (make_id and device.model_id) or (device_type_id and device.model_id):
            # If make or device_type was updated but model wasn't, validate that current model still matches
            current_model = db.query(Model).filter(Model.id == device.model_id).first()
            if current_model:
                if make_id and current_model.make_id != make_id:
                    # Model doesn't belong to the new make, clear it
                    device.model_id = None
                elif device_type_id and current_model.device_type_id != device_type_id:
                    # Model doesn't belong to the new device_type, clear it
                    device.model_id = None
        
        # Handle location hierarchy updates with proper hierarchical validation
        # The order matters: location -> building -> wing -> floor -> datacenter
        
        # Step 1: Update location if provided
        location_id = device.location_id  # Keep current location_id as default
        if "location_name" in data:
            location = get_entity_by_name(db, Location, data["location_name"])
            location_id = location.id
            device.location_id = location.id
        
        # Step 2: Update building if provided, scoped to location
        building_id = device.building_id  # Keep current building_id as default
        if "building_name" in data:
            # Use scoped lookup: building must belong to the location (either new or existing)
            building = get_entity_by_name(db, Building, data["building_name"])
            building_id = building.id
            device.building_id = building.id
        elif location_id and device.building_id:
            # If location was updated but building wasn't, validate that current building still belongs to new location
            current_building = db.query(Building).filter(Building.id == device.building_id).first()
            if current_building and current_building.location_id != location_id:
                # Building doesn't belong to the new location, clear it
                device.building_id = None
                building_id = None
        
        # Step 3: Update wing if provided, scoped to location and building
        wing_id = device.wings_id  # Keep current wing_id as default
        if "wing_name" in data:
            # Use scoped lookup: wing must belong to the location and building (either new or existing)
            wing = get_scoped_entity(
                db,
                Wing,
                data["wing_name"],
                {"location_id": location_id, "building_id": building_id},
            )
            wing_id = wing.id
            device.wings_id = wing.id
        elif (location_id and device.wings_id) or (building_id and device.wings_id):
            # If location or building was updated but wing wasn't, validate that current wing still matches
            current_wing = db.query(Wing).filter(Wing.id == device.wings_id).first()
            if current_wing:
                if location_id and current_wing.location_id != location_id:
                    # Wing doesn't belong to the new location, clear it
                    device.wings_id = None
                    wing_id = None
                elif building_id and current_wing.building_id != building_id:
                    # Wing doesn't belong to the new building, clear it
                    device.wings_id = None
                    wing_id = None
        
        # Step 4: Update floor if provided, scoped to location, building, and wing
        floor_id = device.floor_id  # Keep current floor_id as default
        if "floor_name" in data:
            # Use scoped lookup: floor must belong to the location, building, and wing (either new or existing)
            floor = get_scoped_entity(
                db,
                Floor,
                data["floor_name"],
                {
                    "location_id": location_id,
                    "building_id": building_id,
                    "wing_id": wing_id,
                },
            )
            floor_id = floor.id
            device.floor_id = floor.id
        elif (location_id and device.floor_id) or (building_id and device.floor_id) or (wing_id and device.floor_id):
            # If location, building, or wing was updated but floor wasn't, validate that current floor still matches
            current_floor = db.query(Floor).filter(Floor.id == device.floor_id).first()
            if current_floor:
                if location_id and current_floor.location_id != location_id:
                    # Floor doesn't belong to the new location, clear it
                    device.floor_id = None
                    floor_id = None
                elif building_id and current_floor.building_id != building_id:
                    # Floor doesn't belong to the new building, clear it
                    device.floor_id = None
                    floor_id = None
                elif wing_id and current_floor.wing_id != wing_id:
                    # Floor doesn't belong to the new wing, clear it
                    device.floor_id = None
                    floor_id = None
        
        # Step 5: Update datacenter if provided, scoped to location, building, wing, and floor
        datacenter_id = device.dc_id  # Keep current datacenter_id as default
        if "datacenter_name" in data:
            # Use scoped lookup: datacenter must belong to the location, building, wing, and floor (either new or existing)
            datacenter = get_scoped_entity(
                db,
                Datacenter,
                data["datacenter_name"],
                {
                    "location_id": location_id,
                    "building_id": building_id,
                    "wing_id": wing_id,
                    "floor_id": floor_id,
                },
            )
            datacenter_id = datacenter.id
            device.dc_id = datacenter.id
        elif (location_id and device.dc_id) or (building_id and device.dc_id) or (wing_id and device.dc_id) or (floor_id and device.dc_id):
            # If location, building, wing, or floor was updated but datacenter wasn't, validate that current datacenter still matches
            current_datacenter = db.query(Datacenter).filter(Datacenter.id == device.dc_id).first()
            if current_datacenter:
                if location_id and current_datacenter.location_id != location_id:
                    # Datacenter doesn't belong to the new location, clear it
                    device.dc_id = None
                    datacenter_id = None
                elif building_id and current_datacenter.building_id != building_id:
                    # Datacenter doesn't belong to the new building, clear it
                    device.dc_id = None
                    datacenter_id = None
                elif wing_id and current_datacenter.wing_id != wing_id:
                    # Datacenter doesn't belong to the new wing, clear it
                    device.dc_id = None
                    datacenter_id = None
                elif floor_id and current_datacenter.floor_id != floor_id:
                    # Datacenter doesn't belong to the new floor, clear it
                    device.dc_id = None
                    datacenter_id = None
        
        # Step 6: Update rack if provided, scoped to location, building, wing, floor, and datacenter
        if "rack_name" in data:
            rack_name = data["rack_name"]
            if rack_name:
                # Use scoped lookup: rack must belong to the location, building, wing, floor, and datacenter (if set)
                rack = get_scoped_entity(
                    db,
                    Rack,
                    rack_name,
                    {
                        "location_id": location_id,
                        "building_id": building_id,
                        "wing_id": wing_id,
                        "floor_id": floor_id,
                        "datacenter_id": datacenter_id,
                    },
                )
                target_rack = rack
                device.rack_id = rack.id
            else:
                target_rack = None
                device.rack_id = None
        elif (location_id and device.rack_id) or (building_id and device.rack_id) or (wing_id and device.rack_id) or (floor_id and device.rack_id) or (device.dc_id and device.rack_id):
            # If location hierarchy was updated but rack wasn't, validate that current rack still matches
            current_rack = db.query(Rack).filter(Rack.id == device.rack_id).first()
            if current_rack:
                if location_id and current_rack.location_id != location_id:
                    # Rack doesn't belong to the new location, clear it
                    device.rack_id = None
                    target_rack = None
                elif building_id and current_rack.building_id != building_id:
                    # Rack doesn't belong to the new building, clear it
                    device.rack_id = None
                    target_rack = None
                elif wing_id and current_rack.wing_id != wing_id:
                    # Rack doesn't belong to the new wing, clear it
                    device.rack_id = None
                    target_rack = None
                elif floor_id and current_rack.floor_id != floor_id:
                    # Rack doesn't belong to the new floor, clear it
                    device.rack_id = None
                    target_rack = None
                elif datacenter_id and current_rack.datacenter_id != datacenter_id:
                    # Rack doesn't belong to the new datacenter, clear it
                    device.rack_id = None
                    target_rack = None
        
        # Verify application exists if updating
        if "application_name" in data:
            application = get_entity_by_name(db, ApplicationMapped, data["application_name"])
            device.applications_mapped_id = application.id
    
        # Handle face value from frontend (Front/Rear) - case insensitive
        # If face is provided, it takes precedence over face_front/face_rear
        face_value = data.pop("face", None)
        if face_value:
            # Convert face value to face_front and face_rear booleans
            # - face=Front -> face_front=True, face_rear=True
            # - face=Rear -> face_front=False, face_rear=True
            if face_value.lower() == "front":
                data["face_front"] = True
                data["face_rear"] = True
            elif face_value.lower() == "rear":
                data["face_front"] = False
                data["face_rear"] = True

        # Update all updatable fields
        # Note: front_image and rear_image are now on Model, not Device
        # All direct fields from Device model that can be updated
        updatable_fields = [
            "name",
            "serial_no",
            "position",
            "face_front",
            "face_rear",
            "status",
            "ip",
            "po_number",
            "asset_user",
            "warranty_start_date",
            "warranty_end_date",
            "amc_start_date",
            "amc_end_date",
            "space_required",
            "description",
        ]
        
        # Determine new/effective space requirements before mutating rack capacity
        def _effective_space(value: Any, rack_present: bool) -> int:
            if value and value > 0:
                return value
            return 1 if rack_present else 0

        original_space_effective = _effective_space(device.space_required, bool(original_rack))

        if "space_required" in data:
            new_space_value = data["space_required"]
            if new_space_value is None or new_space_value <= 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="space_required must be greater than zero",
                )
        else:
            new_space_value = device.space_required

        target_rack_obj = target_rack
        effective_space_required = _effective_space(new_space_value, bool(target_rack_obj))

        # Validate position and continuous space availability
        position = data.get("position", device.position)
        if target_rack_obj and position is not None:
            # Sync rack usage to ensure accurate capacity
            sync_rack_usage(db, target_rack_obj)

            # Validate continuous space availability (excluding current device from overlap check)
            ensure_continuous_space(
                db,
                target_rack_obj,
                position,
                effective_space_required,
                exclude_device_id=device.id,
            )

        same_rack = original_rack and target_rack_obj and original_rack.id == target_rack_obj.id
        if same_rack:
            if effective_space_required != original_space_effective:
                release_rack_capacity(original_rack, original_space_effective)
                try:
                    reserve_rack_capacity(target_rack_obj, effective_space_required)
                except HTTPException:
                    reserve_rack_capacity(original_rack, original_space_effective)
                    raise
        else:
            if original_rack:
                release_rack_capacity(original_rack, original_space_effective)
            if target_rack_obj:
                reserve_rack_capacity(target_rack_obj, effective_space_required)

        for field in updatable_fields:
            if field in data:
                setattr(device, field, data[field])
        
        db.commit()
        db.refresh(device)
        
        return {
            "id": device.id,
            "name": device.name,
            "serial_no": device.serial_no,
            "position": device.position,
            "face_front": device.face_front,
            "face_rear": device.face_rear,
            "status": device.status,
            "building_id": device.building_id,
            "rack_id": device.rack_id,
            "last_updated": device.last_updated,
        }


def update_device_type(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing device type by ID."""
    device_type = db.query(DeviceType).filter(DeviceType.id == entity_id).first()
    if not device_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device type with ID '{entity_id}' not found",
        )
    
    # Verify make exists if updating (name-based lookup)
    if "make_name" in data:
        make = db.query(Make).filter(func.upper(Make.name) == func.upper(data["make_name"])).first()
        if not make:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Make with name '{data['make_name']}' not found",
            )
        device_type.make_id = make.id
    
    # Update all other updatable fields
    updatable_fields = ["name", "description"]
    for field in updatable_fields:
        if field in data:
            setattr(device_type, field, data[field])
    
    db.commit()
    db.refresh(device_type)
    
    return {
        "id": device_type.id,
        "name": device_type.name,
        "make_id": device_type.make_id,
        "description": device_type.description,
    }


def update_asset_owner(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing asset owner by ID."""
    asset_owner = db.query(AssetOwner).filter(AssetOwner.id == entity_id).first()
    if not asset_owner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Asset owner with ID '{entity_id}' not found",
        )
    
    # Verify location exists if updating (name-based lookup)
    if "location_name" in data:
        location = db.query(Location).filter(func.upper(Location.name) == func.upper(data["location_name"])).first()
        if not location:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Location with name '{data['location_name']}' not found",
            )
        asset_owner.location_id = location.id
    
    # Update all other updatable fields
    updatable_fields = ["name", "description"]
    for field in updatable_fields:
        if field in data:
            setattr(asset_owner, field, data[field])
    
    db.commit()
    db.refresh(asset_owner)
    
    return {
        "id": asset_owner.id,
        "name": asset_owner.name,
        "location_id": asset_owner.location_id,
        "description": asset_owner.description,
    }


def update_make(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing make by ID."""
    make = db.query(Make).filter(Make.id == entity_id).first()
    if not make:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Make with ID '{entity_id}' not found",
        )
    
    # Check if new name conflicts with existing make (case-insensitive)
    if "name" in data and data["name"].upper() != make.name.upper():
        existing = db.query(Make).filter(func.upper(Make.name) == func.upper(data["name"])).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Make with name '{data['name']}' already exists",
            )
    
    if "name" in data:
        make.name = data["name"]
    if "description" in data:
        make.description = data["description"]
    
    db.commit()
    db.refresh(make)
    
    return {
        "id": make.id,
        "name": make.name,
    }


def update_model(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing model by ID."""
    model = db.query(Model).filter(Model.id == entity_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with ID '{entity_id}' not found",
        )
    
    # Check if new name conflicts with existing model (case-insensitive)
    if "name" in data and data["name"].upper() != model.name.upper():
        existing = db.query(Model).filter(func.upper(Model.name) == func.upper(data["name"])).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Model with name '{data['name']}' already exists",
            )
        model.name = data["name"]
    
    # Handle make and device type updates with proper hierarchical validation
    # The order matters: make -> device_type (device_type must belong to make)
    
    # Step 1: Update make if provided
    make_id = model.make_id  # Keep current make_id as default
    if "make_name" in data:
        make = db.query(Make).filter(func.upper(Make.name) == func.upper(data["make_name"])).first()
        if not make:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Make with name '{data['make_name']}' not found",
            )
        make_id = make.id
        model.make_id = make.id
    
    # Step 2: Update device type if provided, scoped to make
    if "devicetype_name" in data:
        # Use scoped lookup: device_type must belong to the make (either new or existing)
        device_type = get_scoped_entity(
            db, DeviceType, data["devicetype_name"], {"make_id": make_id}
        )
        model.device_type_id = device_type.id
    elif make_id and model.device_type_id:
        # If make was updated but device_type wasn't, validate that current device_type still belongs to new make
        current_device_type = db.query(DeviceType).filter(DeviceType.id == model.device_type_id).first()
        if current_device_type and current_device_type.make_id != make_id:
            # Device type doesn't belong to the new make, raise error
            make_obj = db.query(Make).filter(Make.id == make_id).first()
            make_name = make_obj.name if make_obj else f"make_id={make_id}"
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Current device type '{current_device_type.name}' does not belong to make '{make_name}'. "
                    f"Please also update the device type to one that belongs to '{make_name}'."
                ),
            )
    
    # Validate height update restriction
    if "height" in data and data["height"] != model.height:
        if model.devices:
             raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot update height of a model that has associated devices.",
            )

    # Update all other updatable fields
    updatable_fields = ["name", "height", "description", "front_image", "rear_image"]
    for field in updatable_fields:
        if field in data:
            setattr(model, field, data[field])
    
    db.commit()
    db.refresh(model)
    
    return {
        "id": model.id,
        "name": model.name,
        "make_id": model.make_id,
        "device_type_id": model.device_type_id,
        "height": model.height,
        "description": model.description,
        "front_image": model.front_image,
        "rear_image": model.rear_image,
    }


def update_application(db: Session, entity_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing application by ID."""
    application = db.query(ApplicationMapped).filter(ApplicationMapped.id == entity_id).first()
    if not application:
        raise HTTPException(status_code=404, detail=f"Application with ID '{entity_id}' not found")
    
    # Update name
    if "name" in data:
        application.name = data["name"]
    
    # Handle asset owner update (name-based lookup)
    if "asset_owner_name" in data:
        asset_owner = db.query(AssetOwner).filter(func.upper(AssetOwner.name) == func.upper(data["asset_owner_name"])).first()
        if not asset_owner:
            raise HTTPException(status_code=404, detail=f"Asset owner '{data['asset_owner_name']}' not found")
        application.asset_owner_id = asset_owner.id
    
    # Update description
    if "description" in data:
        application.description = data["description"]
    
    db.commit()
    db.refresh(application)
    
    return {
        "id": application.id,
        "name": application.name,
        "asset_owner_id": application.asset_owner_id,
        "description": application.description,
    }


# =============================================================================
# Entity handler mapping
# =============================================================================

ENTITY_UPDATE_HANDLERS: Dict[ListingType, Callable[[Session, int, Dict[str, Any]], Dict[str, Any]]] = {
    ListingType.locations: update_location,
    ListingType.buildings: update_building,
    ListingType.wings: update_wing,
    ListingType.floors: update_floor,
    ListingType.datacenters: update_datacenter,
    ListingType.racks: update_rack,
    ListingType.devices: update_device,
    ListingType.device_types: update_device_type,
    ListingType.asset_owner: update_asset_owner,
    ListingType.makes: update_make,
    ListingType.models: update_model,
    ListingType.applications: update_application,
}
