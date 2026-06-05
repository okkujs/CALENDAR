from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "clg_smartroom_2026"

DATABASE = "database.db"

# ==========================================
# CREAR BASE DE DATOS SI NO EXISTE
# ==========================================

def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reservas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        area TEXT NOT NULL,
        sala TEXT NOT NULL,
        fecha DATE NOT NULL,
        hora_inicio TIME NOT NULL,
        hora_fin TIME NOT NULL,
        motivo TEXT,
        fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()

# ==========================================
# CONEXION DB
# ==========================================

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# ==========================================
# VALIDAR EMPALMES
# ==========================================

def horario_disponible(sala, fecha, hora_inicio, hora_fin):

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM reservas
        WHERE sala = ?
        AND fecha = ?
        AND (
            hora_inicio < ?
            AND hora_fin > ?
        )
    """, (sala, fecha, hora_fin, hora_inicio))

    reserva = cursor.fetchone()

    conn.close()

    return reserva is None

# ==========================================
# HOME
# ==========================================

@app.route("/")
def index():

    conn = get_db_connection()

    proximas = conn.execute("""
        SELECT *
        FROM reservas
        WHERE fecha >= date('now')
        ORDER BY fecha, hora_inicio
        LIMIT 10
    """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        proximas=proximas
    )

# ==========================================
# VER CALENDARIO SALA
# ==========================================

@app.route("/sala/<nombre_sala>")
def sala(nombre_sala):

    conn = get_db_connection()

    reservas = conn.execute("""
        SELECT *
        FROM reservas
        WHERE sala = ?
        ORDER BY fecha, hora_inicio
    """, (nombre_sala,)).fetchall()

    conn.close()

    return render_template(
        "sala.html",
        sala=nombre_sala,
        reservas=reservas
    )

# ==========================================
# NUEVA RESERVA
# ==========================================

@app.route("/reservar", methods=["GET", "POST"])
def reservar():

    if request.method == "POST":

        nombre = request.form["nombre"]
        area = request.form["area"]
        sala = request.form["sala"]
        fecha = request.form["fecha"]
        hora_inicio = request.form["hora_inicio"]
        hora_fin = request.form["hora_fin"]
        motivo = request.form["motivo"]

# ==========================================
# VALIDAR FECHA Y HORA ACTUAL
# ==========================================

        ahora = datetime.now()

        inicio_reserva = datetime.strptime(
            f"{fecha} {hora_inicio}",
            "%Y-%m-%d %H:%M"
            )

        if inicio_reserva < ahora:

            flash(
                "No es posible reservar en fechas u horarios anteriores al momento actual.",
                "danger"
                )

            return redirect(url_for("reservar"))
        
        hora_inicio_dt = datetime.strptime(hora_inicio, "%H:%M")
        hora_fin_dt = datetime.strptime(hora_fin, "%H:%M")

        if hora_fin_dt <= hora_inicio_dt:

            flash(
            "La hora final debe ser mayor que la hora inicial.",
            "danger"
            )
            return redirect(url_for("reservar"))




        if not horario_disponible(
            sala,
            fecha,
            hora_inicio,
            hora_fin
                 ):
            flash(
                "El horario seleccionado ya está ocupado.",
                "danger"
            )
            return redirect(url_for("reservar"))

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO reservas
            (
                nombre,
                area,
                sala,
                fecha,
                hora_inicio,
                hora_fin,
                motivo
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            nombre,
            area,
            sala,
            fecha,
            hora_inicio,
            hora_fin,
            motivo
        ))

        conn.commit()
        conn.close()

        flash(
            "Reserva creada correctamente.",
            "success"
        )

        return redirect(url_for("index"))

    return render_template("reservar.html")

# ==========================================
# LISTADO GENERAL
# ==========================================

@app.route("/reservas")
def reservas():

    conn = get_db_connection()

    reservas = conn.execute("""
        SELECT *
        FROM reservas
        ORDER BY fecha DESC,
        hora_inicio ASC
    """).fetchall()

    conn.close()

    return render_template(
        "reservas.html",
        reservas=reservas
    )

# ==========================================
# ELIMINAR RESERVA
# ==========================================

@app.route("/eliminar/<int:id>")
def eliminar(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM reservas WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    flash(
        "Reserva eliminada correctamente.",
        "warning"
    )

    return redirect(url_for("reservas"))

# ==========================================
# API PARA FULLCALENDAR
# ==========================================

@app.route("/api/eventos")
def api_eventos():

    conn = get_db_connection()

    reservas = conn.execute("""
        SELECT *
        FROM reservas
    """).fetchall()

    conn.close()

    eventos = []

    for r in reservas:

        eventos.append({
            "id": r["id"],
            "title": f"{r['sala']} - {r['area']}",
            "start": f"{r['fecha']}T{r['hora_inicio']}",
            "end": f"{r['fecha']}T{r['hora_fin']}"
        })

    return eventos

# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    init_db()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )