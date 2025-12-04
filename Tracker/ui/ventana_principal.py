# ui/ventana_principal.py
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
from datetime import datetime
import calendar
import os
from PIL import Image, ImageDraw

# Import Database
from db.database import Database

# Optional PDF
try:
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.pdfgen import canvas as pdfcanvas
    from reportlab.lib import colors as rl_colors
    from reportlab.lib.units import inch
    from reportlab.platypus import Table, TableStyle, Paragraph
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False


class ColorComboBox(ctk.CTkFrame):
    def __init__(self, master, colors, command=None, **kwargs):
        super().__init__(master, **kwargs)
        
        self.colors = colors
        self.command = command
        self.selected_color = list(colors.values())[0]
        self.selected_name = list(colors.keys())[0]
        
        # Crear botón con color
        self.color_btn = ctk.CTkButton(
            self, 
            text="", 
            width=30, 
            height=30,
            fg_color=self.selected_color,
            hover_color=self.selected_color,
            command=self.show_color_menu
        )
        self.color_btn.pack(side="left", padx=(0, 10))
        
        # Label con nombre del color
        self.name_label = ctk.CTkLabel(self, text=self.selected_name, width=100)
        self.name_label.pack(side="left")
        
        # Menú desplegable
        self.menu = None
        
    def show_color_menu(self):
        if self.menu and self.menu.winfo_exists():
            self.menu.destroy()
            
        self.menu = tk.Menu(self, tearoff=0)
        
        for name, color in self.colors.items():
            # Crear imagen del color
            img = Image.new('RGB', (20, 20), color)
            photo = ctk.CTkImage(light_image=img, dark_image=img, size=(20, 20))
            
            # Agregar opción al menú
            self.menu.add_command(
                label=f"   {name}",
                image=photo,
                compound="left",
                command=lambda n=name, c=color: self.select_color(n, c)
            )
        
        # Mostrar menú
        x = self.color_btn.winfo_rootx()
        y = self.color_btn.winfo_rooty() + self.color_btn.winfo_height()
        self.menu.tk_popup(x, y)
        
    def select_color(self, name, color):
        self.selected_color = color
        self.selected_name = name
        self.color_btn.configure(fg_color=color, hover_color=color)
        self.name_label.configure(text=name)
        
        if self.command:
            self.command(color)
    
    def get(self):
        return self.selected_color
    
    def set(self, color):
        for name, col in self.colors.items():
            if col == color:
                self.selected_color = color
                self.selected_name = name
                self.color_btn.configure(fg_color=color, hover_color=color)
                self.name_label.configure(text=name)
                break


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Tracker de Hábitos 2026")
        self.geometry("1400x900")
        self.minsize(1200, 800)

        # Configuración de tema
        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("blue")

        # Base de datos
        self.db = Database()
        
        # Configuración de meses
        self.meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                     "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
        
        # Fecha actual
        now = datetime.now()
        self.mes_actual = now.month
        self.anio_actual = now.year
        
        # Colores predefinidos para el mes
        self.colores_mes = {
            "Verde": "#4CAF50",
            "Azul": "#2196F3",
            "Morado": "#9C27B0",
            "Rojo": "#F44336",
            "Naranja": "#FF9800",
            "Turquesa": "#00BCD4",
            "Rosa": "#E91E63",
            "Índigo": "#3F51B5",
            "Cian": "#00BCD4",
            "Ambar": "#FFC107"
        }
        
        # Variables de estado
        self.habitos = []
        self.botones_celdas = {}  # (habit_id, day) -> canvas
        self.efectividad_labels = {}
        self.color_actual = self.colores_mes["Verde"]
        
        # Configurar layout principal
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        # Crear widgets
        self._crear_sidebar()
        self._crear_contenido_principal()
        
        # Cargar datos iniciales
        self._cargar_mes(self.mes_actual, self.anio_actual)

    def _crear_sidebar(self):
        """Crea la barra lateral izquierda"""
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=10)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.sidebar.grid_propagate(False)
        
        # Título
        titulo = ctk.CTkLabel(
            self.sidebar, 
            text="📊 Tracker 2026", 
            font=("Segoe UI", 20, "bold")
        )
        titulo.pack(pady=(20, 10))
        
        # Selector de mes y año
        frame_selector = ctk.CTkFrame(self.sidebar)
        frame_selector.pack(fill="x", padx=15, pady=(0, 15))
        
        ctk.CTkLabel(frame_selector, text="Mes:", font=("Segoe UI", 12)).pack(anchor="w", pady=(5, 0))
        self.combo_mes = ctk.CTkComboBox(
            frame_selector, 
            values=self.meses,
            command=self._cambiar_mes
        )
        self.combo_mes.set(self.meses[self.mes_actual - 1])
        self.combo_mes.pack(fill="x", pady=(0, 5))
        
        ctk.CTkLabel(frame_selector, text="Año:", font=("Segoe UI", 12)).pack(anchor="w", pady=(5, 0))
        self.spin_anio = ctk.CTkEntry(frame_selector)
        self.spin_anio.insert(0, str(self.anio_actual))
        self.spin_anio.bind("<Return>", lambda e: self._cambiar_mes())
        self.spin_anio.pack(fill="x", pady=(0, 10))
        
        # Botón para aplicar cambios
        ctk.CTkButton(
            frame_selector,
            text="Aplicar",
            command=self._cambiar_mes
        ).pack(fill="x", pady=(0, 5))
        
        # Separador
        ctk.CTkLabel(self.sidebar, text="").pack(pady=5)
        
        # Color del mes
        ctk.CTkLabel(self.sidebar, text="Color del mes:", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=15, pady=(5, 0))
        
        # Usar nuestro ColorComboBox personalizado
        self.color_picker = ColorComboBox(
            self.sidebar,
            colors=self.colores_mes,
            command=self._cambiar_color_mes
        )
        self.color_picker.pack(fill="x", padx=15, pady=5)
        
        # Separador
        ctk.CTkLabel(self.sidebar, text="").pack(pady=10)
        
        # Botones principales
        botones = [
            ("➕ Agregar Hábito", self._mostrar_agregar_habito),
            ("📋 Gestionar Hábitos", self._gestionar_habitos),
            ("🎯 Metas Mensuales", self._mostrar_metas),
            ("💭 Reflexión", self._mostrar_reflexion),
            ("📊 Estadísticas", self._mostrar_estadisticas),
            ("📄 Exportar PDF", self._exportar_pdf),
            ("⚙️ Configuración", self._mostrar_configuracion)
        ]
        
        for texto, comando in botones:
            btn = ctk.CTkButton(
                self.sidebar,
                text=texto,
                command=comando,
                anchor="w",
                height=40
            )
            btn.pack(fill="x", padx=15, pady=2)
        
        # Efectividad global en la parte inferior
        self.frame_efectividad_global = ctk.CTkFrame(self.sidebar, height=80)
        self.frame_efectividad_global.pack(fill="x", side="bottom", padx=15, pady=15)
        self.frame_efectividad_global.pack_propagate(False)
        
        ctk.CTkLabel(
            self.frame_efectividad_global,
            text="EFECTIVIDAD GLOBAL",
            font=("Segoe UI", 12, "bold")
        ).pack(pady=(10, 0))
        
        self.label_efectividad_global = ctk.CTkLabel(
            self.frame_efectividad_global,
            text="0%",
            font=("Segoe UI", 24, "bold")
        )
        self.label_efectividad_global.pack(pady=(0, 10))

    def _crear_contenido_principal(self):
        """Crea el área de contenido principal"""
        self.contenido = ctk.CTkFrame(self, corner_radius=10)
        self.contenido.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=10)
        
        # Frame para la cuadrícula de hábitos
        self.frame_cuadricula = ctk.CTkFrame(self.contenido)
        self.frame_cuadricula.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Canvas con scrollbars
        self.canvas_contenedor = tk.Canvas(self.frame_cuadricula, bg="#f0f0f0", highlightthickness=0)
        
        self.scrollbar_vertical = ctk.CTkScrollbar(
            self.frame_cuadricula, 
            orientation="vertical", 
            command=self.canvas_contenedor.yview
        )
        self.scrollbar_horizontal = ctk.CTkScrollbar(
            self.frame_cuadricula,
            orientation="horizontal",
            command=self.canvas_contenedor.xview
        )
        
        self.canvas_contenedor.configure(
            yscrollcommand=self.scrollbar_vertical.set,
            xscrollcommand=self.scrollbar_horizontal.set
        )
        
        # Grid para los scrollbars y canvas
        self.canvas_contenedor.grid(row=0, column=0, sticky="nsew")
        self.scrollbar_vertical.grid(row=0, column=1, sticky="ns")
        self.scrollbar_horizontal.grid(row=1, column=0, sticky="ew")
        
        self.frame_cuadricula.grid_rowconfigure(0, weight=1)
        self.frame_cuadricula.grid_columnconfigure(0, weight=1)
        
        # Frame interno para la cuadrícula
        self.frame_interno = ctk.CTkFrame(self.canvas_contenedor)
        self.canvas_contenedor.create_window((0, 0), window=self.frame_interno, anchor="nw")
        
        # Frame para efectividades individuales
        self.frame_efectividades = ctk.CTkFrame(self.contenido, height=150)
        self.frame_efectividades.pack(fill="x", padx=10, pady=(0, 10))
        self.frame_efectividades.pack_propagate(False)
        
        ctk.CTkLabel(
            self.frame_efectividades,
            text="EFECTIVIDAD POR HÁBITO",
            font=("Segoe UI", 12, "bold")
        ).pack(pady=(10, 5))
        
        self.contenedor_efectividades = ctk.CTkScrollableFrame(
            self.frame_efectividades,
            orientation="horizontal",
            height=80
        )
        self.contenedor_efectividades.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _cargar_mes(self, mes, anio):
        """Carga los datos del mes especificado"""
        self.mes_actual = mes
        self.anio_actual = anio
        
        # Actualizar selectores
        self.combo_mes.set(self.meses[mes - 1])
        self.spin_anio.delete(0, "end")
        self.spin_anio.insert(0, str(anio))
        
        # Cargar color del mes
        color_mes = self.db.obtener_color_mes(mes, anio)
        self.color_actual = color_mes
        self.color_picker.set(color_mes)
        
        # Cargar hábitos
        self.habitos = self.db.obtener_habitos(mes, anio)
        
        # Reconstruir la interfaz
        self._reconstruir_cuadricula()
        self._actualizar_efectividades()
        self._actualizar_efectividad_global()

    def _cambiar_mes(self, *args):
        """Cambia al mes seleccionado"""
        try:
            mes_nombre = self.combo_mes.get()
            mes = self.meses.index(mes_nombre) + 1
            anio = int(self.spin_anio.get())
            
            if anio < 2000 or anio > 2100:
                messagebox.showwarning("Año inválido", "Por favor ingresa un año entre 2000 y 2100")
                return
            
            self._cargar_mes(mes, anio)
            
        except ValueError:
            messagebox.showerror("Error", "Por favor ingresa un año válido")

    def _cambiar_color_mes(self, color):
        """Cambia el color del mes actual"""
        self.color_actual = color
        self.db.guardar_color_mes(self.mes_actual, self.anio_actual, color)
        
        # Actualizar celdas marcadas
        for (habito_id, dia), canvas in self.botones_celdas.items():
            if hasattr(canvas, 'estado') and canvas.estado == 1:
                canvas.delete("relleno")
                canvas.create_rectangle(
                    2, 2, canvas.winfo_width() - 2, canvas.winfo_height() - 2,
                    fill=color, outline="", tags="relleno"
                )

    def _reconstruir_cuadricula(self):
        """Reconstruye la cuadrícula de hábitos"""
        # Limpiar frame interno
        for widget in self.frame_interno.winfo_children():
            widget.destroy()
        
        self.botones_celdas = {}
        
        if not self.habitos:
            # Mostrar mensaje si no hay hábitos
            ctk.CTkLabel(
                self.frame_interno,
                text="No hay hábitos para este mes.\nHaz clic en 'Agregar Hábito' para comenzar.",
                font=("Segoe UI", 14),
                text_color="gray"
            ).pack(expand=True, pady=100)
            return
        
        # Calcular días del mes
        num_dias = calendar.monthrange(self.anio_actual, self.mes_actual)[1]
        
        # Configurar grid
        for i in range(num_dias + 4):  # +4 para encabezados
            self.frame_interno.grid_rowconfigure(i, weight=1)
        
        for j in range(len(self.habitos) + 1):
            self.frame_interno.grid_columnconfigure(j, weight=1)
        
        # Encabezados de días
        for dia in range(1, num_dias + 1):
            fecha = datetime(self.anio_actual, self.mes_actual, dia)
            dia_semana = fecha.strftime("%a")  # Lun, Mar, etc.
            
            # Número del día
            lbl_dia = ctk.CTkLabel(
                self.frame_interno,
                text=str(dia),
                width=40,
                height=30,
                corner_radius=5,
                fg_color="#e0e0e0",
                font=("Segoe UI", 10, "bold")
            )
            lbl_dia.grid(row=0, column=dia, padx=1, pady=1, sticky="nsew")
            
            # Día de la semana
            lbl_semana = ctk.CTkLabel(
                self.frame_interno,
                text=dia_semana,
                width=40,
                height=25,
                corner_radius=5,
                fg_color="#f0f0f0",
                font=("Segoe UI", 9)
            )
            lbl_semana.grid(row=1, column=dia, padx=1, pady=1, sticky="nsew")
            
            # Semana del mes
            semana = ((dia - 1) // 7) + 1
            lbl_semana_num = ctk.CTkLabel(
                self.frame_interno,
                text=f"S{semana}",
                width=40,
                height=20,
                corner_radius=5,
                fg_color="#f8f8f8",
                font=("Segoe UI", 8)
            )
            lbl_semana_num.grid(row=2, column=dia, padx=1, pady=1, sticky="nsew")
        
        # Nombres de hábitos y celdas
        for i, habito in enumerate(self.habitos):
            # Nombre del hábito
            lbl_nombre = ctk.CTkLabel(
                self.frame_interno,
                text=habito["nombre"],
                width=150,
                height=30,
                corner_radius=5,
                fg_color="#e8f4fd",
                font=("Segoe UI", 11),
                anchor="w"
            )
            lbl_nombre.grid(row=3 + i, column=0, padx=2, pady=2, sticky="nsew")
            
            # Celdas para cada día
            for dia in range(1, num_dias + 1):
                # Crear canvas para la celda
                canvas = tk.Canvas(
                    self.frame_interno,
                    width=40,
                    height=40,
                    bg="white",
                    highlightthickness=1,
                    highlightbackground="#d0d0d0"
                )
                canvas.grid(row=3 + i, column=dia, padx=1, pady=1)
                
                # Obtener estado actual
                estado_texto = self.db.obtener_estado(habito["id"], dia)
                estado = 0
                if estado_texto == "completado":
                    estado = 1
                elif estado_texto == "fallado":
                    estado = -1
                
                canvas.estado = estado
                
                # Dibujar según el estado
                if estado == 1:
                    canvas.create_rectangle(
                        2, 2, 38, 38,
                        fill=self.color_actual,
                        outline="",
                        tags="relleno"
                    )
                elif estado == -1:
                    canvas.create_line(5, 5, 35, 35, fill="red", width=2)
                    canvas.create_line(35, 5, 5, 35, fill="red", width=2)
                
                # Configurar eventos
                canvas.bind("<Button-1>", 
                    lambda e, h=habito["id"], d=dia, c=canvas: self._click_celda(e, h, d, c))
                canvas.bind("<Double-1>", 
                    lambda e, h=habito["id"], d=dia, c=canvas: self._doble_click_celda(e, h, d, c))
                canvas.bind("<Button-3>", 
                    lambda e, h=habito["id"], d=dia, c=canvas: self._click_derecho_celda(e, h, d, c))
                
                self.botones_celdas[(habito["id"], dia)] = canvas
        
        # Ajustar tamaño del canvas
        self.frame_interno.update_idletasks()
        self.canvas_contenedor.configure(
            scrollregion=self.canvas_contenedor.bbox("all"),
            width=self.frame_interno.winfo_width(),
            height=min(600, self.frame_interno.winfo_height())
        )

    def _click_celda(self, event, habito_id, dia, canvas):
        """Maneja clic izquierdo en celda"""
        if canvas.estado == 0 or canvas.estado == -1:
            nuevo_estado = 1
        else:
            nuevo_estado = 0
        
        self._actualizar_celda(habito_id, dia, canvas, nuevo_estado)

    def _doble_click_celda(self, event, habito_id, dia, canvas):
        """Maneja doble clic en celda (marcar como fallado)"""
        self._actualizar_celda(habito_id, dia, canvas, -1)

    def _click_derecho_celda(self, event, habito_id, dia, canvas):
        """Maneja clic derecho en celda (limpiar)"""
        self._actualizar_celda(habito_id, dia, canvas, 0)

    def _actualizar_celda(self, habito_id, dia, canvas, nuevo_estado):
        """Actualiza el estado de una celda"""
        # Actualizar canvas
        canvas.delete("all")
        canvas.estado = nuevo_estado
        
        if nuevo_estado == 1:
            canvas.create_rectangle(
                2, 2, canvas.winfo_width() - 2, canvas.winfo_height() - 2,
                fill=self.color_actual, outline="", tags="relleno"
            )
        elif nuevo_estado == -1:
            canvas.create_line(5, 5, 35, 35, fill="red", width=2)
            canvas.create_line(35, 5, 5, 35, fill="red", width=2)
        
        # Actualizar base de datos
        self.db.actualizar_registro(habito_id, dia, nuevo_estado)
        
        # Actualizar efectividades
        self._actualizar_efectividades()
        self._actualizar_efectividad_global()

    def _actualizar_efectividades(self):
        """Actualiza las efectividades de cada hábito"""
        # Limpiar contenedor
        for widget in self.contenedor_efectividades.winfo_children():
            widget.destroy()
        
        # Obtener efectividades actualizadas
        habitos_con_efectividad = self.db.obtener_habitos(self.mes_actual, self.anio_actual)
        
        for habito in habitos_con_efectividad:
            frame_efectividad = ctk.CTkFrame(self.contenedor_efectividades, width=150, height=60)
            frame_efectividad.pack(side="left", padx=5, pady=5)
            frame_efectividad.pack_propagate(False)
            
            # Nombre del hábito (truncado si es muy largo)
            nombre = habito["nombre"]
            if len(nombre) > 15:
                nombre = nombre[:15] + "..."
            
            lbl_nombre = ctk.CTkLabel(
                frame_efectividad,
                text=nombre,
                font=("Segoe UI", 10),
                wraplength=140
            )
            lbl_nombre.pack(pady=(5, 0))
            
            # Porcentaje
            porcentaje = habito.get("efectividad", 0)
            color = "#4CAF50" if porcentaje >= 70 else "#FF9800" if porcentaje >= 40 else "#F44336"
            
            lbl_porcentaje = ctk.CTkLabel(
                frame_efectividad,
                text=f"{porcentaje}%",
                font=("Segoe UI", 14, "bold"),
                text_color=color
            )
            lbl_porcentaje.pack(pady=(0, 5))
            
            self.efectividad_labels[habito["id"]] = lbl_porcentaje

    def _actualizar_efectividad_global(self):
        """Actualiza la efectividad global del mes"""
        efectividad_global = self.db.calcular_efectividad_mes(self.mes_actual, self.anio_actual)
        
        # Determinar color basado en el porcentaje
        if efectividad_global >= 70:
            color = "#4CAF50"  # Verde
        elif efectividad_global >= 40:
            color = "#FF9800"  # Naranja
        else:
            color = "#F44336"  # Rojo
        
        self.label_efectividad_global.configure(
            text=f"{efectividad_global}%",
            text_color=color
        )

    def _mostrar_agregar_habito(self):
        """Muestra ventana para agregar hábito"""
        ventana = ctk.CTkToplevel(self)
        ventana.title("Agregar Hábito")
        ventana.geometry("400x500")
        ventana.transient(self)
        ventana.grab_set()
        
        # Título
        ctk.CTkLabel(
            ventana,
            text="Agregar Nuevo Hábito",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=20)
        
        # Frame principal
        frame_principal = ctk.CTkFrame(ventana)
        frame_principal.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Hábitos predefinidos
        ctk.CTkLabel(
            frame_principal,
            text="Hábitos Predefinidos:",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(10, 5))
        
        habitos_predefinidos = self.db.obtener_habitos_predefinidos()
        
        # Crear un combobox con los hábitos predefinidos
        nombres_habitos = [h[0] for h in habitos_predefinidos]
        
        self.combo_habitos = ctk.CTkComboBox(
            frame_principal,
            values=nombres_habitos,
            width=300
        )
        self.combo_habitos.pack(pady=10)
        self.combo_habitos.set("Selecciona un hábito")
        
        # O campo para escribir uno nuevo
        ctk.CTkLabel(
            frame_principal,
            text="O escribe uno nuevo:",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(20, 5))
        
        self.entry_nuevo_habito = ctk.CTkEntry(
            frame_principal,
            width=300,
            placeholder_text="Ej: Beber 2L de agua"
        )
        self.entry_nuevo_habito.pack(pady=10)
        
        # Botones
        frame_botones = ctk.CTkFrame(frame_principal)
        frame_botones.pack(pady=30)
        
        ctk.CTkButton(
            frame_botones,
            text="Agregar",
            width=120,
            command=lambda: self._agregar_habito_desde_ventana(ventana)
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            frame_botones,
            text="Cancelar",
            width=120,
            command=ventana.destroy
        ).pack(side="left", padx=10)

    def _agregar_habito_desde_ventana(self, ventana):
        """Agrega hábito desde la ventana de agregar"""
        # Obtener nombre del hábito
        nombre_combo = self.combo_habitos.get()
        nombre_entry = self.entry_nuevo_habito.get().strip()
        
        if nombre_entry:
            nombre = nombre_entry
        elif nombre_combo != "Selecciona un hábito":
            nombre = nombre_combo
        else:
            messagebox.showwarning("Error", "Por favor selecciona o escribe un hábito")
            return
        
        if not nombre:
            messagebox.showwarning("Error", "El nombre del hábito no puede estar vacío")
            return
        
        # Verificar si ya existe
        for habito in self.habitos:
            if habito["nombre"].lower() == nombre.lower():
                messagebox.showwarning("Error", f"El hábito '{nombre}' ya existe para este mes")
                return
        
        # Agregar a la base de datos
        habito_id = self.db.agregar_habito(nombre, self.mes_actual, self.anio_actual)
        
        if habito_id:
            # Recargar la cuadrícula
            self._cargar_mes(self.mes_actual, self.anio_actual)
            messagebox.showinfo("Éxito", f"Hábito '{nombre}' agregado correctamente")
            ventana.destroy()
        else:
            messagebox.showerror("Error", "No se pudo agregar el hábito")

    def _gestionar_habitos(self):
        """Muestra ventana para gestionar hábitos"""
        ventana = ctk.CTkToplevel(self)
        ventana.title("Gestionar Hábitos")
        ventana.geometry("600x500")
        ventana.transient(self)
        ventana.grab_set()
        
        # Título
        ctk.CTkLabel(
            ventana,
            text=f"Hábitos de {self.meses[self.mes_actual - 1]} {self.anio_actual}",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=20)
        
        # Frame para la lista
        frame_lista = ctk.CTkFrame(ventana)
        frame_lista.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Crear Treeview
        columns = ("ID", "Nombre", "Efectividad")
        tree = ttk.Treeview(frame_lista, columns=columns, show="headings", height=15)
        
        # Configurar columnas
        tree.heading("ID", text="ID")
        tree.heading("Nombre", text="Nombre del Hábito")
        tree.heading("Efectividad", text="Efectividad")
        
        tree.column("ID", width=50, anchor="center")
        tree.column("Nombre", width=300)
        tree.column("Efectividad", width=100, anchor="center")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(frame_lista, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Llenar con datos
        for habito in self.habitos:
            tree.insert("", "end", values=(
                habito["id"],
                habito["nombre"],
                f"{habito.get('efectividad', 0)}%"
            ))
        
        # Frame para botones
        frame_botones = ctk.CTkFrame(ventana)
        frame_botones.pack(fill="x", padx=20, pady=20)
        
        def eliminar_seleccionado():
            seleccion = tree.selection()
            if not seleccion:
                messagebox.showwarning("Advertencia", "Por favor selecciona un hábito")
                return
            
            item = tree.item(seleccion[0])
            habito_id = item["values"][0]
            nombre = item["values"][1]
            
            if messagebox.askyesno("Confirmar", f"¿Eliminar el hábito '{nombre}'?"):
                self.db.eliminar_habito(habito_id)
                tree.delete(seleccion[0])
                # Recargar la cuadrícula principal
                self._cargar_mes(self.mes_actual, self.anio_actual)
        
        def renombrar_seleccionado():
            seleccion = tree.selection()
            if not seleccion:
                messagebox.showwarning("Advertencia", "Por favor selecciona un hábito")
                return
            
            item = tree.item(seleccion[0])
            habito_id = item["values"][0]
            nombre_actual = item["values"][1]
            
            nuevo_nombre = simpledialog.askstring(
                "Renombrar Hábito",
                "Nuevo nombre:",
                initialvalue=nombre_actual
            )
            
            if nuevo_nombre and nuevo_nombre != nombre_actual:
                self.db.actualizar_nombre_habito(habito_id, nuevo_nombre)
                tree.item(seleccion[0], values=(
                    habito_id,
                    nuevo_nombre,
                    item["values"][2]
                ))
                # Recargar la cuadrícula principal
                self._cargar_mes(self.mes_actual, self.anio_actual)
        
        # Botones
        ctk.CTkButton(
            frame_botones,
            text="Eliminar Seleccionado",
            command=eliminar_seleccionado,
            width=150
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            frame_botones,
            text="Renombrar",
            command=renombrar_seleccionado,
            width=150
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            frame_botones,
            text="Cerrar",
            command=ventana.destroy,
            width=150
        ).pack(side="right", padx=10)

    def _mostrar_metas(self):
        """Muestra ventana para gestionar metas"""
        ventana = ctk.CTkToplevel(self)
        ventana.title("Metas Mensuales")
        ventana.geometry("500x400")
        ventana.transient(self)
        ventana.grab_set()
        
        # Obtener metas actuales
        metas = self.db.obtener_metas(self.mes_actual, self.anio_actual)
        
        # Título
        ctk.CTkLabel(
            ventana,
            text=f"Metas de {self.meses[self.mes_actual - 1]} {self.anio_actual}",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=20)
        
        # Frame para metas
        frame_metas = ctk.CTkFrame(ventana)
        frame_metas.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.entries_metas = []
        self.checkvars_metas = []
        
        for i in range(3):  # Máximo 3 metas
            frame_meta = ctk.CTkFrame(frame_metas)
            frame_meta.pack(fill="x", padx=10, pady=5)
            
            # Checkbox
            var = tk.IntVar()
            chk = ctk.CTkCheckBox(frame_meta, text="", variable=var, width=30)
            chk.pack(side="left", padx=(0, 10))
            self.checkvars_metas.append(var)
            
            # Entry
            entry = ctk.CTkEntry(frame_meta, width=350, placeholder_text=f"Meta {i+1}")
            entry.pack(side="left", fill="x", expand=True)
            self.entries_metas.append(entry)
            
            # Llenar con datos existentes si los hay
            if i < len(metas):
                meta = metas[i]
                entry.delete(0, "end")
                entry.insert(0, meta[1])  # texto
                var.set(meta[2])  # completada
        
        # Frame para botones
        frame_botones = ctk.CTkFrame(ventana)
        frame_botones.pack(fill="x", padx=20, pady=20)
        
        def guardar_metas():
            # Eliminar metas existentes
            for meta in metas:
                self.db.eliminar_meta(meta[0])
            
            # Guardar nuevas metas
            for i in range(3):
                texto = self.entries_metas[i].get().strip()
                if texto:
                    meta_id = self.db.agregar_meta(
                        self.mes_actual,
                        self.anio_actual,
                        texto,
                        i
                    )
                    if meta_id:
                        self.db.actualizar_meta(meta_id, self.checkvars_metas[i].get())
            
            messagebox.showinfo("Éxito", "Metas guardadas correctamente")
            ventana.destroy()
        
        ctk.CTkButton(
            frame_botones,
            text="Guardar Metas",
            command=guardar_metas,
            width=150
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            frame_botones,
            text="Cerrar",
            command=ventana.destroy,
            width=150
        ).pack(side="right", padx=10)

    def _mostrar_reflexion(self):
        """Muestra ventana para reflexión mensual"""
        ventana = ctk.CTkToplevel(self)
        ventana.title("Reflexión Mensual")
        ventana.geometry("600x400")
        ventana.transient(self)
        ventana.grab_set()
        
        # Obtener reflexión actual
        reflexion_actual = self.db.obtener_reflexion(self.mes_actual, self.anio_actual)
        
        # Título
        ctk.CTkLabel(
            ventana,
            text=f"Reflexión de {self.meses[self.mes_actual - 1]} {self.anio_actual}",
            font=("Segoe UI", 16, "bold")
        ).pack(pady=20)
        
        # Texto
        self.texto_reflexion = ctk.CTkTextbox(ventana, width=550, height=250)
        self.texto_reflexion.pack(padx=20, pady=10)
        
        if reflexion_actual:
            self.texto_reflexion.insert("1.0", reflexion_actual)
        
        # Frame para botones
        frame_botones = ctk.CTkFrame(ventana)
        frame_botones.pack(fill="x", padx=20, pady=20)
        
        def guardar_reflexion():
            texto = self.texto_reflexion.get("1.0", "end-1c").strip()
            self.db.guardar_reflexion(self.mes_actual, self.anio_actual, texto)
            messagebox.showinfo("Éxito", "Reflexión guardada correctamente")
            ventana.destroy()
        
        ctk.CTkButton(
            frame_botones,
            text="Guardar Reflexión",
            command=guardar_reflexion,
            width=150
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            frame_botones,
            text="Cerrar",
            command=ventana.destroy,
            width=150
        ).pack(side="right", padx=10)

    def _mostrar_estadisticas(self):
        """Muestra ventana de estadísticas"""
        ventana = ctk.CTkToplevel(self)
        ventana.title("Estadísticas")
        ventana.geometry("800x600")
        ventana.transient(self)
        ventana.grab_set()
        
        # Título
        ctk.CTkLabel(
            ventana,
            text=f"Estadísticas - {self.meses[self.mes_actual - 1]} {self.anio_actual}",
            font=("Segoe UI", 18, "bold")
        ).pack(pady=20)
        
        # Frame para estadísticas
        frame_stats = ctk.CTkFrame(ventana)
        frame_stats.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Calcular estadísticas
        num_dias = calendar.monthrange(self.anio_actual, self.mes_actual)[1]
        total_dias_posibles = len(self.habitos) * num_dias
        
        # Contar estados
        estados = self.db.obtener_estados_mes(self.mes_actual, self.anio_actual)
        completados = sum(1 for e in estados if e[2] == "completado")
        fallados = sum(1 for e in estados if e[2] == "fallado")
        vacios = total_dias_posibles - (completados + fallados)
        
        # Efectividad por hábito
        efectividad_por_habito = []
        for habito in self.habitos:
            efectividad = self.db.calcular_efectividad_habito(habito["id"], self.mes_actual, self.anio_actual)
            efectividad_por_habito.append((habito["nombre"], efectividad))
        
        # Efectividad global
        efectividad_global = self.db.calcular_efectividad_mes(self.mes_actual, self.anio_actual)
        
        # Mostrar estadísticas
        stats_text = f"""
        RESUMEN DEL MES
        
        📊 Estadísticas Generales:
        • Total de hábitos: {len(self.habitos)}
        • Días en el mes: {num_dias}
        • Total de registros posibles: {total_dias_posibles}
        
        ✅ Completados: {completados} ({completados/total_dias_posibles*100:.1f}%)
        ❌ Fallados: {fallados} ({fallados/total_dias_posibles*100:.1f}%)
        ⬜ Vacíos: {vacios} ({vacios/total_dias_posibles*100:.1f}%)
        
        🎯 Efectividad Global: {efectividad_global}%
        
        📈 Efectividad por Hábito:
        """
        
        for nombre, efect in efectividad_por_habito:
            stats_text += f"• {nombre}: {efect}%\n"
        
        # Widget para mostrar texto
        texto_stats = ctk.CTkTextbox(frame_stats, width=750, height=450)
        texto_stats.pack(fill="both", expand=True, padx=10, pady=10)
        texto_stats.insert("1.0", stats_text)
        texto_stats.configure(state="disabled")
        
        # Botón cerrar
        ctk.CTkButton(
            ventana,
            text="Cerrar",
            command=ventana.destroy,
            width=150
        ).pack(pady=20)

    def _mostrar_configuracion(self):
        """Muestra ventana de configuración"""
        messagebox.showinfo("Configuración", "Funcionalidad de configuración en desarrollo")

    def _exportar_pdf(self):
        """Exporta el mes actual a PDF"""
        if not REPORTLAB_AVAILABLE:
            messagebox.showwarning(
                "ReportLab no disponible",
                "Para exportar a PDF, instala reportlab:\npip install reportlab"
            )
            return
        
        # Pedir ubicación para guardar
        nombre_archivo = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=f"tracker_{self.meses[self.mes_actual-1]}_{self.anio_actual}.pdf"
        )
        
        if not nombre_archivo:
            return
        
        try:
            self._generar_pdf(nombre_archivo)
            messagebox.showinfo("Éxito", f"PDF exportado correctamente:\n{nombre_archivo}")
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar el PDF:\n{str(e)}")

    def _generar_pdf(self, nombre_archivo):
        """Genera el archivo PDF"""
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        
        # Crear documento
        doc = SimpleDocTemplate(
            nombre_archivo,
            pagesize=landscape(A4),
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        elementos = []
        estilos = getSampleStyleSheet()
        
        # Título
        titulo_estilo = ParagraphStyle(
            'Titulo',
            parent=estilos['Heading1'],
            fontSize=20,
            alignment=1,  # Centrado
            spaceAfter=30
        )
        
        titulo = Paragraph(
            f"Tracker de Hábitos - {self.meses[self.mes_actual-1]} {self.anio_actual}",
            titulo_estilo
        )
        elementos.append(titulo)
        
        # Información del mes
        num_dias = calendar.monthrange(self.anio_actual, self.mes_actual)[1]
        info_text = f"Color del mes: {self.color_picker.selected_name} | Días: {num_dias} | Hábitos: {len(self.habitos)}"
        info = Paragraph(info_text, estilos['Normal'])
        elementos.append(info)
        elementos.append(Spacer(1, 20))
        
        # Crear tabla de hábitos
        datos_tabla = []
        
        # Encabezados
        encabezados = ["Hábito"]
        for dia in range(1, num_dias + 1):
            encabezados.append(str(dia))
        encabezados.append("Efectividad")
        datos_tabla.append(encabezados)
        
        # Filas de hábitos
        for habito in self.habitos:
            fila = [habito["nombre"]]
            
            for dia in range(1, num_dias + 1):
                estado = self.db.obtener_estado(habito["id"], dia)
                if estado == "completado":
                    fila.append("✓")
                elif estado == "fallado":
                    fila.append("✗")
                else:
                    fila.append("")
            
            # Efectividad
            efectividad = self.db.calcular_efectividad_habito(habito["id"], self.mes_actual, self.anio_actual)
            fila.append(f"{efectividad}%")
            
            datos_tabla.append(fila)
        
        # Crear tabla
        tabla = Table(datos_tabla, repeatRows=1)
        
        # Estilo de la tabla
        estilo_tabla = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4CAF50")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
            ('ALIGN', (0, 1), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            
            # Columna de efectividad diferente
            ('BACKGROUND', (-1, 1), (-1, -1), colors.HexColor("#E8F5E8")),
            ('FONTNAME', (-1, 1), (-1, -1), 'Helvetica-Bold'),
            
            # Primera columna (nombres) alineada a la izquierda
            ('ALIGN', (0, 1), (0, -1), 'LEFT'),
            ('BACKGROUND', (0, 1), (0, -1), colors.HexColor("#F5F5F5")),
        ])
        
        # Resaltar celdas completadas
        for i, habito in enumerate(self.habitos, 1):
            for j in range(1, num_dias + 1):
                estado = self.db.obtener_estado(habito["id"], j)
                if estado == "completado":
                    estilo_tabla.add('BACKGROUND', (j, i), (j, i), colors.HexColor(self.color_actual))
                    estilo_tabla.add('TEXTCOLOR', (j, i), (j, i), colors.white)
                elif estado == "fallado":
                    estilo_tabla.add('BACKGROUND', (j, i), (j, i), colors.HexColor("#FFEBEE"))
        
        tabla.setStyle(estilo_tabla)
        elementos.append(tabla)
        elementos.append(Spacer(1, 30))
        
        # Efectividad global
        efectividad_global = self.db.calcular_efectividad_mes(self.mes_actual, self.anio_actual)
        global_estilo = ParagraphStyle(
            'Global',
            parent=estilos['Heading2'],
            fontSize=16,
            alignment=1,
            spaceBefore=20,
            spaceAfter=20
        )
        
        global_text = Paragraph(f"Efectividad Global del Mes: {efectividad_global}%", global_estilo)
        elementos.append(global_text)
        
        # Metas del mes
        metas = self.db.obtener_metas(self.mes_actual, self.anio_actual)
        if metas:
            elementos.append(Spacer(1, 20))
            elementos.append(Paragraph("🎯 Metas del Mes:", estilos['Heading3']))
            
            for meta in metas:
                estado = "✓" if meta[2] else "☐"
                meta_text = f"{estado} {meta[1]}"
                elementos.append(Paragraph(meta_text, estilos['Normal']))
                elementos.append(Spacer(1, 5))
        
        # Reflexión
        reflexion = self.db.obtener_reflexion(self.mes_actual, self.anio_actual)
        if reflexion:
            elementos.append(Spacer(1, 20))
            elementos.append(Paragraph("💭 Reflexión del Mes:", estilos['Heading3']))
            
            # Dividir reflexión en líneas
            lineas = reflexion.split('\n')
            for linea in lineas:
                if linea.strip():
                    elementos.append(Paragraph(linea, estilos['Normal']))
                    elementos.append(Spacer(1, 5))
        
        # Generar PDF
        doc.build(elementos)

    def run(self):
        """Inicia la aplicación"""
        self.mainloop()


if __name__ == "__main__":
    app = App()
    app.run()