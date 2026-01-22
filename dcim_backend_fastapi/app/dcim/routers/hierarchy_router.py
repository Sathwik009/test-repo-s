from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select

from app.db.session import get_db
from app.models.entity_models import Location, Building, Wing, Floor, Datacenter, Rack
from app.helpers.auth_helper import get_current_user
from app.helpers.rbac_helper import AccessLevel, require_at_least_viewer

router = APIRouter(prefix="/api/dcim", tags=["Hierarchy"])


@router.get("/hierarchy", response_model=List[dict])
def get_hierarchy(
    access_level: AccessLevel = Depends(require_at_least_viewer),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Returns the full infrastructure hierarchy for dropdown/tree navigation.
    Location -> Buildings -> Wings -> Floors -> Datacenters -> Racks -> Devices
    
    This endpoint returns only the structure (id, name, type) without detailed statistics.
    Use the /overview endpoints for detailed information about each entity.
    """
    stmt = (
        select(Location)
        .options(
            selectinload(Location.buildings)
            .selectinload(Building.wings)
            .selectinload(Wing.floors)
            .selectinload(Floor.datacenters)
            .selectinload(Datacenter.racks)
            .selectinload(Rack.devices)
        )
    )
    
    locations = db.execute(stmt).scalars().all()
    
    result = []
    
    for loc in locations:
        loc_data = {
            "id": loc.id,
            "name": loc.name,
            "type": "Location",
            "children": []
        }
        
        for bldg in loc.buildings:
            bldg_data = {
                "id": bldg.id,
                "name": bldg.name,
                "type": "Building",
                "children": []
            }
            
            for wing in bldg.wings:
                wing_data = {
                    "id": wing.id,
                    "name": wing.name,
                    "type": "Wing",
                    "children": []
                }
                
                for floor in wing.floors:
                    floor_data = {
                        "id": floor.id,
                        "name": floor.name,
                        "type": "Floor",
                        "children": []
                    }
                    
                    for dc in floor.datacenters:
                        dc_data = {
                            "id": dc.id,
                            "name": dc.name,
                            "type": "Datacenter",
                            "children": []
                        }
                        
                        for rack in dc.racks:
                            rack_data = {
                                "id": rack.id,
                                "name": rack.name,
                                "type": "Rack",
                                "children": []
                            }
                            
                            for device in rack.devices:
                                device_data = {
                                    "id": device.id,
                                    "name": device.name,
                                    "type": "Device",
                                    "children": []
                                }
                                rack_data["children"].append(device_data)
                            
                            dc_data["children"].append(rack_data)
                        
                        floor_data["children"].append(dc_data)
                    
                    wing_data["children"].append(floor_data)
                
                bldg_data["children"].append(wing_data)
            
            loc_data["children"].append(bldg_data)
        
        result.append(loc_data)
    
    return result
