"""
Tabular Explainability Module for MedTwinAI.
Pure tabular SHAP/LIME explanations - no imaging dependencies.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any
import warnings
import numpy as np

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False

try:
    import lime
    import lime.lime_tabular
    LIME_AVAILABLE = True
except ImportError:
    LIME_AVAILABLE = False

try:
    import matplotlib.pyplot as plt
except ImportError:
    plt = None

import base64
from io import BytesIO


@dataclass
class TabularExplanationResult:
    """Result of tabular model explanation."""
    method: str
    feature_importance: Dict[str, float]
    local_explanation: Optional[Dict] = None
    global_explanation: Optional[Dict] = None
    visualization_base64: Optional[str] = None
    metadata: Dict = None


class TabularExplainer:
    """
    SHAP/LIME explainer for tabular sklearn models.
    No imaging or torch dependencies.
    """
    
    def __init__(
        self,
        model: Any,
        feature_names: List[str],
        background_data: np.ndarray = None,
        class_names: List[str] = None,
    ):
        self.model = model
        self.feature_names = feature_names
        self.background_data = background_data
        self.class_names = class_names or ["Low Risk", "High Risk"]
        
        self.shap_explainer = None
        self.lime_explainer = None
        self._initialize_explainers()
    
    def _initialize_explainers(self):
        """Initialize SHAP and LIME explainers."""
        if SHAP_AVAILABLE:
            try:
                if hasattr(self.model, 'predict_proba'):
                    self.shap_explainer = shap.TreeExplainer(self.model)
                elif self.background_data is not None:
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
    
    def explain_instance(
        self,
        instance: np.ndarray,
        method: str = "shap",
        num_features: int = 10,
    ) -> TabularExplanationResult:
        """Explain a single prediction."""
        if method == "shap" and self.shap_explainer:
            return self._explain_shap(instance, num_features)
        elif method == "lime" and self.lime_explainer:
            return self._explain_lime(instance, num_features)
        else:
            return self._explain_fallback(instance, num_features)
    
    def _explain_shap(self, instance: np.ndarray, num_features: int) -> TabularExplanationResult:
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
        
        # Get expected value safely
        base_value = 0.0
        if hasattr(self.shap_explainer, 'expected_value'):
            ev = self.shap_explainer.expected_value
            if isinstance(ev, (list, np.ndarray)):
                base_value = float(ev[1] if len(ev) > 1 else ev[0])
            else:
                base_value = float(ev)
        
        return TabularExplanationResult(
            method="SHAP (TreeExplainer)",
            feature_importance=top_features,
            local_explanation={
                "shap_values": shap_values.tolist(),
                "base_value": base_value,
                "model_feature_names": self.feature_names,
            },
            visualization_base64=viz_base64,
            metadata={"num_features": num_features},
        )
    
    def _explain_lime(self, instance: np.ndarray, num_features: int) -> TabularExplanationResult:
        """Generate LIME explanation."""
        predict_fn = self.model.predict_proba if hasattr(self.model, 'predict_proba') else self.model.predict
        exp = self.lime_explainer.explain_instance(
            instance.flatten(), predict_fn, num_features=num_features
        )
        
        feature_importance = dict(exp.as_list())
        
        viz_base64 = self._create_lime_visualization(exp)
        
        return TabularExplanationResult(
            method="LIME",
            feature_importance=feature_importance,
            local_explanation=exp.as_map(),
            visualization_base64=viz_base64,
            metadata={"num_features": num_features},
        )
    
    def _explain_fallback(self, instance: np.ndarray, num_features: int) -> TabularExplanationResult:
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
        
        return TabularExplanationResult(
            method="Built-in",
            feature_importance=dict(sorted_features),
            metadata={"num_features": num_features, "fallback": True},
        )
    
    def explain_global(
        self,
        data: np.ndarray,
        method: str = "shap",
        max_samples: int = 500,
    ) -> TabularExplanationResult:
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
            
            return TabularExplanationResult(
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
    
    def _permutation_importance(self, data: np.ndarray) -> TabularExplanationResult:
        """Compute permutation importance."""
        from sklearn.inspection import permutation_importance
        
        if hasattr(self.model, 'predict_proba'):
            scoring = 'roc_auc'
        else:
            scoring = 'accuracy'
        
        # Use dummy y for unsupervised permutation importance
        result = permutation_importance(
            self.model, data, np.zeros(len(data)),
            n_repeats=10, random_state=42, scoring=scoring
        )
        
        feature_importance = dict(zip(self.feature_names, result.importances_mean.tolist()))
        sorted_features = sorted(
            feature_importance.items(), key=lambda x: x[1], reverse=True
        )
        
        return TabularExplanationResult(
            method="Permutation Importance",
            feature_importance=dict(sorted_features),
            global_explanation={
                "importances_mean": result.importances_mean.tolist(),
                "importances_std": result.importances_std.tolist(),
            },
        )
    
    def _create_shap_visualization(self, shap_values: np.ndarray, instance: np.ndarray) -> str:
        """Create SHAP waterfall plot as base64."""
        if not SHAP_AVAILABLE or plt is None:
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
        if not SHAP_AVAILABLE or plt is None:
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
        if not LIME_AVAILABLE or plt is None:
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


def create_tabular_explainer(
    model: Any,
    feature_names: List[str],
    background_data: np.ndarray = None,
    **kwargs
) -> TabularExplainer:
    """Factory function to create tabular explainer."""
    return TabularExplainer(
        model=model,
        feature_names=feature_names,
        background_data=background_data,
        **kwargs
    )


def explain_tabular_prediction(
    model: Any,
    instance: np.ndarray,
    feature_names: List[str],
    method: str = "auto",
    background_data: np.ndarray = None,
) -> TabularExplanationResult:
    """Convenience function to explain a single tabular prediction."""
    if method == "auto":
        method = "shap" if SHAP_AVAILABLE else "lime" if LIME_AVAILABLE else "fallback"
    
    explainer = create_tabular_explainer(
        model, feature_names, background_data
    )
    
    return explainer.explain_instance(instance, method=method)