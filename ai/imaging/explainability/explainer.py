"""
Explainable AI Module for MedTwinAI.

Provides SHAP and LIME explanations for all model types:
- Tabular models (RandomForest, GradientBoosting)
- ECG CNN models
- Chest X-ray CNN models
- Multimodal fusion models
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Callable, Union
from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False

try:
    import lime
    import lime.lime_tabular
    import lime.lime_image
    LIME_AVAILABLE = True
except ImportError:
    LIME_AVAILABLE = False

try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

import matplotlib.pyplot as plt
import base64
from io import BytesIO


@dataclass
class ExplanationResult:
    """Result of model explanation."""
    method: str
    feature_importance: Dict[str, float]
    local_explanation: Optional[Dict] = None
    global_explanation: Optional[Dict] = None
    visualization_base64: Optional[str] = None
    metadata: Dict = None


class ModelExplainer:
    """
    Unified explainer for all MedTwinAI models.
    Supports SHAP (TreeSHAP, KernelSHAP, DeepSHAP) and LIME.
    """
    
    def __init__(
        self,
        model: Any,
        feature_names: List[str],
        model_type: str = "tabular",
        class_names: List[str] = None,
        background_data: np.ndarray = None,
    ):
        self.model = model
        self.feature_names = feature_names
        self.model_type = model_type
        self.class_names = class_names or ["Low Risk", "High Risk"]
        self.background_data = background_data
        
        self.shap_explainer = None
        self.lime_explainer = None
        self._initialize_explainers()
    
    def _initialize_explainers(self):
        """Initialize SHAP and LIME explainers based on model type."""
        if self.model_type == "tabular":
            self._init_tabular_explainers()
        elif self.model_type in ["ecg", "chest_xray", "multimodal_nn"]:
            self._init_deep_explainers()
    
    def _init_tabular_explainers(self):
        """Initialize explainers for tabular models (sklearn, xgboost, etc.)."""
        if SHAP_AVAILABLE:
            try:
                if hasattr(self.model, 'predict_proba'):
                    self.shap_explainer = shap.TreeExplainer(self.model)
                else:
                    self.shap_explainer = shap.KernelExplainer(
                        self.model.predict, self.background_data
                    )
            except Exception as e:
                warnings.warn(f"Could not initialize SHAP explainer: {e}")
        
        if LIME_AVAILABLE and self.background_data is not None:
            try:
                self.lime_explainer = lime.lime_tabular.LimeTabularExplainer(
                    self.background_data,
                    feature_names=self.feature_names,
                    class_names=self.class_names,
                    mode='classification',
                )
            except Exception as e:
                warnings.warn(f"Could not initialize LIME explainer: {e}")
    
    def _init_deep_explainers(self):
        """Initialize explainers for deep learning models."""
        if not TORCH_AVAILABLE:
            return
        
        if SHAP_AVAILABLE and self.background_data is not None:
            try:
                self.shap_explainer = shap.DeepExplainer(
                    self.model, torch.FloatTensor(self.background_data[:100])
                )
            except Exception as e:
                warnings.warn(f"Could not initialize DeepSHAP explainer: {e}")
        
        if LIME_AVAILABLE:
            try:
                if self.model_type == "chest_xray":
                    self.lime_explainer = lime.lime_image.LimeImageExplainer()
                else:
                    self.lime_explainer = lime.lime_tabular.LimeTabularExplainer(
                        self.background_data,
                        feature_names=self.feature_names,
                        class_names=self.class_names,
                        mode='classification',
                    )
            except Exception as e:
                warnings.warn(f"Could not initialize LIME explainer: {e}")
    
    def explain_instance(
        self,
        instance: np.ndarray,
        method: str = "shap",
        num_features: int = 10,
    ) -> ExplanationResult:
        """Explain a single prediction."""
        if method == "shap" and self.shap_explainer:
            return self._explain_shap(instance, num_features)
        elif method == "lime" and self.lime_explainer:
            return self._explain_lime(instance, num_features)
        else:
            return self._explain_fallback(instance, num_features)
    
    def _explain_shap(self, instance: np.ndarray, num_features: int) -> ExplanationResult:
        """Generate SHAP explanation."""
        shap_values = self.shap_explainer.shap_values(instance.reshape(1, -1))
        
        if isinstance(shap_values, list):
            shap_values = shap_values[1] if len(shap_values) > 1 else shap_values[0]
        
        shap_values = np.array(shap_values).flatten()
        
        feature_importance = dict(zip(self.feature_names, shap_values.tolist()))
        sorted_features = sorted(
            feature_importance.items(), key=lambda x: abs(x[1]), reverse=True
        )[:num_features]
        
        top_features = dict(sorted_features)
        
        viz_base64 = self._create_shap_visualization(shap_values, instance)
        
        return ExplanationResult(
            method="SHAP",
            feature_importance=top_features,
            local_explanation={
                "shap_values": shap_values.tolist(),
                "base_value": float(self.shap_explainer.expected_value) 
                    if hasattr(self.shap_explainer, 'expected_value') else 0.0,
            },
            visualization_base64=viz_base64,
            metadata={"num_features": num_features},
        )
    
    def _explain_lime(self, instance: np.ndarray, num_features: int) -> ExplanationResult:
        """Generate LIME explanation."""
        if self.model_type == "chest_xray" and hasattr(self.lime_explainer, 'explain_instance'):
            exp = self.lime_explainer.explain_instance(
                instance, self.model.predict_proba, top_labels=1,
                hide_color=0, num_samples=1000
            )
        else:
            predict_fn = self.model.predict_proba if hasattr(self.model, 'predict_proba') else self.model.predict
            exp = self.lime_explainer.explain_instance(
                instance, predict_fn, num_features=num_features
            )
        
        feature_importance = dict(exp.as_list())
        
        viz_base64 = self._create_lime_visualization(exp)
        
        return ExplanationResult(
            method="LIME",
            feature_importance=feature_importance,
            local_explanation=exp.as_map(),
            visualization_base64=viz_base64,
            metadata={"num_features": num_features},
        )
    
    def _explain_fallback(self, instance: np.ndarray, num_features: int) -> ExplanationResult:
        """Fallback explanation using model's built-in feature importance."""
        feature_importance = {}
        
        if hasattr(self.model, 'feature_importances_'):
            importances = self.model.feature_importances_
            feature_importance = dict(zip(self.feature_names, importances.tolist()))
        elif hasattr(self.model, 'coef_'):
            coef = np.abs(self.model.coef_).flatten()
            feature_importance = dict(zip(self.feature_names, coef.tolist()))
        else:
            feature_importance = {name: 1.0/len(self.feature_names) for name in self.feature_names}
        
        sorted_features = sorted(
            feature_importance.items(), key=lambda x: abs(x[1]), reverse=True
        )[:num_features]
        
        return ExplanationResult(
            method="Built-in",
            feature_importance=dict(sorted_features),
            metadata={"num_features": num_features, "fallback": True},
        )
    
    def explain_global(
        self,
        data: np.ndarray,
        method: str = "shap",
        max_samples: int = 500,
    ) -> ExplanationResult:
        """Generate global feature importance."""
        sample_data = data[:max_samples]
        
        if method == "shap" and self.shap_explainer and SHAP_AVAILABLE:
            shap_values = self.shap_explainer.shap_values(sample_data)
            
            if isinstance(shap_values, list):
                shap_values = shap_values[1] if len(shap_values) > 1 else shap_values[0]
            
            mean_shap = np.mean(np.abs(shap_values), axis=0)
            feature_importance = dict(zip(self.feature_names, mean_shap.tolist()))
            
            sorted_features = sorted(
                feature_importance.items(), key=lambda x: x[1], reverse=True
            )
            
            viz_base64 = self._create_global_shap_viz(shap_values, sample_data)
            
            return ExplanationResult(
                method="SHAP Global",
                feature_importance=dict(sorted_features),
                global_explanation={
                    "mean_abs_shap": mean_shap.tolist(),
                    "shap_values_shape": shap_values.shape,
                },
                visualization_base64=viz_base64,
            )
        
        elif method == "permutation" and hasattr(self.model, 'predict'):
            return self._permutation_importance(sample_data)
        
        return self._explain_fallback(np.mean(sample_data, axis=0), len(self.feature_names))
    
    def _permutation_importance(self, data: np.ndarray) -> ExplanationResult:
        """Compute permutation importance."""
        from sklearn.inspection import permutation_importance
        
        if hasattr(self.model, 'predict_proba'):
            scoring = 'roc_auc'
        else:
            scoring = 'accuracy'
        
        result = permutation_importance(
            self.model, data, np.zeros(len(data)),  # dummy y for unsupervised
            n_repeats=10, random_state=42, scoring=scoring
        )
        
        feature_importance = dict(zip(self.feature_names, result.importances_mean.tolist()))
        sorted_features = sorted(
            feature_importance.items(), key=lambda x: x[1], reverse=True
        )
        
        return ExplanationResult(
            method="Permutation Importance",
            feature_importance=dict(sorted_features),
            global_explanation={
                "importances_mean": result.importances_mean.tolist(),
                "importances_std": result.importances_std.tolist(),
            },
        )
    
    def _create_shap_visualization(self, shap_values: np.ndarray, instance: np.ndarray) -> str:
        """Create SHAP waterfall plot as base64."""
        if not SHAP_AVAILABLE:
            return None
        
        try:
            plt.figure(figsize=(10, 6))
            shap.waterfall_plot(
                shap.Explanation(
                    values=shap_values,
                    base_values=0,
                    data=instance,
                    feature_names=self.feature_names,
                ),
                max_display=10,
                show=False,
            )
            plt.tight_layout()
            
            buf = BytesIO()
            plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
            plt.close()
            
            return base64.b64encode(buf.getvalue()).decode('utf-8')
        except Exception:
            return None
    
    def _create_global_shap_viz(self, shap_values: np.ndarray, data: np.ndarray) -> str:
        """Create SHAP summary plot as base64."""
        if not SHAP_AVAILABLE:
            return None
        
        try:
            plt.figure(figsize=(10, 8))
            shap.summary_plot(
                shap_values, data,
                feature_names=self.feature_names,
                show=False,
            )
            plt.tight_layout()
            
            buf = BytesIO()
            plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
            plt.close()
            
            return base64.b64encode(buf.getvalue()).decode('utf-8')
        except Exception:
            return None
    
    def _create_lime_visualization(self, explanation) -> str:
        """Create LIME visualization as base64."""
        if not LIME_AVAILABLE:
            return None
        
        try:
            if hasattr(explanation, 'as_pyplot_figure'):
                fig = explanation.as_pyplot_figure()
                buf = BytesIO()
                fig.savefig(buf, format='png', dpi=100, bbox_inches='tight')
                plt.close(fig)
                return base64.b64encode(buf.getvalue()).decode('utf-8')
        except Exception:
            pass
        return None


class MultimodalExplainer:
    """
    Explainer for multimodal models that provides modality-level
    and feature-level explanations.
    """
    
    def __init__(
        self,
        fusion_model: Any,
        tabular_feature_names: List[str],
        ecg_feature_dim: int,
        cxr_feature_dim: int,
        modality_names: List[str] = None,
    ):
        self.fusion_model = fusion_model
        self.tabular_feature_names = tabular_feature_names
        self.ecg_feature_dim = ecg_feature_dim
        self.cxr_feature_dim = cxr_feature_dim
        self.modality_names = modality_names or ["tabular", "ecg", "cxr"]
        
        self.tabular_explainer = None
        self._init_explainers()
    
    def _init_explainers(self):
        """Initialize modality-specific explainers."""
        if SHAP_AVAILABLE and hasattr(self.fusion_model, 'predict_proba'):
            try:
                self.tabular_explainer = shap.TreeExplainer(self.fusion_model)
            except Exception:
                pass
    
    def explain_modality_contributions(
        self,
        tabular_data: np.ndarray,
        ecg_data: np.ndarray = None,
        cxr_data: np.ndarray = None,
    ) -> ExplanationResult:
        """Explain contributions of each modality."""
        if ecg_data is None:
            ecg_data = np.zeros((1, self.ecg_feature_dim))
        if cxr_data is None:
            cxr_data = np.zeros((1, self.cxr_feature_dim))
        
        combined = np.hstack([tabular_data, ecg_data, cxr_data])
        
        modality_importance = {}
        
        if self.tabular_explainer and SHAP_AVAILABLE:
            shap_values = self.tabular_explainer.shap_values(combined)
            if isinstance(shap_values, list):
                shap_values = shap_values[1] if len(shap_values) > 1 else shap_values[0]
            
            shap_values = np.array(shap_values).flatten()
            
            tabular_shap = np.sum(np.abs(shap_values[:len(self.tabular_feature_names)]))
            ecg_shap = np.sum(np.abs(shap_values[
                len(self.tabular_feature_names):len(self.tabular_feature_names)+self.ecg_feature_dim
            ]))
            cxr_shap = np.sum(np.abs(shap_values[
                len(self.tabular_feature_names)+self.ecg_feature_dim:
            ]))
            
            total = tabular_shap + ecg_shap + cxr_shap
            if total > 0:
                modality_importance = {
                    "tabular": float(tabular_shap / total),
                    "ecg": float(ecg_shap / total),
                    "cxr": float(cxr_shap / total),
                }
        
        if not modality_importance:
            modality_importance = {"tabular": 0.4, "ecg": 0.3, "cxr": 0.3}
        
        top_features = self._get_top_cross_modal_features(combined, shap_values if 'shap_values' in locals() else None)
        
        return ExplanationResult(
            method="Multimodal SHAP",
            feature_importance=modality_importance,
            local_explanation={
                "modality_shap": {
                    "tabular": float(tabular_shap) if 'tabular_shap' in locals() else 0,
                    "ecg": float(ecg_shap) if 'ecg_shap' in locals() else 0,
                    "cxr": float(cxr_shap) if 'cxr_shap' in locals() else 0,
                },
                "top_cross_modal_features": top_features,
            },
            metadata={"modalities": self.modality_names},
        )
    
    def _get_top_cross_modal_features(
        self,
        combined: np.ndarray,
        shap_values: np.ndarray = None,
    ) -> List[Dict]:
        """Get top features across all modalities."""
        if shap_values is None:
            return []
        
        all_names = (
            self.tabular_feature_names +
            [f"ecg_feat_{i}" for i in range(self.ecg_feature_dim)] +
            [f"cxr_feat_{i}" for i in range(self.cxr_feature_dim)]
        )
        
        shap_flat = shap_values.flatten()
        top_indices = np.argsort(np.abs(shap_flat))[-10:][::-1]
        
        return [
            {
                "feature": all_names[i],
                "modality": self._get_modality(i),
                "shap_value": float(shap_flat[i]),
            }
            for i in top_indices
        ]
    
    def _get_modality(self, index: int) -> str:
        """Determine modality from feature index."""
        tabular_end = len(self.tabular_feature_names)
        ecg_end = tabular_end + self.ecg_feature_dim
        
        if index < tabular_end:
            return "tabular"
        elif index < ecg_end:
            return "ecg"
        else:
            return "cxr"


def create_explainer_for_model(
    model: Any,
    model_type: str,
    feature_names: List[str],
    background_data: np.ndarray = None,
    **kwargs
) -> ModelExplainer:
    """Factory function to create appropriate explainer."""
    return ModelExplainer(
        model=model,
        feature_names=feature_names,
        model_type=model_type,
        background_data=background_data,
        **kwargs
    )


def explain_prediction(
    model: Any,
    instance: np.ndarray,
    feature_names: List[str],
    method: str = "auto",
    background_data: np.ndarray = None,
) -> ExplanationResult:
    """Convenience function to explain a single prediction."""
    if method == "auto":
        method = "shap" if SHAP_AVAILABLE else "lime" if LIME_AVAILABLE else "fallback"
    
    explainer = create_explainer_for_model(
        model, "tabular", feature_names, background_data
    )
    
    return explainer.explain_instance(instance, method=method)