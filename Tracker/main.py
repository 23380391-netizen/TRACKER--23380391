#!/usr/bin/env python3
# main.py

from ui.ventana_principal import App
import customtkinter as ctk
import sys
import os

def main():
    """Función principal de la aplicación"""
    try:
        # Configurar CustomTkinter
        ctk.set_appearance_mode("system")  # "light", "dark" o "system"
        ctk.set_default_color_theme("blue")
        
        # Crear y ejecutar aplicación
        app = App()
        app.run()
        
    except Exception as e:
        print(f"Error al iniciar la aplicación: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()