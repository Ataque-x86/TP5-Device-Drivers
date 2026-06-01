#!/usr/bin/env python3

from flask import Flask
import threading
import time

DEVICE = "/dev/ataque_x86"

app = Flask(__name__)

# ============================================================
# Buffer global de muestras
# ============================================================

muestras = []

MAX_MUESTRAS = 30


# ============================================================
# Lectura del dispositivo
# ============================================================

def leer_muestra():

    with open(DEVICE, "r") as dev:

        dato = dev.read().strip()

    timestamp, valor = dato.split(",")

    return int(timestamp), int(valor)


# ============================================================
# Hilo de adquisición
# ============================================================

def adquisicion():

    while True:

        try:

            timestamp, valor = leer_muestra()

            muestras.append(
                {
                    "timestamp": timestamp,
                    "valor": valor
                }
            )

            if len(muestras) > MAX_MUESTRAS:
                muestras.pop(0)

        except Exception as e:

            print("ERROR:", e)

        time.sleep(1)


# ============================================================
# Página principal
# ============================================================

@app.route("/")

def index():

    html = """
    <html>
    <head>
        <title>Ataque X86</title>
        <meta http-equiv="refresh" content="1">
    </head>

    <body>

    <h1>Ataque X86</h1>

    <h2>Ultimas muestras</h2>

    <table border="1">

    <tr>
        <th>Tiempo</th>
        <th>Valor</th>
    </tr>
    """

    for muestra in reversed(muestras):

        html += f"""
        <tr>
            <td>{muestra['timestamp']}</td>
            <td>{muestra['valor']}</td>
        </tr>
        """

    html += """
    </table>

    </body>
    </html>
    """

    return html


# ============================================================
# Main
# ============================================================

if __name__ == "__main__":

    hilo = threading.Thread(
        target=adquisicion,
        daemon=True
    )

    hilo.start()

    app.run(
        host="0.0.0.0",
        port=5000
    )