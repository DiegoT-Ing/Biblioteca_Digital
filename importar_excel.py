import sqlite3
import qrcode
import os
import openpyxl

# Ruta del archivo
archivo_excel = "Registro_Libros.xlsx"

# Cargar Excel
wb = openpyxl.load_workbook(archivo_excel)
hoja = wb.active

# Conectar a la base de datos
conn = sqlite3.connect("biblioteca.db")
cursor = conn.cursor()

# Crear nueva tabla de libros
cursor.execute('''
CREATE TABLE IF NOT EXISTS libros (
    id_libro INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    autores TEXT,
    editorial TEXT,
    anio_publicacion TEXT,
    paginas INTEGER,
    seccion TEXT,
    edicion TEXT,
    tomo TEXT,
    estante TEXT,
    ubicacion TEXT,
    cantidad INTEGER DEFAULT 1,
    estado TEXT DEFAULT 'disponible',
    codigo_qr TEXT
)
''')

conn.commit()

# Carpeta para QR
qr_folder = os.path.join("static", "qr")
os.makedirs(qr_folder, exist_ok=True)

# Recorrer filas desde la segunda
for fila in hoja.iter_rows(min_row=2, values_only=True):
    titulo = fila[0]
    cantidad = fila[1]
    autor1 = fila[2] or ""
    autor2 = fila[3] or ""
    autor3 = fila[4] or ""
    editorial = fila[5]
    anio = fila[6]
    paginas = fila[7]
    seccion = fila[8]
    edicion = fila[9]
    tomo = fila[10]
    estante = fila[11]

    # Combinar autores
    autores = ", ".join([a for a in [autor1, autor2, autor3] if a])

    # Ubicación combinada
    ubicacion = f"Estante {estante or '-'}, Tomo {tomo or '-'}"

    # Insertar libro
    cursor.execute('''
        INSERT INTO libros (titulo, autores, editorial, anio_publicacion, paginas,
                            seccion, edicion, tomo, estante, ubicacion, cantidad)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (titulo, autores, editorial, anio, paginas, seccion,
          edicion, tomo, estante, ubicacion, cantidad))
    conn.commit()

    libro_id = cursor.lastrowid

    # Generar QR
    qr_data = f"libro/{libro_id}"
    qr_img = qrcode.make(qr_data)
    qr_filename = f"qr_libro_{libro_id}.png"
    qr_path = os.path.join(qr_folder, qr_filename)
    qr_img.save(qr_path)

    # Guardar QR en BD
    cursor.execute('''
        UPDATE libros SET codigo_qr = ? WHERE id_libro = ?
    ''', (qr_filename, libro_id))
    conn.commit()

conn.close()
print("Libros importados y códigos QR generados.")
