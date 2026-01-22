"""
DCIM Bulk Update Router - API for bulk updating DCIM entities via CSV upload.
Supports updating CSV files for any entity type with detailed row-by-row results.
Uses pandas for robust CSV parsing.

Supported entity types for update:
- devices: Single device entities
- racks: Single rack entities
- entity_wfd: Wings, Floors, Datacenters (hierarchical)
- entity_asset_details: Asset Owners, Applications Mapped
- entity_devicetypes: Makes, Device Types, Models
"""
import io
import re
import uuid
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Callable

import pandas as pd
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func, or_

from app.core.logger import app_logger
from app.db.session import SessionLocal
from app.helpers.rbac_helper import AccessLevel, require_editor_or_admin
from app.helpers.listing_types import ListingType
from app.helpers.update_entity_helper import ENTITY_UPDATE_HANDLERS
from app.helpers.auth_helper import get_current_user
from app.helpers.audit_helper import build_audit_context, log_update
from app.helpers.email_helper import send_bulk_upload_report
from app.schemas.entity_schemas import ENTITY_UPDATE_SCHEMAS
from app.models.auth_models import User
from app.helpers.listing_cache import invalidate_listing_cache_for_entity
from app.helpers.summary_cache import invalidate_location_summary_cache
from app.models.entity_models import (
    Rack, Device, Location, Building, Wing, Floor, Datacenter,
    AssetOwner, ApplicationMapped, Make, DeviceType, Model
)
from app.helpers.db_utils import get_entity_by_name, get_scoped_entity

router = APIRouter(prefix="/api/dcim", tags=["DCIM Bulk Update"])


class BulkUpdateEntityType(str, Enum):
    """Supported entity types for bulk update."""
    devices = "devices"
    racks = "racks"
    entity_wfd = "entity_wfd"  # Wings, Floors, Datacenters
    entity_asset_details = "entity_asset_details"  # Asset Owner, Applications Mapped
    entity_devicetypes = "entity_devicetypes"  # Makes, Device Types, Models


# CSV column to schema field mapping (Reusing from bulk_upload_router or defining similar)
# Maps common CSV column names (case-insensitive) to schema field names
CSV_COLUMN_MAPPING = {
    # Common identification fields
    "id": "id",
    "entity_id": "id",
    
    # Device mappings
    "hostname": "name",
    "host name": "name",
    "device name": "name",
    "asset status": "status",
    "asset_status": "status",
    "building": "building_name",
    "location": "location_name",
    "wing": "wing_name",
    "floor": "floor_name",
    "room/area": "datacenter_name",
    "room area": "datacenter_name",
    "room_area": "datacenter_name",
    "datacenter": "datacenter_name",
    "rack no": "rack_name",
    "rack_no": "rack_name",
    "rack number": "rack_name",
    "rack_number": "rack_name",
    "rack": "rack_name",
    "manufacturer": "make_name",
    "make": "make_name",
    "model id": "model_name",
    "model_id": "model_name",
    "model": "model_name",
    "asset type": "devicetype_name",
    "asset_type": "devicetype_name",
    "device type": "devicetype_name",
    "device_type": "devicetype_name",
    "ip address": "ip",
    "ip_address": "ip",
    "ip": "ip",
    "asset po number": "po_number",
    "asset_po_number": "po_number",
    "po number": "po_number",
    "po_number": "po_number",
    "asset owner": "asset_owner_name",
    "asset_owner": "asset_owner_name",
    "owner": "asset_owner_name",
    "asset user": "asset_user",
    "asset_user": "asset_user",
    "application mapped": "application_name",
    "application_mapped": "application_name",
    "application": "application_name",
    "warranty start date": "warranty_start_date",
    "warranty_start_date": "warranty_start_date",
    "warranty start": "warranty_start_date",
    "warranty_end_date": "warranty_end_date",
    "warranty end date": "warranty_end_date",
    "warranty end": "warranty_end_date",
    "amc start date": "amc_start_date",
    "amc_start_date": "amc_start_date",
    "amc start": "amc_start_date",
    "amc end date": "amc_end_date",
    "amc_end_date": "amc_end_date",
    "amc end": "amc_end_date",
    # Face field (mandatory for devices)
    "face": "face",
    "device face": "face",
    "rack face": "face",
    # Serial number field
    "serial no": "serial_no",
    "serial_no": "serial_no",
    "serial number": "serial_no",
    "serial_number": "serial_no",
    # Position field
    "position": "position",
    "rack position": "position",
    "rack_position": "position",
    "u position": "position",
    "u_position": "position",
    "start position": "position",
    # Space required field
    "space required": "space_required",
    "space_required": "space_required",
    # Rack-specific mappings
    "rack name": "name",
    "rack_name": "name",
    "height": "height",
    "rack height": "height",
    # Power details
    "power source a": "power_kw_source_a",
    "power_source_a": "power_kw_source_a",
    "source a": "power_kw_source_a",
    "power source b": "power_kw_source_b",
    "power_source_b": "power_kw_source_b",
    "source b": "power_kw_source_b",
    "total utilisation": "total_utilisation",
    "total_utilisation": "total_utilisation",
    "utilization": "total_utilisation",
    # Device type mappings
    "device type name": "name",
    "devicetype name": "name",
    "devicetype_name": "devicetype_name",
    # Model mappings
    "model name": "name",
    "model_name": "name",
    "height u": "height",
    "height_u": "height",
    "model height": "height",
    # Make mappings
    "make name": "name",
    "make_name": "name",
    # Application mappings
    "application name": "name",
    "application_name": "name",
    # Asset owner mappings
    "asset owner name": "asset_owner_name",
    # Location hierarchy mappings
    "location name": "location_name",
    "building name": "building_name",
    "wing name": "wing_name",
    "floor name": "floor_name",
    "datacenter name": "datacenter_name",
}

# Integer fields that need type conversion
INT_FIELDS = {"position", "height", "space_required", "id", "entity_id"}

# Date fields that need string format
DATE_FIELDS = {"warranty_start_date", "warranty_end_date", "amc_start_date", "amc_end_date"}

BULK_COMMIT_CHUNK_SIZE = 100


def normalize_column_name(col_name: str) -> str:
    """Normalize CSV column names for consistent mapping."""
    normalized = col_name.strip().lower()
    normalized = re.sub(r'[\s_/]+', ' ', normalized)
    return normalized.strip()


def clean_dataframe_row(row: pd.Series, apply_mapping: bool = True, original_columns: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Convert a pandas DataFrame row to a clean dictionary."""
    result = {}
    for col, value in row.items():
        if pd.isna(value):
            continue
        
        if apply_mapping:
            if original_columns and col in original_columns:
                original_col = original_columns[col]
                # Check if formatted like 'field_name' (snake case)
                if '_' in original_col and ' ' not in original_col:
                     schema_field = original_col
                else:
                    schema_field = CSV_COLUMN_MAPPING.get(col, col)
            elif col in CSV_COLUMN_MAPPING:
                schema_field = CSV_COLUMN_MAPPING[col]
            else:
                schema_field = col
        else:
            schema_field = col
        
        if schema_field in INT_FIELDS:
            try:
                result[schema_field] = int(value)
            except (ValueError, TypeError):
                continue
        elif schema_field in DATE_FIELDS:
            if isinstance(value, pd.Timestamp):
                result[schema_field] = value.strftime("%Y-%m-%d")
            elif isinstance(value, str) and value.strip():
                date_str = value.strip()
                try:
                    parsed_date = pd.to_datetime(date_str, errors='raise')
                    result[schema_field] = parsed_date.strftime("%Y-%m-%d")
                except (ValueError, TypeError):
                    result[schema_field] = date_str
        else:
            str_value = str(value).strip()
            if str_value:
                result[schema_field] = str_value
    
    return result


def _load_dataframe_from_bytes(file_bytes: bytes) -> pd.DataFrame:
    """Parse CSV bytes into a normalized dataframe."""
    try:
        for encoding in ["utf-8-sig", "utf-8", "latin-1", "cp1252"]:
            try:
                df = pd.read_csv(
                    io.BytesIO(file_bytes),
                    encoding=encoding,
                    dtype=str,
                    keep_default_na=True,
                    na_values=["", "NA", "N/A", "null", "NULL", "None"],
                )
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("File encoding not supported. Please use UTF-8 encoding.")
    except pd.errors.EmptyDataError as exc:
        raise ValueError("CSV file is empty") from exc
    except pd.errors.ParserError as exc:
        raise ValueError(f"Failed to parse CSV file: {exc}") from exc
    except Exception as exc:
        raise ValueError(f"Failed to read CSV file: {exc}") from exc

    if df.empty:
        raise ValueError("CSV file must have at least one data row")

    # Store original column names and their order
    original_columns = {normalize_column_name(col): col for col in df.columns}
    original_column_order = list(df.columns)  # Preserve original order
    df.columns = [normalize_column_name(col) for col in df.columns]
    df = df.dropna(how="all")

    if df.empty:
        raise ValueError("CSV file has no valid data rows")

    df.attrs['original_columns'] = original_columns
    df.attrs['original_column_order'] = original_column_order
    return df


def _get_entity_by_name_safe(db: Session, model_class: Any, name: str) -> Optional[Any]:
    """Safe wrapper for get_entity_by_name."""
    try:
        return get_entity_by_name(db, model_class, name)
    except HTTPException:
        return None

def _get_scoped_entity_safe(db: Session, model_class: Any, name: str, scope_criteria: Dict[str, Any]) -> Optional[Any]:
    """Safe wrapper for get_scoped_entity."""
    try:
        return get_scoped_entity(db, model_class, name, scope_criteria)
    except HTTPException:
        return None


def _resolve_entity_id(db: Session, entity_type: ListingType, row_data: Dict[str, Any]) -> Optional[int]:
    """
    Resolve entity ID based on row data.
    First checks 'id' field, then tries to look up by business keys (Name + Hierarchy).
    """
    # 1. Explicit ID
    if "id" in row_data:
        try:
             return int(row_data["id"])
        except (ValueError, TypeError):
             pass

    # 2. Lookup by business keys
    # Reusing scoped lookup helpers or custom query logic
    
    name = row_data.get("name")
    if not name and entity_type != ListingType.devices:
         # Name is usually required for lookup (except maybe device by serial/ip)
         return None

    try:
        if entity_type == ListingType.locations:
            entity = _get_entity_by_name_safe(db, Location, name)
            return entity.id if entity else None

        elif entity_type == ListingType.buildings:
            entity = _get_entity_by_name_safe(db, Building, name)
            # Note: Building name is globally unique in this system per previous code, so name is enough
            return entity.id if entity else None

        elif entity_type == ListingType.wings:
            # Need context: Location -> Building -> Wing
            # For update, we might rely on unique name if enforced, or context.
            # Wings are scoped to Location+Building.
            loc_name = row_data.get("location_name")
            bldg_name = row_data.get("building_name")
            if loc_name and bldg_name:
                loc = _get_entity_by_name_safe(db, Location, loc_name)
                bldg = _get_entity_by_name_safe(db, Building, bldg_name)
                if loc and bldg:
                    entity = _get_scoped_entity_safe(db, Wing, name, {"location_id": loc.id, "building_id": bldg.id})
                    return entity.id if entity else None
            # Fallback: try to find by unique name if applicable, or fail
            return None

        elif entity_type == ListingType.floors:
             # Context: Location -> Building -> Wing -> Floor
             loc_name = row_data.get("location_name")
             bldg_name = row_data.get("building_name")
             wing_name = row_data.get("wing_name")
             if loc_name and bldg_name and wing_name:
                loc = _get_entity_by_name_safe(db, Location, loc_name)
                bldg = _get_entity_by_name_safe(db, Building, bldg_name)
                if loc and bldg:
                     wing = _get_scoped_entity_safe(db, Wing, wing_name, {"location_id": loc.id, "building_id": bldg.id})
                     if wing:
                         entity = _get_scoped_entity_safe(db, Floor, name, {"location_id": loc.id, "building_id": bldg.id, "wing_id": wing.id})
                         return entity.id if entity else None
             return None

        elif entity_type == ListingType.datacenters:
             # Context: Location -> Building -> Wing -> Floor -> Datacenter
             loc_name = row_data.get("location_name")
             bldg_name = row_data.get("building_name")
             wing_name = row_data.get("wing_name")
             floor_name = row_data.get("floor_name")
             if loc_name and bldg_name and wing_name and floor_name:
                loc = _get_entity_by_name_safe(db, Location, loc_name)
                bldg = _get_entity_by_name_safe(db, Building, bldg_name)
                if loc and bldg:
                     wing = _get_scoped_entity_safe(db, Wing, wing_name, {"location_id": loc.id, "building_id": bldg.id})
                     if wing:
                         floor = _get_scoped_entity_safe(db, Floor, floor_name, {"location_id": loc.id, "building_id": bldg.id, "wing_id": wing.id})
                         if floor:
                             entity = _get_scoped_entity_safe(db, Datacenter, name, {"location_id": loc.id, "building_id": bldg.id, "wing_id": wing.id, "floor_id": floor.id})
                             return entity.id if entity else None
             return None

        elif entity_type == ListingType.racks:
            # Racks can be identified by Name + Datacenter (usually unique in DC)
            # Or Name + Full Hierarchy
            # Try full hierarchy first
            dc_name = row_data.get("datacenter_name")
            if dc_name:
                 # Try to find DC first (maybe by unique name if we are lucky or check hierarchy)
                 # Simplified: Find DC by name. If multiple, we might fail or need more context.
                 # Assuming DC names are fairly unique or specified with hierarchy in CSV.
                 # Let's try flexible lookup:
                 query = db.query(Datacenter).filter(func.upper(Datacenter.name) == func.upper(dc_name))
                 # Filter by other hierarchy if available
                 if row_data.get("location_name"):
                      query = query.join(Location).filter(func.upper(Location.name) == func.upper(row_data["location_name"]))
                 if row_data.get("building_name"):
                      query = query.join(Building).filter(func.upper(Building.name) == func.upper(row_data["building_name"]))
                 
                 datacenter = query.first()
                 if datacenter:
                      # Find rack in this DC
                      rack = db.query(Rack).filter(
                           func.upper(Rack.name) == func.upper(name),
                           Rack.datacenter_id == datacenter.id
                      ).first()
                      return rack.id if rack else None
            return None

        elif entity_type == ListingType.devices:
            # Devices: Serial Number (best), IP (good), Name (okay but maybe duplicates across system)
            serial = row_data.get("serial_no")
            if serial:
                 device = db.query(Device).filter(func.upper(Device.serial_no) == func.upper(serial)).first()
                 if device: return device.id
            
            ip = row_data.get("ip")
            if ip:
                 device = db.query(Device).filter(Device.ip == ip).first()
                 if device: return device.id
                 
            if name:
                 # Check if name is unique
                 devices = db.query(Device).filter(func.upper(Device.name) == func.upper(name)).all()
                 if len(devices) == 1:
                      return devices[0].id
                 elif len(devices) > 1:
                      # Ambiguous name, need more context (like rack Name)
                      pass
            return None
        
        elif entity_type == ListingType.asset_owner:
             entity = _get_entity_by_name_safe(db, AssetOwner, name)
             return entity.id if entity else None
             
        elif entity_type == ListingType.makes:
             entity = _get_entity_by_name_safe(db, Make, name)
             return entity.id if entity else None

        elif entity_type == ListingType.device_types:
             make_name = row_data.get("make_name")
             if make_name:
                  make = _get_entity_by_name_safe(db, Make, make_name)
                  if make:
                       entity = _get_scoped_entity_safe(db, DeviceType, name, {"make_id": make.id})
                       return entity.id if entity else None
             return None

        elif entity_type == ListingType.models:
             make_name = row_data.get("make_name")
             dt_name = row_data.get("devicetype_name")
             if make_name:
                  make = _get_entity_by_name_safe(db, Make, make_name)
                  if make:
                       dt_scope = {"make_id": make.id}
                       if dt_name:
                             dt = _get_scoped_entity_safe(db, DeviceType, dt_name, {"make_id": make.id})
                             if dt:
                                  dt_scope["device_type_id"] = dt.id
                       
                       entity = _get_scoped_entity_safe(db, Model, name, dt_scope)
                       return entity.id if entity else None
             return None
             
        elif entity_type == ListingType.applications:
             ao_name = row_data.get("asset_owner_name")
             if ao_name:
                  ao = _get_entity_by_name_safe(db, AssetOwner, ao_name)
                  if ao:
                       entity = _get_scoped_entity_safe(db, ApplicationMapped, name, {"asset_owner_id": ao.id})
                       return entity.id if entity else None
             return None

    except Exception:
        pass

    return None

def _process_row_error(
    exc: Exception,
    row_result: Dict[str, Any],
    skip_errors: bool,
    pending_commit: int,
    row_data: Optional[Dict[str, Any]] = None,
) -> Tuple[bool, int]:
    """Handle row processing errors (reused logic)."""
    error_msg = str(exc)
    if isinstance(exc, HTTPException):
        error_msg = exc.detail
    
    # Simplify error message
    error_msg = re.sub(r'^\d{3}:\s*', '', str(error_msg))
    
    row_result["status"] = "error"
    row_result["error"] = error_msg
    
    return (not skip_errors, pending_commit)


# Entity configurations (reused from upload)
ENTITY_CONFIGS = {
    "entity_wfd": {
        "entities": [
            {"type": ListingType.wings, "name_key": "wing_name", "fallback_key": "name"},
            {"type": ListingType.floors, "name_key": "floor_name", "fallback_key": "name"},
            {"type": ListingType.datacenters, "name_key": "datacenter_name", "fallback_key": "name"},
        ]
    },
    "entity_asset_details": {
        "entities": [
            {"type": ListingType.asset_owner, "name_key": "asset_owner_name", "fallback_key": "name"},
            {"type": ListingType.applications, "name_key": "name", "fallback_key": "application_name"},
        ]
    },
    "entity_devicetypes": {
        "entities": [
            {"type": ListingType.makes, "name_key": "make_name", "fallback_key": "name"},
            {"type": ListingType.device_types, "name_key": "devicetype_name", "fallback_key": "name"},
            {"type": ListingType.models, "name_key": "model_name", "fallback_key": "name"},
        ]
    },
}

def _extract_entity_data_from_row(
    row_data: Dict[str, Any],
    raw_row: Dict[str, str],
    entity_config: Dict[str, Any],
    entity_type: ListingType,
) -> Dict[str, Any]:
    """Extract entity-specific data from row based on configuration (same as upload logic)."""
    # This logic is identical to bulk_upload_router, so we could ideally import it
    # But for now duplicating to avoid tight coupling if that changes
    name_key = entity_config["name_key"]
    fallback_key = entity_config.get("fallback_key", "name")
    
    entity_name = None
    for col in raw_row.keys():
        col_lower = normalize_column_name(col)
        if col_lower in [normalize_column_name(name_key), normalize_column_name(fallback_key)]:
            entity_name = str(raw_row[col]).strip()
            break
    
    if not entity_name:
        entity_name = row_data.get(name_key) or row_data.get(fallback_key)
    
    # Just pass through all row_data
    # The update helper will filter irrelevant fields
    # But we should ensure 'name' is set correctly for the entity context if needed for lookup
    data = row_data.copy()
    if entity_name:
        data["name"] = entity_name
    
    return data

def _process_single_entity_rows(
    db: Session,
    file_bytes: bytes,
    skip_errors: bool,
    current_user: Optional[User],
    audit_context: Optional[Dict[str, Any]],
    entity: ListingType,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Generic processor for single entity type per row."""
    handler = ENTITY_UPDATE_HANDLERS.get(entity)
    schema_class = ENTITY_UPDATE_SCHEMAS.get(entity)
    
    if not handler:
        raise ValueError(f"Unsupported entity type for update: {entity}")

    df = _load_dataframe_from_bytes(file_bytes)
    original_columns = df.attrs.get('original_columns', {})
    original_column_order = df.attrs.get('original_column_order', list(df.columns))

    results: List[Dict[str, Any]] = []
    success_count = 0
    error_count = 0
    aborted_early = False
    pending_commit = 0

    for idx, row in df.iterrows():
        row_number = idx + 2
        original_row_data = {
            col: (row[normalize_column_name(col)] if normalize_column_name(col) in row and pd.notna(row[normalize_column_name(col)]) else "")
            for col in original_column_order
        }
        
        row_result: Dict[str, Any] = {
            "row": row_number,
            "status": "pending",
            "data": None,
            "error": None,
            "original_row": original_row_data,
        }

        try:
            row_data = clean_dataframe_row(row, original_columns=original_columns)
            row_result["input"] = row_data

            if not row_data:
                row_result["status"] = "skipped"
                row_result["error"] = "Row contained no usable data."
                results.append(row_result)
                continue

            # Resolve Entity ID
            entity_id = _resolve_entity_id(db, entity, row_data)
            
            if not entity_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Entity not found. Please check ID or Name/Hierarchy fields."
                )

            # Validate with Schema (Partial update validation)
            if schema_class:
                try:
                    validated = schema_class(**row_data)
                    # Only use set values
                    row_data = validated.model_dump(exclude_unset=True)
                except Exception as exc:
                    raise ValueError(f"Validation error: {exc}")

            # Perform Update
            result = handler(db, entity_id, row_data)
            
            # Log Audit
            object_id = result.get("id") or result.get(f"{entity.value}_id")
            if object_id and audit_context:
                row_context = {**audit_context, "row": row_number}
                log_update(
                    db=db,
                    user=current_user,
                    entity_type=entity.value,
                    object_id=object_id,
                    changes=result,
                    context=row_context,
                )

            row_result["status"] = "success"
            row_result["data"] = result
            success_count += 1
            pending_commit += 1

            if pending_commit >= BULK_COMMIT_CHUNK_SIZE:
                try:
                    db.commit()
                    pending_commit = 0
                except Exception as exc:
                    db.rollback()
                    pending_commit = 0
                    raise RuntimeError(f"Failed to commit batch: {exc}") 

        except (IntegrityError, Exception) as exc:
             # Using simplified error handling
             db.rollback()
             aborted, pending_commit = _process_row_error(exc, row_result, skip_errors, pending_commit, row_data)
             error_count += 1
             if aborted:
                 aborted_early = True
                 results.append(row_result)
                 break

        results.append(row_result)

    if aborted_early:
        db.rollback()
    elif success_count > 0 and pending_commit > 0:
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

    return {
        "entity": entity.value,
        "total_rows": len(df),
        "processed": len(results),
        "unprocessed": len(df) - len(results) if aborted_early else 0,
        "success": success_count,
        "errors": error_count,
        "aborted": aborted_early,
        "skip_errors": skip_errors,
    }, results


def _process_multi_entity_rows(
    db: Session,
    file_bytes: bytes,
    skip_errors: bool,
    current_user: Optional[User],
    audit_context: Optional[Dict[str, Any]],
    config_key: str,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Generic processor for multiple entity types per row."""
    config = ENTITY_CONFIGS[config_key]
    df = _load_dataframe_from_bytes(file_bytes)
    original_columns = df.attrs.get('original_columns', {})
    original_column_order = df.attrs.get('original_column_order', list(df.columns))
    
    results: List[Dict[str, Any]] = []
    success_counts = {entity["type"].value: 0 for entity in config["entities"]}
    error_counts = {entity["type"].value: 0 for entity in config["entities"]}
    aborted_early = False
    
    for entity_config in config["entities"]:
        if aborted_early: break
        
        entity_type = entity_config["type"]
        handler = ENTITY_UPDATE_HANDLERS.get(entity_type)
        schema_class = ENTITY_UPDATE_SCHEMAS.get(entity_type)
        
        if not handler:
            continue # Should raise error but keeping safe
            
        for idx, row in df.iterrows():
            if aborted_early: break
            
            row_number = idx + 2
            row_data = clean_dataframe_row(row, original_columns=original_columns)
            raw_row = {col: row[col] for col in row.index if pd.notna(row[col])}
            
            original_row_data = {
                col: (row[normalize_column_name(col)] if normalize_column_name(col) in row and pd.notna(row[normalize_column_name(col)]) else "")
                for col in original_column_order
            }
            
            entity_result: Dict[str, Any] = {
                "row": row_number,
                "entity_type": entity_type.value,
                "status": "pending",
                "data": None,
                "error": None,
                "original_row": original_row_data,
            }

            try:
                entity_data = _extract_entity_data_from_row(row_data, raw_row, entity_config, entity_type)
                
                # Check for ID or resolve it
                entity_id = _resolve_entity_id(db, entity_type, entity_data)
                
                if not entity_id:
                     # For multi-entity update, if we can't find it, we might skip it or error.
                     # If data is present but entity not found => Error.
                     # If no data relevant to this entity => Skip.
                     # Heuristic: if 'name' is in data (extracted), try to find it.
                     if "name" in entity_data and entity_data["name"]:
                          entity_result["status"] = "error"
                          entity_result["error"] = f"{entity_type.value} not found: '{entity_data['name']}'"
                          error_counts[entity_type.value] += 1
                          if not skip_errors:
                               aborted_early = True
                               
                          results.append(entity_result)
                          continue 
                     else:
                          # No name provided, assume this row doesn't have data for this entity part
                          entity_result["status"] = "skipped"
                          results.append(entity_result)
                          continue

                # Validation & Update
                if schema_class:
                    validated = schema_class(**entity_data)
                    entity_data = validated.model_dump(exclude_unset=True)
                
                result = handler(db, entity_id, entity_data)

                # Log
                object_id = result.get("id")
                if object_id and audit_context:
                    log_update(
                        db=db,
                        user=current_user,
                        entity_type=entity_type.value,
                        object_id=object_id,
                        changes=result,
                        context={**audit_context, "entity": entity_type.value, "row": row_number}
                    )
                
                entity_result["status"] = "success"
                entity_result["data"] = result
                success_counts[entity_type.value] += 1
            
            except (IntegrityError, Exception) as exc:
                db.rollback()
                aborted, _ = _process_row_error(exc, entity_result, skip_errors, 0)
                error_counts[entity_type.value] += 1
                if aborted:
                    aborted_early = True
            
            results.append(entity_result)
    
    if aborted_early:
        db.rollback()
    elif sum(success_counts.values()) > 0:
        try:
            db.commit()
        except:
            db.rollback()
            raise

    return {
        "entity": f"{config_key} ({', '.join([e['type'].value for e in config['entities']])})",
        "total_rows": len(df),
        "processed": len(results),
         # Unprocessed logic slightly complex for multi-entity
        "unprocessed": 0,
        "success": success_counts,
        "errors": error_counts,
        "aborted": aborted_early,
        "skip_errors": skip_errors,
    }, results

def _process_bulk_update_job(
    job_id: str,
    file_bytes: bytes,
    skip_errors: bool,
    current_user_id: int,
    current_user_email: Optional[str],
    entity_type: BulkUpdateEntityType,
) -> None:
    """Unified background task entry point."""
    db: Session = SessionLocal()
    summary: Optional[Dict[str, Any]] = None
    results: List[Dict[str, Any]] = []
    failure_reason: Optional[str] = None
    
    try:
        user = db.get(User, current_user_id)
        router_name = f"dcim.bulk_update.{entity_type.value}"
        audit_context = build_audit_context(
            router=router_name,
            action="bulk_update",
            extra={"job_id": job_id},
        )
        
        if entity_type == BulkUpdateEntityType.devices:
            summary, results = _process_single_entity_rows(
                db=db, file_bytes=file_bytes, skip_errors=skip_errors,
                current_user=user, audit_context=audit_context, entity=ListingType.devices
            )
            invalidate_listing_cache_for_entity(ListingType.devices)
        
        elif entity_type == BulkUpdateEntityType.racks:
            summary, results = _process_single_entity_rows(
                db=db, file_bytes=file_bytes, skip_errors=skip_errors,
                current_user=user, audit_context=audit_context, entity=ListingType.racks
            )
            invalidate_listing_cache_for_entity(ListingType.racks)
            
        elif entity_type == BulkUpdateEntityType.entity_wfd:
            summary, results = _process_multi_entity_rows(
                db=db, file_bytes=file_bytes, skip_errors=skip_errors,
                current_user=user, audit_context=audit_context, config_key="entity_wfd"
            )
            for et in [ListingType.wings, ListingType.floors, ListingType.datacenters]:
                 invalidate_listing_cache_for_entity(et)
        
        elif entity_type == BulkUpdateEntityType.entity_asset_details:
             summary, results = _process_multi_entity_rows(
                db=db, file_bytes=file_bytes, skip_errors=skip_errors,
                current_user=user, audit_context=audit_context, config_key="entity_asset_details"
            )
             for et in [ListingType.asset_owner, ListingType.applications]:
                 invalidate_listing_cache_for_entity(et)
                 
        elif entity_type == BulkUpdateEntityType.entity_devicetypes:
             summary, results = _process_multi_entity_rows(
                db=db, file_bytes=file_bytes, skip_errors=skip_errors,
                current_user=user, audit_context=audit_context, config_key="entity_devicetypes"
            )
             for et in [ListingType.makes, ListingType.device_types, ListingType.models]:
                 invalidate_listing_cache_for_entity(et)
        
        invalidate_location_summary_cache()

    except Exception as exc:
        failure_reason = str(exc)
        app_logger.exception(f"Bulk update {entity_type} failed", extra={"job_id": job_id})
    finally:
        # Reusing the existing send_bulk_upload_report as it's generic enough
        # We might want to rename it later, but "Bulk Operation Report" is fine
        try:
             # Create error CSV if possible
             from app.dcim.routers.bulk_upload_router import _create_error_csv
             error_csv = _create_error_csv(results, job_id) if results else None
             
             send_bulk_upload_report(
                 job_id=job_id,
                 summary=summary,
                 results=results,
                 recipients=[current_user_email],
                 failure_reason=failure_reason,
                 error_csv_bytes=error_csv,
                 subject=f"Bulk Update Report - {entity_type.value}"
             )
        except Exception:
            app_logger.exception("Failed to send bulk update report")
        
        db.close()

@router.post(
    "/bulk-update",
    response_model=Dict[str, Any],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Bulk update entities via CSV file",
)
async def bulk_update_entities(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="CSV file with updates"),
    entity_type: BulkUpdateEntityType = Query(..., description="Entity type to update"),
    skip_errors: bool = Query(False, description="Continue on error"),
    access_level: AccessLevel = Depends(require_editor_or_admin),
    current_user: User = Depends(get_current_user),
):
    """
    Bulk update entities.
    Identifies entities by ID (if 'id' column present) or by Name+Hierarchy.
    Only updates fields present in the CSV.
    """
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Must be CSV")
    
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty file")
        
    job_id = str(uuid.uuid4())
    
    background_tasks.add_task(
        _process_bulk_update_job,
        job_id,
        file_bytes,
        skip_errors,
        current_user.id,
        current_user.email,
        entity_type
    )
    
    return {
        "message": "Bulk update job started",
        "job_id": job_id,
        "status": "processing"
    }
