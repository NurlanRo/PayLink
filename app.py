
from flask import Flask, render_template_string

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="az">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PayLink | Ödəniş</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    min-height: 100vh;
    background: #080d18;
    color: #fff;
    font-family: Arial, sans-serif;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 20px;
}
.container {
    width: 100%;
    max-width: 430px;
    background: #121c2e;
    border: 1px solid #263650;
    border-radius: 20px;
    padding: 28px;
    box-shadow: 0 20px 60px #0008;
}
.logo {
    font-size: 25px;
    font-weight: bold;
    color: #70a7ff;
}
h1 { font-size: 25px; margin-top: 30px; }
.muted { color: #91a0b7; font-size: 14px; }
.amount {
    background: #1c2a40;
    padding: 22px;
    border-radius: 14px;
    margin: 22px 0;
}
.amount strong { font-size: 32px; }
label {
    display: block;
    margin: 18px 0 8px;
    color: #bdc9da;
    font-size: 13px;
}
input {
    width: 100%;
    padding: 15px;
    background: #0b1424;
    border: 1px solid #34445d;
    border-radius: 10px;
    color: white;
    font-size: 15px;
}
button {
    width: 100%;
    padding: 16px;
    margin-top: 25px;
    border: 0;
    border-radius: 11px;
    background: #3978ed;
    color: white;
    font-size: 16px;
    font-weight: bold;
}
.notice {
    text-align: center;
    font-size: 12px;
    color: #91a0b7;
    margin-top: 20px;
    line-height: 1.5;
}
</style>
</head>
<script>
function startCheck() {
    const button = document.getElementById("payButton");
    const checking = document.getElementById("checking");
    const progress = document.getElementById("progress");
    const timer = document.getElementById("timer");
    const status = document.getElementById("status");

    let seconds = 15;

    button.disabled = true;
    button.innerText = "Yoxlanılır...";
    checking.style.display = "block";
    status.innerText = "Demo yoxlaması aparılır...";

    const interval = setInterval(() => {
        seconds--;

        timer.innerText = seconds + " saniyə";
        progress.style.width = ((15 - seconds) / 15 * 100) + "%";

        if (seconds <= 0) {
            clearInterval(interval);
            status.innerText = "Demo yoxlama tamamlandı!";
            timer.innerText = "Real ödəniş həyata keçirilmədi.";
            button.innerText = "Yenidən yoxla";
            button.disabled = false;
        }
    }, 1000);
}
</script>
<body>
<div class="container">
    <div class="logo">PayLink.</div>
    <h1>Ödəniş səhifəsi</h1>
    <p class="muted">Ödəniş məlumatları</p>

    <div class="amount">
        <p class="muted">ÖDƏNİŞ MƏBLƏĞİ</p>
        <strong>50.00 AZN</strong>
    </div>

    <label>Kart məlumatları</label>
    <input placeholder="Kart nömrəsi" disabled>

    <label>Son istifadə tarixi</label>
    <input placeholder="AA/İİ" disabled>

    <label>CVV</label>
    <input placeholder="***" disabled>

    <button id="payButton" type="button" onclick="startCheck()">Ödəniş
</button>
    <div id="checking" style="display:none; margin-top:20px;">
    <p id="status">Ödəniş yoxlanılır...</p>
    <div style="background:#263650;height:9px;border-radius:10px;overflow:hidden;">
        <div id="progress" style="width:0%;height:100%;background:#3978ed;transition:width 1s linear;"></div>
    </div>
    <p id="timer">15 saniyə</p>
</div>
    <p class="notice">
        Kart məlumatlarının düzgün yazılmasından əmin olun. 
    </p>
</div>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/health")
def health():
    return {"status": "ok"}
