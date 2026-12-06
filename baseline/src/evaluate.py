import numpy as np

def metrics(pred_ground, true_ground):
    """Precision/recall/F1 for the ground class, plus the ISPRS error rates:
    type1 = ground points wrongly removed, type2 = object points wrongly kept as ground,
    total = all wrong points / all points."""
    tp = np.sum(pred_ground & true_ground)
    fp = np.sum(pred_ground & ~true_ground)
    fn = np.sum(~pred_ground & true_ground)
    tn = np.sum(~pred_ground & ~true_ground)
    p = tp / max(tp + fp, 1); r = tp / max(tp + fn, 1)
    return dict(precision=p, recall=r, f1=2 * p * r / max(p + r, 1e-9),
                type1=fn / max(tp + fn, 1), type2=fp / max(fp + tn, 1), total=(fp + fn) / max(tp + fp + fn + tn, 1))
