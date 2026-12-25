from flask import Flask, render_template, request, jsonify
from openai import OpenAI
from windows_ocr import read_image
import os

app = Flask(__name__)

# --- API CONFIGURATION ---
@app.route('/')
def index():
    return render_template('index.html')

# MODULE 1: AI Prescription Scanner
@app.route('/analyze_prescription', methods=['POST'])
def analyze_prescription():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files['file']
    try:
        extracted_text = read_image(file.stream)
    except Exception:
        return jsonify({"error":"Could not read the image. Try a clear PNG or JPEG."}),400
    if not extracted_text:
        return jsonify({"analysis":"No text detected. Try better lighting."})
    if request.form.get('online') != 'yes':
        return jsonify({"detected":extracted_text,"analysis":"Local scan complete. Verify the text against the original."})
    try:
        client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPENROUTER_API_KEY"])
        response = client.chat.completions.create(
          model="google/gemini-2.0-flash-001",
          messages=[
            {"role": "system", "content": "You are a medical AI. Identify the medicine and its uses."},
            {"role": "user", "content": f"Analyze: {extracted_text}"}
          ]
        )
        return jsonify({"analysis": response.choices[0].message.content, "detected": extracted_text})
    except Exception as e:
        return jsonify({"detected":extracted_text,"analysis":"Online analysis unavailable. Local scan complete."})

# MODULE 2: Blood Sugar Logic
@app.route('/analyze_vitals', methods=['POST'])
def analyze_vitals():
    data = request.json
    sugar = float(data.get('sugar', 0))
    
    if sugar < 70:
        res = "⚠️ LOW SUGAR (Hypoglycemia). Please consume glucose."
    elif 70 <= sugar <= 100:
        res = "✅ NORMAL SUGAR. Your levels are healthy."
    elif 101 <= sugar <= 125:
        res = "🟡 PREDIABETIC. Monitor your diet and exercise."
    else:
        res = "🚨 HIGH SUGAR (Diabetes Range). Consult a doctor immediately."

    return jsonify({"result": res})

if __name__ == '__main__':
    app.run(host="127.0.0.1", port=5002, debug=False)