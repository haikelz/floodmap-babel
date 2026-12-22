"""Raster helpers on a lon/lat grid: rasterizing polygons, sampling DEM and water tiles, and writing map overlays."""

import math
from dataclasses import dataclass

import numpy as np
import tifffile
from PIL import Image, ImageDraw
from scipy import ndimage


@dataclass
class Grid:
    west: float
    north: float
    res_x: float
    res_y: float
    width: int
    height: int

    @property
    def east(self):
        return self.west + self.width * self.res_x

    @property
    def south(self):
        return self.north - self.height * self.res_y

    def lons(self):
        return self.west + (np.arange(self.width) + 0.5) * self.res_x

    def lats(self):
        return self.north - (np.arange(self.height) + 0.5) * self.res_y

    def pixel_ha(self):
        """Area of one pixel per row, in hectares."""
        return (self.res_x * 111_320) * (self.res_y * 110_574) * np.cos(np.radians(self.lats())) / 1e4

    def bounds(self):
        return [self.west, self.south, self.east, self.north]


def read_geotiff(path) -> tuple[np.ndarray, Grid]:
    with tifffile.TiffFile(path) as t:
        page = t.pages[0]
        tie = page.tags["ModelTiepointTag"].value
        scale = page.tags["ModelPixelScaleTag"].value
        a = page.asarray()
    return a, Grid(tie[3], tie[4], scale[0], scale[1], a.shape[1], a.shape[0])


def rasterize(grid: Grid, features: list[tuple[int, list]]) -> np.ndarray:
    """Burns polygon rings into an int32 label raster. Larger polygons first, so enclaves stay on top."""
    img = Image.new("I", (grid.width, grid.height), 0)
    draw = ImageDraw.Draw(img)
    to_px = lambda x, y: ((x - grid.west) / grid.res_x, (grid.north - y) / grid.res_y)

    def area(rings):
        r = rings[0]
        return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:])))

    for value, rings in sorted(features, key=lambda f: -area(f[1])):
        for ring in rings:
            if len(ring) >= 3:
                draw.polygon([to_px(x, y) for x, y in ring], fill=value)
    return np.array(img, dtype=np.int32)


def sample_tiles(paths, grid: Grid, nodata=np.nan) -> np.ndarray:
    """Nearest-neighbour samples of 1-degree GeoTIFF tiles at the grid's pixel centres."""
    out = np.full((grid.height, grid.width), nodata, dtype=np.float32)
    lons, lats = grid.lons(), grid.lats()
    for p in paths:
        a, g = read_geotiff(p)
        cols = np.floor((lons - g.west) / g.res_x).astype(int)
        rows = np.floor((g.north - lats) / g.res_y).astype(int)
        cin = (cols >= 0) & (cols < g.width)
        rin = (rows >= 0) & (rows < g.height)
        if cin.any() and rin.any():
            out[np.ix_(rin, cin)] = a[np.ix_(rows[rin], cols[cin])]
    return out


def read_window(path, grid: Grid, factor: int) -> np.ndarray:
    """Reads the part of a large tiled GeoTIFF under the grid and max-pools it by `factor` pixels."""
    import zarr

    with tifffile.TiffFile(path) as t:
        page = t.pages[0]
        tie = page.tags["ModelTiepointTag"].value
        scale = page.tags["ModelPixelScaleTag"].value
        z = zarr.open(page.aszarr(), mode="r")
        c0 = round((grid.west - tie[3]) / scale[0])
        r0 = round((tie[4] - grid.north) / scale[1])
        a = np.asarray(z[r0 : r0 + grid.height * factor, c0 : c0 + grid.width * factor])
    return a.reshape(grid.height, factor, grid.width, factor).max(axis=(1, 3))


def connected_to_sea(mask: np.ndarray, land: np.ndarray) -> np.ndarray:
    """Pixels of `mask` that connect to the sea (non-land) through other `mask` pixels."""
    labels, _ = ndimage.label(mask | ~land, structure=np.ones((3, 3)))
    sea_labels = np.unique(labels[~land])
    return mask & np.isin(labels, sea_labels[sea_labels > 0])


def isolated_from_sea(mask: np.ndarray, land: np.ndarray, min_px: int) -> tuple[np.ndarray, np.ndarray]:
    """Connected blobs of `mask` that do not touch the sea and have at least `min_px` pixels."""
    labels, n = ndimage.label(mask, structure=np.ones((3, 3)))
    touching = np.unique(labels[ndimage.binary_dilation(~land) & mask])
    sizes = ndimage.sum(np.ones_like(labels), labels, index=np.arange(n + 1))
    keep = (sizes >= min_px) & ~np.isin(np.arange(n + 1), touching)
    keep[0] = False
    return keep[labels], labels * keep[labels]


def to_mercator_rows(a: np.ndarray, grid: Grid) -> np.ndarray:
    """Resamples rows so they are evenly spaced in Web Mercator, which MapLibre image sources expect."""
    merc = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    y0, y1 = merc(grid.north), merc(grid.south)
    ys = y0 + (np.arange(a.shape[0]) + 0.5) * (y1 - y0) / a.shape[0]
    lats = np.degrees(2 * np.arctan(np.exp(ys)) - math.pi / 2)
    rows = np.clip(np.floor((grid.north - lats) / grid.res_y).astype(int), 0, a.shape[0] - 1)
    return a[rows]


def write_png(path, classes: np.ndarray, grid: Grid, palette: dict[int, str]):
    """Writes a class raster as an RGBA PNG; classes missing from the palette are transparent."""
    rgba = np.zeros(classes.shape + (4,), dtype=np.uint8)
    for value, hex_color in palette.items():
        c = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)] + [255]
        rgba[classes == value] = c
    Image.fromarray(to_mercator_rows(rgba, grid), "RGBA").save(path, optimize=True)
