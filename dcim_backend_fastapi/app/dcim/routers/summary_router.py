from functools import lru_cache
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy import func, case, cast, Float
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.helpers.auth_helper import get_current_user
from app.helpers.rbac_helper import AccessLevel, require_at_least_viewer
from app.helpers.summary_cache import (
    get_cached_location_summary,
    set_cached_location_summary,
)
from app.helpers.location_scope import get_allowed_location_ids


@lru_cache(maxsize=1)
def _get_entity_models():
    from app.models import entity_models as entity_models_module

    return entity_models_module


router = APIRouter(prefix="/api/dcim", tags=["DCIM Listings"])


@router.get(
    "/summary/locations",
    response_model=Dict[str, Any],
    summary="Enhanced summary per location with utilization and capacity metrics",
)
def get_location_summary(
    access_level: AccessLevel = Depends(require_at_least_viewer),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Returns an enhanced summary per location:

    - id: Location ID
    - name: Location name
    - build_image: Location build image (image path string)
    - total_devices: Number of devices in that location
    - device_status_breakdown: Dictionary with counts for each distinct status found in the database
    - total_racks: Number of racks in that location
    - available_racks: Racks with available space
    - total_rack_units: Sum of all rack heights (U)
    - used_rack_units: Total U consumed
    - available_rack_units: Remaining capacity
    - utilization_percent: Overall space utilization
    - total_buildings: Number of buildings
    - total_datacenters: Number of datacenters
    - total_device_types: Number of DISTINCT device types used in that location
    - buildings: List of buildings under that location, each containing:
        - id: Building ID
        - name: Building name
        - total_devices: Number of devices in that building
        - total_racks: Number of racks in that building
        - available_racks: Racks with available space in that building
        - total_rack_units: Sum of all rack heights (U) in that building
        - used_rack_units: Total U consumed in that building
        - available_rack_units: Remaining capacity in that building
        - utilization_percent: Overall space utilization for that building
        - total_buildings: Always 1 (represents the building itself)
        - total_datacenters: Number of datacenters in that building
        - total_device_types: Number of DISTINCT device types used in that building
        - total_wings: Number of wings in that building
        - total_floors: Number of floors in that building
        - total_power_kw_source_a: Total power from source A across all racks in the building (kW)
        - total_power_kw_source_b: Total power from source B across all racks in the building (kW)
        - total_power_utilisation: Total power utilisation across all racks in the building (kW)
        - latitude: Building latitude coordinate (decimal degrees)
        - longitude: Building longitude coordinate (decimal degrees)
    """

    allowed_location_ids = get_allowed_location_ids(current_user, access_level)
    use_cache = allowed_location_ids is None

    cached = get_cached_location_summary() if use_cache else None
    if cached:
        return cached

    models = _get_entity_models()
    Location = models.Location
    Rack = models.Rack
    Device = models.Device
    Building = models.Building
    Datacenter = models.Datacenter
    Wing = models.Wing
    Floor = models.Floor

    # Device aggregation with basic counts
    device_agg_query = (
        db.query(
            Device.location_id.label("location_id"),
            func.count(Device.id).label("device_count"),
            func.count(func.distinct(Device.devicetype_id)).label("device_type_count"),
            func.sum(
                case(
                    (Device.rack_id != None, func.coalesce(Device.space_required, 1)),
                    else_=0
                )
            ).label("used_rack_space"),
        )
        .group_by(Device.location_id)
    )
    if allowed_location_ids is not None:
        device_agg_query = device_agg_query.filter(Device.location_id.in_(allowed_location_ids))
    device_agg_subq = device_agg_query.subquery()

    # Status breakdown per location - dynamically get all distinct statuses
    status_breakdown_query = (
        db.query(
            Device.location_id.label("location_id"),
            func.lower(Device.status).label("status"),
            func.count(Device.id).label("status_count"),
        )
        .group_by(Device.location_id, func.lower(Device.status))
    )
    if allowed_location_ids is not None:
        status_breakdown_query = status_breakdown_query.filter(Device.location_id.in_(allowed_location_ids))
    status_breakdown_subq = status_breakdown_query.subquery()

    # Rack aggregation with capacity metrics
    rack_agg_query = (
        db.query(
            Rack.location_id.label("location_id"),
            func.count(Rack.id).label("rack_count"),
            func.sum(Rack.height).label("total_rack_units"),
            # Removed used_rack_units from here as we calculate it from devices now
            func.sum(
                case(
                    (Rack.space_available > 0, 1),
                    else_=0
                )
            ).label("available_rack_count"),
            func.sum(
                case(
                    (Rack.power_kw_source_a != None, cast(Rack.power_kw_source_a, Float)),
                    else_=0
                )
            ).label("total_power_kw_source_a"),
            func.sum(
                case(
                    (Rack.power_kw_source_b != None, cast(Rack.power_kw_source_b, Float)),
                    else_=0
                )
            ).label("total_power_kw_source_b"),
            func.sum(
                case(
                    (Rack.total_utilisation != None, cast(Rack.total_utilisation, Float)),
                    else_=0
                )
            ).label("total_power_utilisation"),
        )
        .group_by(Rack.location_id)
    )
    if allowed_location_ids is not None:
        rack_agg_query = rack_agg_query.filter(Rack.location_id.in_(allowed_location_ids))
    rack_agg_subq = rack_agg_query.subquery()

    # Building count per location
    building_agg_query = (
        db.query(
            Building.location_id.label("location_id"),
            func.count(Building.id).label("building_count"),
        )
        .group_by(Building.location_id)
    )
    if allowed_location_ids is not None:
        building_agg_query = building_agg_query.filter(Building.location_id.in_(allowed_location_ids))
    building_agg_subq = building_agg_query.subquery()

    # Datacenter count per location
    datacenter_agg_query = (
        db.query(
            Datacenter.location_id.label("location_id"),
            func.count(Datacenter.id).label("datacenter_count"),
        )
        .group_by(Datacenter.location_id)
    )
    if allowed_location_ids is not None:
        datacenter_agg_query = datacenter_agg_query.filter(Datacenter.location_id.in_(allowed_location_ids))
    datacenter_agg_subq = datacenter_agg_query.subquery()

    # Main query joining all aggregations
    rows_query = (
        db.query(
            Location,
            func.coalesce(device_agg_subq.c.device_count, 0).label("device_count"),
            func.coalesce(device_agg_subq.c.device_type_count, 0).label("device_type_count"),
            func.coalesce(device_agg_subq.c.used_rack_space, 0).label("used_rack_units"),
            func.coalesce(rack_agg_subq.c.rack_count, 0).label("rack_count"),
            func.coalesce(rack_agg_subq.c.total_rack_units, 0).label("total_rack_units"),
            func.coalesce(rack_agg_subq.c.available_rack_count, 0).label("available_rack_count"),
            func.coalesce(rack_agg_subq.c.total_power_kw_source_a, 0).label("total_power_kw_source_a"),
            func.coalesce(rack_agg_subq.c.total_power_kw_source_b, 0).label("total_power_kw_source_b"),
            func.coalesce(rack_agg_subq.c.total_power_utilisation, 0).label("total_power_utilisation"),
            func.coalesce(building_agg_subq.c.building_count, 0).label("building_count"),
            func.coalesce(datacenter_agg_subq.c.datacenter_count, 0).label("datacenter_count"),
        )

        .outerjoin(device_agg_subq, Location.id == device_agg_subq.c.location_id)
        .outerjoin(rack_agg_subq, Location.id == rack_agg_subq.c.location_id)
        .outerjoin(building_agg_subq, Location.id == building_agg_subq.c.location_id)
        .outerjoin(datacenter_agg_subq, Location.id == datacenter_agg_subq.c.location_id)
        .order_by(Location.id.asc())
    )
    if allowed_location_ids is not None:
        rows_query = rows_query.filter(Location.id.in_(allowed_location_ids))
    rows = rows_query.all()

    # Get status breakdown for each location
    status_breakdown_rows = db.query(
        status_breakdown_subq.c.location_id,
        status_breakdown_subq.c.status,
        status_breakdown_subq.c.status_count,
    ).all()

    # Build status breakdown dictionary per location (normalize status by trimming whitespace)
    status_breakdown_by_location: Dict[int, Dict[str, int]] = {}
    for location_id, status, count in status_breakdown_rows:
        if location_id not in status_breakdown_by_location:
            status_breakdown_by_location[location_id] = {}
        # Normalize status: lowercase and trim whitespace
        normalized_status = status.strip() if status else ""
        if normalized_status:
            status_breakdown_by_location[location_id][normalized_status] = int(count or 0)
            
    
    # Building-level aggregations for all buildings in allowed locations
    # Device aggregation per building
    building_device_agg_query = (
        db.query(
            Device.building_id.label("building_id"),
            func.count(Device.id).label("device_count"),
            func.count(func.distinct(Device.devicetype_id)).label("device_type_count"),
            func.sum(
                case(
                    (Device.rack_id != None, func.coalesce(Device.space_required, 1)),
                    else_=0
                )
            ).label("used_rack_space"),
        )
        .group_by(Device.building_id)
    )
    if allowed_location_ids is not None:
        # Filter devices by their location_id
        building_device_agg_query = building_device_agg_query.join(
            Location, Device.location_id == Location.id
        ).filter(Location.id.in_(allowed_location_ids))
    building_device_agg_subq = building_device_agg_query.subquery()

    # Rack aggregation per building
    building_rack_agg_query = (
        db.query(
            Rack.building_id.label("building_id"),
            func.count(Rack.id).label("rack_count"),
            func.sum(Rack.height).label("total_rack_units"),
            func.sum(
                case(
                    (Rack.space_available > 0, 1),
                    else_=0
                )
            ).label("available_rack_count"),
            func.sum(
                case(
                    (Rack.power_kw_source_a != None, cast(Rack.power_kw_source_a, Float)),
                    else_=0
                )
            ).label("total_power_kw_source_a"),
            func.sum(
                case(
                    (Rack.power_kw_source_b != None, cast(Rack.power_kw_source_b, Float)),
                    else_=0
                )
            ).label("total_power_kw_source_b"),
            func.sum(
                case(
                    (Rack.total_utilisation != None, cast(Rack.total_utilisation, Float)),
                    else_=0
                )
            ).label("total_power_utilisation"),
        )
        .group_by(Rack.building_id)
    )
    if allowed_location_ids is not None:
        building_rack_agg_query = building_rack_agg_query.join(
            Location, Rack.location_id == Location.id
        ).filter(Location.id.in_(allowed_location_ids))
    building_rack_agg_subq = building_rack_agg_query.subquery()

    # Datacenter count per building
    building_datacenter_agg_query = (
        db.query(
            Datacenter.building_id.label("building_id"),
            func.count(Datacenter.id).label("datacenter_count"),
        )
        .group_by(Datacenter.building_id)
    )
    if allowed_location_ids is not None:
        building_datacenter_agg_query = building_datacenter_agg_query.join(
            Location, Datacenter.location_id == Location.id
        ).filter(Location.id.in_(allowed_location_ids))
    building_datacenter_agg_subq = building_datacenter_agg_query.subquery()

    # Wing count per building
    building_wing_agg_query = (
        db.query(
            Wing.building_id.label("building_id"),
            func.count(Wing.id).label("wing_count"),
        )
        .group_by(Wing.building_id)
    )
    if allowed_location_ids is not None:
        building_wing_agg_query = building_wing_agg_query.join(
            Location, Wing.location_id == Location.id
        ).filter(Location.id.in_(allowed_location_ids))
    building_wing_agg_subq = building_wing_agg_query.subquery()

    # Floor count per building
    building_floor_agg_query = (
        db.query(
            Floor.building_id.label("building_id"),
            func.count(Floor.id).label("floor_count"),
        )
        .group_by(Floor.building_id)
    )
    if allowed_location_ids is not None:
        building_floor_agg_query = building_floor_agg_query.join(
            Location, Floor.location_id == Location.id
        ).filter(Location.id.in_(allowed_location_ids))
    building_floor_agg_subq = building_floor_agg_query.subquery()

    # Query all buildings with their aggregated metrics
    building_rows_query = (
        db.query(
            Building,
            func.coalesce(building_device_agg_subq.c.device_count, 0).label("device_count"),
            func.coalesce(building_device_agg_subq.c.device_type_count, 0).label("device_type_count"),
            func.coalesce(building_device_agg_subq.c.used_rack_space, 0).label("used_rack_units"),
            func.coalesce(building_rack_agg_subq.c.rack_count, 0).label("rack_count"),
            func.coalesce(building_rack_agg_subq.c.total_rack_units, 0).label("total_rack_units"),
            func.coalesce(building_rack_agg_subq.c.available_rack_count, 0).label("available_rack_count"),
            func.coalesce(building_rack_agg_subq.c.total_power_kw_source_a, 0).label("total_power_kw_source_a"),
            func.coalesce(building_rack_agg_subq.c.total_power_kw_source_b, 0).label("total_power_kw_source_b"),
            func.coalesce(building_rack_agg_subq.c.total_power_utilisation, 0).label("total_power_utilisation"),
            func.coalesce(building_datacenter_agg_subq.c.datacenter_count, 0).label("datacenter_count"),
            func.coalesce(building_wing_agg_subq.c.wing_count, 0).label("wing_count"),
            func.coalesce(building_floor_agg_subq.c.floor_count, 0).label("floor_count"),
        )
        .outerjoin(building_device_agg_subq, Building.id == building_device_agg_subq.c.building_id)
        .outerjoin(building_rack_agg_subq, Building.id == building_rack_agg_subq.c.building_id)
        .outerjoin(building_datacenter_agg_subq, Building.id == building_datacenter_agg_subq.c.building_id)
        .outerjoin(building_wing_agg_subq, Building.id == building_wing_agg_subq.c.building_id)
        .outerjoin(building_floor_agg_subq, Building.id == building_floor_agg_subq.c.building_id)
        .order_by(Building.location_id.asc(), Building.id.asc())
    )
    if allowed_location_ids is not None:
        building_rows_query = building_rows_query.filter(Building.location_id.in_(allowed_location_ids))
    building_rows = building_rows_query.all()

    # Group buildings by location_id
    buildings_by_location: Dict[int, List[Dict[str, Any]]] = {}
    for (building, bld_device_count, bld_device_type_count, bld_used_rack_units,
         bld_rack_count, bld_total_rack_units, bld_available_rack_count, 
         bld_total_power_a, bld_total_power_b, bld_total_power_util,
         bld_datacenter_count, bld_wing_count, bld_floor_count) in building_rows:
        
        bld_total_units = int(bld_total_rack_units or 0)
        bld_used_units = int(bld_used_rack_units or 0)
        bld_available_units = max(0, bld_total_units - bld_used_units)
        bld_utilization_percent = round((bld_used_units / bld_total_units * 100), 1) if bld_total_units > 0 else 0
        
        building_data = {
            "id": building.id,
            "name": building.name,
            "total_devices": int(bld_device_count or 0),
            "total_racks": int(bld_rack_count or 0),
            "available_racks": int(bld_available_rack_count or 0),
            "total_rack_units": bld_total_units,
            "used_rack_units": bld_used_units,
            "available_rack_units": bld_available_units,
            "utilization_percent": bld_utilization_percent,
            "total_buildings": 1,  # Each building represents 1 building
            "total_datacenters": int(bld_datacenter_count or 0),
            "total_device_types": int(bld_device_type_count or 0),
            "total_wings": int(bld_wing_count or 0),
            "total_floors": int(bld_floor_count or 0),
            "total_power_kw_source_a": round(float(bld_total_power_a or 0), 2),
            "total_power_kw_source_b": round(float(bld_total_power_b or 0), 2),
            "total_power_utilisation": round(float(bld_total_power_util or 0), 2),
            "latitude": float(building.latitude) if building.latitude is not None else None,
            "longitude": float(building.longitude) if building.longitude is not None else None,
        }
        
        if building.location_id not in buildings_by_location:
            buildings_by_location[building.location_id] = []
        buildings_by_location[building.location_id].append(building_data)

    results: List[Dict[str, Any]] = []
    for (location, device_count, device_type_count, used_rack_units, rack_count, 
         total_rack_units, available_rack_count, total_power_a, total_power_b, total_power_util,
         building_count, datacenter_count) in rows:
        
        total_devices = int(device_count or 0)
        
        # Get status breakdown for this location (dynamically from DB)
        device_status_breakdown = status_breakdown_by_location.get(location.id, {})
        
        total_units = int(total_rack_units or 0)
        used_units = int(used_rack_units or 0)
        available_units = max(0, total_units - used_units)
        
        # Calculate utilization percentage
        utilization_percent = round((used_units / total_units * 100), 1) if total_units > 0 else 0
        
        # Get buildings for this location
        location_buildings = buildings_by_location.get(location.id, [])
        
        results.append(
            {
                "id": location.id,
                "name": location.name,
                "build_image": location.build_image,
                "total_devices": total_devices,
                "device_status_breakdown": device_status_breakdown,
                "total_racks": int(rack_count or 0),
                "available_racks": int(available_rack_count or 0),
                "total_rack_units": total_units,
                "used_rack_units": used_units,
                "available_rack_units": available_units,
                "utilization_percent": utilization_percent,
                "total_power_kw_source_a": round(float(total_power_a or 0), 2),
                "total_power_kw_source_b": round(float(total_power_b or 0), 2),
                "total_power_utilisation": round(float(total_power_util or 0), 2),
                "total_buildings": int(building_count or 0),
                "total_datacenters": int(datacenter_count or 0),
                "total_device_types": int(device_type_count or 0),
                "buildings": location_buildings,
            }
        )

    payload = {
        "total_locations": len(results),
        "results": results,
    }
    if use_cache:
        set_cached_location_summary(payload)
    return payload
