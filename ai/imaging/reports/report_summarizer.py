"""
Medical Report Summarization for MedTwinAI.

Provides structured summarization of radiology reports, ECG reports,
and other clinical documents using NLP.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from pathlib import Path
import re
import json

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False


@dataclass
class SummarizationResult:
    """Result of report summarization."""
    summary: str
    key_findings: List[str]
    impressions: List[str]
    recommendations: List[str]
    structured_data: Dict[str, Any]
    confidence: float
    model_used: str


class ReportSummarizer:
    """
    Medical report summarizer supporting:
    - Radiology reports (Chest X-ray, CT, MRI)
    - ECG reports
    - General clinical notes
    """
    
    def __init__(
        self,
        model_name: str = "facebook/bart-large-cnn",
        device: str = "cpu",
        use_clinical_model: bool = False,
    ):
        self.device = device
        self.model_name = model_name
        self.summarizer = None
        self.ner_model = None
        self.clinical_patterns = self._load_clinical_patterns()
        
        if TRANSFORMERS_AVAILABLE:
            self._load_models(use_clinical_model)
        
        if SPACY_AVAILABLE:
            try:
                self.nlp = spacy.load("en_core_web_sm")
            except OSError:
                self.nlp = None
        else:
            self.nlp = None
    
    def _load_models(self, use_clinical: bool):
        """Load summarization and NER models."""
        try:
            if use_clinical:
                self.summarizer = pipeline(
                    "summarization",
                    model="microsoft/BiomedNLP-PubMedBERT-base-uncased-abstract",
                    device=0 if self.device == "cuda" else -1,
                )
            else:
                self.summarizer = pipeline(
                    "summarization",
                    model=self.model_name,
                    device=0 if self.device == "cuda" else -1,
                )
        except Exception as e:
            print(f"Warning: Could not load summarization model: {e}")
            self.summarizer = None
        
        try:
            self.ner_model = pipeline(
                "ner",
                model="d4data/biomedical-ner-all",
                aggregation_strategy="simple",
                device=0 if self.device == "cuda" else -1,
            )
        except Exception:
            self.ner_model = None
    
    def _load_clinical_patterns(self) -> Dict:
        """Load regex patterns for clinical entity extraction."""
        return {
            "measurements": re.compile(
                r'\b(\d+(?:\.\d+)?)\s*(mm|cm|mL|L|mg/dL|mmHg|bpm|°[CF]|%)\b',
                re.IGNORECASE
            ),
            "anatomy": re.compile(
                r'\b(heart|lung|lungs|chest|thorax|mediastinum|pleura|pericardium|'
                r'aorta|pulmonary|cardiac|ventricle|atrium|valve|artery|vein)\b',
                re.IGNORECASE
            ),
            "pathology": re.compile(
                r'\b(atelectasis|cardiomegaly|consolidation|edema|effusion|'
                r'pneumonia|pneumothorax|fracture|lesion|nodule|mass|opacity|'
                r'infiltrate|infiltration|thickening|calcification|hypertrophy|'
                r'dilatation|enlargement|normal|unremarkable|clear)\b',
                re.IGNORECASE
            ),
            "negation": re.compile(
                r'\b(no|without|absence of|negative for|rule out|denies|free of)\b',
                re.IGNORECASE
            ),
            "uncertainty": re.compile(
                r'\b(possibly|probably|likely|suggestive of|consistent with|'
                r'cannot exclude|questionable|equivocal|may represent)\b',
                re.IGNORECASE
            ),
            "recommendations": re.compile(
                r'\b(recommend|suggest|consider|follow.up|repeat|correlation|'
                f'clinical correlation|further evaluation|additional imaging)\b',
                re.IGNORECASE
            ),
        }
    
    def summarize(
        self,
        report_text: str,
        report_type: str = "general",
        max_length: int = 150,
        min_length: int = 50,
    ) -> SummarizationResult:
        """Summarize a medical report."""
        cleaned_text = self._clean_text(report_text)
        
        summary = self._generate_summary(cleaned_text, max_length, min_length)
        
        key_findings = self._extract_key_findings(cleaned_text, report_type)
        impressions = self._extract_impressions(cleaned_text)
        recommendations = self._extract_recommendations(cleaned_text)
        structured_data = self._extract_structured_data(cleaned_text, report_type)
        
        confidence = self._compute_confidence(summary, key_findings)
        model_used = self.model_name if self.summarizer else "rule-based"
        
        return SummarizationResult(
            summary=summary,
            key_findings=key_findings,
            impressions=impressions,
            recommendations=recommendations,
            structured_data=structured_data,
            confidence=confidence,
            model_used=model_used,
        )
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize report text."""
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[^\w\s\.\,\;\:\-\(\)\[\]\/\%\°]', '', text)
        return text.strip()
    
    def _generate_summary(self, text: str, max_len: int, min_len: int) -> str:
        """Generate summary using transformer or extractive method."""
        if self.summarizer and len(text.split()) > 50:
            try:
                result = self.summarizer(text, max_length=max_len, min_length=min_len, do_sample=False)
                return result[0]['summary_text']
            except Exception:
                pass
        
        return self._extractive_summary(text, max_len)
    
    def _extractive_summary(self, text: str, max_len: int) -> str:
        """Simple extractive summarization."""
        sentences = re.split(r'(?<=[.!?])\s+', text)
        scored_sentences = []
        
        for sent in sentences:
            score = 0
            sent_lower = sent.lower()
            
            if any(kw in sent_lower for kw in ['finding', 'impression', 'conclusion', 'diagnosis']):
                score += 3
            if any(kw in sent_lower for kw in ['recommend', 'suggest', 'follow']):
                score += 2
            if self.clinical_patterns["pathology"].search(sent):
                score += 2
            if self.clinical_patterns["measurements"].search(sent):
                score += 1
            
            scored_sentences.append((score, sent))
        
        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        summary_sentences = [s for _, s in scored_sentences[:3]]
        
        summary = ' '.join(summary_sentences)
        if len(summary) > max_len:
            summary = summary[:max_len].rsplit(' ', 1)[0] + '...'
        
        return summary
    
    def _extract_key_findings(self, text: str, report_type: str) -> List[str]:
        """Extract key clinical findings."""
        findings = []
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        for sent in sentences:
            sent_lower = sent.lower()
            
            if any(kw in sent_lower for kw in [
                'finding', 'shows', 'demonstrates', 'reveals', 'indicates',
                'evidence of', 'consistent with', 'suggestive of'
            ]):
                pathology_matches = self.clinical_patterns["pathology"].findall(sent)
                if pathology_matches:
                    findings.append(sent.strip())
                elif self.clinical_patterns["measurements"].search(sent):
                    findings.append(sent.strip())
        
        if report_type == "chest_xray":
            cxr_findings = self._extract_cxr_findings(text)
            findings.extend(cxr_findings)
        elif report_type == "ecg":
            ecg_findings = self._extract_ecg_findings(text)
            findings.extend(ecg_findings)
        
        return list(dict.fromkeys(findings))[:10]
    
    def _extract_cxr_findings(self, text: str) -> List[str]:
        """Extract chest X-ray specific findings."""
        findings = []
        cxr_keywords = [
            'cardiomegaly', 'atelectasis', 'effusion', 'consolidation',
            'edema', 'pneumonia', 'pneumothorax', 'fracture',
            'lung opacity', 'pleural', 'mediastinum', 'heart size',
            'vascular', 'hilar', 'costophrenic', 'diaphragm'
        ]
        
        sentences = re.split(r'(?<=[.!?])\s+', text)
        for sent in sentences:
            if any(kw in sent.lower() for kw in cxr_keywords):
                findings.append(sent.strip())
        
        return findings
    
    def _extract_ecg_findings(self, text: str) -> List[str]:
        """Extract ECG specific findings."""
        findings = []
        ecg_keywords = [
            'rhythm', 'rate', 'axis', 'interval', 'pr', 'qr', 'qrs', 'qt',
            'st', 't wave', 'p wave', 'atrial', 'ventricular', 'block',
            'hypertrophy', 'infarct', 'ischemia', 'normal sinus'
        ]
        
        sentences = re.split(r'(?<=[.!?])\s+', text)
        for sent in sentences:
            if any(kw in sent.lower() for kw in ecg_keywords):
                findings.append(sent.strip())
        
        return findings
    
    def _extract_impressions(self, text: str) -> List[str]:
        """Extract impression/conclusion section."""
        impressions = []
        
        impression_section = re.search(
            r'(impression|conclusion|diagnosis|summary):\s*(.*?)(?:\n\n|\Z)',
            text, re.IGNORECASE | re.DOTALL
        )
        
        if impression_section:
            imp_text = impression_section.group(2)
            sentences = re.split(r'(?<=[.!?])\s+', imp_text)
            impressions = [s.strip() for s in sentences if s.strip()]
        
        return impressions
    
    def _extract_recommendations(self, text: str) -> List[str]:
        """Extract recommendations."""
        recommendations = []
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        for sent in sentences:
            if self.clinical_patterns["recommendations"].search(sent):
                recommendations.append(sent.strip())
        
        return recommendations
    
    def _extract_structured_data(self, text: str, report_type: str) -> Dict:
        """Extract structured clinical data."""
        structured = {
            "measurements": [],
            "anatomical_sites": [],
            "pathologies": [],
            "negated_findings": [],
            "uncertain_findings": [],
        }
        
        for match in self.clinical_patterns["measurements"].finditer(text):
            structured["measurements"].append({
                "value": match.group(1),
                "unit": match.group(2),
                "context": text[max(0, match.start()-50):match.end()+50],
            })
        
        for match in self.clinical_patterns["anatomy"].finditer(text):
            structured["anatomical_sites"].append(match.group(1).lower())
        
        for match in self.clinical_patterns["pathology"].finditer(text):
            start = max(0, match.start() - 100)
            context = text[start:match.end()]
            is_negated = bool(self.clinical_patterns["negation"].search(context))
            is_uncertain = bool(self.clinical_patterns["uncertainty"].search(context))
            
            finding = {
                "pathology": match.group(1).lower(),
                "context": context.strip(),
                "negated": is_negated,
                "uncertain": is_uncertain,
            }
            
            if is_negated:
                structured["negated_findings"].append(finding)
            elif is_uncertain:
                structured["uncertain_findings"].append(finding)
            else:
                structured["pathologies"].append(finding)
        
        structured["anatomical_sites"] = list(set(structured["anatomical_sites"]))
        
        return structured
    
    def _compute_confidence(self, summary: str, findings: List[str]) -> float:
        """Compute confidence score for summarization."""
        confidence = 0.5
        
        if self.summarizer:
            confidence += 0.3
        
        if findings:
            confidence += min(0.2, len(findings) * 0.02)
        
        if len(summary.split()) > 20:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def batch_summarize(
        self,
        reports: List[Dict[str, str]],
        report_type: str = "general",
    ) -> List[SummarizationResult]:
        """Summarize multiple reports."""
        return [self.summarize(r["text"], report_type) for r in reports]


class ECGReportSummarizer(ReportSummarizer):
    """Specialized summarizer for ECG reports."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ecg_patterns = {
            "rhythm": re.compile(r'(sinus rhythm|atrial fibrillation|atrial flutter|junctional rhythm|ventricular rhythm|paced rhythm)', re.IGNORECASE),
            "rate": re.compile(r'(rate|heart rate)\s*:?\s*(\d+)', re.IGNORECASE),
            "axis": re.compile(r'axis\s*:?\s*([\-\+]?\d+)', re.IGNORECASE),
            "intervals": re.compile(r'(PR|QRS|QT|QTc)\s*:?\s*(\d+)', re.IGNORECASE),
        }
    
    def summarize(self, report_text: str, **kwargs) -> SummarizationResult:
        result = super().summarize(report_text, report_type="ecg", **kwargs)
        
        ecg_data = self._extract_ecg_parameters(report_text)
        result.structured_data["ecg_parameters"] = ecg_data
        
        return result
    
    def _extract_ecg_parameters(self, text: str) -> Dict:
        """Extract structured ECG parameters."""
        params = {}
        
        rhythm_match = self.ecg_patterns["rhythm"].search(text)
        if rhythm_match:
            params["rhythm"] = rhythm_match.group(1)
        
        rate_match = self.ecg_patterns["rate"].search(text)
        if rate_match:
            params["rate"] = int(rate_match.group(2))
        
        axis_match = self.ecg_patterns["axis"].search(text)
        if axis_match:
            params["axis"] = int(axis_match.group(1))
        
        intervals = {}
        for match in self.ecg_patterns["intervals"].finditer(text):
            intervals[match.group(1).upper()] = int(match.group(2))
        if intervals:
            params["intervals"] = intervals
        
        return params


class RadiologyReportSummarizer(ReportSummarizer):
    """Specialized summarizer for radiology reports."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.radlex_patterns = self._load_radlex_patterns()
    
    def _load_radlex_patterns(self) -> Dict:
        """Load RadLex-based patterns for radiology."""
        return {
            "anatomical_location": re.compile(
                r'\b(right|left|upper|lower|middle|lower|lateral|medial|'
                r'anterior|posterior|superior|inferior|apical|basal|hilar)\b',
                re.IGNORECASE
            ),
            "size_descriptor": re.compile(
                r'\b(small|large|enlarged|reduced|normal.size|increased|decreased)\b',
                re.IGNORECASE
            ),
            "density": re.compile(
                r'\b(opacity|lucency|consolidation|ground.glass|reticular|nodular|'
                r'linear|mass|lesion|nodule)\b',
                re.IGNORECASE
            ),
        }
    
    def summarize(self, report_text: str, **kwargs) -> SummarizationResult:
        result = super().summarize(report_text, report_type="chest_xray", **kwargs)
        
        radlex_data = self._extract_radlex_features(report_text)
        result.structured_data["radlex_features"] = radlex_data
        
        return result
    
    def _extract_radlex_features(self, text: str) -> Dict:
        """Extract RadLex-structured features."""
        features = {}
        
        for key, pattern in self.radlex_patterns.items():
            matches = pattern.findall(text)
            if matches:
                features[key] = list(set(matches))
        
        return features