"""
DCIM Update Router - Generic API for updating existing DCIM entities.
Supports updating entities of any type via a single parameterized endpoint.
"""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Path, Request, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.db.session import get_db
from app.helpers.rbac_helper import AccessLevel, require_editor_or_admin
from app.helpers.listing_types import ListingType
from app.helpers.auth_helper import get_current_user
from app.helpers.audit_helper import build_audit_context, log_update
from app.helpers.listing_cache import invalidate_listing_cache_for_entity
from app.helpers.summary_cache import invalidate_location_summary_cache
from app.models.auth_models import User

router = APIRouter(prefix="/api/dcim", tags=["DCIM Update"])


def _get_update_handlers():
    """Lazy import to keep startup fast."""
    from app.helpers.update_entity_helper import ENTITY_UPDATE_HANDLERS

    return ENTITY_UPDATE_HANDLERS


def _get_update_schemas():
    from app.schemas.entity_schemas import ENTITY_UPDATE_SCHEMAS

    return ENTITY_UPDATE_SCHEMAS


@router.put(
    "/update/{entity_id}",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Generic DCIM update API - Update existing entity by type and ID",
)
async def update_entity(
    request: Request,
    entity_id: int = Path(
        ...,
        ge=1,
        description="The ID of the entity to update",
    ),
    entity: ListingType = Query(
        ...,
        description=(
            "Entity type to update: racks | devices | device_types | "
            "locations | buildings | asset_owner | makes | models"
        ),
    ),
    access_level: AccessLevel = Depends(require_editor_or_admin),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Single endpoint to update any DCIM entity by ID.
    
    **Required access level:** Editor or Admin
    
    **Identifier:**
    - Use ID (integer) as identifier for all entities
    
    **Data Format:**
    - Use `application/json` content type
    - Send JSON object directly in request body
    - For models, include `front_image` and `rear_image` as Base64 strings in the JSON body.
    
    **Entity types and updatable fields:**
    
    - **locations**: `name`, `description`, `build_image`
    - **buildings**: `name`, `status`, `location_name`, `description`, `address`, `latitude`, `longitude`
    - **wings**: `name`, `location_name`, `building_name`, `description`
    - **floors**: `name`, `location_name`, `building_name`, `wing_name`, `description`
    - **datacenters**: `name`, `location_name`, `building_name`, `wing_name`, `floor_name`, `description`
    - **racks**: `name`, `building_name`, `location_name`, `wing_name`, `floor_name`, `datacenter_name`, `status`, `height`, `description`, `power_kw_source_a`, `power_kw_source_b`, `total_utilisation`
    - **devices**: All device fields including:
      - Basic: `name`, `serial_no`, `position`, `status`, `ip`, `po_number`, `asset_user`, `description`
      - Face: `face` (Front/Rear) or `face_front`/`face_rear` booleans
      - Relationships (by name): `building_name`, `location_name`, `rack_name`, `datacenter_name`, `wing_name`, `floor_name`, `devicetype_name`, `make_name`, `model_name`, `application_name`
      - Dates: `warranty_start_date`, `warranty_end_date`, `amc_start_date`, `amc_end_date`
      - Space: `space_required`
    - **device_types**: `name`, `make_name`, `description`
    - **asset_owner**: `name`, `location_name`, `description`
    - **makes**: `name`, `description`
    - **models**: `name`, `make_name`, `devicetype_name`, `height`, `description`, `front_image`, `rear_image`
    - **applications**: `name`, `asset_owner_name`, `description`
    
    All fields are optional - only provided fields will be updated.
    For foreign key relationships, use the `*_name` field (name-based lookup).
    
    Returns the updated entity data.
    """
    try:
        data_dict = await request.json()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON request body: {str(e)}",
        )
    
    # Get the updater function
    updater = _get_update_handlers().get(entity)
    if not updater:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported entity type: {entity}",
        )
    
    # Get schema for validation
    schema_class = _get_update_schemas().get(entity)
    if schema_class:
        try:
            # Validate, excluding defaults
            validated = schema_class(**data_dict)
            # Only use set values
            data_dict = validated.model_dump(exclude_unset=True)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Validation error: {str(e)}",
            )
    
    audit_entry = None
    try:
        # Perform the update
        result = updater(db, entity_id, data_dict)
        
        # Log the update action
        object_id = result.get("id") or result.get(f"{entity.value}_id")
        audit_context = build_audit_context(
            router="dcim.update",
            action="update",
            entity=entity.value,
            request=request,
        )
        audit_entry = log_update(
            db=db,
            user=current_user,
            entity_type=entity.value,
            object_id=object_id,
            changes=result,
            context=audit_context,
        )
        db.commit()
        
        # Invalidate listing cache
        invalidate_listing_cache_for_entity(entity)
        # Invalidate location summary cache if location/building/etc changed
        invalidate_location_summary_cache()
        
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Database integrity error: {str(e.orig)}",
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update entity: {str(e)}",
        )
    
    return {
        "entity": entity,
        "message": f"{entity.value} updated successfully",
        "data": result,
        "change_log_id": audit_entry.id if audit_entry else None,
    }

