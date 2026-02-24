"""
Remove Selected ZIPs from TopoJSON
Removes ZIPs selected in Script 01 (remove mode)

================================================================================
INPUT/OUTPUT - EDIT THESE
================================================================================
INPUT:  00_Orginial_Topojson/*.json (or any TopoJSON file)
        02_Assigned_Topojson/*.json (config with zipsToRemove)
OUTPUT: 06_Trimmed_Topojson/trimmed.json
        Auto-opens preview in browser
================================================================================
"""

# ============================================================================
# CONFIGURATION
# ============================================================================
CONFIG_FOLDER = "02_Assigned_Topojson"
ORIGINAL_FOLDER = "07_Transformed_Topojson"  # Or specify exact file path
OUTPUT_FILE = "08_Trimmed_Topojson/trimmed.json"
AUTO_PREVIEW = True
# ============================================================================

import json
import subprocess
import sys
from pathlib import Path


def load_config():
    """Load configuration to get ZIPs to remove"""
    config_folder = Path(CONFIG_FOLDER)
    json_files = list(config_folder.glob("*.json"))
    
    if not json_files:
        print(f"❌ No config found in {CONFIG_FOLDER}")
        return None
    
    with open(json_files[0], 'r') as f:
        config = json.load(f)
    
    return config


def load_original_topojson():
    """Load the original TopoJSON file"""
    original_folder = Path(ORIGINAL_FOLDER)
    
    if not original_folder.exists():
        print(f"❌ Folder not found: {ORIGINAL_FOLDER}")
        return None
    
    json_files = [f for f in original_folder.glob("*.json") if f.is_file()]
    
    if not json_files:
        print(f"❌ No .json files found in: {ORIGINAL_FOLDER}")
        return None
    
    if len(json_files) > 1:
        print(f"⚠️  Multiple JSON files found, using: {json_files[0].name}")
    
    original_path = json_files[0]
    print(f"📂 Loading: {original_path}")
    
    with open(original_path, 'r') as f:
        return json.load(f)


def remove_zips(topojson_data, zips_to_remove):
    """Remove specified ZIPs from TopoJSON"""
    
    objects_key = list(topojson_data['objects'].keys())[0]
    geometries = topojson_data['objects'][objects_key]['geometries']
    
    original_count = len(geometries)
    
    # Filter out geometries with ZIPs in removal list
    filtered_geometries = [
        g for g in geometries
        if g['properties'].get('zip') not in zips_to_remove
    ]
    
    removed_count = original_count - len(filtered_geometries)
    
    # Update TopoJSON
    topojson_data['objects'][objects_key]['geometries'] = filtered_geometries
    
    print(f"✓ Original: {original_count} ZIPs")
    print(f"✓ Removed: {removed_count} ZIPs")
    print(f"✓ Remaining: {len(filtered_geometries)} ZIPs")
    
    if removed_count == 0:
        print("⚠️  No ZIPs were removed - check that ZIP codes match")
    
    return topojson_data


def main():
    print("="*60)
    print("Remove ZIPs from TopoJSON")
    print("="*60)
    
    # Load config
    print("\n📂 Loading configuration...")
    config = load_config()
    if not config:
        return
    
    zips_to_remove = config.get('removeZips', [])
    print(f"✓ ZIPs to remove: {zips_to_remove}")
    print(f"✓ ZIPs to duplicate: {config.get('duplicateZips', [])} (ignored by this script)")
    
    if not zips_to_remove:
        print("❌ No ZIPs specified for removal")
        return
    
    # Load TopoJSON
    print(f"\n📂 Loading TopoJSON...")
    topojson_data = load_original_topojson()
    if not topojson_data:
        return
    
    # Remove ZIPs
    print("\n🗑️  Removing ZIPs...")
    trimmed_data = remove_zips(topojson_data, zips_to_remove)
    
    # Save
    output_path = Path(OUTPUT_FILE)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(trimmed_data, f, indent=2)
    
    print(f"\n💾 Saved: {output_path}")
    print(f"📦 File size: {output_path.stat().st_size / 1024:.1f} KB")
    
    # Preview
    if AUTO_PREVIEW:
        print("\n🌐 Opening preview...")
        try:
            subprocess.run([sys.executable, "View_Topojson.py", str(output_path)])
        except Exception as e:
            print(f"⚠️  Could not auto-preview: {e}")
    
    print("\n" + "="*60)
    print("✓ COMPLETE!")
    print("="*60)
    print(f"\n✓ Removed {len(zips_to_remove)} ZIPs")
    print(f"✓ Ready to use in Power BI!")


if __name__ == "__main__":
    main()