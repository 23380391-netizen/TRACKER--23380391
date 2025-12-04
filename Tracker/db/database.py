import sqlite3
import os


class Database:
    def __init__(self):
        self.db_path = os.path.join("db", "habitos.db")
        self._ensure_database()

    # --------------------------------------------------------------
    #   CREA LA BASE DE DATOS SI NO EXISTE
    # --------------------------------------------------------------
    def _ensure_database(self):
        file_exists = os.path.exists(self.db_path)
        
        # Asegurar que existe la carpeta db
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        
        # Siempre crear las tablas si no existen
        self._create_tables()
        
        # Solo verificar esquema si el archivo ya existía
        if file_exists:
            self._verify_and_fix_schema()

    # --------------------------------------------------------------
    #   CREA TODAS LAS TABLAS DESDE CERO (si no existen)
    # --------------------------------------------------------------
    def _create_tables(self):
        tables = {
            "Habitos": """
                CREATE TABLE IF NOT EXISTS Habitos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    mes INTEGER NOT NULL,
                    anio INTEGER NOT NULL,
                    posicion INTEGER NOT NULL DEFAULT 0,
                    color_habito TEXT DEFAULT NULL,
                    UNIQUE(nombre, mes, anio)
                )
            """,
            "Registro": """
                CREATE TABLE IF NOT EXISTS Registro (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_habito INTEGER NOT NULL,
                    dia INTEGER NOT NULL,
                    estado TEXT NOT NULL DEFAULT 'vacio',
                    FOREIGN KEY(id_habito) REFERENCES Habitos(id) ON DELETE CASCADE,
                    UNIQUE(id_habito, dia)
                )
            """,
            "ColoresMes": """
                CREATE TABLE IF NOT EXISTS ColoresMes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mes INTEGER NOT NULL,
                    anio INTEGER NOT NULL,
                    color TEXT NOT NULL,
                    UNIQUE(mes, anio)
                )
            """,
            "Metas": """
                CREATE TABLE IF NOT EXISTS Metas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mes INTEGER NOT NULL,
                    anio INTEGER NOT NULL,
                    texto TEXT NOT NULL,
                    completada INTEGER NOT NULL DEFAULT 0,
                    posicion INTEGER NOT NULL DEFAULT 0,
                    UNIQUE(texto, mes, anio)
                )
            """,
            "Reflexion": """
                CREATE TABLE IF NOT EXISTS Reflexion (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mes INTEGER NOT NULL,
                    anio INTEGER NOT NULL,
                    texto TEXT NOT NULL,
                    UNIQUE(mes, anio)
                )
            """,
            "HabitosPredefinidos": """
                CREATE TABLE IF NOT EXISTS HabitosPredefinidos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL UNIQUE,
                    categoria TEXT DEFAULT 'General'
                )
            """
        }
        
        for table_name, create_sql in tables.items():
            try:
                self.cursor.execute(create_sql)
            except Exception as e:
                print(f"Error creando tabla {table_name}: {e}")
        
        # Insertar hábitos predefinidos si no existen
        self._insertar_habitos_predefinidos()
        
        self.conn.commit()

    def _insertar_habitos_predefinidos(self):
        habitos_predefinidos = [
            ("Ejercicio", "Salud"),
            ("Meditación", "Salud Mental"),
            ("Lectura", "Desarrollo Personal"),
            ("Estudiar", "Educación"),
            ("Beber agua", "Salud"),
            ("Dormir temprano", "Salud"),
            ("Organizar", "Productividad"),
            ("Aprender algo nuevo", "Desarrollo Personal"),
            ("Escribir diario", "Reflexión"),
            ("Gratitud", "Salud Mental"),
            ("Planificar día", "Productividad"),
            ("Limitar redes sociales", "Salud Digital"),
            ("Cocinar saludable", "Salud"),
            ("Finanzas", "Economía"),
            ("Proyecto personal", "Desarrollo"),
            ("Socializar", "Social"),
            ("Descanso activo", "Salud"),
            ("Ordenar espacio", "Hogar"),
            ("Practicar idioma", "Educación"),
            ("Revisar metas", "Productividad")
        ]
        
        for nombre, categoria in habitos_predefinidos:
            try:
                self.cursor.execute(
                    "INSERT OR IGNORE INTO HabitosPredefinidos (nombre, categoria) VALUES (?, ?)",
                    (nombre, categoria)
                )
            except:
                pass
        
        self.conn.commit()

    # --------------------------------------------------------------
    #   VERIFICA CADA TABLA Y AGREGA COLUMNAS FALTANTES
    # --------------------------------------------------------------
    def _verify_and_fix_schema(self):
        def ensure_column(table, column, type_def):
            try:
                self.cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
                if not self.cursor.fetchone():
                    return
                    
                self.cursor.execute(f"PRAGMA table_info({table})")
                cols = [c[1] for c in self.cursor.fetchall()]
                if column not in cols:
                    try:
                        self.cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {type_def}")
                        self.conn.commit()
                    except sqlite3.OperationalError as e:
                        pass
            except Exception:
                pass

        ensure_column("Habitos", "color_habito", "TEXT DEFAULT NULL")

    # --------------------------------------------------------------
    #   MÉTODOS HABITOS
    # --------------------------------------------------------------
    def agregar_habito(self, nombre, mes, anio, posicion=None):
        if posicion is None:
            self.cursor.execute("SELECT MAX(posicion) FROM Habitos WHERE mes=? AND anio=?", (mes, anio))
            max_pos = self.cursor.fetchone()[0]
            posicion = 0 if max_pos is None else max_pos + 1
        
        try:
            self.cursor.execute(
                "INSERT INTO Habitos(nombre, mes, anio, posicion) VALUES (?, ?, ?, ?)",
                (nombre, mes, anio, posicion)
            )
            self.conn.commit()
            return self.cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

    def obtener_habitos(self, mes, anio):
        self.cursor.execute(
            "SELECT id, nombre, posicion FROM Habitos WHERE mes=? AND anio=? ORDER BY posicion ASC",
            (mes, anio)
        )
        rows = self.cursor.fetchall()
        # Calcular efectividad para cada hábito
        habitos_con_efectividad = []
        for row in rows:
            habito_id, nombre, posicion = row
            efectividad = self.calcular_efectividad_habito(habito_id, mes, anio)
            habitos_con_efectividad.append({
                "id": habito_id,
                "nombre": nombre,
                "posicion": posicion,
                "efectividad": efectividad
            })
        return habitos_con_efectividad

    def calcular_efectividad_habito(self, habito_id, mes, anio):
        # Obtener número de días del mes
        import calendar
        num_dias = calendar.monthrange(anio, mes)[1]
        
        # Contar días completados
        self.cursor.execute(
            "SELECT COUNT(*) FROM Registro WHERE id_habito=? AND estado='completado' AND dia BETWEEN 1 AND ?",
            (habito_id, num_dias)
        )
        completados = self.cursor.fetchone()[0] or 0
        
        # Calcular porcentaje
        if num_dias > 0:
            efectividad = round((completados / num_dias) * 100, 1)
        else:
            efectividad = 0
            
        return efectividad

    def calcular_efectividad_mes(self, mes, anio):
        import calendar
        num_dias = calendar.monthrange(anio, mes)[1]
        
        # Obtener todos los hábitos del mes
        self.cursor.execute(
            "SELECT id FROM Habitos WHERE mes=? AND anio=?", (mes, anio)
        )
        habitos = self.cursor.fetchall()
        
        if not habitos:
            return 0
            
        total_dias_posibles = len(habitos) * num_dias
        if total_dias_posibles == 0:
            return 0
        
        # Contar todos los días completados
        total_completados = 0
        for habito in habitos:
            habito_id = habito[0]
            self.cursor.execute(
                "SELECT COUNT(*) FROM Registro WHERE id_habito=? AND estado='completado' AND dia BETWEEN 1 AND ?",
                (habito_id, num_dias)
            )
            completados = self.cursor.fetchone()[0] or 0
            total_completados += completados
        
        efectividad_global = round((total_completados / total_dias_posibles) * 100, 1)
        return efectividad_global

    def eliminar_habito(self, habito_id):
        self.cursor.execute("DELETE FROM Registro WHERE id_habito=?", (habito_id,))
        self.cursor.execute("DELETE FROM Habitos WHERE id=?", (habito_id,))
        self.conn.commit()

    def actualizar_nombre_habito(self, habito_id, nuevo_nombre):
        self.cursor.execute(
            "UPDATE Habitos SET nombre=? WHERE id=?",
            (nuevo_nombre, habito_id)
        )
        self.conn.commit()

    def obtener_habitos_predefinidos(self):
        self.cursor.execute("SELECT nombre, categoria FROM HabitosPredefinidos ORDER BY categoria, nombre")
        return self.cursor.fetchall()

    # --------------------------------------------------------------
    #   MÉTODOS REGISTRO DE DÍAS
    # --------------------------------------------------------------
    def actualizar_registro(self, id_habito, dia, estado):
        # Mapear valores numéricos a texto
        if estado == 1:
            estado_texto = "completado"
        elif estado == -1:
            estado_texto = "fallado"
        else:
            estado_texto = "vacio"
        
        self.cursor.execute(
            "SELECT id FROM Registro WHERE id_habito=? AND dia=?",
            (id_habito, dia)
        )

        existing = self.cursor.fetchone()

        if existing:
            self.cursor.execute(
                "UPDATE Registro SET estado=? WHERE id_habito=? AND dia=?",
                (estado_texto, id_habito, dia)
            )
        else:
            self.cursor.execute(
                "INSERT INTO Registro(id_habito, dia, estado) VALUES (?, ?, ?)",
                (id_habito, dia, estado_texto)
            )

        self.conn.commit()

    def obtener_estado(self, id_habito, dia):
        self.cursor.execute(
            "SELECT estado FROM Registro WHERE id_habito=? AND dia=?",
            (id_habito, dia)
        )
        r = self.cursor.fetchone()
        return r[0] if r else "vacio"

    def obtener_estados_mes(self, mes, anio):
        """Obtiene todos los estados de un mes específico"""
        self.cursor.execute("""
            SELECT r.id_habito, r.dia, r.estado 
            FROM Registro r 
            JOIN Habitos h ON r.id_habito = h.id 
            WHERE h.mes=? AND h.anio=?
        """, (mes, anio))
        return self.cursor.fetchall()

    # --------------------------------------------------------------
    #   MÉTODOS COLORES
    # --------------------------------------------------------------
    def guardar_color_mes(self, mes, anio, color):
        self.cursor.execute(
            "SELECT id FROM ColoresMes WHERE mes=? AND anio=?", (mes, anio)
        )
        existing = self.cursor.fetchone()
        
        if existing:
            self.cursor.execute(
                "UPDATE ColoresMes SET color=? WHERE mes=? AND anio=?",
                (color, mes, anio)
            )
        else:
            self.cursor.execute(
                "INSERT INTO ColoresMes(mes, anio, color) VALUES(?, ?, ?)",
                (mes, anio, color)
            )
        self.conn.commit()

    def obtener_color_mes(self, mes, anio):
        self.cursor.execute(
            "SELECT color FROM ColoresMes WHERE mes=? AND anio=?", (mes, anio)
        )
        r = self.cursor.fetchone()
        return r[0] if r else "#4CAF50"  # Verde por defecto

    # --------------------------------------------------------------
    #   MÉTODOS METAS MENSUALES
    # --------------------------------------------------------------
    def agregar_meta(self, mes, anio, texto, posicion):
        self.cursor.execute(
            "INSERT INTO Metas(mes, anio, texto, posicion) VALUES (?, ?, ?, ?)",
            (mes, anio, texto, posicion)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def obtener_metas(self, mes, anio):
        self.cursor.execute(
            "SELECT id, texto, completada, posicion FROM Metas WHERE mes=? AND anio=? ORDER BY posicion ASC",
            (mes, anio)
        )
        return self.cursor.fetchall()

    def actualizar_meta(self, meta_id, completada):
        self.cursor.execute(
            "UPDATE Metas SET completada=? WHERE id=?",
            (completada, meta_id)
        )
        self.conn.commit()

    def eliminar_meta(self, meta_id):
        self.cursor.execute("DELETE FROM Metas WHERE id=?", (meta_id,))
        self.conn.commit()

    # --------------------------------------------------------------
    #   MÉTODOS REFLEXIÓN MENSUAL
    # --------------------------------------------------------------
    def guardar_reflexion(self, mes, anio, texto):
        self.cursor.execute(
            "SELECT id FROM Reflexion WHERE mes=? AND anio=?", (mes, anio)
        )
        existing = self.cursor.fetchone()
        
        if existing:
            self.cursor.execute(
                "UPDATE Reflexion SET texto=? WHERE mes=? AND anio=?",
                (texto, mes, anio)
            )
        else:
            self.cursor.execute(
                "INSERT INTO Reflexion(mes, anio, texto) VALUES (?, ?, ?)",
                (mes, anio, texto)
            )
        self.conn.commit()

    def obtener_reflexion(self, mes, anio):
        self.cursor.execute(
            "SELECT texto FROM Reflexion WHERE mes=? AND anio=?",
            (mes, anio)
        )
        r = self.cursor.fetchone()
        return r[0] if r else ""

    def __del__(self):
        if hasattr(self, 'conn'):
            self.conn.close()