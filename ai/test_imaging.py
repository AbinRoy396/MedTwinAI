#!/usr/bin/env python
"""
Test script for MedTwinAI medical imaging components.
"""

import sys
from pathlib import Path
import numpy as np
from PIL import Image
import io
import base64

sys.path.insert(0, str(Path(__file__).parent.parent))

from ai.imaging.ecg.ecg_model import ECGModel, ECGAnalysisResult
from ai.imaging.chest_xray.chest_xray_model import ChestXrayModel, ChestXrayAnalysisResult
from ai.imaging.multimodal.fusion_model import MultimodalFusionModel, FusionResult
from ai.imaging.reports.report_summarizer import ReportSummarizer, ECGReportSummarizer, RadiologyReportSummarizer
from ai.imaging.explainability.explainer import ModelExplainer


def test_ecg_model():
    """Test ECG model inference."""
    print("Testing ECG Model...")
    
    model = ECGModel()
    
    ecg_signal = np.random.randn(12, 1000).astype(np.float32)
    t = np.linspace(0, 10, 1000)
    for lead in range(12):
        ecg_signal[lead] += 0.5 * np.sin(2 * np.pi * 1.2 * t)
    
    result = model.predict(ecg_signal)
    
    assert isinstance(result, ECGAnalysisResult)
    assert isinstance(result.predictions, dict)
    assert len(result.predictions) == 5
    assert result.risk_level in ["Low Risk", "Moderate Risk", "High Risk"]
    assert 0 <= result.confidence <= 1
    assert len(result.contributors) > 0
    
    print(f"  Risk Level: {result.risk_level}")
    print(f"  Confidence: {result.confidence:.2%}")
    print(f"  Top predictions: {result.top_predictions}")
    print("  ✓ ECG Model test passed")


def test_cxr_model():
    """Test Chest X-ray model inference."""
    print("Testing Chest X-ray Model...")
    
    model = ChestXrayModel()
    
    img_array = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)
    
    result = model.predict(img)
    
    assert isinstance(result, ChestXrayAnalysisResult)
    assert isinstance(result.predictions, dict)
    assert len(result.predictions) == 7
    assert result.risk_level in ["Low Risk", "Moderate Risk", "High Risk"]
    assert 0 <= result.confidence <= 1
    
    print(f"  Risk Level: {result.risk_level}")
    print(f"  Confidence: {result.confidence:.2%}")
    print(f"  Top predictions: {result.top_predictions}")
    print("  ✓ Chest X-ray Model test passed")


def test_fusion_model():
    """Test multimodal fusion model."""
    print("Testing Multimodal Fusion Model...")
    
    model = MultimodalFusionModel()
    
    tabular_data = {
        "age": 62, "bmi": 31.2, "systolic_bp": 158,
        "cholesterol": 245, "glucose": 160,
        "smoking": 1, "exercise": 0, "family_history": 1
    }
    
    ecg_signal = np.random.randn(12, 1000).astype(np.float32)
    img_array = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)
    
    result = model.predict(
        tabular_data=tabular_data,
        ecg_data=ecg_signal,
        cxr_image=img,
    )
    
    assert isinstance(result, FusionResult)
    assert result.prediction in ["Low Risk", "High Risk"]
    assert 0 <= result.confidence <= 100
    assert "tabular" in result.modality_contributions
    assert "ecg" in result.modality_contributions
    assert "cxr" in result.modality_contributions
    
    print(f"  Prediction: {result.prediction}")
    print(f"  Confidence: {result.confidence:.1f}%")
    print(f"  Modality contributions: {result.modality_contributions}")
    print("  ✓ Fusion Model test passed")


def test_report_summarizer():
    """Test report summarization."""
    print("Testing Report Summarizer...")
    
    summarizer = ReportSummarizer()
    
    report_text = """
    CHEST X-RAY REPORT
    
    FINDINGS: The heart size is within normal limits. The mediastinal contours are normal.
    There is a small right pleural effusion. No pneumothorax. The lungs are clear
    without evidence of consolidation, edema, or mass. The visualized bony structures
    are intact without fracture.
    
    IMPRESSION: 1. Small right pleural effusion. 2. Otherwise normal chest radiograph.
    
    RECOMMENDATION: Clinical correlation. Follow-up chest X-ray if clinically indicated.
    """
    
    result = summarizer.summarize(report_text, report_type="chest_xray")
    
    assert hasattr(result, 'summary')
    assert hasattr(result, 'key_findings')
    assert hasattr(result, 'impressions')
    assert hasattr(result, 'recommendations')
    assert hasattr(result, 'structured_data')
    
    print(f"  Summary: {result.summary[:100]}...")
    print(f"  Key findings: {result.key_findings[:3]}")
    print(f"  Confidence: {result.confidence:.2f}")
    print("  ✓ Report Summarizer test passed")


def test_ecg_report_summarizer():
    """Test ECG report summarizer."""
    print("Testing ECG Report Summarizer...")
    
    summarizer = ECGReportSummarizer()
    
    ecg_report = """
    ECG REPORT
    
    Rhythm: Normal sinus rhythm
    Rate: 72 bpm
    Axis: 45 degrees
    PR Interval: 160 ms
    QRS Duration: 90 ms
    QT Interval: 400 ms
    QTc: 420 ms
    
    No ST-T wave abnormalities. No pathological Q waves.
    Normal ECG.
    """
    
    result = summarizer.summarize(ecg_report)
    
    assert "ecg_parameters" in result.structured_data
    ecg_params = result.structured_data["ecg_parameters"]
    
    print(f"  ECG Parameters: {ecg_params}")
    print(f"  Summary: {result.summary[:100]}...")
    print("  ✓ ECG Report Summarizer test passed")


def test_explainability():
    """Test explainability module."""
    print("Testing Explainability...")
    
    from ai.diseases.heart_disease import HeartDiseaseModel
    
    model = HeartDiseaseModel()
    feature_names = model.feature_names
    
    background_data = np.random.rand(100, len(feature_names))
    background_data[:, 0] = background_data[:, 0] * 50 + 30
    background_data[:, 1] = background_data[:, 1] * 20 + 18
    
    explainer = ModelExplainer(
        model=model.model,
        feature_names=feature_names,
        model_type="tabular",
        background_data=background_data,
    )
    
    instance = np.array([[62, 31.2, 158, 245, 160, 1, 0, 1]], dtype=np.float32)
    
    result = explainer.explain_instance(instance, method="shap")
    
    assert result.method in ["SHAP", "Built-in"]
    assert isinstance(result.feature_importance, dict)
    assert len(result.feature_importance) > 0
    
    print(f"  Method: {result.method}")
    print(f"  Top features: {list(result.feature_importance.keys())[:5]}")
    print("  ✓ Explainability test passed")


def test_api_endpoints():
    """Test API endpoint data structures."""
    print("Testing API endpoint data structures...")
    
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))
    
    from app.main import (
        ECGInput, ChestXrayInput, MultimodalInput, 
        ReportSummarizationInput, ExplainabilityInput
    )
    
    ecg_input = ECGInput(
        ecg_signal=np.random.randn(12, 1000).tolist(),
        sampling_rate=100,
    )
    assert ecg_input.sampling_rate == 100
    
    img = Image.fromarray(np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8))
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    img_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    
    cxr_input = ChestXrayInput(
        image_base64=img_b64,
        view="PA",
    )
    assert cxr_input.view == "PA"
    
    multimodal_input = MultimodalInput(
        tabular_data={"age": 62, "bmi": 31.2},
        ecg_signal=np.random.randn(12, 1000).tolist(),
        image_base64=img_b64,
    )
    assert "age" in multimodal_input.tabular_data
    
    report_input = ReportSummarizationInput(
        report_text="Test report text for summarization.",
        report_type="general",
    )
    assert report_input.report_type == "general"
    
    explain_input = ExplainabilityInput(
        model_type="tabular",
        instance_data={"age": 62, "bmi": 31.2},
        method="auto",
    )
    assert explain_input.method == "auto"
    
    print("  ✓ API endpoint data structures test passed")


def run_all_tests():
    """Run all tests."""
    print("=" * 60)
    print("MedTwinAI Medical Imaging Component Tests")
    print("=" * 60)
    
    tests = [
        test_ecg_model,
        test_cxr_model,
        test_fusion_model,
        test_report_summarizer,
        test_ecg_report_summarizer,
        test_explainability,
        test_api_endpoints,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"  ✗ {test.__name__} FAILED: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
        print()
    
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)