"""
Imprime las QR Etiqueta de una fecha y al final un resumen.

Instalar (una sola vez), en CMD:
    pip install requests pillow reportlab

Uso:
    python imprimir_qr.py
"""
import csv
import io
import os
import time
from datetime import datetime

import requests
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

# ---------------- CONFIGURACION ----------------
# ID de tu hoja: es el texto largo de la URL entre /d/ y /edit
SHEET_ID = "18k_KZK9Tiy7RRZ7E_2j-AC5Fi-UQ5RXRPtj3KdcMgmU"
GID = "2011298961"            # pestaña "Procesados" (viene en la URL como gid=)
IMPRIMIR_DIRECTO = True       # False = solo genera los PDF, tú los imprimes
PAUSA_SEGUNDOS = 4            # espera entre impresiones
CARPETA = "etiquetas_impresas"
# -----------------------------------------------


def leer_hoja():
    """Descarga la pestaña como CSV. Si no es posible, pide un CSV local."""
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={GID}"
    try:
        r = requests.get(url, timeout=30)
        if r.status_code == 200 and "text/csv" in r.headers.get("Content-Type", ""):
            return list(csv.DictReader(io.StringIO(r.content.decode("utf-8-sig"))))
    except requests.RequestException:
        pass
    print("No pude leer la hoja directamente (debe estar compartida como")
    print("'Cualquier persona con el enlace' - Lector).")
    ruta = input("Escribe la ruta de un CSV descargado de la pestaña Procesados: ").strip('" ')
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def parsear_fecha(texto):
    """'3/12/2026 19:48:06' -> date(2026, 12, 3)  (día/mes/año)"""
    return datetime.strptime(texto.strip().split()[0], "%d/%m/%Y").date()


def imprimir(ruta_pdf):
    if IMPRIMIR_DIRECTO:
        os.startfile(os.path.abspath(ruta_pdf), "print")
        time.sleep(PAUSA_SEGUNDOS)


def main():
    os.makedirs(CARPETA, exist_ok=True)
    fecha = parsear_fecha(input("Fecha a imprimir (dd/mm/aaaa): "))

    filas = []
    for fila in leer_hoja():
        try:
            if parsear_fecha(fila["Fecha"]) == fecha and fila["QR Etiqueta"].strip():
                filas.append(fila)
        except (ValueError, KeyError, IndexError):
            continue

    if not filas:
        print("No hay registros con esa fecha.")
        return
    print(f"Se encontraron {len(filas)} etiquetas.")

    resumen = [["Nombre", "Apellido", "Fecha", "Código"]]
    for i, fila in enumerate(filas, 1):
        enlace = fila["QR Etiqueta"].strip()
        codigo = enlace.rstrip("/").split("/")[-1]          # MXL0000029TFF
        try:
            img = requests.get(enlace, timeout=30)
            img.raise_for_status()
            imagen = Image.open(io.BytesIO(img.content)).convert("RGB")
        except Exception as e:
            print(f"[{i}] ERROR con {codigo}: {e}")
            resumen.append([fila["Nombre"], fila["Apellido"], fila["Fecha"], f"{codigo} (ERROR)"])
            continue

        pdf = os.path.join(CARPETA, f"{codigo}.pdf")
        imagen.save(pdf, "PDF", resolution=96)               # página del tamaño de la etiqueta
        print(f"[{i}/{len(filas)}] Imprimiendo {codigo}")
        imprimir(pdf)
        resumen.append([fila["Nombre"], fila["Apellido"], fila["Fecha"], codigo])

    # ---- Resumen final ----
    pdf_resumen = os.path.join(CARPETA, f"resumen_{fecha:%Y-%m-%d}.pdf")
    estilos = getSampleStyleSheet()
    tabla = Table(resumen, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    SimpleDocTemplate(pdf_resumen, pagesize=letter).build([
        Paragraph(f"Resumen de etiquetas - {fecha:%d/%m/%Y}", estilos["Title"]),
        Paragraph(f"Total: {len(resumen) - 1}", estilos["Normal"]),
        Spacer(1, 12),
        tabla,
    ])
    print("Imprimiendo resumen...")
    imprimir(pdf_resumen)
    print(f"Listo. Los PDF quedaron en la carpeta '{CARPETA}'.")


if __name__ == "__main__":
    main()
