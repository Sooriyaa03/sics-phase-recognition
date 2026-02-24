// src/api.js

export async function predictPhases(file, doctor) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("doctor", doctor); // 👨‍⚕️ send surgeon name

  const response = await fetch("http://127.0.0.1:8000/predict", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const err = await response.json();
    throw new Error(err.detail || "Prediction failed");
  }

  return response.json();
}