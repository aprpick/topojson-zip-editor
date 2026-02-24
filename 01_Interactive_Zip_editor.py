"""
Interactive TopoJSON ZIP Editor
Select ZIPs, duplicate and enlarge them to a new location

================================================================================
INPUT/OUTPUT - EDIT THESE
================================================================================
INPUT:  TopoJSON file from Topojson folder
OUTPUT: Modified TopoJSON with duplicated ZIPs saved to Topojson/output/
USAGE:  python interactive_zip_editor.py
================================================================================
"""

# ============================================================================
# CONFIGURATION
# ============================================================================
TOPOJSON_FOLDER ="00_Orginial_Topojson"
SCALE_FACTOR = 3.0  # How much to enlarge duplicated ZIPs
FAKE_ZIP_PREFIX = "9"  # Prefix for fake ZIPs (e.g., 60604 -> 960604)
# ============================================================================

import json
import webbrowser
import tempfile
from pathlib import Path
import shutil

try:
    import topojson as tp
    HAS_TOPOJSON = True
except ImportError:
    HAS_TOPOJSON = False


def find_json_files(folder):
    """Find all .json files in the specified folder"""
    folder_path = Path(folder)
    if not folder_path.exists():
        return []
    return sorted(folder_path.glob("*.json"))


def create_interactive_html(geojson_data, title="ZIP Selector"):
    """Create interactive HTML for selecting and positioning ZIPs"""
    
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>{title}</title>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <link rel="stylesheet" href="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.css" />
    <style>
        body {{ margin: 0; padding: 0; font-family: Arial, sans-serif; }}
        #map {{ height: 100vh; width: 70%; float: left; }}
        #controls {{
            width: 30%;
            height: 100vh;
            float: right;
            background: #f5f5f5;
            padding: 20px;
            box-sizing: border-box;
            overflow-y: auto;
        }}
        .selected {{ background-color: #ff6b6b !important; }}
        .control-section {{
            background: white;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 5px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        button {{
            background: #4CAF50;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 4px;
            cursor: pointer;
            margin: 5px;
            font-size: 14px;
        }}
        button:hover {{ background: #45a049; }}
        button:disabled {{
            background: #cccccc;
            cursor: not-allowed;
        }}
        .danger {{ background: #f44336; }}
        .danger:hover {{ background: #da190b; }}
        #selectedList {{
            max-height: 200px;
            overflow-y: auto;
            border: 1px solid #ddd;
            padding: 10px;
            margin-top: 10px;
            border-radius: 4px;
        }}
        .zip-item {{
            padding: 5px;
            margin: 2px 0;
            background: #e3f2fd;
            border-radius: 3px;
            cursor: pointer;
        }}
        .zip-item:hover {{ background: #bbdefb; }}
        h3 {{ margin-top: 0; color: #333; }}
        .step {{ color: #666; font-size: 13px; margin-bottom: 10px; }}
        #status {{
            padding: 10px;
            margin-top: 10px;
            border-radius: 4px;
            display: none;
        }}
        .info {{ background: #e3f2fd; color: #1976d2; }}
        .success {{ background: #c8e6c9; color: #388e3c; }}
        .error {{ background: #ffcdd2; color: #c62828; }}
    </style>
</head>
<body>
    <div id="map"></div>
    <div id="controls">
        <div class="control-section">
            <h3>📍 Step 1: Select ZIPs</h3>
            <p class="step">Click ZIPs to select. Right-click to mark for removal (shows in orange)</p>
            <div id="selectedList">
                <em>No ZIPs selected</em>
            </div>
            <button onclick="clearSelection()">Clear Selection</button>
        </div>
        
        <div class="control-section">
            <h3>📐 Step 2: Draw Target Box (Optional)</h3>
            <p class="step">Only needed if duplicating ZIPs. Use rectangle tool to mark where enlarged copies go.</p>
            <div id="boxInfo" style="margin-top: 10px; display: none; color: #4CAF50;">
                ✓ Target box drawn
            </div>
        </div>
        
        <div class="control-section">
            <h3>⚙️ Step 3: Configure</h3>
            <label>Anchor Corner:</label>
            <select id="anchorCorner" style="padding: 5px; margin-left: 10px;">
                <option value="top-left">Top-Left</option>
                <option value="top-right">Top-Right</option>
                <option value="bottom-left" selected>Bottom-Left</option>
                <option value="bottom-right">Bottom-Right</option>
            </select>
            <br><br>
            <label>Scale Factor:</label>
            <input type="number" id="scaleFactor" value="{SCALE_FACTOR}" step="0.5" min="1" max="10" 
                   style="width: 60px; padding: 5px; margin-left: 10px;">
            <br><br>
            <label>Fake ZIP Prefix:</label>
            <input type="text" id="zipPrefix" value="{FAKE_ZIP_PREFIX}" maxlength="2"
                   style="width: 40px; padding: 5px; margin-left: 10px;">
            <p class="step" style="margin-top: 10px;">
                Example: 60604 becomes {FAKE_ZIP_PREFIX}60604
            </p>
        </div>
        
        <div class="control-section">
            <h3>💾 Step 4: Save Configuration</h3>
            <p class="step">Saves both duplicate and remove selections to one file</p>
            <button onclick="generateOutput()" id="generateBtn" disabled>
                Save Configuration
            </button>
            <div id="status"></div>
        </div>
        
        <div class="control-section" style="background: #fff3e0;">
            <h3>ℹ️ Instructions</h3>
            <ol style="padding-left: 20px; font-size: 13px;">
                <li><strong>Left-click</strong> ZIPs to duplicate (red)</li>
                <li><strong>Right-click</strong> ZIPs to remove (orange)</li>
                <li>If duplicating: draw target box with rectangle tool</li>
                <li>Adjust settings if needed</li>
                <li>Save configuration (downloads one file)</li>
                <li>Move to 03_Assigned_Topojson/ folder</li>
                <li>Run scripts 03, 05, and/or 06 as needed</li>
            </ol>
        </div>
    </div>
    
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script src="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.js"></script>
    <script>
        var map = L.map('map').setView([41.8781, -87.6298], 11);
        
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '© OpenStreetMap contributors'
        }}).addTo(map);
        
        var geojsonData = {json.dumps(geojson_data)};
        var duplicateZips = [];
        var removeZips = [];
        var targetBox = null;
        var drawnItems = new L.FeatureGroup();
        map.addLayer(drawnItems);
        
        function style(feature) {{
            return {{
                fillColor: '#3388ff',
                weight: 2,
                opacity: 1,
                color: 'white',
                fillOpacity: 0.5
            }};
        }}
        
        function onEachFeature(feature, layer) {{
            var zipCode = feature.properties.zip;
            
            // Left click - toggle duplicate
            layer.on('click', function(e) {{
                L.DomEvent.stopPropagation(e);
                toggleDuplicate(zipCode, layer);
            }});
            
            // Right click - toggle remove
            layer.on('contextmenu', function(e) {{
                L.DomEvent.stopPropagation(e);
                L.DomEvent.preventDefault(e);
                toggleRemove(zipCode, layer);
            }});
            
            layer.bindTooltip('ZIP: ' + zipCode, {{
                permanent: false,
                direction: 'center'
            }});
        }}
        
        function toggleDuplicate(zipCode, layer) {{
            // Remove from remove list if present
            var removeIdx = removeZips.indexOf(zipCode);
            if (removeIdx > -1) {{
                removeZips.splice(removeIdx, 1);
            }}
            
            // Toggle in duplicate list
            var dupIdx = duplicateZips.indexOf(zipCode);
            if (dupIdx > -1) {{
                duplicateZips.splice(dupIdx, 1);
                layer.setStyle(style(layer.feature));
            }} else {{
                duplicateZips.push(zipCode);
                layer.setStyle({{
                    fillColor: '#ff6b6b',
                    fillOpacity: 0.7,
                    weight: 3
                }});
            }}
            updateSelectedList();
            checkGenerateReady();
        }}
        
        function toggleRemove(zipCode, layer) {{
            // Remove from duplicate list if present
            var dupIdx = duplicateZips.indexOf(zipCode);
            if (dupIdx > -1) {{
                duplicateZips.splice(dupIdx, 1);
            }}
            
            // Toggle in remove list
            var removeIdx = removeZips.indexOf(zipCode);
            if (removeIdx > -1) {{
                removeZips.splice(removeIdx, 1);
                layer.setStyle(style(layer.feature));
            }} else {{
                removeZips.push(zipCode);
                layer.setStyle({{
                    fillColor: '#ff9800',
                    fillOpacity: 0.7,
                    weight: 3
                }});
            }}
            updateSelectedList();
            checkGenerateReady();
        }}
        
        function updateSelectedList() {{
            var listDiv = document.getElementById('selectedList');
            if (duplicateZips.length === 0 && removeZips.length === 0) {{
                listDiv.innerHTML = '<em>No ZIPs selected</em>';
            }} else {{
                var html = '';
                if (duplicateZips.length > 0) {{
                    html += '<strong style="color: #ff6b6b;">Duplicate:</strong><br>';
                    html += duplicateZips.map(zip => 
                        `<div class="zip-item" style="background: #ffebee;">${{zip}}</div>`
                    ).join('');
                }}
                if (removeZips.length > 0) {{
                    if (duplicateZips.length > 0) html += '<br>';
                    html += '<strong style="color: #ff9800;">Remove:</strong><br>';
                    html += removeZips.map(zip => 
                        `<div class="zip-item" style="background: #fff3e0;">${{zip}}</div>`
                    ).join('');
                }}
                listDiv.innerHTML = html;
            }}
        }}
        
        function clearSelection() {{
            duplicateZips = [];
            removeZips = [];
            geojsonLayer.eachLayer(function(layer) {{
                layer.setStyle(style(layer.feature));
            }});
            updateSelectedList();
            checkGenerateReady();
        }}
        
        var geojsonLayer = L.geoJSON(geojsonData, {{
            style: style,
            onEachFeature: onEachFeature
        }}).addTo(map);
        
        map.fitBounds(geojsonLayer.getBounds());
        
        // Drawing controls - enable by default
        var drawControl = new L.Control.Draw({{
            draw: {{
                rectangle: {{
                    shapeOptions: {{
                        color: '#ff6b6b',
                        weight: 3
                    }}
                }},
                polygon: false,
                circle: false,
                marker: false,
                polyline: false,
                circlemarker: false
            }},
            edit: false
        }});
        
        // Add controls immediately
        map.addControl(drawControl);
        
        map.on('draw:created', function(e) {{
            drawnItems.clearLayers();
            var layer = e.layer;
            drawnItems.addLayer(layer);
            targetBox = layer.getBounds();
            document.getElementById('boxInfo').style.display = 'block';
            checkGenerateReady();
        }});
        
        map.on('draw:deleted', function(e) {{
            targetBox = null;
            document.getElementById('boxInfo').style.display = 'none';
            checkGenerateReady();
        }});
        
        function checkGenerateReady() {{
            var ready = duplicateZips.length > 0 || removeZips.length > 0;
            document.getElementById('generateBtn').disabled = !ready;
        }}
        
        function showStatus(message, type) {{
            var status = document.getElementById('status');
            status.textContent = message;
            status.className = type;
            status.style.display = 'block';
        }}
        
        function generateOutput() {{
            var config = {{
                duplicateZips: duplicateZips,
                removeZips: removeZips
            }};
            
            // Add duplicate-specific config if applicable
            if (duplicateZips.length > 0 && targetBox) {{
                var scaleFactor = parseFloat(document.getElementById('scaleFactor').value);
                var zipPrefix = document.getElementById('zipPrefix').value;
                var anchorCorner = document.getElementById('anchorCorner').value;
                
                config.targetBounds = {{
                    north: targetBox.getNorth(),
                    south: targetBox.getSouth(),
                    east: targetBox.getEast(),
                    west: targetBox.getWest()
                }};
                config.scaleFactor = scaleFactor;
                config.zipPrefix = zipPrefix;
                config.anchorCorner = anchorCorner;
            }}
            
            // Save configuration to localStorage for Python to read
            localStorage.setItem('zipEditorConfig', JSON.stringify(config));
            
            showStatus('Configuration saved! Check console for next steps.', 'success');
            console.log('='.repeat(60));
            console.log('CONFIGURATION SAVED:');
            console.log(JSON.stringify(config, null, 2));
            console.log('='.repeat(60));
            console.log('Copy the configuration above and run:');
            console.log('python process_zip_selection.py');
            
            // Download config as JSON
            var dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(config, null, 2));
            var downloadAnchor = document.createElement('a');
            downloadAnchor.setAttribute("href", dataStr);
            downloadAnchor.setAttribute("download", "zip_selection_config.json");
            document.body.appendChild(downloadAnchor);
            downloadAnchor.click();
            downloadAnchor.remove();
            
            showStatus('Configuration downloaded! Move it to Edited_Topojson/ folder, then run: python process_zip_selection.py', 'success');
        }}
    </script>
</body>
</html>
"""
    return html


def main():
    # Find TopoJSON files
    json_files = find_json_files(TOPOJSON_FOLDER)
    
    if not json_files:
        print(f"❌ No .json files found in '{TOPOJSON_FOLDER}' folder")
        return
    
    # Select file
    if len(json_files) == 1:
        file_path = json_files[0]
    else:
        print("\nAvailable files:")
        for i, f in enumerate(json_files, 1):
            print(f"  {i}. {f.name}")
        choice = int(input(f"Select file (1-{len(json_files)}): ")) - 1
        file_path = json_files[choice]
    
    print(f"📂 Loading: {file_path.name}")
    
    # Load and convert TopoJSON
    with open(file_path, 'r') as f:
        topojson_data = json.load(f)
    
    
    # Convert to GeoJSON for visualization
    objects_list = list(topojson_data.get('objects', {}).keys())
    if HAS_TOPOJSON and objects_list:
        topo = tp.Topology(topojson_data, object_name=objects_list[0])
        geojson_output = topo.to_geojson()
        geojson_data = json.loads(geojson_output) if isinstance(geojson_output, str) else geojson_output
    else:
        print("⚠️  topojson library not available, using basic conversion")
        # Basic conversion would go here
        return
    
    # Create interactive HTML
    html_content = create_interactive_html(geojson_data, "ZIP Code Editor")
    
    # Save and open
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8')
    temp_file.write(html_content)
    temp_file.close()
    
    print(f"\n🌐 Opening interactive editor...")
    webbrowser.open('file://' + temp_file.name)
    
    print("\n" + "="*60)
    print("INSTRUCTIONS:")
    print("  1. Select ZIPs by clicking on them (they turn red)")
    print("  2. Enable drawing and draw a box for target location")
    print("  3. Click 'Generate' to download configuration")
    print("  4. Run: python process_zip_selection.py")
    print("="*60)


if __name__ == "__main__":
    main()