"""
MCP Server for querying crop classification TIF images.

This server provides tools to analyze TIF images from crop classification models
where each pixel represents a 30m x 30m area and contains a class value (0-12).
"""

import rasterio
import numpy as np
from pathlib import Path
from typing import Literal, Optional
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("skyterra-tif-mcp")

# Global state to store loaded images
loaded_images = {}


@mcp.tool()
def load_tif_image(file_path: str, image_id: str = "default") -> str:
    """
    Load a crop classification TIF image for analysis.

    Args:
        file_path: Path to the TIF file
        image_id: Identifier for this image (default: "default")

    Returns:
        Summary of the loaded image including dimensions and class range
    """
    try:
        path = Path(file_path).expanduser().resolve()
        if not path.exists():
            return f"Error: File not found at {file_path}"

        # Open the TIF file
        with rasterio.open(path) as src:
            # Read the data
            data = src.read(1)  # Read first band

            # Store the data and metadata
            loaded_images[image_id] = {
                "data": data,
                "path": str(path),
                "shape": data.shape,
                "transform": src.transform,
                "crs": src.crs,
                "bounds": src.bounds
            }

        info = loaded_images[image_id]
        height, width = info["shape"]
        unique_classes = np.unique(info["data"])

        return (
            f"Successfully loaded image '{image_id}' from {path.name}\n"
            f"Dimensions: {width} x {height} pixels\n"
            f"Total area: ~{(width * height * 900) / 1_000_000:.2f} km² "
            f"({width * height * 900 / 10_000:.2f} hectares)\n"
            f"Classes found: {list(unique_classes)}\n"
            f"Valid class range: 0-12"
        )

    except Exception as e:
        return f"Error loading image: {str(e)}"


@mcp.tool()
def query_area_class(
    area: Literal["center", "top-left", "top-right", "bottom-left", "bottom-right",
                  "top-edge", "bottom-edge", "left-edge", "right-edge", "entire"],
    image_id: str = "default",
    sample_size: int = 100
) -> str:
    """
    Query which crop classes are present in a general area of the image.

    Args:
        area: General area to query (e.g., "center", "top-left", "bottom-edge")
        image_id: Identifier of the loaded image (default: "default")
        sample_size: Number of pixels to sample from the area (default: 100)

    Returns:
        Summary of classes found in that area with counts and percentages
    """
    if image_id not in loaded_images:
        return f"Error: No image loaded with id '{image_id}'. Load an image first using load_tif_image."

    data = loaded_images[image_id]["data"]
    height, width = data.shape

    # Define area boundaries
    if area == "center":
        y_slice = slice(height // 3, 2 * height // 3)
        x_slice = slice(width // 3, 2 * width // 3)
    elif area == "top-left":
        y_slice = slice(0, height // 3)
        x_slice = slice(0, width // 3)
    elif area == "top-right":
        y_slice = slice(0, height // 3)
        x_slice = slice(2 * width // 3, width)
    elif area == "bottom-left":
        y_slice = slice(2 * height // 3, height)
        x_slice = slice(0, width // 3)
    elif area == "bottom-right":
        y_slice = slice(2 * height // 3, height)
        x_slice = slice(2 * width // 3, width)
    elif area == "top-edge":
        y_slice = slice(0, height // 4)
        x_slice = slice(0, width)
    elif area == "bottom-edge":
        y_slice = slice(3 * height // 4, height)
        x_slice = slice(0, width)
    elif area == "left-edge":
        y_slice = slice(0, height)
        x_slice = slice(0, width // 4)
    elif area == "right-edge":
        y_slice = slice(0, height)
        x_slice = slice(3 * width // 4, width)
    elif area == "entire":
        y_slice = slice(0, height)
        x_slice = slice(0, width)
    else:
        return f"Error: Unknown area '{area}'"

    # Extract the region
    region = data[y_slice, x_slice]

    # Sample or use all pixels if region is small
    total_pixels = region.size
    if total_pixels > sample_size:
        # Random sampling
        flat_region = region.flatten()
        sampled_pixels = np.random.choice(flat_region, size=sample_size, replace=False)
    else:
        sampled_pixels = region.flatten()

    # Count classes
    unique, counts = np.unique(sampled_pixels, return_counts=True)
    class_percentages = (counts / len(sampled_pixels)) * 100

    # Build result
    result = f"Classes in {area} area (sampled {len(sampled_pixels)} pixels):\n"
    for cls, count, pct in sorted(zip(unique, counts, class_percentages),
                                   key=lambda x: x[1], reverse=True):
        result += f"  Class {int(cls)}: {count} pixels ({pct:.1f}%)\n"

    # Add dominant class
    dominant_idx = np.argmax(counts)
    result += f"\nDominant class: {int(unique[dominant_idx])} ({class_percentages[dominant_idx]:.1f}%)"

    return result


@mcp.tool()
def calculate_class_area(
    crop_class: int,
    image_id: str = "default",
    unit: Literal["square_meters", "hectares", "square_kilometers"] = "hectares"
) -> str:
    """
    Calculate the approximate area covered by a specific crop class.

    Args:
        crop_class: The crop class number (0-12) to calculate area for
        image_id: Identifier of the loaded image (default: "default")
        unit: Unit for area measurement (default: "hectares")

    Returns:
        Area statistics for the specified class
    """
    if image_id not in loaded_images:
        return f"Error: No image loaded with id '{image_id}'. Load an image first using load_tif_image."

    if crop_class < 0 or crop_class > 12:
        return f"Error: Invalid crop class {crop_class}. Must be between 0 and 12."

    data = loaded_images[image_id]["data"]

    # Count pixels of this class
    class_pixels = np.sum(data == crop_class)
    total_pixels = data.size
    percentage = (class_pixels / total_pixels) * 100

    # Calculate area (each pixel is 30m x 30m = 900 m²)
    area_m2 = class_pixels * 900

    # Convert to requested unit
    if unit == "square_meters":
        area_value = area_m2
        unit_str = "m²"
    elif unit == "hectares":
        area_value = area_m2 / 10_000
        unit_str = "hectares"
    elif unit == "square_kilometers":
        area_value = area_m2 / 1_000_000
        unit_str = "km²"
    else:
        return f"Error: Unknown unit '{unit}'"

    result = (
        f"Crop Class {crop_class} Coverage:\n"
        f"  Pixels: {class_pixels:,} / {total_pixels:,} ({percentage:.2f}%)\n"
        f"  Area: {area_value:,.2f} {unit_str}"
    )

    return result


@mcp.tool()
def get_image_info(image_id: str = "default") -> str:
    """
    Get metadata and statistics about a loaded TIF image.

    Args:
        image_id: Identifier of the loaded image (default: "default")

    Returns:
        Comprehensive information about the image
    """
    if image_id not in loaded_images:
        return f"Error: No image loaded with id '{image_id}'. Load an image first using load_tif_image."

    info = loaded_images[image_id]
    data = info["data"]
    height, width = info["shape"]

    # Calculate statistics
    total_pixels = data.size
    total_area_m2 = total_pixels * 900
    total_area_km2 = total_area_m2 / 1_000_000
    total_area_ha = total_area_m2 / 10_000

    result = (
        f"Image Information for '{image_id}':\n"
        f"  File: {info['path']}\n"
        f"  Dimensions: {width} x {height} pixels\n"
        f"  Total pixels: {total_pixels:,}\n"
        f"  Total area: {total_area_km2:.2f} km² ({total_area_ha:.2f} hectares)\n"
        f"  Pixel resolution: 30m x 30m (900 m² per pixel)\n"
    )

    if info.get("crs"):
        result += f"  Coordinate System: {info['crs']}\n"

    if info.get("bounds"):
        bounds = info["bounds"]
        result += f"  Bounds: ({bounds.left:.4f}, {bounds.bottom:.4f}) to ({bounds.right:.4f}, {bounds.top:.4f})\n"

    return result


@mcp.tool()
def get_class_distribution(image_id: str = "default") -> str:
    """
    Get the distribution of all crop classes in the image.

    Args:
        image_id: Identifier of the loaded image (default: "default")

    Returns:
        Complete breakdown of all classes present in the image
    """
    if image_id not in loaded_images:
        return f"Error: No image loaded with id '{image_id}'. Load an image first using load_tif_image."

    data = loaded_images[image_id]["data"]
    total_pixels = data.size

    # Get class distribution
    unique_classes, counts = np.unique(data, return_counts=True)
    percentages = (counts / total_pixels) * 100

    # Calculate areas in hectares
    areas_ha = (counts * 900) / 10_000

    result = "Crop Class Distribution:\n"
    result += f"{'Class':<8} {'Pixels':<12} {'Percentage':<12} {'Area (ha)':<12}\n"
    result += "-" * 50 + "\n"

    for cls, count, pct, area in sorted(zip(unique_classes, counts, percentages, areas_ha),
                                         key=lambda x: x[1], reverse=True):
        result += f"{int(cls):<8} {count:<12,} {pct:<11.2f}% {area:<12,.2f}\n"

    result += "-" * 50 + "\n"
    result += f"{'Total':<8} {total_pixels:<12,} {100.0:<11.1f}% {(total_pixels * 900 / 10_000):<12,.2f}\n"

    return result


@mcp.tool()
def list_loaded_images() -> str:
    """
    List all currently loaded images.

    Returns:
        List of loaded image IDs and their basic info
    """
    if not loaded_images:
        return "No images currently loaded. Use load_tif_image to load an image."

    result = "Loaded Images:\n"
    for img_id, info in loaded_images.items():
        height, width = info["shape"]
        result += f"  - '{img_id}': {Path(info['path']).name} ({width}x{height} pixels)\n"

    return result


if __name__ == "__main__":
    # Run the MCP server
    mcp.run()
