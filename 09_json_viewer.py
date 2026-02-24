"""
View Trimmed TopoJSON
Opens 06_Trimmed_Topojson/*.json in browser for visual verification

================================================================================
INPUT
================================================================================
INPUT:  06_Trimmed_Topojson/*.json
================================================================================
"""

INPUT_FOLDER = "08_Trimmed_Topojson"

import json
import webbrowser
import tempfile
from pathlib import Path


def load_topojson():
    folder = Path(INPUT_FOLDER)
    if not folder.exists():
        print(f"❌ Folder not found: {INPUT_FOLDER}")
        return None, None

    json_files = [f for f in folder.glob("*.json") if f.is_file()]
    if not json_files:
        print(f"❌ No JSON files found in {INPUT_FOLDER}")
        return None, None

    if len(json_files) > 1:
        print(f"⚠️  Multiple files found, using: {json_files[0].name}")

    path = json_files[0]
    print(f"📂 Loading: {path}")
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f), path.name


def create_html(topojson_data, filename):
    # Summarise objects for the info panel
    summary = []
    for obj_name, obj_data in topojson_data.get('objects', {}).items():
        geoms = obj_data.get('geometries', [])
        originals  = [g for g in geoms if not g.get('properties', {}).get('is_duplicate')]
        duplicates = [g for g in geoms if g.get('properties', {}).get('is_duplicate')]
        connectors = [g for g in geoms if g.get('properties', {}).get('is_connector')]
        summary.append({
            'name': obj_name,
            'total': len(geoms),
            'originals': len(originals),
            'duplicates': len(duplicates),
            'connectors': len(connectors),
        })

    topojson_json = json.dumps(topojson_data)
    summary_json  = json.dumps(summary)

    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>TopoJSON Viewer - {filename}</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.8.5/d3.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/topojson/3.0.2/topojson.min.js"></script>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: 'Segoe UI', sans-serif; background: #1a1a2e; color: #eee; display: flex; flex-direction: column; height: 100vh; }}
        header {{ background: #16213e; padding: 12px 20px; display: flex; align-items: center; gap: 16px; border-bottom: 1px solid #0f3460; }}
        header h1 {{ font-size: 16px; font-weight: 600; color: #e94560; }}
        header span {{ font-size: 13px; color: #aaa; }}
        #main {{ display: flex; flex: 1; overflow: hidden; }}
        #map-container {{ flex: 1; position: relative; }}
        svg {{ width: 100%; height: 100%; }}
        .zip-polygon {{ fill: #0f3460; stroke: #e94560; stroke-width: 0.5; transition: fill 0.15s; cursor: pointer; }}
        .zip-polygon:hover {{ fill: #e94560; }}
        .zip-duplicate {{ fill: #1a472a; stroke: #52b788; stroke-width: 1; }}
        .zip-duplicate:hover {{ fill: #52b788; }}
        .connector {{ stroke: #ffd60a; stroke-width: 1.5; fill: none; stroke-dasharray: 6,3; }}
        #panel {{ width: 260px; background: #16213e; border-left: 1px solid #0f3460; padding: 16px; overflow-y: auto; font-size: 13px; }}
        #panel h2 {{ font-size: 14px; color: #e94560; margin-bottom: 12px; }}
        .obj-block {{ margin-bottom: 16px; padding: 10px; background: #0f3460; border-radius: 6px; }}
        .obj-name {{ font-weight: 700; color: #ffd60a; margin-bottom: 6px; }}
        .obj-row {{ display: flex; justify-content: space-between; color: #ccc; margin-top: 3px; }}
        .obj-row span:last-child {{ color: #fff; font-weight: 600; }}
        #tooltip {{ position: absolute; background: rgba(0,0,0,0.85); color: #fff; padding: 6px 10px; border-radius: 4px; font-size: 12px; pointer-events: none; display: none; border: 1px solid #e94560; }}
        .legend {{ display: flex; gap: 16px; align-items: center; }}
        .legend-item {{ display: flex; align-items: center; gap: 5px; font-size: 12px; color: #aaa; }}
        .legend-box {{ width: 14px; height: 14px; border-radius: 2px; }}
    </style>
</head>
<body>
<header>
    <h1>TopoJSON Viewer</h1>
    <span>{filename}</span>
    <div class="legend" style="margin-left:auto">
        <div class="legend-item"><div class="legend-box" style="background:#0f3460;border:1px solid #e94560"></div>Original ZIPs</div>
        <div class="legend-item"><div class="legend-box" style="background:#1a472a;border:1px solid #52b788"></div>Inset ZIPs</div>
        <div class="legend-item"><div class="legend-box" style="background:#ffd60a;width:20px;height:3px;border-radius:2px"></div>Connector</div>
    </div>
</header>
<div id="main">
    <div id="map-container">
        <svg id="map"></svg>
        <div id="tooltip"></div>
    </div>
    <div id="panel">
        <h2>File Structure</h2>
        <div id="summary"></div>
    </div>
</div>

<script>
const topoData = {topojson_json};
const summary  = {summary_json};

// ── Summary panel ──────────────────────────────────────────
const panel = document.getElementById('summary');
summary.forEach(obj => {{
    const block = document.createElement('div');
    block.className = 'obj-block';
    let rows = `<div class="obj-name">${{obj.name}}</div>
        <div class="obj-row"><span>Total geometries</span><span>${{obj.total}}</span></div>`;
    if (obj.originals)  rows += `<div class="obj-row"><span>Original ZIPs</span><span>${{obj.originals}}</span></div>`;
    if (obj.duplicates) rows += `<div class="obj-row"><span>Inset ZIPs</span><span>${{obj.duplicates}}</span></div>`;
    if (obj.connectors) rows += `<div class="obj-row"><span>Connector lines</span><span>${{obj.connectors}}</span></div>`;
    block.innerHTML = rows;
    panel.appendChild(block);
}});

// ── Map render ────────────────────────────────────────────
const svg     = d3.select('#map');
const tooltip = document.getElementById('tooltip');
const g       = svg.append('g');

const objKeys = Object.keys(topoData.objects);
const mainKey = objKeys.find(k => k !== 'connectors') || objKeys[0];

// Collect all features to fit projection
const allFeatures = [];
objKeys.forEach(key => {{
    const fc = topojson.feature(topoData, topoData.objects[key]);
    if (fc.features) allFeatures.push(...fc.features);
    else if (fc.geometries) allFeatures.push(...fc.geometries);
}});

const projection = d3.geoMercator().fitSize(
    [document.getElementById('map-container').offsetWidth, window.innerHeight - 48],
    {{ type: 'FeatureCollection', features: allFeatures }}
);
const path = d3.geoPath().projection(projection);

// Draw main ZIP polygons
const mainFC = topojson.feature(topoData, topoData.objects[mainKey]);
g.selectAll('.zip-polygon')
    .data(mainFC.features)
    .enter().append('path')
    .attr('class', d => d.properties.is_duplicate ? 'zip-polygon zip-duplicate' : 'zip-polygon')
    .attr('d', path)
    .on('mousemove', (event, d) => {{
        tooltip.style.display = 'block';
        tooltip.style.left = (event.offsetX + 12) + 'px';
        tooltip.style.top  = (event.offsetY - 10) + 'px';
        const zip  = d.properties.zip || '?';
        const orig = d.properties.original_zip ? ` (copy of ${{d.properties.original_zip}})` : '';
        tooltip.textContent = `ZIP: ${{zip}}${{orig}}`;
    }})
    .on('mouseleave', () => {{ tooltip.style.display = 'none'; }});

// Draw connector lines
if (topoData.objects.connectors) {{
    const connFC = topojson.feature(topoData, topoData.objects.connectors);
    g.selectAll('.connector')
        .data(connFC.features)
        .enter().append('path')
        .attr('class', 'connector')
        .attr('d', path);
}}

// Zoom & pan
svg.call(d3.zoom().scaleExtent([0.5, 20]).on('zoom', e => g.attr('transform', e.transform)));
</script>
</body>
</html>"""
    return html


def main():
    print("="*60)
    print("View Trimmed TopoJSON")
    print("="*60)

    topojson_data, filename = load_topojson()
    if not topojson_data:
        return

    html = create_html(topojson_data, filename)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False,
                                     encoding='utf-8') as f:
        f.write(html)
        tmp_path = f.name

    print(f"🌐 Opening in browser...")
    webbrowser.open(f"file:///{tmp_path}")
    print("✓ Done! Use scroll to zoom, drag to pan.")


if __name__ == "__main__":
    main()