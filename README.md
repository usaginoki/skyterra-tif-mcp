# SkyTerra TIF MCP Server

An MCP (Model Context Protocol) server for querying and analyzing crop classification TIF images. This server enables LLM agents to read and query geospatial TIF files where each pixel represents a classified crop type in a 30m x 30m area.

## Overview

This MCP server provides tools to analyze TIF images from crop classification models where:
- Each pixel contains a class value (0-12) representing a crop type
- Each pixel corresponds to a 30m x 30m area (900 m²)
- The entire image represents classified agricultural land

## Installation

```bash
# Clone the repository
cd skyterra-tif-mcp

# Install dependencies using uv
uv sync
```

## Running the Server

```bash
# Using uv
uv run python main.py

# Or activate the virtual environment first
source .venv/bin/activate  # On Linux/Mac
python main.py
```

## Configuring with Claude Desktop

Add this configuration to your Claude Desktop config file:

**MacOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "skyterra-tif": {
      "command": "uv",
      "args": [
        "--directory",
        "/path/to/skyterra-tif-mcp",
        "run",
        "python",
        "main.py"
      ]
    }
  }
}
```

Replace `/path/to/skyterra-tif-mcp` with the actual path to this directory.

## Available Tools

### 1. `load_tif_image`
Load a crop classification TIF image for analysis.

**Parameters:**
- `file_path` (str): Path to the TIF file
- `image_id` (str, optional): Identifier for this image (default: "default")

**Example:**
```
Load the TIF image at /data/crops/field_2024.tif
```

### 2. `query_area_class`
Query which crop classes are present in a general area of the image.

**Parameters:**
- `area` (str): Area to query - one of:
  - `center`, `top-left`, `top-right`, `bottom-left`, `bottom-right`
  - `top-edge`, `bottom-edge`, `left-edge`, `right-edge`, `entire`
- `image_id` (str, optional): Image identifier (default: "default")
- `sample_size` (int, optional): Number of pixels to sample (default: 100)

**Example:**
```
What crop classes are in the center of the image?
What's growing in the bottom-right corner?
```

### 3. `calculate_class_area`
Calculate the approximate area covered by a specific crop class.

**Parameters:**
- `crop_class` (int): Crop class number (0-12)
- `image_id` (str, optional): Image identifier (default: "default")
- `unit` (str, optional): Unit for measurement - `square_meters`, `hectares`, or `square_kilometers` (default: "hectares")

**Example:**
```
What is the area of crop class 5?
How many hectares of class 8 are there?
```

### 4. `get_image_info`
Get metadata and statistics about a loaded TIF image.

**Parameters:**
- `image_id` (str, optional): Image identifier (default: "default")

**Example:**
```
Show me information about the loaded image
What are the dimensions of the image?
```

### 5. `get_class_distribution`
Get the distribution of all crop classes in the image.

**Parameters:**
- `image_id` (str, optional): Image identifier (default: "default")

**Example:**
```
What's the distribution of all crop classes?
Show me a breakdown of crops in the image
```

### 6. `list_loaded_images`
List all currently loaded images.

**Example:**
```
What images are currently loaded?
```

## Example Usage Workflow

```
User: Load the TIF file at /data/field_map.tif

Agent: [Calls load_tif_image with file_path="/data/field_map.tif"]
Response: Successfully loaded image 'default' from field_map.tif
Dimensions: 1000 x 800 pixels
Total area: ~72.00 km² (7200.00 hectares)
Classes found: [0, 1, 2, 5, 7, 8, 11]

User: What crop classes are in the center?

Agent: [Calls query_area_class with area="center"]
Response: Classes in center area (sampled 100 pixels):
  Class 5: 45 pixels (45.0%)
  Class 7: 32 pixels (32.0%)
  Class 2: 23 pixels (23.0%)

Dominant class: 5 (45.0%)

User: How many hectares of class 5 are there?

Agent: [Calls calculate_class_area with crop_class=5]
Response: Crop Class 5 Coverage:
  Pixels: 285,432 / 800,000 (35.68%)
  Area: 2,568.89 hectares
```

## Technical Details

### Image Processing
- Uses `rasterio` for reading geospatial TIF files
- Uses `numpy` for efficient array operations
- Maintains image data in memory for fast queries
- Supports multiple simultaneously loaded images with different IDs

### Area Calculations
- Each pixel = 30m x 30m = 900 m²
- Supports conversion between square meters, hectares, and square kilometers
- Pixel counts are exact; area calculations are based on nominal 30m resolution

### Coordinate Systems
- Preserves original CRS (Coordinate Reference System) from TIF
- Stores geospatial bounds for reference
- Can handle any projected coordinate system

## Dependencies

- `fastmcp` (>=2.12.4): MCP server framework
- `rasterio` (>=1.4.3): Geospatial raster I/O
- `numpy`: Array operations
- `matplotlib` (>=3.10.7): Plotting support
- `scipy` (>=1.16.2): Scientific computing

## License

See LICENSE file for details.
