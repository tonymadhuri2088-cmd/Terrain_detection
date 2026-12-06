"""Digital Terrain Model from ground points + GeoTIFF export."""
import numpy as np
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator

def build_dtm(ground_xyz, cell=1.0, bounds=None):
    x0, y0, x1, y1 = bounds if bounds else (*ground_xyz[:, :2].min(0), *ground_xyz[:, :2].max(0))
    xs, ys = np.arange(x0 + cell / 2, x1, cell), np.arange(y0 + cell / 2, y1, cell)
    gx, gy = np.meshgrid(xs, ys)
    lin = LinearNDInterpolator(ground_xyz[:, :2], ground_xyz[:, 2])(gx, gy)   # TIN-style
    nn = NearestNDInterpolator(ground_xyz[:, :2], ground_xyz[:, 2])(gx, gy)  # edge fill
    return np.where(np.isnan(lin), nn, lin), (x0, y0, cell)

def save_geotiff(path, dtm, origin, crs=None):
    import rasterio
    from rasterio.transform import from_origin
    x0, y0, cell = origin
    # rasters are stored top-down, our grid rows go bottom-up -> flip
    with rasterio.open(path, "w", driver="GTiff", height=dtm.shape[0], width=dtm.shape[1],
                       count=1, dtype="float32", crs=crs,
                       transform=from_origin(x0, y0 + dtm.shape[0] * cell, cell, cell)) as dst:
        dst.write(np.flipud(dtm).astype("float32"), 1)
