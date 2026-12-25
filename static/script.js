function showScreen(id) {
    document.querySelectorAll('.screen').forEach(s => s.style.display = 'none');
    document.getElementById(id).style.display = 'block';
}

async function analyzeMedicine() {
    const fileInput = document.getElementById('imageInput');
    const resultDiv = document.getElementById('medicineResult');
    const loader = document.getElementById('loader');

    if (!fileInput.files[0]) return alert("Select image!");

    resultDiv.innerHTML = "";
    loader.style.display = "block";

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);

    if (document.getElementById('onlineScan').checked) formData.append('online','yes');
    try {
        const response = await fetch('/analyze_prescription', { method: 'POST', body: formData });
        const data = await response.json();
        resultDiv.style.whiteSpace = 'pre-wrap';
        resultDiv.textContent = [data.detected, data.analysis || data.error].filter(Boolean).join('\n\n');
    } catch {
        resultDiv.textContent = 'Scan failed. Check that Health Analyzer is running.';
    } finally {
        loader.style.display = 'none';
    }
}

async function analyzeBloodSugar() {
    const sugarVal = document.getElementById('sugarInput').value;
    const resultDiv = document.getElementById('bloodResult');

    const response = await fetch('/analyze_vitals', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ sugar: sugarVal })
    });
    const data = await response.json();
    resultDiv.innerHTML = data.result;
}