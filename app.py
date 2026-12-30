import calendar
import os
import re
import secrets
import sqlite3
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

BANCO = Path(__file__).with_name("usuarios.db")
TIPOS = {"entrada": "Entrada", "fixa": "Despesa fixa", "variavel": "Despesa variável"}

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.permanent_session_lifetime = timedelta(days=30)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")


# ---------- banco ----------

def banco():
    if "db" not in g:
        g.db = sqlite3.connect(BANCO)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def fechar_banco(_erro):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# ---------- proteção CSRF ----------

def token_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = token_csrf


@app.before_request
def checar_csrf():
    if request.method == "POST":
        enviado = request.form.get("csrf", "")
        esperado = session.get("csrf", "")
        if not enviado or not esperado or not secrets.compare_digest(enviado, esperado):
            abort(400, "Sessão expirada. Volte e tente de novo.")


# ---------- login ----------

def exige_login(funcao):
    @wraps(funcao)
    def interna(*args, **kwargs):
        if "usuario_id" not in session:
            return redirect("/")
        return funcao(*args, **kwargs)
    return interna


@app.route("/")
def login():
    if "usuario_id" in session:
        return redirect("/painel")
    return render_template("index-login.html")


@app.route("/cadastro", methods=["POST"])
def cadastro():
    email = request.form.get("email", "").strip().lower()
    senha = request.form.get("senha", "")

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        flash("Digite um e-mail válido.")
    elif len(senha) < 8:
        flash("A senha precisa ter pelo menos 8 caracteres.")
    else:
        try:
            banco().execute(
                "INSERT INTO usuarios (email, senha) VALUES (?, ?)",
                (email, generate_password_hash(senha)),
            )
            banco().commit()
            flash("Conta criada! Agora é só entrar.")
        except sqlite3.IntegrityError:
            flash("Esse e-mail já está cadastrado.")
    return redirect("/")


@app.route("/entrar", methods=["POST"])
def entrar():
    email = request.form.get("email", "").strip().lower()
    senha = request.form.get("senha", "")

    usuario = banco().execute(
        "SELECT id, senha FROM usuarios WHERE email = ?", (email,)
    ).fetchone()

    if usuario and check_password_hash(usuario["senha"], senha):
        session.clear()
        session.permanent = "lembrar" in request.form
        session["usuario_id"] = usuario["id"]
        session["email"] = email
        return redirect("/painel")

    flash("E-mail ou senha incorretos.")
    return redirect("/")


@app.route("/sair", methods=["POST"])
def sair():
    session.clear()
    return redirect("/")


# ---------- painel ----------

def mes_valido(texto):
    try:
        ano, mes = texto.split("-")
        date(int(ano), int(mes), 1)
        return len(ano) == 4 and len(mes) == 2
    except (ValueError, AttributeError):
        return False


@app.route("/painel")
@exige_login
def painel():
    mes = request.args.get("mes", "")
    if not mes_valido(mes):
        mes = date.today().strftime("%Y-%m")

    uid = session["usuario_id"]
    db = banco()

    linhas = db.execute(
        "SELECT id, tipo, descricao, centavos, data FROM lancamentos "
        "WHERE usuario_id = ? AND substr(data, 1, 7) = ? "
        "ORDER BY data DESC, id DESC",
        (uid, mes),
    ).fetchall()

    meses = [
        r[0] for r in db.execute(
            "SELECT DISTINCT substr(data, 1, 7) FROM lancamentos "
            "WHERE usuario_id = ? ORDER BY 1 DESC",
            (uid,),
        )
    ]
    if mes not in meses:
        meses = sorted(meses + [mes], reverse=True)

    def soma(tipo):
        return sum(l["centavos"] for l in linhas if l["tipo"] == tipo)

    entradas, fixas, variaveis = soma("entrada"), soma("fixa"), soma("variavel")
    despesas = [l for l in linhas if l["tipo"] != "entrada"]
    maior = max(despesas, key=lambda l: l["centavos"]) if despesas else None

    return render_template(
        "painel.html",
        email=session["email"],
        lancamentos=linhas,
        entradas=entradas,
        fixas=fixas,
        variaveis=variaveis,
        saldo=entradas - fixas - variaveis,
        maior=maior,
        mes=mes,
        meses=meses,
        tipos=TIPOS,
        hoje=date.today().isoformat(),
    )


@app.template_filter("reais")
def reais(centavos):
    texto = f"{abs(centavos) / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-R$ " if centavos < 0 else "R$ ") + texto


@app.template_filter("data_br")
def data_br(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


@app.template_filter("mes_br")
def mes_br(valor):
    return f"{valor[5:7]}/{valor[:4]}"


@app.route("/lancar", methods=["POST"])
@exige_login
def lancar():
    try:
        tipo = request.form["tipo"]
        descricao = request.form["descricao"].strip()[:100]
        valor = Decimal(request.form["valor"].replace(",", "."))
        data = date.fromisoformat(request.form["data"])
        parcelas = int(request.form.get("parcelas", 1))
        centavos = int((valor * 100).to_integral_value())

        if tipo not in TIPOS or not descricao:
            raise ValueError
        if not 1 <= parcelas <= 60 or centavos < parcelas:
            raise ValueError
    except (KeyError, ValueError, InvalidOperation, OverflowError):
        flash("Lançamento inválido. Confira os campos.")
        return redirect("/painel")

    base, resto = divmod(centavos, parcelas)
    db = banco()

    for i in range(parcelas):
        total_meses = data.month - 1 + i
        ano = data.year + total_meses // 12
        mes = total_meses % 12 + 1
        dia = min(data.day, calendar.monthrange(ano, mes)[1])

        texto = descricao if parcelas == 1 else f"{descricao} ({i + 1}/{parcelas})"
        db.execute(
            "INSERT INTO lancamentos (usuario_id, tipo, descricao, centavos, data) "
            "VALUES (?, ?, ?, ?, ?)",
            (session["usuario_id"], tipo, texto,
             base + (1 if i < resto else 0), date(ano, mes, dia).isoformat()),
        )
    db.commit()
    return redirect("/painel?mes=" + data.strftime("%Y-%m"))


@app.route("/apagar/<int:id>", methods=["POST"])
@exige_login
def apagar(id):
    mes = request.form.get("mes", "")
    banco().execute(
        "DELETE FROM lancamentos WHERE id = ? AND usuario_id = ?",
        (id, session["usuario_id"]),
    )
    banco().commit()
    return redirect("/painel?mes=" + mes if mes_valido(mes) else "/painel")


if __name__ == "__main__":
    app.run(debug=True)  # use debug=False ao publicar