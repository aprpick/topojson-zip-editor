"""
Process ZIP Selection - Generate Modified TopoJSON
Takes the configuration from interactive_zip_editor.py and creates modified TopoJSON

================================================================================
INPUT/OUTPUT - EDIT THESE
================================================================================
INPUT:  zip_selection_config.json (from interactive editor)
        Topojson/output/original_topojson.json
OUTPUT: Topojson/output/modified_with_duplicates.json
        Auto-opens preview in browser
================================================================================
"""

# ============================================================================
# CONFIGURATION
# ============================================================================
CONFIG_FOLDER = "02_Assigned_Topojson"  # Auto-finds any .json here
ORIGINAL_FOLDER = "00_Orginial_Topojson"  # Auto-finds any .json here
OUTPUT_FOLDER = "05_Edited_Topojson"
OUTPUT_FILE = "05_Edited_Topojson/modified_with_duplicates.json"
AUTO_PREVIEW = True  # Automatically open result in browser
# ============================================================================

import json
import webbrowser
import subprocess
from pathlib import Path
import sys

def load_config():
    """Load the configuration from interactive editor"""
    config_folder = Path(CONFIG_FOLDER)
    
    if not config_folder.exists():
        print(f"❌ Folder not found: {CONFIG_FOLDER}")
        print(f"Create the folder and put your config JSON there")
        return None
    
    # Find any .json file in the folder
    json_files = list(config_folder.glob("*.json"))
    
    if not json_files:
        print(f"❌ No .json files found in: {CONFIG_FOLDER}")
        print("Move the downloaded config file there first")
        return None
    
    if len(json_files) > 1:
        print(f"⚠️  Multiple JSON files found, using: {json_files[0].name}")
    
    config_path = json_files[0]
    print(f"📂 Loading config: {config_path}")
    
    with open(config_path, 'r') as f:
        return json.load(f)


def load_original_topojson():
    """Load the original TopoJSON file"""
    original_folder = Path(ORIGINAL_FOLDER)
    
    if not original_folder.exists():
        print(f"❌ Folder not found: {ORIGINAL_FOLDER}")
        return None
    
    # Find any .json file in the folder (excluding subdirectories)
    json_files = [f for f in original_folder.glob("*.json") if f.is_file()]
    
    if not json_files:
        print(f"❌ No .json files found in: {ORIGINAL_FOLDER}")
        return None
    
    if len(json_files) > 1:
        print(f"⚠️  Multiple JSON files found, using: {json_files[0].name}")
    
    original_path = json_files[0]
    print(f"📂 Loading original: {original_path}")
    
    with open(original_path, 'r') as f:
        return json.load(f)


def calculate_bounds(geometries, zip_codes):
    """Calculate the bounding box of selected ZIP geometries"""
    # This is simplified - actual implementation would decode arcs
    # For now, return None and we'll work with the data directly
    return None


def duplicate_and_transform_zips(topojson_data, config):
    """
    Duplicate selected ZIPs, transform them to target location, and assign new ZIP codes
    
    This is the complex part - it requires:
    1. Extract selected ZIP geometries
    2. Calculate their current bounds
    3. Scale and translate them to target bounds
    4. Assign new fake ZIP codes
    5. Add back to the TopoJSON
    """
    
    objects_key = list(topojson_data['objects'].keys())[0]
    geometries = topojson_data['objects'][objects_key]['geometries']
    
    # Find selected geometries
    selected_geometries = [
        g for g in geometries 
        if g['properties']['zip'] in config.get('duplicateZips', [])
    ]
    
    print(f"📊 Found {len(selected_geometries)} selected ZIPs")
    
    if not selected_geometries:
        print("❌ No matching ZIPs found in TopoJSON")
        return topojson_data
    
    # Get transform info
    transform = topojson_data.get('transform', {})
    scale = transform.get('scale', [1, 1])
    translate = transform.get('translate', [0, 0])
    
    # Calculate bounds of selected ZIPs in coordinate space
    # This requires decoding all arcs - complex!
    # For now, we'll create duplicates with modified ZIP codes but same geometry
    # (You'd need more complex arc transformation for actual repositioning)
    
    duplicated_geometries = []
    zip_prefix = config['zipPrefix']
    
    for geom in selected_geometries:
        # Create a copy
        new_geom = json.loads(json.dumps(geom))
        
        # Modify ZIP code
        original_zip = new_geom['properties']['zip']
        new_zip = f"{zip_prefix}{original_zip}"
        new_geom['properties']['zip'] = new_zip
        new_geom['properties']['original_zip'] = original_zip
        new_geom['properties']['is_duplicate'] = True
        
        # TODO: Transform arcs to new location
        # This requires:
        # 1. Decode arcs using transform
        # 2. Calculate current bounds
        # 3. Scale and translate to target bounds
        # 4. Re-encode arcs
        # This is complex and requires arc manipulation
        
        duplicated_geometries.append(new_geom)
    
    # Add duplicated geometries
    topojson_data['objects'][objects_key]['geometries'].extend(duplicated_geometries)
    
    print(f"✓ Added {len(duplicated_geometries)} duplicate ZIPs")
    print(f"✓ New ZIP codes: {[g['properties']['zip'] for g in duplicated_geometries]}")
    
    return topojson_data


def save_and_preview(topojson_data, output_path):
    """Save TopoJSON and optionally preview it"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(topojson_data, f, indent=2)
    
    print(f"\n💾 Saved: {output_path}")
    print(f"📦 File size: {output_path.stat().st_size / 1024:.1f} KB")
    
    if AUTO_PREVIEW:
        print("\n🌐 Opening preview...")
        # Use the view_topojson.py script
        try:
            subprocess.run([
                sys.executable, 
                "View_Topojson.py", 
                str(output_path)
            ])
        except Exception as e:
            print(f"⚠️  Could not auto-preview: {e}")
            print(f"Manually run: python View_Topojson.py {output_path}")


def main():
    print("="*60)
    print("ZIP Selection Processor")
    print("="*60)
    
    # Load configuration
    print("\n📂 Loading configuration...")
    config = load_config()
    if not config:
        return
    
    print(f"✓ Duplicate ZIPs: {config.get('duplicateZips', [])}")
    print(f"✓ Remove ZIPs: {config.get('removeZips', [])}")
    if config.get('targetBounds'):
        print(f"✓ Target bounds: {config['targetBounds']}")
        print(f"✓ Scale factor: {config.get('scaleFactor', 1.0)}")
        print(f"✓ ZIP prefix: {config.get('zipPrefix', '99')}")
    
    # Load original TopoJSON
    print(f"\n📂 Loading original TopoJSON...")
    topojson_data = load_original_topojson()
    if not topojson_data:
        return
    
    print(f"✓ Loaded {len(topojson_data['objects'])} objects")
    
    # Process
    print(f"\n🔄 Duplicating and transforming ZIPs...")
    print("⚠️  Note: Geometric transformation not yet implemented")
    print("   Duplicates will have new ZIP codes but same location")
    
    modified_data = duplicate_and_transform_zips(topojson_data, config)
    
    # Save and preview
    save_and_preview(modified_data, OUTPUT_FILE)
    
    print("\n" + "="*60)
    print("✓ COMPLETE!")
    print("="*60)
    print(f"\nNext steps:")
    print(f"  1. Check the preview in your browser")
    print(f"  2. Import {OUTPUT_FILE} into Power BI")
    print(f"  3. Note: Geometric transformation needs implementation")
    print(f"      (Currently duplicates exist but at same location)")


if __name__ == "__main__":
    main()