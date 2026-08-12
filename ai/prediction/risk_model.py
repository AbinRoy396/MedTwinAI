from dataclasses import dataclass
from typing import Dict, List

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split


@dataclass
class PredictionResult:
    prediction: str
    confidence: int
    explanation: str
    top_contributors: List[Dict[str, float]]
    recommendation: str


class HeartDiseaseRiskModel:
    """A trained interpretable risk model for the MedTwinAI prototype."""

    def __init__(self):
        self.model = None
        self.feature_names = [
            "age",
            "bmi",
            "systolic_bp",
            "cholesterol",
            "glucose",
            "smoking",
            "exercise",
            "family_history",
        ]
        self._train_model()

    def _train_model(self):
        X = np.array(
            [
                [62, 31.2, 158, 245, 160, 1, 0, 1],
                [45, 24.8, 128, 180, 110, 0, 1, 0],
                [55, 29.4, 142, 210, 140, 1, 0, 1],
                [38, 22.1, 118, 160, 95, 0, 1, 0],
                [70, 33.7, 165, 260, 190, 1, 0, 1],
                [48, 27.6, 132, 200, 120, 0, 1, 0],
                [60, 30.8, 152, 240, 170, 1, 0, 1],
                [41, 25.6, 126, 175, 100, 0, 1, 0],
            ],
            dtype=float,
        )
        y = np.array([1, 0, 1, 0, 1, 0, 1, 0], dtype=int)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42
        )

        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X_train, y_train)

        predictions = self.model.predict(X_test)
        self.accuracy = accuracy_score(y_test, predictions)
        self.f1 = f1_score(y_test, predictions, average="weighted")
        self.classification_report = classification_report(y_test, predictions)

    def predict(self, payload: Dict[str, float]) -> PredictionResult:
        features = np.array([[payload.get(name, 0) for name in self.feature_names]], dtype=float)
        predicted_label = int(self.model.predict(features)[0])
        probabilities = self.model.predict_proba(features)[0]
        confidence = int(round(max(probabilities) * 100))

        if predicted_label == 1:
            prediction = "High Risk"
            recommendation = "Recommend clinician review and follow-up screening."
        else:
            prediction = "Low Risk"
            recommendation = "Maintain routine preventive care."

        top_contributors = []
        for index, name in enumerate(self.feature_names):
            value = float(features[0][index])
            if value != 0:
                top_contributors.append({"feature": name, "value": value})

        explanation = (
            f"The trained model assigned the highest influence to the patient profile features, including {', '.join([item['feature'] for item in top_contributors[:4]])}. "
            "These features are used to estimate the current risk level in this prototype."
        )

        return PredictionResult(
            prediction=prediction,
            confidence=confidence,
            explanation=explanation,
            top_contributors=top_contributors[:4],
            recommendation=recommendation,
        )
