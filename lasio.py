"""Read / write LAS-LAZ and ISPRS text files, with validation. ASPRS class 2 = ground, 1 = unclassified."""
import numpy as np, laspy


class InputError(ValueError):
    """The input file or point cloud cannot be processed (message says why)."""


def read_las_full(path):
    """Returns dict(xyz, ref, crs_wkt, n_noise_dropped). `ref` is None when the file has no class-2 (ground) points,
    so that evaluation is skipped instead of silently scoring against an empty reference. ASPRS noise classes 7 and 18
    and 'withheld' points are dropped."""
    try:
        las = laspy.read(path)
    except Exception as e:
        raise InputError(f"cannot read '{path}' as LAS/LAZ: {e}") from e
    if len(las.x) == 0:
        raise InputError(f"'{path}' contains no points")
    cls = np.asarray(las.classification)
    ok = ~np.isin(cls, (7, 18))
    if "withheld" in las.point_format.dimension_names:
        ok &= ~np.asarray(las.withheld).astype(bool)
    xyz = np.c_[las.x, las.y, las.z][ok]
    ref = (cls[ok] == 2) if (cls[ok] == 2).any() else None
    wkt = None
    try:
        crs = las.header.parse_crs()
        if crs is not None:
            horiz = crs.sub_crs_list[0] if getattr(crs, "is_compound", False) else crs
            wkt = horiz.to_wkt()
    except Exception:
        wkt = None
    return dict(xyz=xyz, ref=ref, crs_wkt=wkt, n_noise_dropped=int((~ok).sum()))


def read_las(path):
    d = read_las_full(path)
    return d["xyz"], d["ref"]


def write_las(path, xyz, is_ground, crs_wkt=None):
    """Writes x, y, z and classification (2 = ground, 1 = other) only; other attributes are not copied.
    Coordinate resolution is 1 mm when the extent allows it, else 1 cm."""
    xyz = np.asarray(xyz, float)
    span = float(np.ptp(xyz, axis=0).max()) if len(xyz) else 0.0
    scale = 0.001 if span < 2e6 else 0.01
    hdr = laspy.LasHeader(point_format=3, version="1.2")
    hdr.offsets, hdr.scales = (xyz.min(0) if len(xyz) else np.zeros(3)), [scale] * 3
    las = laspy.LasData(hdr)
    las.x, las.y, las.z = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    las.classification = np.where(is_ground, 2, 1).astype(np.uint8)
    if crs_wkt:
        try:
            import pyproj
            hdr.add_crs(pyproj.CRS.from_wkt(crs_wkt))
        except Exception:
            pass
    las.write(path)
    return scale


def validate_las(path, xyz, is_ground, scale):
    """Read the written file back: point count, ground count and coordinates (within one scale unit) must match."""
    back = laspy.read(path)
    assert len(back.x) == len(xyz), f"LAS has {len(back.x)} points, expected {len(xyz)}"
    assert int((np.asarray(back.classification) == 2).sum()) == int(np.sum(is_ground)), "ground count differs after writing"
    err = np.abs(np.c_[back.x, back.y, back.z] - xyz).max() if len(xyz) else 0.0
    assert err <= scale * 1.01, f"coordinate error {err} exceeds LAS scale {scale}"
    return dict(points=len(xyz), ground=int(np.sum(is_ground)), max_coord_error=float(err))


def read_txt(path):
    """ISPRS Filtertest text files.
    4 columns  -> reference file:  X Y Z label   (0 = ground, 1 = non-ground)
    8 columns  -> original file:   X1 Y1 Z1 I1 X2 Y2 Z2 I2  (first & last return of each pulse)
    Returns xyz, is_ground (None when no reference labels are available)."""
    try:
        a = np.loadtxt(path, ndmin=2)
    except Exception as e:
        raise InputError(f"cannot read '{path}' as a numeric text file: {e}") from e
    if a.size == 0:
        raise InputError(f"'{path}' contains no points")
    if a.shape[1] == 4:
        return a[:, :3], a[:, 3] == 0
    if a.shape[1] == 8:
        pts = np.vstack([a[:, 0:3], a[:, 4:7]])
        return np.unique(pts, axis=0), None
    raise InputError(f"unexpected column count {a.shape[1]} in '{path}' (expected 4 or 8)")
