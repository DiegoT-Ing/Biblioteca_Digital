# init_db.py (modificado solo para usuarios y prestamos)
import sqlite3

conn = sqlite3.connect('biblioteca.db')
cursor = conn.cursor()

# Tabla de usuarios
cursor.execute('''
CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    matricula TEXT UNIQUE NOT NULL,
    tipo TEXT CHECK(tipo IN ('estudiante', 'docente', 'admin')) NOT NULL,
    email TEXT,
    password TEXT,
    codigo_barras TEXT
)
''')

# Crear tabla de préstamos
cursor.execute('''
CREATE TABLE IF NOT EXISTS prestamos (
    id_prestamo INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER,
    id_libro INTEGER,
    fecha_prestamo TEXT,
    fecha_devolucion TEXT,
    estado TEXT DEFAULT 'activo',
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
    FOREIGN KEY (id_libro) REFERENCES libros(id_libro)
)
''')

conn.commit()
conn.close()
print("Tablas de usuarios y préstamos creadas.")
