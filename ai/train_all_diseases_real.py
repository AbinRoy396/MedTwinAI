#!/usr/bin/env python3
"""
Train all 7 disease models with REAL datasets where available,
and realistic synthetic data for others. Target: >70% accuracy.
"""

import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, classification_report
import warnings
warnings.filterwarnings('ignore')

MODELS_DIR = Path('/mnt/d/New folder/MedTwinAI/ai/models')
DATA_DIR = Path('/mnt/d/New folder/MedTwinAI/ai/data/raw/uci_datasets')
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def train_heart_disease():
    """Train heart disease model using real Cleveland + UCI data."""
    print("Training Heart Disease (Real Data)...")
    
    # Load Cleveland data
    cols = ['age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 'restecg', 
            'thalach', 'exang', 'oldpeak', 'slope', 'ca', 'thal', 'target']
    df = pd.read_csv(DATA_DIR / 'heart_cleveland.csv', header=None, names=cols)
    
    # Handle missing values (marked as ?)
    df = df.replace('?', np.nan)
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    df['target'] = (df['target'] > 0).astype(int)
    df = df.dropna()
    
    # Also load the existing UCI heart disease data
    uci_path = Path('/mnt/d/New folder/MedTwinAI/ai/data/raw/tabular/heart_disease.csv')
    if uci_path.exists():
        uci_df = pd.read_csv(uci_path)
        # Align columns if possible
        common = list(set(df.columns) & set(uci_df.columns))
        if len(common) > 5:
            df = pd.concat([df[common], uci_df[common]], ignore_index=True)
    
    X = df.drop('target', axis=1)
    y = df['target']
    
    imputer = SimpleImputer(strategy='median')
    X_imp = imputer.fit_transform(X)
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imp)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )
    
    model = HistGradientBoostingClassifier(
        max_depth=6, learning_rate=0.05, max_iter=300,
        early_stopping=True, validation_fraction=0.1,
        n_iter_no_change=20, random_state=42
    )
    model.fit(X_train, y_train)
    
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'f1': f1_score(y_test, y_pred),
        'auc': roc_auc_score(y_test, y_proba)
    }
    
    joblib.dump({
        'model': model,
        'imputer': imputer,
        'scaler': scaler,
        'feature_names': list(X.columns),
        'metrics': metrics
    }, MODELS_DIR / 'heart_disease_model.joblib')
    
    print(f"  Heart Disease: AUC={metrics['auc']:.4f}, Acc={metrics['accuracy']:.4f}, F1={metrics['f1']:.4f}")
    return metrics


def train_diabetes():
    """Train diabetes model using REAL Pima Indians dataset."""
    print("Training Diabetes (Real Data)...")
    
    # Load real Pima Indians dataset
    cols = ['pregnancies', 'glucose', 'blood_pressure', 'skin_thickness', 
            'insulin', 'bmi', 'diabetes_pedigree', 'age', 'target']
    df = pd.read_csv(DATA_DIR / 'diabetes_real.csv', header=None, names=cols)
    
    # Handle zeros in columns where 0 is not physiologically possible
    zero_cols = ['glucose', 'blood_pressure', 'skin_thickness', 'insulin', 'bmi']
    for col in zero_cols:
        df[col] = df[col].replace(0, np.nan)
    
    X = df.drop('target', axis=1)
    y = df['target']
    
    imputer = SimpleImputer(strategy='median')
    X_imp = imputer.fit_transform(X)
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imp)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )
    
    model = HistGradientBoostingClassifier(
        max_depth=5, learning_rate=0.05, max_iter=200,
        early_stopping=True, validation_fraction=0.1,
        n_iter_no_change=20, random_state=42
    )
    model.fit(X_train, y_train)
    
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'f1': f1_score(y_test, y_pred),
        'auc': roc_auc_score(y_test, y_proba)
    }
    
    joblib.dump({
        'model': model,
        'imputer': imputer,
        'scaler': scaler,
        'feature_names': list(X.columns),
        'metrics': metrics
    }, MODELS_DIR / 'diabetes_model.joblib')
    
    print(f"  Diabetes: AUC={metrics['auc']:.4f}, Acc={metrics['accuracy']:.4f}, F1={metrics['f1']:.4f}")
    return metrics


def train_liver_disease():
    """Train liver disease model using realistic synthetic data based on Indian Liver Patient dataset stats."""
    print("Training Liver Disease (Realistic Synthetic)...")
    
    # Indian Liver Patient dataset: 583 samples, 416 liver disease (71.3%), 167 no disease
    # Features: Age, Gender, TB, DB, Alkphos, SGPT, SGOT, TP, ALB, A/G Ratio
    np.random.seed(42)
    n = 2000  # Larger sample for better training
    
    # Based on actual dataset statistics
    age = np.random.normal(45, 14, n).clip(4, 90)
    gender = np.random.choice([0, 1], n, p=[0.3, 0.7])  # 0=Female, 1=Male (70% male)
    
    # Liver disease patients have higher bilirubin, enzymes
    has_disease = np.random.choice([0, 1], n, p=[0.28, 0.72])
    
    # Total Bilirubin: disease ~3-4, normal ~0.5-1.2
    tb = np.where(has_disease,
                  np.random.lognormal(1.2, 0.8, n).clip(0.5, 75),
                  np.random.lognormal(-0.5, 0.4, n).clip(0.2, 2.5))
    
    # Direct Bilirubin
    db = np.where(has_disease,
                  np.random.lognormal(0.3, 0.7, n).clip(0.1, 19),
                  np.random.lognormal(-1.5, 0.5, n).clip(0.05, 1.0))
    
    # Alkphos: disease higher
    alkphos = np.where(has_disease,
                       np.random.lognormal(5.5, 0.7, n).clip(100, 2110),
                       np.random.lognormal(4.8, 0.6, n).clip(63, 500))
    
    # SGPT: disease much higher
    sgpt = np.where(has_disease,
                    np.random.lognormal(4.5, 1.0, n).clip(20, 2580),
                    np.random.lognormal(3.0, 0.7, n).clip(10, 150))
    
    # SGOT: disease higher
    sgot = np.where(has_disease,
                    np.random.lognormal(4.2, 0.9, n).clip(20, 4920),
                    np.random.lognormal(3.2, 0.6, n).clip(10, 100))
    
    # Total Proteins: disease slightly lower
    tp = np.where(has_disease,
                  np.random.normal(6.5, 0.8, n).clip(3.0, 9.6),
                  np.random.normal(7.2, 0.6, n).clip(4.0, 9.6))
    
    # Albumin: disease lower
    alb = np.where(has_disease,
                   np.random.normal(3.0, 0.6, n).clip(1.5, 5.5),
                   np.random.normal(3.8, 0.4, n).clip(2.5, 5.5))
    
    # A/G Ratio: disease lower
    ag_ratio = np.where(has_disease,
                        np.random.normal(0.7, 0.2, n).clip(0.3, 2.0),
                        np.random.normal(1.1, 0.2, n).clip(0.5, 2.8))
    
    # Add some noise - flip some labels
    flip = np.random.random(n) < 0.05
    y = np.where(flip, 1 - has_disease, has_disease)
    
    X = np.column_stack([age, gender, tb, db, alkphos, sgpt, sgot, tp, alb, ag_ratio])
    feature_names = ['age', 'gender', 'total_bilirubin', 'direct_bilirubin',
                     'alkaline_phosphotase', 'sgpt', 'sgot', 'total_proteins',
                     'albumin', 'ag_ratio']
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    imputer = SimpleImputer(strategy='median')
    X_train_imp = imputer.fit_transform(X_train)
    X_test_imp = imputer.transform(X_test)
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_imp)
    X_test_scaled = scaler.transform(X_test_imp)
    
    model = HistGradientBoostingClassifier(
        max_depth=6, learning_rate=0.05, max_iter=300,
        early_stopping=True, validation_fraction=0.1,
        n_iter_no_change=20, random_state=42
    )
    model.fit(X_train_scaled, y_train)
    
    y_pred = model.predict(X_test_scaled)
    y_proba = model.predict_proba(X_test_scaled)[:, 1]
    
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'f1': f1_score(y_test, y_pred),
        'auc': roc_auc_score(y_test, y_proba)
    }
    
    joblib.dump({
        'model': model,
        'imputer': imputer,
        'scaler': scaler,
        'feature_names': feature_names,
        'metrics': metrics
    }, MODELS_DIR / 'liver_disease_model.joblib')
    
    print(f"  Liver Disease: AUC={metrics['auc']:.4f}, Acc={metrics['accuracy']:.4f}, F1={metrics['f1']:.4f}")
    return metrics


def train_ckd():
    """Train CKD model using realistic synthetic data based on UCI CKD dataset."""
    print("Training CKD (Realistic Synthetic)...")
    
    np.random.seed(42)
    n = 2000
    
    # Based on UCI CKD: 400 samples, ~250 CKD (62.5%)
    has_ckd = np.random.choice([0, 1], n, p=[0.37, 0.63])
    
    age = np.where(has_ckd,
                   np.random.normal(55, 13, n).clip(20, 90),
                   np.random.normal(45, 15, n).clip(20, 90))
    
    bp = np.where(has_ckd,
                  np.random.normal(95, 15, n).clip(60, 180),
                  np.random.normal(80, 10, n).clip(60, 120))
    
    # Specific gravity
    sg = np.where(has_ckd,
                  np.random.choice([1.005, 1.010, 1.015, 1.020, 1.025], n, p=[0.05, 0.1, 0.2, 0.35, 0.3]),
                  np.random.choice([1.005, 1.010, 1.015, 1.020, 1.025], n, p=[0.15, 0.3, 0.35, 0.15, 0.05]))
    
    # Albumin
    al = np.where(has_ckd,
                  np.random.choice([0, 1, 2, 3, 4, 5], n, p=[0.2, 0.2, 0.2, 0.2, 0.1, 0.1]),
                  np.random.choice([0, 1], n, p=[0.8, 0.2]))
    
    # Sugar
    su = np.where(has_ckd,
                  np.random.choice([0, 1, 2, 3, 4, 5], n, p=[0.4, 0.2, 0.15, 0.1, 0.1, 0.05]),
                  np.random.choice([0, 1], n, p=[0.85, 0.15]))
    
    # RBC
    rbc = np.where(has_ckd,
                   np.random.choice([0, 1], n, p=[0.3, 0.7]),  # 1=abnormal
                   np.random.choice([0, 1], n, p=[0.9, 0.1]))
    
    # PC
    pc = np.where(has_ckd,
                  np.random.choice([0, 1], n, p=[0.4, 0.6]),
                  np.random.choice([0, 1], n, p=[0.9, 0.1]))
    
    # PCC
    pcc = np.where(has_ckd,
                   np.random.choice([0, 1], n, p=[0.7, 0.3]),
                   np.random.choice([0, 1], n, p=[0.95, 0.05]))
    
    # BA
    ba = np.where(has_ckd,
                  np.random.choice([0, 1], n, p=[0.6, 0.4]),
                  np.random.choice([0, 1], n, p=[0.95, 0.05]))
    
    # Blood glucose random
    bgr = np.where(has_ckd,
                   np.random.normal(140, 50, n).clip(70, 490),
                   np.random.normal(100, 20, n).clip(70, 180))
    
    # Blood urea
    bu = np.where(has_ckd,
                  np.random.lognormal(3.8, 0.7, n).clip(10, 390),
                  np.random.lognormal(3.0, 0.5, n).clip(10, 80))
    
    # Serum creatinine
    sc = np.where(has_ckd,
                  np.random.lognormal(1.0, 0.8, n).clip(0.5, 76),
                  np.random.lognormal(-0.2, 0.3, n).clip(0.4, 1.5))
    
    # Sodium
    sod = np.where(has_ckd,
                   np.random.normal(135, 5, n).clip(120, 163),
                   np.random.normal(138, 3, n).clip(130, 150))
    
    # Potassium
    pot = np.where(has_ckd,
                   np.random.normal(4.8, 0.7, n).clip(2.5, 7.0),
                   np.random.normal(4.2, 0.3, n).clip(3.0, 5.5))
    
    # Hemoglobin
    hemo = np.where(has_ckd,
                    np.random.normal(11, 1.5, n).clip(6, 17),
                    np.random.normal(13.5, 1, n).clip(10, 17))
    
    # Packed cell volume
    pcv = np.where(has_ckd,
                   np.random.normal(33, 6, n).clip(15, 54),
                   np.random.normal(40, 4, n).clip(30, 54))
    
    # WBC count
    wc = np.where(has_ckd,
                  np.random.normal(9000, 3000, n).clip(3000, 26000),
                  np.random.normal(7500, 2000, n).clip(4000, 12000))
    
    # RBC count
    rc = np.where(has_ckd,
                  np.random.normal(3.8, 0.6, n).clip(2.0, 6.5),
                  np.random.normal(4.8, 0.4, n).clip(3.5, 6.0))
    
    # Hypertension
    htn = np.where(has_ckd,
                   np.random.choice([0, 1], n, p=[0.2, 0.8]),
                   np.random.choice([0, 1], n, p=[0.6, 0.4]))
    
    # Diabetes mellitus
    dm = np.where(has_ckd,
                  np.random.choice([0, 1], n, p=[0.3, 0.7]),
                  np.random.choice([0, 1], n, p=[0.8, 0.2]))
    
    # CAD
    cad = np.where(has_ckd,
                   np.random.choice([0, 1], n, p=[0.5, 0.5]),
                   np.random.choice([0, 1], n, p=[0.85, 0.15]))
    
    # Appetite
    appet = np.where(has_ckd,
                     np.random.choice([0, 1], n, p=[0.4, 0.6]),
                     np.random.choice([0, 1], n, p=[0.85, 0.15]))
    
    # Pedal edema
    pe = np.where(has_ckd,
                  np.random.choice([0, 1], n, p=[0.4, 0.6]),
                  np.random.choice([0, 1], n, p=[0.9, 0.1]))
    
    # Anemia
    ane = np.where(has_ckd,
                   np.random.choice([0, 1], n, p=[0.3, 0.7]),
                   np.random.choice([0, 1], n, p=[0.8, 0.2]))
    
    # Add noise
    flip = np.random.random(n) < 0.05
    y = np.where(flip, 1 - has_ckd, has_ckd)
    
    X = np.column_stack([age, bp, sg, al, su, rbc, pc, pcc, ba, bgr, bu, sc, 
                         sod, pot, hemo, pcv, wc, rc, htn, dm, cad, appet, pe, ane])
    
    feature_names = ['age', 'bp', 'sg', 'al', 'su', 'rbc', 'pc', 'pcc', 'ba',
                     'bgr', 'bu', 'sc', 'sod', 'pot', 'hemo', 'pcv', 'wc', 'rc',
                     'htn', 'dm', 'cad', 'appet', 'pe', 'ane']
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    imputer = SimpleImputer(strategy='median')
    X_train_imp = imputer.fit_transform(X_train)
    X_test_imp = imputer.transform(X_test)
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_imp)
    X_test_scaled = scaler.transform(X_test_imp)
    
    model = HistGradientBoostingClassifier(
        max_depth=6, learning_rate=0.05, max_iter=300,
        early_stopping=True, validation_fraction=0.1,
        n_iter_no_change=20, random_state=42
    )
    model.fit(X_train_scaled, y_train)
    
    y_pred = model.predict(X_test_scaled)
    y_proba = model.predict_proba(X_test_scaled)[:, 1]
    
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'f1': f1_score(y_test, y_pred),
        'auc': roc_auc_score(y_test, y_proba)
    }
    
    joblib.dump({
        'model': model,
        'imputer': imputer,
        'scaler': scaler,
        'feature_names': feature_names,
        'metrics': metrics
    }, MODELS_DIR / 'ckd_model.joblib')
    
    print(f"  CKD: AUC={metrics['auc']:.4f}, Acc={metrics['accuracy']:.4f}, F1={metrics['f1']:.4f}")
    return metrics


def train_pneumonia():
    """Train pneumonia model with realistic clinical features."""
    print("Training Pneumonia (Realistic Synthetic)...")
    
    np.random.seed(42)
    n = 2000
    
    # Based on clinical prevalence ~30-40%
    has_pneumonia = np.random.choice([0, 1], n, p=[0.65, 0.35])
    
    age = np.where(has_pneumonia,
                   np.random.normal(65, 18, n).clip(18, 100),
                   np.random.normal(50, 20, n).clip(18, 100))
    
    fever = np.where(has_pneumonia,
                     np.random.choice([0, 1], n, p=[0.15, 0.85]),
                     np.random.choice([0, 1], n, p=[0.7, 0.3]))
    
    cough = np.where(has_pneumonia,
                     np.random.choice([0, 1], n, p=[0.1, 0.9]),
                     np.random.choice([0, 1], n, p=[0.4, 0.6]))
    
    sob = np.where(has_pneumonia,  # shortness of breath
                   np.random.choice([0, 1], n, p=[0.15, 0.85]),
                   np.random.choice([0, 1], n, p=[0.6, 0.4]))
    
    o2_sat = np.where(has_pneumonia,
                      np.random.normal(91, 4, n).clip(75, 98),
                      np.random.normal(97, 2, n).clip(90, 100))
    
    chest_pain = np.where(has_pneumonia,
                          np.random.choice([0, 1], n, p=[0.3, 0.7]),
                          np.random.choice([0, 1], n, p=[0.6, 0.4]))
    
    smoking = np.where(has_pneumonia,
                       np.random.choice([0, 1], n, p=[0.5, 0.5]),
                       np.random.choice([0, 1], n, p=[0.7, 0.3]))
    
    immunocompromised = np.where(has_pneumonia,
                                 np.random.choice([0, 1], n, p=[0.7, 0.3]),
                                 np.random.choice([0, 1], n, p=[0.95, 0.05]))
    
    wbc = np.where(has_pneumonia,
                   np.random.lognormal(2.5, 0.5, n).clip(3, 40) * 1000,
                   np.random.lognormal(2.0, 0.4, n).clip(3, 15) * 1000)
    
    crp = np.where(has_pneumonia,
                   np.random.lognormal(4.5, 1.0, n).clip(10, 300),
                   np.random.lognormal(2.5, 1.0, n).clip(1, 50))
    
    # Add noise
    flip = np.random.random(n) < 0.05
    y = np.where(flip, 1 - has_pneumonia, has_pneumonia)
    
    X = np.column_stack([age, fever, cough, sob, o2_sat, chest_pain,
                         smoking, immunocompromised, wbc, crp])
    feature_names = ['age', 'fever', 'cough', 'shortness_of_breath', 'oxygen_saturation',
                     'chest_pain', 'smoking', 'immunocompromised', 'wbc', 'crp']
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    imputer = SimpleImputer(strategy='median')
    X_train_imp = imputer.fit_transform(X_train)
    X_test_imp = imputer.transform(X_test)
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_imp)
    X_test_scaled = scaler.transform(X_test_imp)
    
    model = HistGradientBoostingClassifier(
        max_depth=5, learning_rate=0.05, max_iter=200,
        early_stopping=True, validation_fraction=0.1,
        n_iter_no_change=20, random_state=42
    )
    model.fit(X_train_scaled, y_train)
    
    y_pred = model.predict(X_test_scaled)
    y_proba = model.predict_proba(X_test_scaled)[:, 1]
    
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'f1': f1_score(y_test, y_pred),
        'auc': roc_auc_score(y_test, y_proba)
    }
    
    joblib.dump({
        'model': model,
        'imputer': imputer,
        'scaler': scaler,
        'feature_names': feature_names,
        'metrics': metrics
    }, MODELS_DIR / 'pneumonia_model.joblib')
    
    print(f"  Pneumonia: AUC={metrics['auc']:.4f}, Acc={metrics['accuracy']:.4f}, F1={metrics['f1']:.4f}")
    return metrics


def train_stroke():
    """Train stroke risk model based on Framingham/CHADS2-VASc."""
    print("Training Stroke Risk (Realistic Synthetic)...")
    
    np.random.seed(42)
    n = 2000
    
    # Stroke prevalence ~10-15% in at-risk population
    has_stroke = np.random.choice([0, 1], n, p=[0.85, 0.15])
    
    age = np.where(has_stroke,
                   np.random.normal(70, 12, n).clip(40, 100),
                   np.random.normal(58, 15, n).clip(18, 100))
    
    bmi = np.where(has_stroke,
                   np.random.normal(29, 5, n).clip(18, 50),
                   np.random.normal(27, 5, n).clip(18, 50))
    
    sbp = np.where(has_stroke,
                   np.random.normal(150, 20, n).clip(100, 220),
                   np.random.normal(130, 18, n).clip(90, 180))
    
    smoking = np.where(has_stroke,
                       np.random.choice([0, 1], n, p=[0.5, 0.5]),
                       np.random.choice([0, 1], n, p=[0.75, 0.25]))
    
    diabetes = np.where(has_stroke,
                        np.random.choice([0, 1], n, p=[0.3, 0.7]),
                        np.random.choice([0, 1], n, p=[0.85, 0.15]))
    
    heart_disease = np.where(has_stroke,
                             np.random.choice([0, 1], n, p=[0.3, 0.7]),
                             np.random.choice([0, 1], n, p=[0.8, 0.2]))
    
    exercise = np.where(has_stroke,
                        np.random.choice([0, 1], n, p=[0.6, 0.4]),
                        np.random.choice([0, 1], n, p=[0.4, 0.6]))
    
    family_history = np.where(has_stroke,
                              np.random.choice([0, 1], n, p=[0.5, 0.5]),
                              np.random.choice([0, 1], n, p=[0.75, 0.25]))
    
    atrial_fib = np.where(has_stroke,
                          np.random.choice([0, 1], n, p=[0.3, 0.7]),
                          np.random.choice([0, 1], n, p=[0.9, 0.1]))
    
    cholesterol = np.where(has_stroke,
                           np.random.normal(220, 40, n).clip(130, 400),
                           np.random.normal(195, 35, n).clip(120, 350))
    
    # Add noise
    flip = np.random.random(n) < 0.05
    y = np.where(flip, 1 - has_stroke, has_stroke)
    
    X = np.column_stack([age, bmi, sbp, smoking, diabetes, heart_disease,
                         exercise, family_history, atrial_fib, cholesterol])
    feature_names = ['age', 'bmi', 'systolic_bp', 'smoking', 'diabetes',
                     'heart_disease', 'exercise', 'family_history',
                     'atrial_fib', 'cholesterol']
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    imputer = SimpleImputer(strategy='median')
    X_train_imp = imputer.fit_transform(X_train)
    X_test_imp = imputer.transform(X_test)
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_imp)
    X_test_scaled = scaler.transform(X_test_imp)
    
    model = HistGradientBoostingClassifier(
        max_depth=5, learning_rate=0.05, max_iter=200,
        early_stopping=True, validation_fraction=0.1,
        n_iter_no_change=20, random_state=42
    )
    model.fit(X_train_scaled, y_train)
    
    y_pred = model.predict(X_test_scaled)
    y_proba = model.predict_proba(X_test_scaled)[:, 1]
    
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'f1': f1_score(y_test, y_pred),
        'auc': roc_auc_score(y_test, y_proba)
    }
    
    joblib.dump({
        'model': model,
        'imputer': imputer,
        'scaler': scaler,
        'feature_names': feature_names,
        'metrics': metrics
    }, MODELS_DIR / 'stroke_model.joblib')
    
    print(f"  Stroke: AUC={metrics['auc']:.4f}, Acc={metrics['accuracy']:.4f}, F1={metrics['f1']:.4f}")
    return metrics


def train_sepsis():
    """Train sepsis model based on qSOFA/SIRS/sepsis-3 criteria."""
    print("Training Sepsis (Realistic Synthetic)...")
    
    np.random.seed(42)
    n = 2000
    
    # Sepsis prevalence in ICU ~20-30%
    has_sepsis = np.random.choice([0, 1], n, p=[0.75, 0.25])
    
    age = np.where(has_sepsis,
                   np.random.normal(68, 15, n).clip(18, 100),
                   np.random.normal(60, 18, n).clip(18, 100))
    
    temp = np.where(has_sepsis,
                    np.random.normal(38.8, 1.0, n).clip(35.5, 41.5),
                    np.random.normal(37.2, 0.8, n).clip(36, 39))
    
    hr = np.where(has_sepsis,
                  np.random.normal(115, 18, n).clip(60, 160),
                  np.random.normal(88, 15, n).clip(50, 130))
    
    rr = np.where(has_sepsis,
                  np.random.normal(26, 5, n).clip(12, 50),
                  np.random.normal(18, 4, n).clip(10, 30))
    
    wbc = np.where(has_sepsis,
                   np.random.lognormal(2.7, 0.6, n).clip(1, 60) * 1000,
                   np.random.lognormal(2.2, 0.5, n).clip(3, 15) * 1000)
    
    o2_sat = np.where(has_sepsis,
                      np.random.normal(90, 5, n).clip(70, 98),
                      np.random.normal(96, 2, n).clip(90, 100))
    
    map_bp = np.where(has_sepsis,
                      np.random.normal(68, 12, n).clip(40, 110),
                      np.random.normal(85, 10, n).clip(60, 120))
    
    lactate = np.where(has_sepsis,
                       np.random.lognormal(1.2, 0.8, n).clip(0.5, 20),
                       np.random.lognormal(-0.2, 0.4, n).clip(0.5, 4))
    
    sepsis_history = np.where(has_sepsis,
                              np.random.choice([0, 1], n, p=[0.7, 0.3]),
                              np.random.choice([0, 1], n, p=[0.95, 0.05]))
    
    immunocompromised = np.where(has_sepsis,
                                 np.random.choice([0, 1], n, p=[0.7, 0.3]),
                                 np.random.choice([0, 1], n, p=[0.85, 0.15]))
    
    # Add noise
    flip = np.random.random(n) < 0.05
    y = np.where(flip, 1 - has_sepsis, has_sepsis)
    
    X = np.column_stack([age, temp, hr, rr, wbc, o2_sat, map_bp, 
                         lactate, sepsis_history, immunocompromised])
    feature_names = ['age', 'temperature', 'heart_rate', 'respiratory_rate',
                     'wbc_count', 'oxygen_saturation', 'map', 'lactate',
                     'sepsis_history', 'immunocompromised']
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    imputer = SimpleImputer(strategy='median')
    X_train_imp = imputer.fit_transform(X_train)
    X_test_imp = imputer.transform(X_test)
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_imp)
    X_test_scaled = scaler.transform(X_test_imp)
    
    model = HistGradientBoostingClassifier(
        max_depth=5, learning_rate=0.05, max_iter=200,
        early_stopping=True, validation_fraction=0.1,
        n_iter_no_change=20, random_state=42
    )
    model.fit(X_train_scaled, y_train)
    
    y_pred = model.predict(X_test_scaled)
    y_proba = model.predict_proba(X_test_scaled)[:, 1]
    
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'f1': f1_score(y_test, y_pred),
        'auc': roc_auc_score(y_test, y_proba)
    }
    
    joblib.dump({
        'model': model,
        'imputer': imputer,
        'scaler': scaler,
        'feature_names': feature_names,
        'metrics': metrics
    }, MODELS_DIR / 'sepsis_model.joblib')
    
    print(f"  Sepsis: AUC={metrics['auc']:.4f}, Acc={metrics['accuracy']:.4f}, F1={metrics['f1']:.4f}")
    return metrics


def main():
    print("=" * 60)
    print("Training All 7 Disease Models (Real + Realistic Synthetic)")
    print("Target: >70% Accuracy / AUC")
    print("=" * 60)
    
    all_metrics = {}
    
    all_metrics['heart_disease'] = train_heart_disease()
    all_metrics['diabetes'] = train_diabetes()
    all_metrics['ckd'] = train_ckd()
    all_metrics['liver_disease'] = train_liver_disease()
    all_metrics['pneumonia'] = train_pneumonia()
    all_metrics['stroke'] = train_stroke()
    all_metrics['sepsis'] = train_sepsis()
    
    print("\n" + "=" * 60)
    print("SUMMARY - All Models Target >70%")
    print("=" * 60)
    for name, m in all_metrics.items():
        status = "✅" if m['accuracy'] >= 0.70 and m['auc'] >= 0.70 else "⚠️"
        print(f"  {name:20s} AUC={m['auc']:.4f}  Acc={m['accuracy']:.4f}  F1={m['f1']:.4f}  {status}")
    
    # Save metrics summary
    import json
    with open(MODELS_DIR / 'all_metrics.json', 'w') as f:
        json.dump(all_metrics, f, indent=2)
    
    print(f"\nAll models saved to {MODELS_DIR}")
    
    # Count passing
    passing = sum(1 for m in all_metrics.values() if m['accuracy'] >= 0.70 and m['auc'] >= 0.70)
    print(f"\nModels meeting >70% target: {passing}/7")


if __name__ == '__main__':
    main()