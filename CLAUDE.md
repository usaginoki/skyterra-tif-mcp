# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a FastMCP server that provides tools for LLM agents to query and analyze crop classification TIF images. The images are outputs from crop-classification models where each pixel represents a 30m x 30m area and contains a class value (0-12).

## Development Commands

```bash
# Install dependencies
uv sync

# Run the MCP server
uv run python main.py

# Check Python syntax
python -m py_compile main.py
```

## Architecture

**Single-file MCP server** (`main.py`):
- All MCP tools are defined as `@mcp.tool()` decorated functions
- Global `loaded_images` dictionary stores TIF data in memory (keyed by image_id)
- Each loaded image stores: numpy array data, metadata (shape, transform, CRS, bounds), and file path

**Core workflow**:
1. Load TIF with `load_tif_image()` → stores in `loaded_images` dict
2. Query tools access data via `image_id` parameter (default: "default")
3. All area calculations assume 30m x 30m pixel resolution (900 m² per pixel)

**Tool categories**:
- **Loading**: `load_tif_image`, `list_loaded_images`
- **Querying**: `query_area_class` (supports 9 predefined areas: corners, edges, center, entire)
- **Analysis**: `calculate_class_area`, `get_class_distribution`, `get_image_info`

## Important Implementation Details

**Area definitions in `query_area_class`**:
- Corners: 1/3 of width/height from respective edges
- Edges: 1/4 of width/height from respective edges
- Center: middle 1/3 of both dimensions
- Uses slicing for region extraction: `data[y_slice, x_slice]`

**Sampling strategy**:
- If region > `sample_size` pixels (default: 100), random sampling is used
- Otherwise, all pixels in region are analyzed
- This prevents performance issues with large regions

**Multi-image support**:
- `image_id` parameter allows multiple TIF files to be loaded simultaneously
- Each tool defaults to `image_id="default"` for single-image workflows

## Configuration

The server is configured for Claude Desktop via `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "skyterra-tif": {
      "command": "uv",
      "args": ["--directory", "/path/to/skyterra-tif-mcp", "run", "python", "main.py"]
    }
  }
}
```

Replace `/path/to/skyterra-tif-mcp` with the actual absolute path.

## Dependencies

- **rasterio**: Reads geospatial TIF files (handles CRS, transforms, georeferencing)
- **numpy**: Array operations and statistics
- **fastmcp**: MCP server framework
- **matplotlib, scipy**: Listed in dependencies but not currently used in main.py

## Data Model

Each pixel in TIF images:
- Contains integer class value: 0-12 (crop classification)
- Represents 30m x 30m area = 900 m²
- Area conversions: ×900 → m², ÷10,000 → hectares, ÷1,000,000 → km²
