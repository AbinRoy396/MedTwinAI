"""Local research attribution for the exact 28x28 public logistic benchmark."""
import numpy as np
from sklearn.linear_model import LogisticRegression

from ai.research_binary_contract import checked_threshold, binary_score


def decompose(model, x, reference):
    """Signed changes in positive-class log odds from one fixed image."""
    checked_threshold(model.classes_, .5)
    if (type(model) is not LogisticRegression or model.coef_.shape != (1, 784)
            or model.intercept_.shape != (1,) or x.ndim != 2 or x.shape[1] != 784
            or not 1 <= len(x) <= 512 or reference.shape != (1, 784)):
        raise ValueError("Unsupported image explanation contract.")
    for array in (x, reference):
        if array.dtype.kind not in "fiu" or not np.all((0 <= array) & (array <= 1)):
            raise ValueError("Expected finite unit-scale pixels.")
    effects = (x.astype(float)-reference.astype(float))*model.coef_[0]
    base = float(model.decision_function(reference)[0])
    expected = model.decision_function(x)
    residual = np.abs(effects.sum(axis=1)+base-expected)
    if not np.all(residual < 1e-9):
        raise ValueError("Image attribution failed reconstruction.")
    return effects.reshape(-1, 28, 28), base, float(np.max(residual))


def explain_image(adapter, pixels):
    """Calculate a research explanation in memory. Do not persist individual maps."""
    from ai.diseases.models import PneumoniaModel

    if type(adapter) is not PneumoniaModel:
        raise ValueError("Expected the public pneumonia image adapter.")
    if not isinstance(pixels, (list, tuple)) or len(pixels) != 784 or any(
            type(value) not in (int, float) for value in pixels):
        raise ValueError("Expected 784 numeric pixels in row-major order.")
    x = adapter._pixels({"pixels": pixels})
    maps, base, err = decompose(adapter.model, x, np.zeros_like(x))
    quadrants = maps.reshape(2, 14, 2, 14).sum(axis=(1, 3)).ravel()
    labels = ("upper left", "upper right", "lower left", "lower right")
    k = int(np.argmax(abs(quadrants)))
    value = float(quadrants[k])
    if abs(value) < 1e-9:
        text = "No measurable net quadrant contribution."
    else:
        direction = "increases" if value > 0 else "decreases"
        text = (f"The {labels[k]} quadrant {direction} the model log odds by "
                f"{abs(value):.4g} relative to black pixels.")
    score = binary_score(adapter.model.predict_proba(x))
    return dict(model_id=16, method="linear pixel contributions", units="log odds",
                score=score, threshold=adapter.threshold,
                reference="all black", reference_log_odds=base, research_only=True,
                quadrant_changes=dict(zip(labels, quadrants.tolist())), reconstruction_error=err,
                explanation=text + " Research attribution only. Localization and prediction uncertainty are unverified.")
