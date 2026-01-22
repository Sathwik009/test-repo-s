
import csv
import random
import os
from datetime import datetime, timedelta

# Configuration
OUTPUT_DIR = "sample_csv"
LOCATIONS = ["Mumbai", "Chennai", "NDR"]
BUILDINGS = {
    "Mumbai": ["MUM-B1", "MUM-B2"],
    "Chennai": ["CHE-B1", "CHE-B2"],
    "NDR": ["NDR-B1", "NDR-B2"],
}

MAKES = ["Dell", "HPE", "Cisco", "Juniper", "Arista", "Lenovo", "Palo Alto", "F5", "NetApp", "APC"]
DEVICE_TYPES = {
    "Server": ["Dell", "HPE", "Lenovo", "Cisco"],
    "Switch": ["Cisco", "Juniper", "Arista", "HPE"],
    "Router": ["Cisco", "Juniper"],
    "Firewall": ["Palo Alto", "Cisco", "Juniper"],
    "Storage": ["NetApp", "Dell", "HPE"],
    "Load Balancer": ["F5", "Citrix"],
    "PDU": ["APC", "Raritan", "Server Technology"],
    "Patch Panel": ["CommScope", "Panduit"],
}
MODELS = {
    ("Dell", "Server"): [("PowerEdge R740", 2), ("PowerEdge R640", 1), ("PowerEdge MX7000", 7)],
    ("HPE", "Server"): [("ProLiant DL380", 2), ("ProLiant DL360", 1), ("Synergy 12000", 10)],
    ("Cisco", "Switch"): [("Catalyst 9300", 1), ("Nexus 9000", 3), ("MDS 9700", 10)],
    ("Juniper", "Router"): [("MX960", 10), ("MX240", 5), ("SRX5800", 5)],
    ("Palo Alto", "Firewall"): [("PA-7000", 9), ("PA-5200", 3)],
    ("NetApp", "Storage"): [("AFF A400", 4), ("FAS8700", 4)],
    ("F5", "Load Balancer"): [("BIG-IP i10000", 2)],
    ("APC", "PDU"): [("AP8841", 0)], # Zero U PDUs often treated as 0 or handled differently, but let's say 0 for side mount
    ("CommScope", "Patch Panel"): [("CPP-48", 1)],
}

ASSET_OWNERS = ["Finance Dept", "HR Dept", "Engineering", "Sales", "Operations", "External Client A", "External Client B"]
APPLICATIONS = ["SAP", "Salesforce CRM", "Internal Wiki", "Jira", "GitLab", "Hadoop Cluster", "VDI", "Exchange", "SharePoint", "E-commerce Platform"]

PARAMS = {
    "WINGS_PER_BUILDING": 3,
    "FLOORS_PER_WING": 4,
    "DCS_PER_FLOOR": 3,
    "RACKS_PER_DC": 15, # Reduced for manageable total size during specific regeneration, user asked for more? Let's check. "more variations and quantity". Let's do 10 racks per DC * 2 DCs * 4 Floors * 3 Wings * 6 Buildings = ~1440 Racks. Good volume.
    "DEVICES_PER_RACK": 8,
}

def ensure_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

# 1x1 transparent pixel GIF base64
TINY_IMAGE = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"

def generate_entity_devicetypes():
    distinct_models = []
    # Generate models based on map
    for (make, dtype), models in MODELS.items():
        for model_name, height in models:
            distinct_models.append({
                "make_name": make,
                "devicetype_name": dtype,
                "model_name": model_name,
                "height": height,
                "front_image": TINY_IMAGE,
                "rear_image": TINY_IMAGE,
                "description": f"Standard {make} {dtype}"
            })
    
    # Fill in generic models for other combinations
    for dtype, makes in DEVICE_TYPES.items():
        for make in makes:
            found = False
            if (make, dtype) in MODELS: continue
            
            # Create a generic model
            distinct_models.append({
                "make_name": make,
                "devicetype_name": dtype,
                "model_name": f"{make} {dtype} Gen1",
                "height": 1 if dtype in ["Switch", "Patch Panel"] else 2,
                "front_image": TINY_IMAGE,
                "rear_image": TINY_IMAGE,
                "description": f"Generic {make} {dtype}"
            })

    filename = os.path.join(OUTPUT_DIR, "entity_devicetypes.csv")
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["make_name", "devicetype_name", "model_name", "height", "front_image", "rear_image", "description"])
        writer.writeheader()
        writer.writerows(distinct_models)
    
    return distinct_models

def generate_entity_asset_details():
    rows = []
    for owner in ASSET_OWNERS:
        for _ in range(random.randint(2, 5)):
            app = random.choice(APPLICATIONS) + " - " + owner.split()[0]
            if any(r['application_name'] == app for r in rows): continue
            
            rows.append({
                "asset_owner_name": owner,
                "location_name": random.choice(LOCATIONS), # Logic in bulk upload might require owner per location? The CSV template has location_name.
                "application_name": app,
                "description": f"Managed by {owner}"
            })
            
    # Normalize: Ensure every location has owners
    final_rows = []
    seen = set()
    for loc in LOCATIONS:
        for owner in ASSET_OWNERS:
            key = (loc, owner)
            if key not in seen:
                final_rows.append({
                    "asset_owner_name": owner,
                    "location_name": loc,
                    "application_name": f"App-{owner}-{loc}",
                    "description": f"Owner {owner} in {loc}"
                })
                seen.add(key)
                # Add a few apps
                for i in range(2):
                    final_rows.append({
                         "asset_owner_name": owner,
                         "location_name": loc,
                         "application_name": f"App-{owner}-{loc}-{i}",
                         "description": f"App {i}"
                    })

    filename = os.path.join(OUTPUT_DIR, "entity_asset_details.csv")
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["asset_owner_name", "location_name", "application_name", "description"])
        writer.writeheader()
        writer.writerows(final_rows)
    return final_rows

def generate_wfd_racks_devices(models_list, asset_details):
    wfd_rows = []
    rack_rows = []
    device_rows = []
    
    # Pre-compute valid asset/app pairs per location
    loc_assets = {l: [] for l in LOCATIONS}
    for row in asset_details:
        loc_assets[row["location_name"]].append((row["asset_owner_name"], row["application_name"]))

    for loc in LOCATIONS:
        for bld in BUILDINGS[loc]:
            for w in range(1, PARAMS["WINGS_PER_BUILDING"] + 1):
                wing_name = f"{bld}-Wing{chr(64+w)}" # WingA, WingB...
                
                for fl in range(1, PARAMS["FLOORS_PER_WING"] + 1):
                    floor_name = f"{wing_name}-Floor{fl}"
                    
                    for dc in range(1, PARAMS["DCS_PER_FLOOR"] + 1):
                        dc_name = f"{floor_name}-DC{dc}"
                        
                        wfd_rows.append({
                            "location_name": loc,
                            "building_name": bld,
                            "wing_name": wing_name,
                            "floor_name": floor_name,
                            "datacenter_name": dc_name,
                            "description": "Auto-generated zone"
                        })
                        
                        # Racks
                        for r in range(1, PARAMS["RACKS_PER_DC"] + 1):
                            rack_name = f"{dc_name}-R{r:02d}"
                            rack_height = random.choice([42, 45, 48])
                            
                            rack_rows.append({
                                "name": rack_name,
                                "location_name": loc,
                                "building_name": bld,
                                "wing_name": wing_name,
                                "floor_name": floor_name,
                                "datacenter_name": dc_name,
                                "status": "active",
                                "height": rack_height,
                                "description": "Standard Rack"
                            })
                            
                            # Devices
                            current_u = 1
                            devices_count = random.randint(PARAMS["DEVICES_PER_RACK"] // 2, PARAMS["DEVICES_PER_RACK"])
                            
                            for d in range(devices_count):
                                if current_u > rack_height: break
                                
                                model = random.choice(models_list)
                                mh = model["height"]
                                
                                if current_u + mh > rack_height: break
                                
                                # Device details
                                dev_name = f"{rack_name}-D{d+1:02d}-{model['devicetype_name'][:3].upper()}"
                                ip = f"10.{random.randint(1,250)}.{random.randint(1,250)}.{random.randint(1,250)}"
                                asset_pair = random.choice(loc_assets[loc]) if loc_assets[loc] else ("Available", "None")
                                
                                device_rows.append({
                                    "name": dev_name,
                                    "serial_no": f"SN-{uuid_hash(dev_name)}",
                                    "position": current_u,
                                    "face": random.choice(["front", "rear"]),
                                    "status": random.choice(["active", "active", "active", "maintenance"]),
                                    "devicetype_name": model["devicetype_name"],
                                    "location_name": loc,
                                    "building_name": bld,
                                    "rack_name": rack_name,
                                    "datacenter_name": dc_name,
                                    "wing_name": wing_name,
                                    "floor_name": floor_name,
                                    "make_name": model["make_name"],
                                    "model_name": model["model_name"],
                                    "ip": ip,
                                    "po_number": f"PO-{datetime.now().year}-{random.randint(1000,9999)}",
                                    "asset_user": "in use",
                                    "asset_owner_name": asset_pair[0],
                                    "application_name": asset_pair[1],
                                    "warranty_start_date": "2023-01-01",
                                    "warranty_end_date": "2026-01-01",
                                    "amc_start_date": "2023-01-01",
                                    "amc_end_date": "2026-01-01",
                                    "description": f"Auto-generated {model['model_name']}"
                                })
                                
                                current_u += mh + 1 # Leave 1U gap sometimes? No, let's just stack or gap randomly.
                                if random.random() > 0.7: current_u += 1

    # Write files
    with open(os.path.join(OUTPUT_DIR, "entity_wfd.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "location_name", "building_name", "wing_name", "floor_name", "datacenter_name", "description"
        ])
        writer.writeheader()
        writer.writerows(wfd_rows)
        
    with open(os.path.join(OUTPUT_DIR, "racks.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "name", "location_name", "building_name", "wing_name", "floor_name", "datacenter_name", 
            "status", "height", "description"
        ])
        writer.writeheader()
        writer.writerows(rack_rows)

    with open(os.path.join(OUTPUT_DIR, "devices.csv"), "w", newline="") as f:
         # Based on devices.csv header in README
         headers = [
             "name", "serial_no", "position", "face", "status", "devicetype_name", "location_name",
             "building_name", "rack_name", "datacenter_name", "wing_name", "floor_name", "make_name",
             "model_name", "ip", "po_number", "asset_user", "asset_owner_name", "application_name",
             "warranty_start_date", "warranty_end_date", "amc_start_date", "amc_end_date", "description"
         ]
         writer = csv.DictWriter(f, fieldnames=headers)
         writer.writeheader()
         writer.writerows(device_rows)

    print(f"Generated {len(wfd_rows)} WFD zones")
    print(f"Generated {len(rack_rows)} Racks")
    print(f"Generated {len(device_rows)} Devices")

def uuid_hash(s):
    import hashlib
    return hashlib.md5(s.encode()).hexdigest()[:10].upper()

if __name__ == "__main__":
    ensure_dir()
    print("Generating entity types...")
    models = generate_entity_devicetypes()
    print("Generating asset details...")
    assets = generate_entity_asset_details()
    print("Generating hierarchy and devices...")
    generate_wfd_racks_devices(models, assets)
    print("Done. Files in sample_csv/")
