"""
Medical Imaging AI Module for MedTwinAI.

This module provides:
- ECG analysis (PTB-XL dataset)
- Chest X-ray analysis (CheXpert dataset)
- Multimodal fusion (imaging + tabular)
- Report summarization
- Explainable AI (SHAP/LIME)
"""

from ai.imaging.ecg.ecg_model import ECGModel, ECGAnalysisResult
from ai.imaging.chest_xray.chest_xray_model import ChestXrayModel, ChestXrayAnalysisResult
from ai.imaging.multimodal.fusion_model import MultimodalFusionModel, FusionResult
from ai.imaging.reports.report_summarizer import ReportSummarizer, SummarizationResult
from ai.imaging.explainability.explainer import ModelExplainer, ExplanationResult

__all__ = [
    "ECGModel",
    "ECGAnalysisResult",
    "ChestXrayModel",
    "ChestXrayAnalysisResult",
    "MultimodalFusionModel",
    "FusionResult",
    "ReportSummarizer",
    "SummarizationResult",
    "ModelExplainer",
    "ExplanationResult",
]