"""Digital Terrain Model from ground points + GeoTIFF export and validation."""
import numpy as np
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.spatial import QhullError

NODATA = -9999.0

def _dedupe_xy(p):
    """Merge points with identical XY (mean z): Delaunay triangulation needs unique sites."""
    key = np.round(p[:, :2], 6)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    z = np.bincount(inv, weights=p[:, 2]) / np.bincount(inv)
    return np.c_[uniq, z]

def build_dtm(ground_xyz, cell=1.0, bounds=None, return_info=False):
    """Linear (TIN-style) interpolation of the ground points on a regular grid, nearest-neighbour fill outside the
    convex hull. Falls back to nearest-neighbour only when the points cannot be triangulated (fewer than 3 distinct
    locations, or all collinear). Raises ValueError for an empty point set."""
    ground_xyz = np.asarray(ground_xyz, float)
    if len(ground_xyz) == 0:
        raise ValueError("no ground points: cannot build a DTM")
    p = _dedupe_xy(ground_xyz)
    x0, y0, x1, y1 = bounds if bounds else (*p[:, :2].min(0), *p[:, :2].max(0))
    xs, ys = np.arange(x0 + cell / 2, x1, cell), np.arange(y0 + cell / 2, y1, cell)
    if xs.size == 0: xs = np.array([x0 + cell / 2])
    if ys.size == 0: ys = np.array([y0 + cell / 2])
    gx, gy = np.meshgrid(xs, ys)
    nn = NearestNDInterpolator(p[:, :2], p[:, 2])(gx, gy)
    method = "nearest"
    if len(p) >= 3:
        try:
            lin = LinearNDInterpolator(p[:, :2], p[:, 2])(gx, gy)
            nn = np.where(np.isnan(lin), nn, lin); method = "linear+nearest"
        except QhullError:
            pass
    info = dict(method=method, n_ground=int(len(ground_xyz)), n_unique_sites=int(len(p)))
    return (nn, (x0, y0, cell), info) if return_info else (nn, (x0, y0, cell))

def save_geotiff(path, dtm, origin, crs=None, tags=None):
    """Write the DTM as a float32 GeoTIFF. `crs` may be an EPSG string ('EPSG:26910'), a WKT string or None."""
    import rasterio
    from rasterio.transform import from_origin
    x0, y0, cell = origin
    arr = np.where(np.isfinite(dtm), dtm, NODATA).astype("float32")
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1, dtype="float32",
                       crs=crs, nodata=NODATA, transform=from_origin(x0, y0 + arr.shape[0] * cell, cell, cell),
                       compress="deflate") as dst:
        dst.write(np.flipud(arr), 1)             # rasters are stored top-down, our rows go bottom-up
        dst.update_tags(**{"units": "metres (z as in input)", "cell_size": str(cell), **(tags or {})})

def validate_geotiff(path, expected_shape=None, expected_cell=None, expect_crs=False):
    """Read the file back and check shape, pixel size, nodata, finite values and (optionally) CRS. Returns a dict of facts;
    raises AssertionError on a violated expectation."""
    import rasterio
    with rasterio.open(path) as src:
        a = src.read(1); facts = dict(shape=a.shape, cell=src.res, crs=str(src.crs) if src.crs else None, nodata=src.nodata,
                                      bounds=tuple(src.bounds), finite_fraction=float(np.isfinite(a).mean()), nodata_fraction=float((a == src.nodata).mean()),
                                      zmin=float(a[a != src.nodata].min()) if (a != src.nodata).any() else None)
    if expected_shape is not None: assert a.shape == tuple(expected_shape), f"GeoTIFF shape {a.shape} != {expected_shape}"
    if expected_cell is not None: assert np.allclose(facts["cell"], expected_cell), f"pixel size {facts['cell']} != {expected_cell}"
    if expect_crs: assert facts["crs"], "GeoTIFF has no CRS although one was expected"
    assert facts["finite_fraction"] == 1.0, "GeoTIFF contains NaN/inf"
    return facts
