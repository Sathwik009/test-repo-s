# app/helpers/delete_entity_helper.py
"""
Helper functions for deleting DCIM entities.
Contains all entity-specific deletion logic with validation.
Updated to match Alembic migrations.
Optimized: Uses utility functions, proper exception handling.
"""
from typing import Any, Dict, Callable

from fastapi import HTTPException, status
from sqlalchemy import func, exc
from sqlalchemy.orm import Session

from app.helpers.listing_types import ListingType
from app.helpers.db_utils import get_entity_by_name, db_operation
from app.helpers.rack_capacity_helper import release_rack_capacity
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
# Entity-specific delete functions
# =============================================================================

def delete_location(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a location by ID with proper exception handling."""
    with db_operation(db, "delete location"):
        location = db.query(Location).filter(Location.id == entity_id).first()
        if not location:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Location with ID '{entity_id}' not found",
            )
        
        location_data = {
            "id": location.id,
            "name": location.name,
        }
        
        db.delete(location)
        db.commit()
        
        return location_data


def delete_building(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a building by ID."""
    building = db.query(Building).filter(Building.id == entity_id).first()
    if not building:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Building with ID '{entity_id}' not found",
        )
    
    building_data = {
        "id": building.id,
        "name": building.name,
        "status": building.status,
        "location_id": building.location_id,
    }
    
    db.delete(building)
    db.commit()
    
    return building_data


def delete_wing(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a wing by ID."""
    wing = db.query(Wing).filter(Wing.id == entity_id).first()
    if not wing:
        raise HTTPException(status_code=404, detail=f"Wing with ID '{entity_id}' not found")
    
    wing_data = {"id": wing.id, "name": wing.name}
    db.delete(wing)
    db.commit()
    return wing_data


def delete_floor(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a floor by ID."""
    floor = db.query(Floor).filter(Floor.id == entity_id).first()
    if not floor:
        raise HTTPException(status_code=404, detail=f"Floor with ID '{entity_id}' not found")
    
    floor_data = {"id": floor.id, "name": floor.name}
    db.delete(floor)
    db.commit()
    return floor_data


def delete_datacenter(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a datacenter by ID."""
    datacenter = db.query(Datacenter).filter(Datacenter.id == entity_id).first()
    if not datacenter:
        raise HTTPException(status_code=404, detail=f"Datacenter with ID '{entity_id}' not found")
    
    datacenter_data = {"id": datacenter.id, "name": datacenter.name}
    db.delete(datacenter)
    db.commit()
    return datacenter_data


def delete_rack(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a rack by ID."""
    rack = db.query(Rack).filter(Rack.id == entity_id).first()
    if not rack:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rack with ID '{entity_id}' not found",
        )
    
    rack_data = {
        "id": rack.id,
        "name": rack.name,
        "building_id": rack.building_id,
        "location_id": rack.location_id,
        "status": rack.status,
    }
    
    db.delete(rack)
    db.commit()
    
    return rack_data


def delete_device(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a device by ID with proper exception handling.
    
    Note: Device images are now stored on the Model entity, not on Device.
    Image cleanup happens when the Model is deleted, not the Device.
    """
    with db_operation(db, "delete device"):
        device = db.query(Device).filter(Device.id == entity_id).first()
        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Device with ID '{entity_id}' not found",
            )
        
        device_data = {
            "id": device.id,
            "name": device.name,
            "serial_no": device.serial_no,
            "position": device.position,
            "face_front": device.face_front,
            "face_rear": device.face_rear,
            "status": device.status,
            "building_id": device.building_id,
            "rack_id": device.rack_id,
        }
        
        if device.rack:
            used_space = device.space_required if device.space_required and device.space_required > 0 else 1
            release_rack_capacity(device.rack, used_space)

        db.delete(device)
        db.commit()
        
        return device_data


def delete_device_type(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a device type by ID."""
    device_type = db.query(DeviceType).filter(DeviceType.id == entity_id).first()
    if not device_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device type with ID '{entity_id}' not found",
        )
    
    device_type_data = {
        "id": device_type.id,
        "name": device_type.name,
        "make_id": device_type.make_id,
    }
    
    db.delete(device_type)
    db.commit()
    
    return device_type_data


def delete_asset_owner(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete an asset owner by ID."""
    asset_owner = db.query(AssetOwner).filter(AssetOwner.id == entity_id).first()
    if not asset_owner:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Asset owner with ID '{entity_id}' not found",
        )
    
    asset_owner_data = {
        "id": asset_owner.id,
        "name": asset_owner.name,
        "location_id": asset_owner.location_id,
    }
    
    db.delete(asset_owner)
    db.commit()
    
    return asset_owner_data


def delete_make(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a make by ID."""
    make = db.query(Make).filter(Make.id == entity_id).first()
    if not make:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Make with ID '{entity_id}' not found",
        )
    
    make_data = {
        "id": make.id,
        "name": make.name,
    }
    
    db.delete(make)
    db.commit()
    
    return make_data


def delete_model(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete a model by ID and its associated images."""
    model = db.query(Model).filter(Model.id == entity_id).first()
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model with ID '{entity_id}' not found",
        )
    
    model_data = {
        "id": model.id,
        "name": model.name,
        "make_id": model.make_id,
    }
    
    # Images are now stored as Base64 in DB, no need to delete files
    
    db.delete(model)
    db.commit()
    
    return model_data


def delete_application(db: Session, entity_id: int) -> Dict[str, Any]:
    """Delete an application by ID."""
    application = db.query(ApplicationMapped).filter(ApplicationMapped.id == entity_id).first()
    if not application:
        raise HTTPException(status_code=404, detail=f"Application with ID '{entity_id}' not found")
    
    application_data = {"id": application.id, "name": application.name}
    db.delete(application)
    db.commit()
    return application_data


# =============================================================================
# Entity handler mapping
# =============================================================================

ENTITY_DELETE_HANDLERS: Dict[ListingType, Callable[[Session, int], Dict[str, Any]]] = {
    ListingType.locations: delete_location,
    ListingType.buildings: delete_building,
    ListingType.wings: delete_wing,
    ListingType.floors: delete_floor,
    ListingType.datacenters: delete_datacenter,
    ListingType.racks: delete_rack,
    ListingType.devices: delete_device,
    ListingType.device_types: delete_device_type,
    ListingType.asset_owner: delete_asset_owner,
    ListingType.makes: delete_make,
    ListingType.models: delete_model,
    ListingType.applications: delete_application,
}
