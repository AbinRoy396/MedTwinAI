const form = document.getElementById('patient-form');
const resultBox = document.getElementById('result');

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form).entries());
  const payload = {
    ...data,
    age: Number(data.age),
    bmi: Number(data.bmi),
    systolic_bp: Number(data.systolic_bp),
    diastolic_bp: Number(data.diastolic_bp),
    cholesterol: Number(data.cholesterol),
    glucose: Number(data.glucose),
    smoking: Number(data.smoking),
    exercise: Number(data.exercise),
    family_history: Number(data.family_history),
  };

  resultBox.textContent = 'Sending request...';

  try {
    const response = await fetch('http://127.0.0.1:8000/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    const result = await response.json();
    resultBox.textContent = JSON.stringify(result, null, 2);
  } catch (error) {
    resultBox.textContent = `Request failed: ${error.message}`;
  }
});
