from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import csv
from flask import Response

app = Flask(__name__)
app.secret_key = 'clave_asistencia'

# Función para conectar a la base de datos
def get_db_connection():
    conn = sqlite3.connect('asistencia.db')
    conn.row_factory = sqlite3.Row
    return conn

# Crear tablas si no existen
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS materias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            docente TEXT,
            grupo TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS estudiantes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            carrera TEXT,
            correo TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS asistencias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_materia INTEGER,
            id_estudiante INTEGER,
            fecha TEXT,
            presente INTEGER,
            FOREIGN KEY (id_materia) REFERENCES materias(id),
            FOREIGN KEY (id_estudiante) REFERENCES estudiantes(id)
        )
    """)
    conn.commit()
    conn.close()

init_db()

@app.route("/")
def index():
    return redirect(url_for("materias"))     

# Rutas para materias
@app.route("/materias")
def materias():
    conn = get_db_connection()
    materias = conn.execute("SELECT * FROM materias").fetchall()
    conn.close()
    return render_template("materias.html", materias=materias)

@app.route("/materia/nueva", methods=["GET", "POST"])
def nueva_materia():
    if request.method == "POST":
        nombre = request.form["nombre"]
        docente = request.form["docente"]
        grupo = request.form["grupo"]
        conn = get_db_connection()
        conn.execute("INSERT INTO materias (nombre, docente, grupo) VALUES (?, ?, ?)",
                     (nombre, docente, grupo))
        conn.commit()
        conn.close()
        flash("Materia registrada correctamente.", "success")
        return redirect(url_for("materias"))
    return render_template("form_materias.html")

# Rutas para estudiantes
@app.route("/estudiantes")
def estudiantes():
    conn = get_db_connection()
    estudiantes = conn.execute("SELECT * FROM estudiantes").fetchall()
    conn.close()
    return render_template("estudiantes.html", estudiantes=estudiantes)

@app.route("/estudiante/nuevo", methods=["GET", "POST"])
def nuevo_estudiante():
    if request.method == "POST":
        nombre = request.form["nombre"]
        carrera = request.form["carrera"]
        correo = request.form["correo"]
        conn = get_db_connection()
        conn.execute("INSERT INTO estudiantes (nombre, carrera, correo) VALUES (?, ?, ?)",
                     (nombre, carrera, correo))
        conn.commit()
        conn.close()
        flash("Estudiante registrado correctamente.", "success")
        return redirect(url_for("estudiantes"))
    return render_template("form_estudiantes.html")

# Rutas para asistencia
@app.route("/asistencia")
def asistencia():
    conn = get_db_connection()
    asistencias = conn.execute("""
        SELECT a.id, e.nombre AS estudiante, m.nombre AS materia, a.fecha, a.presente
        FROM asistencias a
        JOIN estudiantes e ON a.id_estudiante = e.id
        JOIN materias m ON a.id_materia = m.id
    """).fetchall()
    conn.close()
    return render_template("asistencia.html", asistencias=asistencias)

@app.route("/asistencia/registrar", methods=["GET", "POST"])
def registrar_asistencia():
    conn = get_db_connection()
    materias = conn.execute("SELECT * FROM materias").fetchall()
    estudiantes = conn.execute("SELECT * FROM estudiantes").fetchall()

    if request.method == "POST":
        id_materia = request.form["id_materia"]
        fecha = request.form["fecha"]
        for estudiante in estudiantes:
            presente = 1 if request.form.get(f"presente_{estudiante['id']}") == "on" else 0
            conn.execute("""
                INSERT INTO asistencias (id_materia, id_estudiante, fecha, presente)
                VALUES (?, ?, ?, ?)
            """, (id_materia, estudiante["id"], fecha, presente))
        conn.commit()
        conn.close()
        flash("Asistencia registrada correctamente.", "success")
        return redirect(url_for("asistencia"))

    return render_template("form_asistencia.html", materias=materias, estudiantes=estudiantes)

@app.route("/estadisticas")
def estadisticas():
    conn = get_db_connection()
    datos = conn.execute("""
        SELECT e.nombre,
               COUNT(a.id) AS total_clases,
               SUM(a.presente) AS asistencias,
               ROUND(100.0 * SUM(a.presente) / COUNT(a.id), 2) AS porcentaje
        FROM asistencias a
        JOIN estudiantes e ON a.id_estudiante = e.id
        GROUP BY e.id
    """).fetchall()
    conn.close()
    return render_template("estadisticas.html", datos=datos)


@app.route("/exportar_csv")
def exportar_csv():
    conn = get_db_connection()
    asistencias = conn.execute("""
        SELECT e.nombre AS estudiante, m.nombre AS materia, a.fecha, a.presente
        FROM asistencias a
        JOIN estudiantes e ON a.id_estudiante = e.id
        JOIN materias m ON a.id_materia = m.id
    """).fetchall()
    conn.close()

    def generar_csv():
        yield "Estudiante,Materia,Fecha,Presente\n"
        for a in asistencias:
            fila = f"{a['estudiante']},{a['materia']},{a['fecha']},{'Sí' if a['presente'] else 'No'}\n"
            yield fila

    return Response(generar_csv(), mimetype='text/csv',
                    headers={"Content-Disposition": "attachment;filename=asistencia.csv"})


if __name__ == "__main__":
    app.run(debug=True)
