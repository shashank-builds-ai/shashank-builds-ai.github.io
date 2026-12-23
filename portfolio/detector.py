"""Train the small detector behind the lane toy, then export its weights.

    python -m portfolio.detector /path/to/google-maps-lane-churn-detection

The trace generator, the feature builder and the model recipe all come from
Shashank's lane-churn repository. The toy only sees sideways movement, so the
model here is trained on the eight offset features and leaves out heading,
speed and source. The page runs the exported weights in JavaScript, and
tests/test_detector.py checks both give the same answer.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OFFSET_FEATURES = ["offset_mean", "offset_std", "offset_median", "offset_abs_mean",
                   "offset_max_abs", "offset_p95_abs", "offset_frac_gt_2m", "offset_drift"]


def train(repo: Path) -> dict:
    sys.path.insert(0, str(repo))
    import numpy as np
    from sklearn.metrics import accuracy_score, recall_score
    from sklearn.model_selection import GroupShuffleSplit
    from src.data.synth_traces import generate
    from src.features.trace_features import build_trace_features
    from src.models.churn_classifier import build_models

    traces, _ = generate(n_segments=200, traces_per_segment=8, seed=42)
    table = build_trace_features(traces)
    x, y = table[OFFSET_FEATURES].to_numpy(), table["label"].to_numpy()
    # split by road segment so no segment appears on both sides
    fit, held = next(GroupShuffleSplit(1, test_size=.25, random_state=42).split(x, y, table["segment_id"]))
    model = build_models()["logistic_regression"].fit(x[fit], y[fit])
    said = model.predict(x[held])
    scaler, clf = model.named_steps["scaler"], model.named_steps["clf"]
    probe = held[:6]
    return {
        "features": OFFSET_FEATURES,
        "mean": [round(float(v), 8) for v in scaler.mean_],
        "scale": [round(float(v), 8) for v in scaler.scale_],
        "weights": [round(float(v), 8) for v in clf.coef_[0]],
        "bias": round(float(clf.intercept_[0]), 8),
        "trained_on": int(len(fit)), "tested_on": int(len(held)),
        "recall": round(float(recall_score(y[held], said)), 3),
        "accuracy": round(float(accuracy_score(y[held], said)), 3),
        "probe": [{"offsets": [float(v) for v in traces[traces.trace_id == table.trace_id.iloc[i]].sort_values("point_idx").gnss_offset_m],
                   "p": round(float(model.predict_proba(x[i:i + 1])[0, 1]), 6)} for i in probe],
        "segment_m": 400.0,
    }


if __name__ == "__main__":
    out = train(Path(sys.argv[1]).resolve())
    (HERE / "data" / "detector.json").write_text(json.dumps(out, indent=1) + "\n")
    print({k: out[k] for k in ("trained_on", "tested_on", "recall", "accuracy", "bias")}, dict(zip(out["features"], out["weights"])))
