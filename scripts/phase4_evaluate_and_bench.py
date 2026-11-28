"""
Phase 4 — Evaluation & Benchmarking

Usage examples:
  python scripts\phase4_evaluate_and_bench.py --model ai/models/cxr_model_chexpert.pt --test-csv ai/data/real_cohort/test.csv --out results/phase4_metrics.json

This script is intentionally simple and guarded: if no test CSV is found it prints instructions rather than failing silently.
"""
import argparse
import json
import os
import sys
import numpy as np
from sklearn.metrics import roc_auc_score, accuracy_score, precision_score, recall_score

try:
    import torch
except Exception:
    torch = None


def load_test_data(csv_path):
    import pandas as pd
    if not os.path.exists(csv_path):
        return None
    df = pd.read_csv(csv_path)
    if 'label' not in df.columns:
        raise ValueError("test CSV must contain a 'label' column")
    X = df.drop(columns=['label']).values
    y = df['label'].values
    return X, y


def load_model_pt(path):
    if torch is None:
        raise RuntimeError('PyTorch not available in this environment.')
    model = torch.load(path, map_location='cpu')
    model.eval()
    return model


def predict_with_model(model, X):
    import torch
    # If model expects tensors, convert; otherwise try predict_proba-like API
    try:
        with torch.no_grad():
            t = torch.tensor(X, dtype=torch.float32)
            out = model(t)
            if isinstance(out, tuple) or isinstance(out, list):
                out = out[0]
            probs = torch.softmax(out, dim=1).cpu().numpy()
            preds = probs.argmax(axis=1)
            return preds, probs
    except Exception:
        # fallback: try sklearn-style predict/predict_proba
        if hasattr(model, 'predict_proba'):
            probs = model.predict_proba(X)
            preds = probs.argmax(axis=1)
            return preds, probs
        elif hasattr(model, 'predict'):
            preds = model.predict(X)
            probs = None
            return preds, probs
        raise


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--model', default='ai/models/cxr_model_chexpert.pt')
    p.add_argument('--test-csv', default='ai/data/real_cohort/test.csv')
    p.add_argument('--out', default='results/phase4_metrics.json')
    args = p.parse_args()

    if not os.path.exists(args.test_csv):
        print('\nTest dataset not found: {}'.format(args.test_csv))
        print('Please prepare a CSV with features columns and a `label` column at that path.')
        sys.exit(2)

    Xy = load_test_data(args.test_csv)
    if Xy is None:
        print('Failed to load test CSV. Exiting.')
        sys.exit(2)
    X, y = Xy

    model = None
    try:
        model = load_model_pt(args.model)
    except Exception as e:
        print('Could not load model with PyTorch loader: {}'.format(e))
        # Try joblib/sklearn
        try:
            import joblib
            model = joblib.load(args.model)
        except Exception as e2:
            print('Also failed to load as joblib/sklearn model: {}'.format(e2))
            sys.exit(2)

    preds, probs = predict_with_model(model, X)

    metrics = {}
    metrics['accuracy'] = float(accuracy_score(y, preds))
    try:
        if probs is not None and probs.shape[1] == 2:
            # binary - use probability for class 1
            auc = roc_auc_score(y, probs[:, 1])
            metrics['roc_auc'] = float(auc)
    except Exception:
        metrics['roc_auc'] = None
    metrics['precision'] = float(precision_score(y, preds, zero_division=0))
    metrics['recall'] = float(recall_score(y, preds, zero_division=0))

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'w') as f:
        json.dump(metrics, f, indent=2)

    print('Evaluation complete. Metrics written to {}'.format(args.out))
    print(json.dumps(metrics, indent=2))


if __name__ == '__main__':
    main()
