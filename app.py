import csv
import io
import os
from flask import Flask, Response, redirect, render_template_string, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

app = Flask(__name__)

db_url = os.environ.get("DATABASE_URL", "sqlite:///dronlar_local.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif db_url.startswith("postgresql://"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Operator(db.Model):
    __tablename__ = "operatorlar"
    OperatorID = db.Column(db.Integer, primary_key=True)
    FISH = db.Column(db.String(150), nullable=False, unique=True)
    Tajriba = db.Column(db.Integer, nullable=False)
    dronlar = db.relationship("Dron", backref="operator", lazy=True)


class Dron(db.Model):
    __tablename__ = "dronlar"
    DronID = db.Column(db.Integer, primary_key=True)
    Model = db.Column(db.String(120), nullable=False)
    IshlabChiqaruvchi = db.Column(db.String(120), nullable=False)
    Narx = db.Column(db.Float, nullable=False)
    Holat = db.Column(db.String(60), nullable=False)
    OperatorID = db.Column(
        db.Integer, db.ForeignKey("operatorlar.OperatorID"), nullable=False
    )


def boshlangich_malumot():
    if Operator.query.count() == 0:
        o1 = Operator(FISH="Azimov Sardorbek Rustamovich", Tajriba=5)
        o2 = Operator(FISH="Qodirova Nilufar Anvarovna", Tajriba=3)
        o3 = Operator(FISH="Tursunov Bekzod Olimovich", Tajriba=7)
        db.session.add_all([o1, o2, o3])
        db.session.commit()

    if Dron.query.count() == 0:
        o1 = Operator.query.filter_by(FISH="Azimov Sardorbek Rustamovich").first()
        o2 = Operator.query.filter_by(FISH="Qodirova Nilufar Anvarovna").first()
        o3 = Operator.query.filter_by(FISH="Tursunov Bekzod Olimovich").first()

        d_list = [
            Dron(
                Model="DJI Mavic 3 Pro",
                IshlabChiqaruvchi="DJI",
                Narx=2199.0,
                Holat="Tayyor",
                OperatorID=o1.OperatorID,
            ),
            Dron(
                Model="Autel EVO Lite+",
                IshlabChiqaruvchi="Autel Robotics",
                Narx=1499.0,
                Holat="Parvozda",
                OperatorID=o2.OperatorID,
            ),
            Dron(
                Model="DJI Phantom 4 RTK",
                IshlabChiqaruvchi="DJI",
                Narx=4500.0,
                Holat="Tayyor",
                OperatorID=o3.OperatorID,
            ),
            Dron(
                Model="Skydio 2+",
                IshlabChiqaruvchi="Skydio",
                Narx=1099.0,
                Holat="Texnik xizmatda",
                OperatorID=o1.OperatorID,
            ),
        ]
        db.session.add_all(d_list)
        db.session.commit()


with app.app_context():
    db.create_all()
    boshlangich_malumot()


SHABLON = """
<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Dronlar va Operatorlar</title>
  <style>
    body { margin:0; font-family:Arial,sans-serif; background:#f1f5f9; color:#0f172a; }
    header { background:#0369a1; color:#fff; padding:20px; text-align:center; }
    .wrap { max-width:1080px; margin:20px auto; padding:0 16px; }
    .stats { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin-bottom:16px; }
    .box, .card { background:#fff; border-radius:10px; padding:16px; box-shadow:0 2px 6px rgba(15,23,42,.08); margin-bottom:16px; }
    .box b { display:block; font-size:22px; color:#0369a1; margin-top:6px; }
    .grid2 { display:grid; grid-template-columns:repeat(auto-fit,minmax(310px,1fr)); gap:16px; }
    input, select { width:100%; padding:10px; margin:6px 0 12px; border:1px solid #cbd5e1; border-radius:8px; box-sizing:border-box; }
    button, .btn { background:#0369a1; color:#fff; border:none; padding:9px 14px; border-radius:8px; cursor:pointer; text-decoration:none; display:inline-block; font-size:14px; }
    .btn-red { background:#dc2626; }
    .btn-gray { background:#64748b; }
    table { width:100%; border-collapse:collapse; margin-top:8px; }
    th, td { padding:9px; border-bottom:1px solid #e2e8f0; text-align:left; font-size:14px; }
    th { background:#e0f2fe; }
    .err { background:#fee2e2; color:#991b1b; padding:12px; border-radius:8px; margin-bottom:14px; }
    .row-actions { display:flex; gap:6px; flex-wrap:wrap; }
    .row-actions form { display:inline; }
  </style>
</head>
<body>
  <header>
    <h1>Dronlar va Operatorlar boshqaruvi</h1>
    <p>Bog'langan jadvallar · PostgreSQL database</p>
  </header>
  <div class="wrap">
    {% if xato %}<div class="err">{{ xato }}</div>{% endif %}

    <div class="stats">
      <div class="box">Jami dronlar<b>{{ jami_dron }}</b></div>
      <div class="box">Jami operatorlar<b>{{ jami_op }}</b></div>
      <div class="box">O'rtacha narx<b>${{ ort_narx }}</b></div>
      <div class="box">O'rtacha tajriba<b>{{ ort_tajriba }} yil</b></div>
    </div>

    <div class="grid2">
      <div class="card">
        {% if tahrir_dron %}
          <h3>Dronni tahrirlash (#{{ tahrir_dron.DronID }})</h3>
          <form method="post" action="/dron/yangilash/{{ tahrir_dron.DronID }}">
            <label>Model</label>
            <input type="text" name="model" value="{{ tahrir_dron.Model }}" required />
            <label>Ishlab chiqaruvchi</label>
            <input type="text" name="ishlab_chiqaruvchi" value="{{ tahrir_dron.IshlabChiqaruvchi }}" required />
            <label>Narx ($)</label>
            <input type="number" step="0.01" min="0" name="narx" value="{{ tahrir_dron.Narx }}" required />
            <label>Holat</label>
            <select name="holat" required>
              {% for h in ["Tayyor", "Parvozda", "Texnik xizmatda"] %}
                <option value="{{ h }}" {% if tahrir_dron.Holat == h %}selected{% endif %}>{{ h }}</option>
              {% endfor %}
            </select>
            <label>Operator</label>
            <select name="operator_id" required>
              {% for o in operatorlar %}
                <option value="{{ o.OperatorID }}" {% if o.OperatorID == tahrir_dron.OperatorID %}selected{% endif %}>
                  {{ o.FISH }} ({{ o.Tajriba }} yil tajriba)
                </option>
              {% endfor %}
            </select>
            <button type="submit">Yangilash</button>
            <a href="/" class="btn btn-gray">Bekor qilish</a>
          </form>
        {% else %}
          <h3>Yangi dron qo'shish</h3>
          <form method="post" action="/dron/qoshish">
            <label>Model</label>
            <input type="text" name="model" placeholder="Masalan: DJI Air 3" required />
            <label>Ishlab chiqaruvchi</label>
            <input type="text" name="ishlab_chiqaruvchi" placeholder="Masalan: DJI" required />
            <label>Narx ($)</label>
            <input type="number" step="0.01" min="0" name="narx" placeholder="Masalan: 1549" required />
            <label>Holat</label>
            <select name="holat" required>
              <option value="Tayyor">Tayyor</option>
              <option value="Parvozda">Parvozda</option>
              <option value="Texnik xizmatda">Texnik xizmatda</option>
            </select>
            <label>Operator</label>
            <select name="operator_id" required>
              {% for o in operatorlar %}
                <option value="{{ o.OperatorID }}">{{ o.FISH }} ({{ o.Tajriba }} yil tajriba)</option>
              {% endfor %}
            </select>
            <button type="submit">Bazaga yozish</button>
          </form>
        {% endif %}
      </div>

      <div class="card">
        <h3>Yangi operator qo'shish</h3>
        <form method="post" action="/operator/qoshish">
          <label>F.I.SH</label>
          <input type="text" name="fish" placeholder="Masalan: Karimov Jasur Baxtiyorovich" required />
          <label>Tajriba (yil)</label>
          <input type="number" min="0" max="50" name="tajriba" placeholder="Masalan: 4" required />
          <button type="submit">Operator qo'shish</button>
        </form>

        <h4 style="margin-top:20px;">Operatorlar jadvali</h4>
        <table>
          <tr><th>ID</th><th>F.I.SH</th><th>Tajriba</th><th>Dronlar</th><th>Amal</th></tr>
          {% for o in operatorlar %}
            <tr>
              <td>{{ o.OperatorID }}</td>
              <td><b>{{ o.FISH }}</b></td>
              <td>{{ o.Tajriba }} yil</td>
              <td>{{ o.dronlar|length }}</td>
              <td>
                <form method="post" action="/operator/ochirish/{{ o.OperatorID }}">
                  <button type="submit" class="btn btn-red">O'chirish</button>
                </form>
              </td>
            </tr>
          {% endfor %}
        </table>
      </div>
    </div>

    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <h3 style="margin:0;">Dronlar ro'yxati</h3>
        <a href="/eksport" class="btn btn-gray">CSV (Excel) yuklash</a>
      </div>

      <form method="get" action="/" style="margin-top:12px;">
        <div class="grid2">
          <input type="text" name="q" value="{{ q }}" placeholder="Model, ishlab chiqaruvchi yoki operator bo'yicha qidirish" />
          <select name="holat">
            <option value="">Barcha holatlar</option>
            {% for h in ["Tayyor", "Parvozda", "Texnik xizmatda"] %}
              <option value="{{ h }}" {% if holat == h %}selected{% endif %}>{{ h }}</option>
            {% endfor %}
          </select>
        </div>
        <button type="submit">Filtrlash</button>
        <a href="/" class="btn btn-gray">Tozalash</a>
      </form>

      <table>
        <tr>
          <th>DronID</th><th>Model</th><th>Ishlab chiqaruvchi</th><th>Narx</th>
          <th>Holat</th><th>Operator</th><th>Tajriba</th><th>Amallar</th>
        </tr>
        {% for d in dronlar %}
          <tr>
            <td>{{ d.DronID }}</td>
            <td><b>{{ d.Model }}</b></td>
            <td>{{ d.IshlabChiqaruvchi }}</td>
            <td>${{ "%.2f"|format(d.Narx) }}</td>
            <td>{{ d.Holat }}</td>
            <td>{{ d.operator.FISH }}</td>
            <td>{{ d.operator.Tajriba }} yil</td>
            <td>
              <div class="row-actions">
                <a href="/?edit_id={{ d.DronID }}" class="btn btn-gray">Tahrir</a>
                <form method="post" action="/dron/ochirish/{{ d.DronID }}">
                  <button type="submit" class="btn btn-red">O'chirish</button>
                </form>
              </div>
            </td>
          </tr>
        {% else %}
          <tr><td colspan="8">Ma'lumot topilmadi.</td></tr>
        {% endfor %}
      </table>
    </div>
  </div>
</body>
</html>
"""


@app.route("/")
def bosh_sahifa():
    q = request.args.get("q", "").strip()
    holat = request.args.get("holat", "").strip()
    edit_id = request.args.get("edit_id", "").strip()
    xato = request.args.get("xato", "").strip()

    operatorlar = Operator.query.order_by(Operator.OperatorID).all()
    so = Dron.query.join(Operator)

    if q:
        so = so.filter(
            db.or_(
                Dron.Model.ilike(f"%{q}%"),
                Dron.IshlabChiqaruvchi.ilike(f"%{q}%"),
                Operator.FISH.ilike(f"%{q}%"),
            )
        )
    if holat:
        so = so.filter(Dron.Holat == holat)

    dronlar = so.order_by(Dron.DronID.desc()).all()

    jami_dron = db.session.query(func.count(Dron.DronID)).scalar() or 0
    jami_op = db.session.query(func.count(Operator.OperatorID)).scalar() or 0
    ort_narx = db.session.query(func.avg(Dron.Narx)).scalar() or 0
    ort_tajriba = db.session.query(func.avg(Operator.Tajriba)).scalar() or 0

    tahrir_dron = db.session.get(Dron, int(edit_id)) if edit_id.isdigit() else None

    return render_template_string(
        SHABLON,
        dronlar=dronlar,
        operatorlar=operatorlar,
        jami_dron=jami_dron,
        jami_op=jami_op,
        ort_narx=f"{float(ort_narx):.2f}",
        ort_tajriba=f"{float(ort_tajriba):.1f}",
        q=q,
        holat=holat,
        tahrir_dron=tahrir_dron,
        xato=xato,
    )


@app.route("/dron/qoshish", methods=["POST"])
def dron_qoshish():
    model = request.form.get("model", "").strip()
    ishlab_chiqaruvchi = request.form.get("ishlab_chiqaruvchi", "").strip()
    holat = request.form.get("holat", "").strip()
    operator_id = request.form.get("operator_id", "").strip()
    try:
        narx = float(request.form.get("narx", "0"))
    except ValueError:
        return redirect(url_for("bosh_sahifa", xato="Narx noto'g'ri kiritildi."))

    if not model or not ishlab_chiqaruvchi or not holat or not operator_id.isdigit() or narx < 0:
        return redirect(url_for("bosh_sahifa", xato="Barcha maydonlarni to'g'ri to'ldiring."))

    db.session.add(
        Dron(
            Model=model,
            IshlabChiqaruvchi=ishlab_chiqaruvchi,
            Narx=narx,
            Holat=holat,
            OperatorID=int(operator_id),
        )
    )
    db.session.commit()
    return redirect(url_for("bosh_sahifa"))


@app.route("/dron/yangilash/<int:did>", methods=["POST"])
def dron_yangilash(did):
    d = db.session.get(Dron, did)
    if d is None:
        return redirect(url_for("bosh_sahifa", xato="Dron topilmadi."))

    model = request.form.get("model", "").strip()
    ishlab_chiqaruvchi = request.form.get("ishlab_chiqaruvchi", "").strip()
    holat = request.form.get("holat", "").strip()
    operator_id = request.form.get("operator_id", "").strip()
    try:
        narx = float(request.form.get("narx", "0"))
    except ValueError:
        return redirect(url_for("bosh_sahifa", xato="Narx noto'g'ri kiritildi."))

    if not model or not ishlab_chiqaruvchi or not holat or not operator_id.isdigit() or narx < 0:
        return redirect(url_for("bosh_sahifa", xato="Maydonlar bo'sh bo'lmasin."))

    d.Model = model
    d.IshlabChiqaruvchi = ishlab_chiqaruvchi
    d.Narx = narx
    d.Holat = holat
    d.OperatorID = int(operator_id)
    db.session.commit()
    return redirect(url_for("bosh_sahifa"))


@app.route("/dron/ochirish/<int:did>", methods=["POST"])
def dron_ochirish(did):
    d = db.session.get(Dron, did)
    if d is not None:
        db.session.delete(d)
        db.session.commit()
    return redirect(url_for("bosh_sahifa"))


@app.route("/operator/qoshish", methods=["POST"])
def operator_qoshish():
    fish = request.form.get("fish", "").strip()
    try:
        tajriba = int(request.form.get("tajriba", "-1"))
    except ValueError:
        return redirect(url_for("bosh_sahifa", xato="Tajriba noto'g'ri kiritildi."))

    if not fish or tajriba < 0:
        return redirect(url_for("bosh_sahifa", xato="Operator ma'lumotlarini to'g'ri kiriting."))

    if Operator.query.filter_by(FISH=fish).first():
        return redirect(url_for("bosh_sahifa", xato="Bunday F.I.SH bilan operator allaqachon mavjud."))

    db.session.add(Operator(FISH=fish, Tajriba=tajriba))
    db.session.commit()
    return redirect(url_for("bosh_sahifa"))


@app.route("/operator/ochirish/<int:oid>", methods=["POST"])
def operator_ochirish(oid):
    o = db.session.get(Operator, oid)
    if o is not None:
        if len(o.dronlar) > 0:
            return redirect(
                url_for("bosh_sahifa", xato="Avval bu operatorga biriktirilgan dronlarni o'chiring yoki boshqa operatorga o'tkazing.")
            )
        db.session.delete(o)
        db.session.commit()
    return redirect(url_for("bosh_sahifa"))


@app.route("/eksport")
def eksport():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["DronID", "Model", "IshlabChiqaruvchi", "Narx", "Holat", "OperatorID", "OperatorFISH", "Tajriba"])
    for d in Dron.query.join(Operator).order_by(Dron.DronID).all():
        w.writerow([
            d.DronID,
            d.Model,
            d.IshlabChiqaruvchi,
            d.Narx,
            d.Holat,
            d.OperatorID,
            d.operator.FISH,
            d.operator.Tajriba,
        ])
    return Response(
        "\ufeff" + buf.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=dronlar.csv"},
    )
