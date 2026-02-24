"""
Transform Duplicate ZIP Geometries
Moves and scales duplicate ZIPs to target location

================================================================================
INPUT/OUTPUT - EDIT THESE
================================================================================
INPUT:  04_Edited_Topojson/modified_with_duplicates.json
        02_Assigned_Topojson/*.json (config with target bounds)
OUTPUT: 05_Transformed_Topojson/transformed_Topjson.json
================================================================================
"""

# ============================================================================
# CONFIGURATION
# ============================================================================
CONFIG_FOLDER = "02_Assigned_Topojson"
INPUT_FILE = "05_Edited_Topojson/modified_with_duplicates.json"
OUTPUT_FILE = "07_Transformed_Topojson/transformed_Topjson.json"
AUTO_PREVIEW = True
# ============================================================================

import json
import subprocess
import sys
from pathlib import Path


def load_config():
    config_folder = Path(CONFIG_FOLDER)
    json_files = list(config_folder.glob("*.json"))
    if not json_files:
        print(f"❌ No config found in {CONFIG_FOLDER}")
        return None
    with open(json_files[0], 'r') as f:
        return json.load(f)


def decode_arc(arc, transform):
    scale = transform.get('scale', [1, 1])
    translate = transform.get('translate', [0, 0])
    coordinates = []
    x, y = 0, 0
    for dx, dy in arc:
        x += dx
        y += dy
        lon = x * scale[0] + translate[0]
        lat = y * scale[1] + translate[1]
        coordinates.append([lon, lat])
    return coordinates


def encode_arc(coordinates, transform):
    scale = transform.get('scale', [1, 1])
    translate = transform.get('translate', [0, 0])
    arc = []
    prev_x, prev_y = 0, 0
    last_idx = len(coordinates) - 1
    for i, (lon, lat) in enumerate(coordinates):
        x = round((lon - translate[0]) / scale[0])
        y = round((lat - translate[1]) / scale[1])
        dx = x - prev_x
        dy = y - prev_y
        # Skip zero-delta interior points, but ALWAYS encode the last point.
        # Dropping the last point shifts the arc endpoint, which breaks ring
        # connectivity and produces diagonal artifact lines across polygons.
        if dx == 0 and dy == 0 and i != last_idx:
            continue
        arc.append([dx, dy])
        prev_x, prev_y = x, y
    return arc


def get_bounds_from_coordinates(coordinates):
    lons = [c[0] for c in coordinates]
    lats = [c[1] for c in coordinates]
    return {
        'west': min(lons),
        'east': max(lons),
        'south': min(lats),
        'north': max(lats)
    }


def transform_coordinates(coordinates, source_bounds, target_bounds, scale_factor, anchor_corner='bottom-left'):
    source_width  = source_bounds['east'] - source_bounds['west']
    source_height = source_bounds['north'] - source_bounds['south']
    new_width  = source_width  * scale_factor
    new_height = source_height * scale_factor

    if anchor_corner == 'top-left':
        target_center_x = target_bounds['west'] + (new_width / 2)
        target_center_y = target_bounds['north'] - (new_height / 2)
    elif anchor_corner == 'top-right':
        target_center_x = target_bounds['east'] - (new_width / 2)
        target_center_y = target_bounds['north'] - (new_height / 2)
    elif anchor_corner == 'bottom-right':
        target_center_x = target_bounds['east'] - (new_width / 2)
        target_center_y = target_bounds['south'] + (new_height / 2)
    else:  # bottom-left
        target_center_x = target_bounds['west'] + (new_width / 2)
        target_center_y = target_bounds['south'] + (new_height / 2)

    source_center_x = (source_bounds['west'] + source_bounds['east']) / 2
    source_center_y = (source_bounds['south'] + source_bounds['north']) / 2

    transformed = []
    for lon, lat in coordinates:
        x = (lon - source_center_x) * scale_factor + target_center_x
        y = (lat - source_center_y) * scale_factor + target_center_y
        transformed.append([x, y])
    return transformed


def transform_topojson(topojson_data, config):
    objects_key = list(topojson_data['objects'].keys())[0]
    geometries = topojson_data['objects'][objects_key]['geometries']
    arcs = topojson_data['arcs']
    transform = topojson_data.get('transform', {'scale': [1, 1], 'translate': [0, 0]})

    duplicates = [g for g in geometries if g['properties'].get('is_duplicate')]
    print(f"📊 Found {len(duplicates)} duplicates to transform")

    if not duplicates:
        print("⚠️  No duplicates found! Run 03_Process_Zip_Selection.py first")
        return topojson_data

    print("🔄 Decoding arcs...")
    decoded_arcs = [decode_arc(arc, transform) for arc in arcs]

    # Calculate source bounds from all duplicate ZIPs in original position
    print("📐 Calculating source bounds...")
    all_coords = []

    def collect_coords(rings):
        for ring in rings:
            for arc_idx in ring:
                coords = decoded_arcs[~arc_idx][::-1] if arc_idx < 0 else decoded_arcs[arc_idx]
                all_coords.extend(coords)

    for geom in duplicates:
        if geom['type'] == 'Polygon':
            collect_coords(geom['arcs'])
        elif geom['type'] == 'MultiPolygon':
            for rings in geom['arcs']:
                collect_coords(rings)

    source_bounds = get_bounds_from_coordinates(all_coords)
    target_bounds = config['targetBounds']
    scale_factor  = config.get('scaleFactor', 1.0)
    anchor_corner = config.get('anchorCorner', 'bottom-left')

    print(f"📍 Source bounds: {source_bounds}")
    print(f"🎯 Target bounds: {target_bounds}")
    print(f"🔍 Scale factor:  {scale_factor}x")
    print(f"📌 Anchor corner: {anchor_corner}")

    # Transform each duplicate's arcs
    print("✨ Transforming geometries...")
    new_arcs = list(arcs)

    def transform_rings(rings):
        new_arc_indices = []
        for ring in rings:
            new_ring = []
            for arc_idx in ring:
                if arc_idx < 0:
                    # Encode the arc in its FORWARD (natural) direction and mark it
                    # as reversed with a negative index.
                    #
                    # The old code did: encode(reversed_coords) then store as ~idx
                    # The decoder then reverses again → double-inversion → wrong direction.
                    # Two arcs that should share an endpoint end up pointing at completely
                    # different locations, and the renderer bridges the gap with a straight
                    # diagonal line across the inset polygon.
                    #
                    # Correct approach: encode forward, let the negative index tell the
                    # decoder to reverse exactly once.
                    coords = decoded_arcs[~arc_idx]           # forward direction
                    transformed_coords = transform_coordinates(
                        coords, source_bounds, target_bounds, scale_factor, anchor_corner
                    )
                    new_arc = encode_arc(transformed_coords, transform)
                    new_arc_idx = len(new_arcs)
                    new_arcs.append(new_arc)
                    new_ring.append(~new_arc_idx)             # negative = reversed when read
                else:
                    coords = decoded_arcs[arc_idx]
                    transformed_coords = transform_coordinates(
                        coords, source_bounds, target_bounds, scale_factor, anchor_corner
                    )
                    new_arc = encode_arc(transformed_coords, transform)
                    new_arc_idx = len(new_arcs)
                    new_arcs.append(new_arc)
                    new_ring.append(new_arc_idx)
            new_arc_indices.append(new_ring)
        return new_arc_indices

    for geom in duplicates:
        if geom['type'] == 'Polygon':
            geom['arcs'] = transform_rings(geom['arcs'])
        elif geom['type'] == 'MultiPolygon':
            geom['arcs'] = [transform_rings(rings) for rings in geom['arcs']]
        else:
            print(f"⚠️  Skipping unsupported type: {geom['type']}")

    topojson_data['arcs'] = new_arcs
    print(f"✓ Transformed {len(duplicates)} duplicate ZIPs")

    return topojson_data


def main():
    print("="*60)
    print("Transform Duplicate Geometries")
    print("="*60)

    print("\n📂 Loading configuration...")
    config = load_config()
    if not config:
        return

    print(f"\n📂 Loading TopoJSON: {INPUT_FILE}")
    input_path = Path(INPUT_FILE)
    if not input_path.exists():
        print(f"❌ File not found: {INPUT_FILE}")
        print("Run 03_Process_Zip_Selection.py first")
        return

    with open(input_path, 'r') as f:
        topojson_data = json.load(f)

    print("\n🔄 Transforming geometries...")
    transformed_data = transform_topojson(topojson_data, config)

    output_path = Path(OUTPUT_FILE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        json.dump(transformed_data, f, indent=2)

    print(f"\n💾 Saved: {output_path}")
    print(f"📦 File size: {output_path.stat().st_size / 1024:.1f} KB")

    if AUTO_PREVIEW:
        print("\n🌐 Opening preview...")
        try:
            subprocess.run([sys.executable, "View_Topojson.py", str(output_path)])
        except Exception as e:
            print(f"⚠️  Could not auto-preview: {e}")

    print("\n" + "="*60)
    print("✓ TRANSFORMATION COMPLETE!")
    print("="*60)
    print(f"\n✓ Duplicates moved and scaled {config.get('scaleFactor', 1.0)}x")
    print(f"✓ Anchor corner: {config.get('anchorCorner', 'bottom-left')}")
    print(f"✓ Ready for Script 06!")


if __name__ == "__main__":
    main()