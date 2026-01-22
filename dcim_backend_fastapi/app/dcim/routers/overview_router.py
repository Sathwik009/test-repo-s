from typing import Dict, List, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select
from collections import Counter
from enum import Enum
from sqlalchemy.exc import MultipleResultsFound

from app.helpers.auth_helper import get_current_user
from app.helpers.rbac_helper import AccessLevel, require_at_least_viewer
from app.db.session import get_db
from app.models.entity_models import (
    Location, Building, Wing, Floor, Datacenter, Rack, Device, DeviceType
)

router = APIRouter(prefix="/api/dcim", tags=["Overview"])


# ==========================
# ENUMS
# ==========================

class EntityType(str, Enum):
    location = "location"
    building = "building"
    wing = "wing"
    floor = "floor"
    datacenter = "datacenter"
    rack = "rack"


# ==========================
# ENTITY CONFIG
# ==========================

ENTITY_CONFIG = {
    EntityType.location: {
        "model": Location,
        "options": lambda: [
            selectinload(Location.buildings),
            selectinload(Location.wings),
            selectinload(Location.floors),
            selectinload(Location.datacenters),
            selectinload(Location.racks)
                .selectinload(Rack.devices)
                .selectinload(Device.device_type),
            selectinload(Location.devices)
                .selectinload(Device.device_type),
        ],
    },
    EntityType.building: {
        "model": Building,
        "options": lambda: [
            selectinload(Building.wings),
            selectinload(Building.floors),
            selectinload(Building.datacenters),
            selectinload(Building.racks)
                .selectinload(Rack.devices)
                .selectinload(Device.device_type),
            selectinload(Building.devices)
                .selectinload(Device.device_type),
        ],
    },
    EntityType.wing: {
        "model": Wing,
        "options": lambda: [
            selectinload(Wing.floors),
            selectinload(Wing.datacenters),
            selectinload(Wing.racks)
                .selectinload(Rack.devices)
                .selectinload(Device.device_type),
            selectinload(Wing.devices)
                .selectinload(Device.device_type),
        ],
    },
    EntityType.floor: {
        "model": Floor,
        "options": lambda: [
            selectinload(Floor.datacenters),
            selectinload(Floor.racks)
                .selectinload(Rack.devices)
                .selectinload(Device.device_type),
            selectinload(Floor.devices)
                .selectinload(Device.device_type),
        ],
    },
    EntityType.datacenter: {
        "model": Datacenter,
        "options": lambda: [
            selectinload(Datacenter.racks)
                .selectinload(Rack.devices)
                .selectinload(Device.device_type),
            selectinload(Datacenter.devices)
                .selectinload(Device.device_type),
        ],
    },
    EntityType.rack: {
        "model": Rack,
        "options": lambda: [
            selectinload(Rack.devices)
                .selectinload(Device.device_type),
        ],
    },
}


# ==========================
# HIERARCHY FILTERING
# ==========================

def apply_hierarchy_filters(
    query,
    model,
    *,
    location: Optional[str],
    building: Optional[str],
    wing: Optional[str],
    floor: Optional[str],
    datacenter: Optional[str],
):
    """
    Apply hierarchy-based joins & filters to avoid name collisions.
    """

    if location:
        query = query.join(model.location).where(Location.name == location)

    if building:
        query = query.join(model.building).where(Building.name == building)

    if wing:
        query = query.join(model.wing).where(Wing.name == wing)

    if floor:
        query = query.join(model.floor).where(Floor.name == floor)

    if datacenter:
        query = query.join(model.datacenter).where(Datacenter.name == datacenter)

    return query


# ==========================
# STATS HELPERS
# ==========================

def calculate_space_stats(devices: List[Device], total_height: int) -> Dict[str, Any]:
    used_space = sum((d.space_required or 1) for d in devices)
    available_space = total_height - used_space
    usage_percent = round((used_space / total_height) * 100, 2) if total_height else 0

    return {
        "used_space": used_space,
        "available_space": available_space,
        "total_space": total_height,
        "used_space_percent": usage_percent,
        "available_space_percent": round(100 - usage_percent, 2),
        "unit": "U",
    }


def calculate_device_stats(devices: List[Device]) -> Dict[str, Any]:
    """
    Calculate device statistics dynamically based on actual status values in the database.
    Returns counts for each distinct status found in the devices.
    """
    total = len(devices)
    
    # Dynamically count devices by their actual status values
    status_counter: Counter = Counter()
    for device in devices:
        if device.status:
            # Normalize status to lowercase and trim whitespace
            normalized_status = device.status.lower().strip()
            status_counter[normalized_status] += 1
    
    # Convert Counter to dictionary for JSON serialization
    device_status_breakdown = dict(status_counter)
    
    return {
        "total_devices": total,
        "device_status_breakdown": device_status_breakdown,
    }


def get_device_type_breakdown(devices: List[Device]) -> List[Dict[str, Any]]:
    counter: Counter = Counter()

    for device in devices:
        counter[device.device_type.name if device.device_type else "Unknown"] += 1

    return [
        {"device_type": k, "count": v}
        for k, v in sorted(counter.items(), key=lambda x: -x[1])
    ]


# ==========================
# RESPONSE BUILDERS
# ==========================

def build_location_response(entity, devices, space, stats, breakdown):
    return {
        "id": entity.id,
        "name": entity.name,
        "type": "Location",
        "build_image": entity.build_image,
        "counts": {
            "buildings": len(entity.buildings),
            "wings": len(entity.wings),
            "floors": len(entity.floors),
            "datacenters": len(entity.datacenters),
            "racks": len(entity.racks),
            "devices": len(devices),
        },
        "device_stats": stats,
        "device_type_breakdown": breakdown,
        "space_stats": space,
    }


def build_building_response(entity, devices, space, stats, breakdown):
    return {
        "id": entity.id,
        "name": entity.name,
        "type": "Building",
        "status": entity.status,
        "address": entity.address,
        "counts": {
            "wings": len(entity.wings),
            "floors": len(entity.floors),
            "datacenters": len(entity.datacenters),
            "racks": len(entity.racks),
            "devices": len(devices),
        },
        "device_stats": stats,
        "device_type_breakdown": breakdown,
        "space_stats": space,
    }


def build_wing_response(entity, devices, space, stats, breakdown):
    return {
        "id": entity.id,
        "name": entity.name,
        "type": "Wing",
        "counts": {
            "floors": len(entity.floors),
            "datacenters": len(entity.datacenters),
            "racks": len(entity.racks),
            "devices": len(devices),
        },
        "device_stats": stats,
        "device_type_breakdown": breakdown,
        "space_stats": space,
    }


def build_floor_response(entity, devices, space, stats, breakdown):
    return {
        "id": entity.id,
        "name": entity.name,
        "type": "Floor",
        "counts": {
            "datacenters": len(entity.datacenters),
            "racks": len(entity.racks),
            "devices": len(devices),
        },
        "device_stats": stats,
        "device_type_breakdown": breakdown,
        "space_stats": space,
    }


def build_datacenter_response(entity, devices, space, stats, breakdown):
    return {
        "id": entity.id,
        "name": entity.name,
        "type": "Datacenter",
        "counts": {
            "racks": len(entity.racks),
            "devices": len(devices),
        },
        "device_stats": stats,
        "device_type_breakdown": breakdown,
        "space_stats": space,
    }


def build_rack_response(entity, space, stats, breakdown):
    return {
        "id": entity.id,
        "name": entity.name,
        "type": "Rack",
        "status": entity.status,
        "height": entity.height or 42,
        "counts": {
            "devices": len(entity.devices)
        },
        "device_stats": stats,
        "device_type_breakdown": breakdown,
        "space_stats": space,
        "power_stats": {
            "source_a": entity.power_kw_source_a,
            "source_b": entity.power_kw_source_b,
            "total": entity.total_utilisation,
        },
    }


# ==========================
# MAIN ENDPOINT
# ==========================

@router.get("/overview/{entity_name}")
def get_entity_overview(
    entity_name: str,
    entity_type: EntityType = Query(...),

    location: Optional[str] = Query(None),
    building: Optional[str] = Query(None),
    wing: Optional[str] = Query(None),
    floor: Optional[str] = Query(None),
    datacenter: Optional[str] = Query(None),

    access_level: AccessLevel = Depends(require_at_least_viewer),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Hierarchy-aware overview endpoint.
    Prevents name collisions across DCIM structure.
    """

    config = ENTITY_CONFIG[entity_type]
    model = config["model"]
    options = config["options"]()

    query = select(model).where(model.name == entity_name)

    query = apply_hierarchy_filters(
        query,
        model,
        location=location,
        building=building,
        wing=wing,
        floor=floor,
        datacenter=datacenter,
    )

    for opt in options:
        query = query.options(opt)

    # entity = db.execute(query).scalar_one_or_none()

    try:
        entity = db.execute(query).scalar_one_or_none()
    except MultipleResultsFound:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Multiple {entity_type.value.capitalize()} entities named '{entity_name}' found. "
                f"Please specify hierarchy parameters like location, building, wing, floor, or datacenter."
            ),
        )


    if not entity:
        raise HTTPException(
            status_code=404,
            detail=f"{entity_type.value.capitalize()} '{entity_name}' not found with given hierarchy",
        )

    # Rack handling
    if entity_type == EntityType.rack:
        space = calculate_space_stats(entity.devices, entity.height or 42)
        stats = calculate_device_stats(entity.devices)
        breakdown = get_device_type_breakdown(entity.devices)
        return build_rack_response(entity, space, stats, breakdown)

    # All others
    devices = entity.devices
    total_height = sum((r.height or 42) for r in entity.racks)

    space = calculate_space_stats(devices, total_height)
    stats = calculate_device_stats(devices)
    breakdown = get_device_type_breakdown(devices)

    builders = {
        EntityType.location: build_location_response,
        EntityType.building: build_building_response,
        EntityType.wing: build_wing_response,
        EntityType.floor: build_floor_response,
        EntityType.datacenter: build_datacenter_response,
    }

    return builders[entity_type](entity, devices, space, stats, breakdown)
