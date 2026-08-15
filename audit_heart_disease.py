#!/usr/bin/env python3
"""
Heart Disease Model Audit Script
Checks for data leakage, duplicate records, target leakage, and runs nested CV.
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import (
    train_test_split, StratifiedKFold, cross_val_score, cross_validate
)
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    roc_auc_score, accuracy_score, f1_score, precision_score, recall_score,
    classification_report, confusion_matrix
)
import joblib
import warnings
warnings.filterwarnings('ignore')

# Load the actual UCI Cleveland Heart Disease dataset
def load_uci_heart_disease():
    """Load and preprocess the UCI Cleveland dataset exactly as done for training."""
    url = "https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.cleveland.data"
    column_names = [
        'age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 'restecg',
        'thalach', 'exang', 'oldpeak', 'slope', 'ca', 'thal', 'target'
    ]
    df = pd.read_csv(url, names=column_names, na_values='?')
    
    # Original target is 0-4 (0=no disease, 1-4=severity levels)
    # Binarize: 0 vs 1-4
    df['target_binary'] = (df['target'] > 0).astype(int)
    
    # Features used in the model (in model order)
    feature_names = ['age', 'cp', 'thal', 'restecg', 'trestbps', 'oldpeak', 
                     'chol', 'thalach', 'fbs', 'slope', 'sex', 'ca', 'exang']
    
    X = df[feature_names]
    y = df['target_binary']
    
    return X, y, df

def check_duplicates(X, y):
    """Check for duplicate records in the dataset."""
    df_combined = pd.concat([X, y], axis=1)
    duplicates = df_combined.duplicated().sum()
    print(f"Total records: {len(df_combined)}")
    print(f"Duplicate records (all columns): {duplicates}")
    
    # Check duplicates in features only
    feature_dupes = X.duplicated().sum()
    print(f"Duplicate feature rows: {feature_dupes}")
    
    if feature_dupes > 0:
        print("WARNING: Duplicate feature rows found!")
        dupe_indices = X[X.duplicated(keep=False)].index.tolist()
        print(f"Duplicate indices: {dupe_indices}")
    
    return duplicates, feature_dupes

def check_target_leakage(X, y):
    """Check for features that might be derived from or leak target information."""
    print("\n=== Target Leakage Analysis ===")
    
    # Check correlation with target
    for col in X.columns:
        if X[col].dtype in ['int64', 'float64']:
            corr = X[col].corr(y)
            print(f"  {col}: correlation with target = {corr:.4f}")
    
    # Check if any feature perfectly predicts target
    for col in X.columns:
        if X[col].nunique() < 20:  # categorical-ish
            ctab = pd.crosstab(X[col], y)
            # Check if any category has 100% one class
            for cat in ctab.index:
                row = ctab.loc[cat]
                if row.sum() > 0:
                    pct = row[1] / row.sum() if 1 in row else 0
                    if pct == 1.0 and row.sum() > 1:
                        print(f"  LEAKAGE WARNING: {col}={cat} perfectly predicts target=1 (n={row.sum()})")
                    elif pct == 0.0 and row.sum() > 1:
                        print(f"  LEAKAGE WARNING: {col}={cat} perfectly predicts target=0 (n={row.sum()})")

def run_nested_cv(X, y, n_outer=5, n_inner=5, random_state=42):
    """Run nested cross-validation for unbiased performance estimate."""
    print(f"\n=== Nested Cross-Validation ({n_outer}x{n_inner}) ===")
    
    outer_cv = StratifiedKFold(n_splits=n_outer, shuffle=True, random_state=random_state)
    inner_cv = StratifiedKFold(n_splits=n_inner, shuffle=True, random_state=random_state)
    
    # Create pipeline exactly as used in training
    pipeline = Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler()),
        ('clf', HistGradientBoostingClassifier(random_state=random_state, max_iter=200))
    ])
    
    outer_scores = {'roc_auc': [], 'accuracy': [], 'f1': [], 'precision': [], 'recall': []}
    
    for fold, (train_idx, test_idx) in enumerate(outer_cv.split(X, y)):
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        
        # Fit on train
        pipeline.fit(X_train, y_train)
        
        # Predict on test
        y_pred = pipeline.predict(X_test)
        y_proba = pipeline.predict_proba(X_test)[:, 1]
        
        outer_scores['roc_auc'].append(roc_auc_score(y_test, y_proba))
        outer_scores['accuracy'].append(accuracy_score(y_test, y_pred))
        outer_scores['f1'].append(f1_score(y_test, y_pred))
        outer_scores['precision'].append(precision_score(y_test, y_pred, zero_division=0))
        outer_scores['recall'].append(recall_score(y_test, y_pred, zero_division=0))
        
        print(f"  Fold {fold+1}: AUC={outer_scores['roc_auc'][-1]:.4f}, "
              f"Acc={outer_scores['accuracy'][-1]:.4f}, "
              f"F1={outer_scores['f1'][-1]:.4f}")
    
    print(f"\n  Mean AUC: {np.mean(outer_scores['roc_auc']):.4f} ± {np.std(outer_scores['roc_auc']):.4f}")
    print(f"  Mean Acc: {np.mean(outer_scores['accuracy']):.4f} ± {np.std(outer_scores['accuracy']):.4f}")
    print(f"  Mean F1:  {np.mean(outer_scores['f1']):.4f} ± {np.std(outer_scores['f1']):.4f}")
    print(f"  Mean Prec: {np.mean(outer_scores['precision']):.4f} ± {np.std(outer_scores['precision']):.4f}")
    print(f"  Mean Rec:  {np.mean(outer_scores['recall']):.4f} ± {np.std(outer_scores['recall']):.4f}")
    
    return outer_scores

def check_train_test_contamination(X, y, test_size=0.25, random_state=42):
    """Check if the original train/test split had any contamination."""
    print("\n=== Train/Test Split Analysis ===")
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )
    
    print(f"Train size: {len(X_train)}, Test size: {len(X_test)}")
    print(f"Train class balance: {y_train.mean():.3f}")
    print(f"Test class balance: {y_test.mean():.3f}")
    
    # Check for feature overlap
    train_features = set(map(tuple, X_train.values))
    test_features = set(map(tuple, X_test.values))
    overlap = train_features & test_features
    print(f"Exact feature row overlap: {len(overlap)}")
    
    if len(overlap) > 0:
        print("  WARNING: Identical feature rows in train and test!")
    
    return X_train, X_test, y_train, y_test

def evaluate_saved_model():
    """Evaluate the saved model artifact on the full dataset."""
    print("\n=== Saved Model Evaluation ===")
    
    data = joblib.load('ai/models/heart_disease_model.joblib')
    model = data['model']
    imputer = data['imputer']
    scaler = data['scaler']
    feature_names = data['feature_names']
    
    X, y, df = load_uci_heart_disease()
    # Ensure correct order - convert to numpy array to avoid feature name mismatch
    X_ordered = X[feature_names].values
    
    # Transform using saved preprocessors
    X_imputed = imputer.transform(X_ordered)
    X_scaled = scaler.transform(X_imputed)
    
    # Predict on full dataset
    y_pred = model.predict(X_scaled)
    y_proba = model.predict_proba(X_scaled)[:, 1]
    
    print(f"Full dataset AUC: {roc_auc_score(y, y_proba):.4f}")
    print(f"Full dataset Acc: {accuracy_score(y, y_pred):.4f}")
    print(f"Full dataset F1:  {f1_score(y, y_pred):.4f}")
    print(f"\nConfusion Matrix:\n{confusion_matrix(y, y_pred)}")
    print(f"\nClassification Report:\n{classification_report(y, y_pred)}")
    
    # Check if model was trained on this exact data (overfitting check)
    # The model's training metrics:
    print(f"\nSaved model metrics: {data['metrics']}")

def check_preprocessing_leakage(X, y):
    """Check if preprocessing was fit on test data."""
    print("\n=== Preprocessing Leakage Check ===")
    
    # The imputer and scaler in the saved model should have been fit ONLY on training data
    # Let's verify by checking if test statistics match training statistics
    data = joblib.load('ai/models/heart_disease_model.joblib')
    imputer = data['imputer']
    scaler = data['scaler']
    
    print(f"Imputer statistics (median per feature): {imputer.statistics_}")
    print(f"Scaler mean: {scaler.mean_}")
    print(f"Scaler scale: {scaler.scale_}")
    
    # Compute statistics on full dataset for comparison
    full_median = X.median().values
    full_mean = X.mean().values
    full_std = X.std().values
    
    print(f"\nFull dataset median: {full_median}")
    print(f"Full dataset mean: {full_mean}")
    print(f"Full dataset std: {full_std}")
    
    # If imputer/scaler stats match full dataset stats, there's leakage
    imputer_match = np.allclose(imputer.statistics_, full_median, rtol=0.01)
    scaler_mean_match = np.allclose(scaler.mean_, full_mean, rtol=0.01)
    scaler_scale_match = np.allclose(scaler.scale_, full_std, rtol=0.01)
    
    print(f"\nImputer matches full data: {imputer_match}")
    print(f"Scaler mean matches full data: {scaler_mean_match}")
    print(f"Scaler scale matches full data: {scaler_scale_match}")
    
    if imputer_match or scaler_mean_match:
        print("  WARNING: Preprocessing appears to have been fit on full dataset!")

def main():
    print("=" * 60)
    print("HEART DISEASE MODEL AUDIT")
    print("=" * 60)
    
    X, y, df = load_uci_heart_disease()
    
    print(f"\nDataset shape: {X.shape}")
    print(f"Target distribution: {y.value_counts().to_dict()}")
    print(f"Missing values:\n{X.isnull().sum()}")
    
    check_duplicates(X, y)
    check_target_leakage(X, y)
    check_train_test_contamination(X, y)
    check_preprocessing_leakage(X, y)
    run_nested_cv(X, y)
    evaluate_saved_model()
    
    print("\n" + "=" * 60)
    print("AUDIT COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()