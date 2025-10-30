from flask import Flask, request, jsonify
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, date
import sqlite3
import random
import os

PORT = int(os.environ.get("PORT", 10000))

app = Flask(__name__)
scheduler = BackgroundScheduler()
scheduler.start()

# --- Base de datos ---
conn = sqlite3.connect("navidbot.db")
c = conn.cursor()
# Contactos: id, nombre, numero, grupo (normal/adviento)
c.execute("""CREATE TABLE IF NOT EXISTS contactos (
                id INTEGER PRIMARY KEY,
                nombre TEXT,
                numero TEXT,
                grupo TEXT
            )""")
# Mensajes programados: contacto_id, mensaje, fecha_hora, enviado
c.execute("""CREATE TABLE IF NOT EXISTS mensajes_programados (
                id INTEGER PRIMARY KEY,
                contacto_id INTEGER,
                mensaje TEXT,
                fecha_hora TEXT,
                enviado INTEGER DEFAULT 0
            )""")
# Mensajes adviento: dia, mensaje
c.execute("""CREATE TABLE IF NOT EXISTS mensajes_adviento (
                dia INTEGER PRIMARY KEY,
                mensaje TEXT
            )""")
conn.commit()
conn.close()

# --- Funciones ---
def generar_mensaje(nombre, tipo="normal"):
    mensajes = {
        "normal": [
            f"🎄 ¡Feliz Navidad, {nombre}!",
            f"🎅 {nombre}, que tengas un día mágico."
        ],
        "adviento": [
            "🎁 Hoy es un gran día para sonreír",
            "❄️ ¡La Navidad está más cerca, disfruta!"
        ]
    }
    return random.choice(mensajes[tipo])

def enviar_mensaje_programado(contacto_id, tipo="normal"):
    conn = sqlite3.connect("navidbot.db")
    c = conn.cursor()
    c.execute("SELECT nombre, numero FROM contactos WHERE id=?", (contacto_id,))
    contacto = c.fetchone()
    if contacto:
        nombre, numero = contacto
        mensaje = generar_mensaje(nombre, tipo)
        # Guardar mensaje generado
        c.execute("INSERT INTO mensajes_programados (contacto_id, mensaje, fecha_hora, enviado) VALUES (?, ?, ?, ?)",
                  (contacto_id, mensaje, datetime.now().isoformat(), 1))
        conn.commit()
        print(f"[{datetime.now()}] Mensaje generado para {nombre} ({numero}): {mensaje}")
    conn.close()

# --- Endpoints ---
@app.route("/programar", methods=["POST"])
def programar():
    data = request.json
    contacto_id = data["contacto_id"]
    fecha_hora = datetime.fromisoformat(data["fecha_hora"])
    tipo = data.get("tipo", "normal")
    scheduler.add_job(enviar_mensaje_programado, 'date', run_date=fecha_hora, args=[contacto_id, tipo])
    return jsonify({"status": "ok", "mensaje": "Mensaje programado"})

@app.route("/contactos", methods=["GET", "POST"])
def contactos():
    conn = sqlite3.connect("navidbot.db")
    c = conn.cursor()
    if request.method == "POST":
        data = request.json
        c.execute("INSERT INTO contactos (nombre, numero, grupo) VALUES (?, ?, ?)",
                  (data["nombre"], data["numero"], data["grupo"]))
        conn.commit()
        return jsonify({"status": "ok"})
    else:
        c.execute("SELECT id, nombre, numero, grupo FROM contactos")
        lista = [{"id": r[0], "nombre": r[1], "numero": r[2], "grupo": r[3]} for r in c.fetchall()]
        return jsonify(lista)
    conn.close()

# --- Adviento diario ---
def enviar_mensaje_adviento():
    hoy = date.today()
    dia = hoy.day
    conn = sqlite3.connect("navidbot.db")
    c = conn.cursor()
    c.execute("SELECT mensaje FROM mensajes_adviento WHERE dia=?", (dia,))
    res = c.fetchone()
    if res:
        mensaje_dia = res[0]
        c.execute("SELECT id, nombre, numero FROM contactos WHERE grupo='adviento'")
        for contacto in c.fetchall():
            contacto_id, nombre, numero = contacto
            # Guardar mensaje
            c.execute("INSERT INTO mensajes_programados (contacto_id, mensaje, fecha_hora, enviado) VALUES (?, ?, ?, ?)",
                      (contacto_id, mensaje_dia, datetime.now().isoformat(), 1))
            print(f"[{datetime.now()}] Adviento para {nombre}: {mensaje_dia}")
    conn.commit()
    conn.close()

scheduler.add_job(enviar_mensaje_adviento, 'cron', hour=9, minute=0)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=10000)
