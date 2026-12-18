
import os
import hmac
import secrets
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone

from flask import (
    Flask, request, redirect, url_for,
    render_template_string, session, jsonify, abort
)

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]

app.config.update(
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)

# Demo məlumatları yaddaşda saxlanılır.
# Server yenidən başladıqda sıfırlanır.
payments = {}

def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]

def check_csrf():
    supplied = request.form.get("csrf", "")
    expected = session.get("csrf", "")
    if not expected or not hmac.compare_digest(supplied, expected):
        abort(403)

HOME = """
<!doctype html>
<html lang="az">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PayLink</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#080d18;color:white;font-family:Arial;
display:flex;justify-content:center;align-items:center;min-height:100vh;padding:20px}
.card{width:100%;max-width:430px;background:#121c2e;border:1px solid #263650;
border-radius:20px;padding:28px}
.logo{font-size:25px;font-weight:bold;color:#70a7ff}
h1{margin-top:30px}
label{display:block;margin:18px 0 8px;color:#bdc9da}
input{width:100%;padding:15px;background:#0b1424;border:1px solid #34445d;
border-radius:10px;color:white;font-size:16px}
button{width:100%;padding:16px;margin-top:22px;border:0;border-radius:10px;
background:#3978ed;color:white;font-weight:bold;font-size:16px}
.note{color:#91a0b7;font-size:12px;line-height:1.5;text-align:center}
</style>
</head>
<body>
<div class="card">
<div class="logo">PayLink.</div>
<h1>Ödəniş sorğusu</h1>
<p style="color:#91a0b7">Demo ödəniş sorğusu yarat</p>
<form method="post" action="/create">
<label>Məbləğ (AZN)</label>
<input name="amount" type="number" min="0.01" max="100000"
step="0.01" placeholder="50.00" required>
<label>Ödəniş açıqlaması</label>
<input name="description" maxlength="100"
placeholder="Məhsul və ya xidmət" required>
<button type="submit">Ödəniş sorğusu yarat</button>
</form>
<p class="note">Kart məlumatlarının düzgünlüyündən əmin olun.</p>
</div>
</body>
</html>
"""

PAYMENT_PAGE = """
<!doctype html>
<html lang="az">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PayLink | Ödəniş statusu</title>
<style>
body{margin:0;background:#080d18;color:white;font-family:Arial;
display:flex;justify-content:center;align-items:center;min-height:100vh;padding:20px}
.card{width:100%;max-width:430px;background:#121c2e;border:1px solid #263650;
border-radius:20px;padding:28px;text-align:center}
.logo{font-size:25px;font-weight:bold;color:#70a7ff;text-align:left}
.amount{font-size:34px;font-weight:bold;margin:25px 0}
.status{background:#1c2a40;border-radius:12px;padding:20px;margin-top:20px}
.note{font-size:12px;color:#91a0b7;line-height:1.5}
</style>
</head>
<body>
<div class="card">
<div class="logo">PayLink.</div>
<h2>Ödəniş sorğusu</h2>
<p>{{ payment.description }}</p>
<div class="amount">{{ payment.amount }} AZN</div>
<div class="status">
<h3 id="status">Ödəniş gözlənilir</h3>
<p id="message">Təsdiqləmə gözlənilir.</p>
</div>
<p class="note">Demo sistemidir. Real bank ödənişi aparılmır.</p>
</div>
<script>
const paymentId = {{ payment.id|tojson }};

async function refreshStatus() {
    try {
        const response = await fetch("/api/payment/" + paymentId);
        if (!response.ok) return;

        const data = await response.json();
        const status = document.getElementById("status");
        const message = document.getElementById("message");

        if (data.status === "paid") {
            status.textContent = "Demo ödəniş tamamlandı";
            message.textContent = "Admin ödənişi tamamlandı kimi təsdiqlədi.";
        } else if (data.status === "cancelled") {
            status.textContent = "Ödəniş ləğv edildi";
            message.textContent = "Admin bu sorğunu ləğv etdi.";
        } else {
            status.textContent = "Ödəniş gözlənilir";
            message.textContent = "Admin təsdiqini gözləyin.";
            setTimeout(refreshStatus, 2000);
        }
    } catch (error) {
        setTimeout(refreshStatus, 4000);
    }
}
refreshStatus();
</script>
</body>
</html>
"""

ADMIN_PAGE = """
<!doctype html>
<html lang="az">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PayLink Admin</title>
<style>
body{margin:0;background:#080d18;color:white;font-family:Arial;padding:20px}
.wrap{max-width:900px;margin:auto}
.card{background:#121c2e;border:1px solid #263650;border-radius:14px;
padding:20px;margin:15px 0;overflow-wrap:anywhere}
input{padding:12px;background:#0b1424;color:white;border:1px solid #34445d;
border-radius:8px}
button{padding:11px 16px;border:0;border-radius:8px;color:white;
font-weight:bold;margin:5px 5px 5px 0}
.complete{background:#16845b}
.cancel{background:#b83d4c}
a{color:#83b6ff}
.small{color:#9aabc2;font-size:13px}
</style>
</head>
<body>
<div class="wrap">
<h1>PayLink Admin</h1>
{% if not logged_in %}
<div class="card">
<h3>Admin girişi</h3>
<form method="post">
<input type="hidden" name="csrf" value="{{ token }}">
<input type="password" name="password" placeholder="Admin parolu" required>
<button class="complete">Daxil ol</button>
</form>
</div>
{% else %}
<p><a href="/admin">Yenilə</a> | <a href="/logout">Çıxış</a></p>
<h2>Ödəniş sorğuları</h2>
{% for p in rows %}
<div class="card">
<h3>{{ p.description }}</h3>
<p><b>{{ p.amount }} AZN</b></p>
<p>İD: {{ p.id }}</p>
<p>Status:
{% if p.status == "pending" %}Gözləyir
{% elif p.status == "paid" %}Tamamlandı
{% else %}Ləğv edildi{% endif %}
</p>
<p class="small">{{ p.time }}</p>
<p><a href="/payment/{{ p.id }}" target="_blank">Müştəri səhifəsini aç</a></p>
{% if p.status == "pending" %}
<form method="post" action="/admin/action/{{ p.id }}/complete" style="display:inline">
<input type="hidden" name="csrf" value="{{ token }}">
<button class="complete">Tamamla</button>
</form>
<form method="post" action="/admin/action/{{ p.id }}/cancel" style="display:inline">
<input type="hidden" name="csrf" value="{{ token }}">
<button class="cancel">Ləğv et</button>
</form>
{% endif %}
</div>
{% else %}
<p>Hələ ödəniş sorğusu yoxdur.</p>
{% endfor %}
{% endif %}
</div>
</body>
</html>
"""

@app.get("/")
def home():
    return render_template_string(HOME)

@app.post("/create")
def create_payment():
    raw_amount = request.form.get("amount", "")
    description = request.form.get("description", "").strip()[:100]

    try:
        amount = Decimal(raw_amount).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        abort(400)

    if not amount.is_finite() or amount <= 0 or amount > 100000:
        abort(400)
    if not description:
        abort(400)

    payment_id = secrets.token_urlsafe(9)
    payments[payment_id] = {
        "id": payment_id,
        "amount": str(amount),
        "description": description,
        "status": "pending",
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    }
    return redirect(url_for("payment_page", payment_id=payment_id))

@app.get("/payment/<payment_id>")
def payment_page(payment_id):
    payment = payments.get(payment_id)
    if not payment:
        abort(404)
    return render_template_string(PAYMENT_PAGE, payment=payment)

@app.get("/api/payment/<payment_id>")
def payment_status(payment_id):
    payment = payments.get(payment_id)
    if not payment:
        abort(404)
    return jsonify({"status": payment["status"]})

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        check_csrf()
        supplied = request.form.get("password", "")
        if not hmac.compare_digest(supplied, ADMIN_PASSWORD):
            abort(401)
        session["admin"] = True
        session.pop("csrf", None)
        return redirect(url_for("admin"))

    if not session.get("admin"):
        return render_template_string(
            ADMIN_PAGE, logged_in=False, token=csrf_token()
        )

    rows = sorted(
        payments.values(),
        key=lambda p: p["time"],
        reverse=True
    )
    return render_template_string(
        ADMIN_PAGE, logged_in=True, rows=rows, token=csrf_token()
    )

@app.post("/admin/action/<payment_id>/<action>")
def admin_action(payment_id, action):
    if not session.get("admin"):
        abort(401)
    check_csrf()

    payment = payments.get(payment_id)
    if not payment:
        abort(404)

    if payment["status"] != "pending":
        abort(409)

    if action == "complete":
        payment["status"] = "paid"
    elif action == "cancel":
        payment["status"] = "cancelled"
    else:
        abort(400)

    return redirect(url_for("admin"))

@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("admin"))

@app.get("/health")
def health():
    return {"status": "ok"}
