"""
Utilities for tracking rack capacity (space used/available).
"""
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.entity_models import Rack, Device


def _recalculate_available_space(rack: Rack) -> None:
    """Recompute available units from height and used space."""
    rack_height = rack.height or 0
    used = rack.space_used or 0
    rack.space_available = max(rack_height - used, 0)


def ensure_rack_capacity(rack: Rack, space_required: int) -> None:
    """
    Validate that the rack has enough free units for the incoming device.
    Raises HTTP 400 if the request exceeds capacity.
    """
    if space_required <= 0:
        return

    if rack.space_available is None:
        _recalculate_available_space(rack)

    available = rack.space_available or 0
    if available < space_required:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Rack '{rack.name}' only has {available}U available "
                f"but {space_required}U is required"
            ),
        )


def ensure_continuous_space(
    db: Session,
    rack: Rack,
    position: Optional[int],
    space_required: int,
    exclude_device_id: Optional[int] = None,
) -> None:
    """
    Validate that there is continuous space available at the specified position.
    
    This function checks:
    1. Position is valid (>= 1)
    2. Position + space_required doesn't exceed rack height
    3. The requested position range doesn't overlap with any existing devices
    
    Args:
        db: Database session
        rack: The rack to check
        position: Starting position (1-based)
        space_required: Number of continuous units needed
        exclude_device_id: Optional device ID to exclude from overlap check (for updates)
    
    Raises:
        HTTPException: If position is invalid or space is not available
    """

    if position is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Position is required for device placement",
        )

    try:
        pos_int = int(position)
        space_int = int(space_required)
        rack_height_int = int(rack.height or 0)
    except (ValueError, TypeError):
         raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid values for position ({position}), space ({space_required}) or rack height ({rack.height})"
        )

    if space_int <= 0:
        return
    
    if pos_int < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Position must be >= 1, got {pos_int}",
        )
    
    if rack_height_int == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Rack '{rack.name}' has no height defined",
        )
    
    # Calculate the end position (inclusive)
    end_position = pos_int + space_int - 1
    
    # Log the check for debugging
    from app.core.logger import app_logger
    app_logger.info(
        f"Validation Check: Rack '{rack.name}' (H:{rack_height_int}) | "
        f"Device Pos: {pos_int} + Space: {space_int} -> End: {end_position}"
    )

    # Check if the range exceeds rack height
    if end_position > rack_height_int:
        app_logger.warning(
            f"Validation Failed: {end_position} > {rack_height_int} for Rack '{rack.name}'"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Device position {pos_int} + space {space_int} "
                f"(ends at position {end_position}) exceeds rack height {rack_height_int}"
            ),
        )
    
    # Query all devices in the rack (excluding the device being updated if specified)
    query = db.query(Device).filter(Device.rack_id == rack.id)
    if exclude_device_id is not None:
        query = query.filter(Device.id != exclude_device_id)
    
    existing_devices = query.filter(Device.position.isnot(None)).all()
    
    # Check for overlaps with existing devices
    requested_positions = set(range(pos_int, end_position + 1))
    
    for device in existing_devices:
        if device.position is None:
            continue
        
        device_space = device.space_required or 1
        device_start = device.position
        device_end = device_start + device_space - 1
        
        # Calculate occupied positions for this device
        occupied_positions = set(range(device_start, device_end + 1))
        
        # Check for overlap
        overlap = requested_positions & occupied_positions
        if overlap:
            overlap_list = sorted(list(overlap))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot place device at position {position} (requires {space_required}U, "
                    f"positions {position}-{end_position}). "
                    f"Positions {overlap_list[0]}-{overlap_list[-1]} are already occupied by "
                    f"device '{device.name}' (position {device_start}, {device_space}U)"
                ),
            )


def reserve_rack_capacity(rack: Rack, space_required: int) -> None:
    """Consume rack space after a device is added."""
    if space_required <= 0:
        return

    ensure_rack_capacity(rack, space_required)
    rack.space_used = (rack.space_used or 0) + space_required
    _recalculate_available_space(rack)


def release_rack_capacity(rack: Rack, space_released: int) -> None:
    """Give back rack space when a device is removed or resized."""
    if space_released <= 0:
        return

    rack.space_used = max((rack.space_used or 0) - space_released, 0)
    _recalculate_available_space(rack)



def sync_rack_usage(db: Session, rack: Rack) -> None:
    """
    Recalculate space_used and space_available based on actual devices in the rack.
    This fixes issues where the counter gets out of sync.
    """
    if not rack.height:
        return

    # Sum space_required of all active devices in this rack
    # We treat 'space_required' as the source of truth
    total_used = (
        db.query(func.sum(Device.space_required))
        .filter(Device.rack_id == rack.id)
        .scalar()
    ) or 0

    rack.space_used = total_used
    rack.space_available = max(rack.height - total_used, 0)
    # We commit locally or let the caller commit? 
    # Usually caller commits, but we want the object updated in session.
