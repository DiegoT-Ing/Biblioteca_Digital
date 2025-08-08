from flask import Flask, request, jsonify
import sqlite3
from datetime import datetime, timedelta
import os
import qrcode
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
DATABASE = 'biblioteca.db'


def conectar_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


@app.route('/')
def home():
    return "Servidor de Biblioteca activo ✅"


# ---------------------- LIBROS ----------------------

@app.route('/libros', methods=['GET'])
def obtener_libros():
    conn = conectar_db()
    libros = conn.execute("SELECT * FROM libros").fetchall()
    conn.close()
    return jsonify([dict(l) for l in libros])


@app.route('/libros/<int:id_libro>', methods=['GET'])
def obtener_libro(id_libro):
    conn = conectar_db()
    libro = conn.execute("SELECT * FROM libros WHERE id_libro = ?", (id_libro,)).fetchone()
    conn.close()
    return jsonify(dict(libro)) if libro else (jsonify({'error': 'Libro no encontrado'}), 404)


# ---------------------- USUARIOS ----------------------

@app.route('/usuarios/registrar', methods=['POST'])
def registrar_usuario():
    data = request.json
    campos = ['nombre', 'matricula', 'tipo', 'email', 'password']
    if not all(data.get(c) for c in ['nombre', 'matricula', 'tipo', 'password']):
        return jsonify({'error': 'Faltan datos obligatorios'}), 400

    try:
        conn = conectar_db()
        conn.execute('''
            INSERT INTO usuarios (nombre, matricula, tipo, email, password)
            VALUES (?, ?, ?, ?, ?)
        ''', tuple(data.get(c) for c in campos))
        conn.commit()
        conn.close()
        return jsonify({'mensaje': 'Usuario registrado'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Matrícula ya registrada'}), 409


@app.route('/usuarios/login', methods=['POST'])
def login():
    data = request.json
    matricula = data.get('matricula')
    password = data.get('password')

    conn = conectar_db()
    usuario = conn.execute(
        'SELECT id_usuario, nombre, tipo FROM usuarios WHERE matricula = ? AND password = ?',
        (matricula, password)
    ).fetchone()
    conn.close()

    if usuario:
        return jsonify(dict(usuario))
    return jsonify({'error': 'Credenciales inválidas'}), 401


# ---------------------- PRÉSTAMOS Y DEVOLUCIONES ----------------------

@app.route('/prestamos', methods=['POST'])
def prestar_libro():
    data = request.json
    id_libro = data.get('id_libro')
    id_usuario = data.get('id_usuario')

    conn = conectar_db()
    cursor = conn.cursor()

    # Verificar disponibilidad
    estado = cursor.execute("SELECT estado FROM libros WHERE id_libro = ?", (id_libro,)).fetchone()
    if not estado or estado['estado'] != 'disponible':
        conn.close()
        return jsonify({'error': 'Libro no disponible'}), 400

    # Registrar préstamo
    hoy = datetime.now().date()
    devolucion = hoy + timedelta(days=7)

    cursor.execute('''
        INSERT INTO prestamos (id_usuario, id_libro, fecha_prestamo, fecha_devolucion, estado)
        VALUES (?, ?, ?, ?, 'activo')
    ''', (id_usuario, id_libro, hoy.isoformat(), devolucion.isoformat()))

    cursor.execute("UPDATE libros SET estado = 'prestado' WHERE id_libro = ?", (id_libro,))
    conn.commit()
    conn.close()

    return jsonify({'mensaje': 'Préstamo registrado'}), 201


@app.route('/devoluciones', methods=['POST'])
def devolver_libro():
    data = request.json
    id_libro = data.get('id_libro')

    conn = conectar_db()
    cursor = conn.cursor()

    cursor.execute('''
        UPDATE prestamos SET estado = 'devuelto'
        WHERE id_libro = ? AND estado = 'activo'
    ''', (id_libro,))
    cursor.execute("UPDATE libros SET estado = 'disponible' WHERE id_libro = ?", (id_libro,))
    conn.commit()
    conn.close()

    return jsonify({'mensaje': 'Libro devuelto'}), 200


# ---------------------- IMPORTACIÓN EXCEL (ya funcional) ----------------------

@app.route('/importar-excel', methods=['POST'])
def importar_excel():
    from openpyxl import load_workbook
    file = request.files['file']
    wb = load_workbook(file)
    ws = wb.active

    conn = conectar_db()
    cursor = conn.cursor()

    for i, fila in enumerate(ws.iter_rows(min_row=2, values_only=True)):
        if not fila[0]: continue
        cursor.execute('''
            INSERT INTO libros (titulo, autores, editorial, anio, seccion, estado)
            VALUES (?, ?, ?, ?, ?, 'disponible')
        ''', fila[:5])
        libro_id = cursor.lastrowid

        # Crear QR
        qr_data = f"libro/{libro_id}"
        qr = qrcode.make(qr_data)
        nombre_archivo = f"qr_libro_{libro_id}.png"
        ruta = os.path.join("static/qr", nombre_archivo)
        qr.save(ruta)

        cursor.execute('UPDATE libros SET codigo_qr = ? WHERE id_libro = ?', (nombre_archivo, libro_id))

    conn.commit()
    conn.close()

    return "Archivo importado correctamente"


# ---------------------- MAIN ----------------------

if __name__ == '__main__':
    app.run(debug=True)
