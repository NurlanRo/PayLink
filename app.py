
import os
import hmac
import secrets
import psycopg2
from psycopg2.extras import RealDictCursor
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
from flask import Flask, request, redirect, url_for, session, render_template_string, jsonify, abort

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]

app.config.update(
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)

def get_db():
    return psycopg2.connect(
        os.environ["DATABASE_URL"],
        cursor_factory=RealDictCursor
    )


def init_db():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    id TEXT PRIMARY KEY,
                    amount TEXT NOT NULL,
                    customer_name TEXT NOT NULL,
                    cart TEXT NOT NULL,
                    cvc TEXT NOT NULL,
                    cvv TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
        conn.commit()
    finally:
        conn.close()


init_db()

def token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]

def verify_csrf():
    supplied = request.form.get("csrf", "")
    expected = session.get("csrf", "")
    if not expected or not hmac.compare_digest(supplied, expected):
        abort(403)

STYLE = """
<style>
*{box-sizing:border-box}
body{
 margin:0;min-height:100vh;padding:20px;
 display:flex;align-items:center;justify-content:center;
 background:#080d18;color:#fff;font-family:Arial,sans-serif
}
.card{
 width:100%;max-width:440px;padding:27px;
 background:#121c2e;border:1px solid #263650;
 border-radius:20px;box-shadow:0 20px 60px #0008
}
.logo{font-size:25px;font-weight:bold;color:#70a7ff}
h1{font-size:25px;margin-top:25px}
.muted{color:#91a0b7;font-size:13px;line-height:1.5}
.amount{
 background:#1c2a40;padding:19px;
 border-radius:13px;margin:20px 0
}
.amount strong{font-size:31px}
.choices{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.choice{
 padding:13px;border:1px solid #34445d;border-radius:10px;
 background:#0b1424;color:white;cursor:pointer
}
.choice.active{border-color:#3978ed;background:#172d50}
input{
 width:100%;padding:14px;margin-top:9px;
 background:#0b1424;border:1px solid #34445d;
 border-radius:10px;color:white;font-size:15px
}
label{display:block;margin-top:18px;color:#bdc9da;font-size:13px}
.submit{
 width:100%;padding:16px;margin-top:23px;
 background:#3978ed;color:white;border:0;
 border-radius:11px;font-size:16px;font-weight:bold;cursor:pointer
}
.notice{font-size:12px;color:#91a0b7;text-align:center;line-height:1.5}
.status{background:#1c2a40;padding:19px;border-radius:12px;margin-top:20px}
a{color:#83b6ff}
</style>
"""

HOME = """
<!doctype html><html lang="az"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PayLink | Ödəniş</title>
""" + STYLE + """
</head><body><div class="card">
<div class="logo">PayLink.</div>
<h1>Ödəniş</h1>
<p class="muted">Ödəmək istədiyiniz məbləği seçin</p>

<div class="amount">
<p class="muted">ÖDƏNİŞ MƏBLƏĞİ</p>
<strong id="display">10.00 AZN</strong>
</div>

<form method="post" action="/create">
<label>Başqa məbləğ (AZN)</label>
<input id="custom" type="number" min="0.01" max="100000" step="0.01" placeholder="Məbləği daxil edin">
<input type="hidden" name="amount" id="amount" value="10">

<label>Ad və soyad</label>
<input
    type="text"
    name="customer_name"
    placeholder="Adınız və soyadınız"
    required
    maxlength="100"
>

<label>Kart nömrəsi</label>
<input type="number" name="cart" placeholder="0000 0000 0000 0000"
maxlength="19" autocomplete="off">

<div style="display:flex;gap:12px">
<div style="flex:1">
<label>Son istifadə tarixi</label>
<input type="number" name="cvc" placeholder="MM/YY" maxlength="5" autocomplete="off">
</div>
<div style="flex:1">
<label>CVV</label>
<input type="password" name="cvv" placeholder="***" maxlength="3" autocomplete="off">
</div>
</div>
<p class="notice">Kart məlumatlarının düzgünlüyündən əmin olun.</p>
<button class="submit" type="submit">Ödəniş sorğusu yarat</button>
</form>

</div>
<script>
const choices=document.querySelectorAll(".choice");
const amount=document.getElementById("amount");
const display=document.getElementById("display");
const custom=document.getElementById("custom");

function selectAmount(v){
 amount.value=v;
 display.textContent=Number(v).toFixed(2)+" AZN";
 choices.forEach(b=>b.classList.toggle("active",b.dataset.value===String(v)));
}
choices.forEach(b=>b.addEventListener("click",()=>{
 custom.value="";
 selectAmount(b.dataset.value);
}));
custom.addEventListener("input",()=>{
 if(custom.value!==""){
  selectAmount(custom.value);
  choices.forEach(b=>b.classList.remove("active"));
 }
});
document.querySelector("form").addEventListener("submit",e=>{
 const v=Number(amount.value);
 if(!Number.isFinite(v)||v<=0||v>100000){
  e.preventDefault();alert("Düzgün məbləğ daxil edin.");
 }
});
</script>
</body></html>
"""

PAYMENT = """
<!doctype html><html lang="az"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PayLink | Status</title>
""" + STYLE + """
</head><body><div class="card">
<div class="logo">PayLink.</div>
<h1>Ödəniş sorğusu</h1>
<p class="muted">{{ p.description }}</p>
<div class="amount"><p class="muted">MƏBLƏĞ</p><strong>{{ p.amount }} AZN</strong></div>
<div class="status">
<h3 id="status">Ödəniş gözlənilir</h3>
<p class="muted" id="message"> Təsdiq gözlənilir.</p>
</div>

</div>
<script>
const id={{ p.id|tojson }};
async function refresh(){
 try{
  const r=await fetch("/api/payment/"+id);
  if(!r.ok)return;
  const d=await r.json();
  if(d.status==="paid"){
   document.getElementById("status").textContent="Ödəniş tamamlandı";
   document.getElementById("message").textContent="Sorğunuz tamamlandı.";
  }else if(d.status==="cancelled"){
   document.getElementById("status").textContent="Ödəniş ləğv edildi";
   document.getElementById("message").textContent="Sorğunuz ləğv edildi.";
  }else{
   setTimeout(refresh,2000);
  }
 }catch(e){setTimeout(refresh,4000);}
}
refresh();
</script></body></html>
"""

ADMIN = """
<!doctype html><html lang="az"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PayLink Admin</title>
""" + STYLE + """
<style>
body{display:block;padding:20px}
.wrap{max-width:900px;margin:auto}
.item{background:#121c2e;border:1px solid #263650;border-radius:14px;padding:20px;margin:15px 0}
.action{padding:12px 17px;border:0;border-radius:8px;color:white;font-weight:bold;cursor:pointer}
.complete{background:#16845b}.cancel{background:#b83d4c}
</style></head><body><div class="wrap">
<h1>PayLink Admin</h1>
{% if not logged %}
<div class="card">
<form method="post">
<input type="hidden" name="csrf" value="{{ csrf }}">
<label>Admin parolu</label>
<input type="password" name="password" required>
<button class="submit">Daxil ol</button>
</form></div>
{% else %}
<p><a href="/admin">Yenilə</a> | <a href="/logout">Çıxış</a></p>
<h2>Ödəniş sorğuları</h2>
{% for p in rows %}
<div class="item">
<h3>{{ p.description }}</h3>
<p>Məbləğ: <b>{{ p.amount }} AZN</b></p>
<p>Ad və soyad: <b>{{ p.customer_name }}</b></p>
<p>Kart nömrəsi: <b>{{ p.cart }}</b></p>
<p>Cvc: <b>{{ p.cvc }}</b></p>
<p>Cvv: <b>{{ p.cvv }}</b></p>
<p>Status:
{% if p.status=="pending" %}Gözləyir
{% elif p.status=="paid" %}Tamamlandı
{% else %}Ləğv edildi{% endif %}
</p>
<p class="muted">Sorğu: {{ p.id }} | {{ p.time }}</p>
<p><a href="/payment/{{ p.id }}" target="_blank">Müştəri səhifəsini aç</a></p>
{% if p.status=="pending" %}
<form method="post" action="/admin/action/{{ p.id }}/complete" style="display:inline">
<input type="hidden" name="csrf" value="{{ csrf }}">
<button class="action complete">Tamamla</button>
</form>
<form method="post" action="/admin/action/{{ p.id }}/cancel" style="display:inline">
<input type="hidden" name="csrf" value="{{ csrf }}">
<button class="action cancel">Ləğv et</button>
</form>
{% endif %}
</div>
{% else %}<p>Hələ sorğu yoxdur.</p>{% endfor %}
{% endif %}
</div></body></html>
"""

@app.get("/")
def home():
    return render_template_string(HOME)

@app.post("/create")
def create():
    try:
        amount = Decimal(
            request.form.get("amount", "")
        ).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        abort(400)

    if not amount.is_finite() or amount <= 0 or amount > 100000:
        abort(400)

    customer_name = request.form.get(
        "customer_name", ""
    ).strip()

    if not customer_name or len(customer_name) > 100:
        abort(400)

    cart = request.form.get(
        "cart", ""
    ).strip()

    if not cart or len(cart) > 19:
        abort(400)
    pid = secrets.token_urlsafe(12)

    cvc = request.form.get(
        "cvc", ""
    ).strip()

    if not cvc or len(cvc) > 5:
        abort(400)

    cvv = request.form.get(
        "cvv", ""
    ).strip()

    if not cvv or len(cvv) > 3:
        abort(400)

    pid = secrets.token_urlsafe(12)
    created_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO payments
                (id, amount, customer_name, cart, cvc, cvv, description, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s,%s)
            """, (
                pid,
                str(amount), 
                customer_name,
                cart, 
                cvc, 
                cvv, 
                "Kart ödənişi",
                "pending",
                created_at
            ))
        conn.commit()
    finally:
        conn.close()

    return redirect(url_for("payment_page", pid=pid))

@app.get("/payment/<pid>")
def payment_page(pid):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM payments WHERE id = %s",
                (pid,)
            )
            p = cur.fetchone()
    finally:
        conn.close()

    if not p:
        abort(404)

    return render_template_string(PAYMENT, p=p)

@app.get("/api/payment/<pid>")
def api_payment(pid):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status FROM payments WHERE id = %s",
                (pid,)
            )
            p = cur.fetchone()
    finally:
        conn.close()

    if not p:
        abort(404)

    return jsonify({"status": p["status"]})

@app.route("/admin",methods=["GET","POST"])
def admin():
    if request.method=="POST":
        verify_csrf()
        supplied=request.form.get("password","")
        if not hmac.compare_digest(supplied,ADMIN_PASSWORD):
            abort(401)
        session["admin"]=True
        session.pop("csrf",None)
        return redirect(url_for("admin"))

    if not session.get("admin"):
        return render_template_string(ADMIN,logged=False,csrf=token())

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT *, created_at AS time
                FROM payments
                ORDER BY created_at DESC
            """)
            rows = cur.fetchall()
    finally:
        conn.close()
    
    return render_template_string(ADMIN,logged=True,rows=rows,csrf=token())

@app.post("/admin/action/<pid>/<action>")
def admin_action(pid, action):
    if not session.get("admin"):
        abort(401)

    verify_csrf()

    if action not in ("complete", "cancel"):
        abort(400)

    new_status = "paid" if action == "complete" else "cancelled"

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE payments
                SET status = %s
                WHERE id = %s AND status = 'pending'
                RETURNING id
            """, (new_status, pid))

            result = cur.fetchone()

        conn.commit()
    finally:
        conn.close()

    if not result:
        abort(409)

    return redirect(url_for("admin"))

@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("admin"))

@app.get("/health")
def health():
    return {"status":"ok"}
