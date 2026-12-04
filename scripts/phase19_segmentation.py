"""Prepared CT slice transform for synthetic kidney and liver segmentation fixtures.

The input contract is aligned, preconverted HU and mask slices. Patient grouping,
orientation, and label semantics must be validated at cohort intake.
"""
import numpy as np
from PIL import Image


def ct_slice(image, mask, *, task, size=128):
    allowed = {"kidney_tumor": (0, 1, 2, 3), "liver_lesion": (0, 1, 2)}
    if (task not in allowed or type(size) is not int or not 1 <= size <= 256
            or image.ndim != 2 or image.shape != mask.shape
            or not 1 <= image.size <= 1024 * 1024
            or not np.issubdtype(image.dtype, np.number) or np.iscomplexobj(image)
            or not np.issubdtype(mask.dtype, np.integer)):
        raise ValueError("Invalid CT slice contract")
    if not np.isfinite(image).all() or not np.isin(mask, allowed[task]).all():
        raise ValueError("Invalid HU values or task labels")
    scaled = (image.astype(np.float32).clip(-150, 250) + 150) / 400
    hu = Image.fromarray(scaled).resize((size, size), Image.Resampling.BILINEAR)
    labels = Image.fromarray(mask.astype(np.uint8)).resize((size, size), Image.Resampling.NEAREST)
    return np.asarray(hu)[None], np.asarray(labels)


def dice_iou(predicted, truth, label):
    if predicted.shape != truth.shape:
        raise ValueError("Shape mismatch")
    foreground, expected = predicted == label, truth == label
    overlap = np.count_nonzero(foreground & expected)
    total = np.count_nonzero(foreground) + np.count_nonzero(expected)
    return (2 * overlap / total, overlap / (total - overlap)) if total else (None, None)
