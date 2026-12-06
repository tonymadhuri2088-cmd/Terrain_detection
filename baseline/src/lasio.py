"""Read / write LAS-LAZ files. ASPRS class 2 = ground, 1 = unclassified."""
import numpy as np, laspy

def read_las(path):
    las = laspy.read(path)
    xyz = np.c_[las.x, las.y, las.z]
    ref = np.asarray(las.classification) == 2 if hasattr(las, "classification") else None
    return xyz, ref

def write_las(path, xyz, is_ground):
    hdr = laspy.LasHeader(point_format=3, version="1.2")
    hdr.offsets, hdr.scales = xyz.min(0), [0.01] * 3
    las = laspy.LasData(hdr)
    las.x, las.y, las.z = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    las.classification = np.where(is_ground, 2, 1).astype(np.uint8)
    las.write(path)


def read_txt(path):
    """ISPRS Filtertest text files.
    4 columns  -> reference file:  X Y Z label   (0 = ground, 1 = non-ground)
    8 columns  -> original file:   X1 Y1 Z1 I1 X2 Y2 Z2 I2  (first & last return of each pulse)
    Returns xyz, is_ground (None when no reference labels are available)."""
    a = np.loadtxt(path, ndmin=2)
    if a.shape[1] == 4:
        return a[:, :3], a[:, 3] == 0
    if a.shape[1] == 8:
        pts = np.vstack([a[:, 0:3], a[:, 4:7]])
        return np.unique(pts, axis=0), None
    raise ValueError(f"unexpected column count {a.shape[1]} in {path}")
