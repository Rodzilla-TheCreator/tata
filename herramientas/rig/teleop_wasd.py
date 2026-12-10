#!/usr/bin/env python3
"""teleop_wasd.py — manejar el equipo con el teclado (teleop_wasd.ino). maje PARADO EN EL PEDAL REAL.

    py teleop_wasd.py            (COM6)        py teleop_wasd.py COM7

  W / S   marcha (soltar = 0)                     A / D   rueda (soltar = se queda)
  Q / E   uñas ARRIBA / ABAJO                     U / O   pantógrafo ADELANTE / ATRÁS
  J / L   desplazador IZQUIERDA / DERECHA         I / K   puntas de las uñas ARRIBA / ABAJO
  H       pito
  Todo menos A/D vuelve a 0 al soltar. ESPACIO = PARAR (todo a 0, timón quieto). Sin foco = todo a 0.
  M       MARCA (24-nov): deja «>>> MARCA n» en el log y pone en cero la pose de la odometría en vivo (el giro, el
          avance y cuánto se movió el medio del eje de carga desde la marca: percepcion/odometria.py, motriz corrida)
  Botones de rueda: la recta (RECTA, -1.3 en el MT 122), tope corto, tope largo y la receta del giro (analisis/giro_opciones.py).
  Para la prueba de giros con tiza: campo/giros_odometria/LEEME.md.
  NO reemplaza al pedal: levantar el pie es el paro.
  Arranque: llave en OFF → «ARMAR» → subir la llave → esperar «OPERACIONAL».
  Manda la línea de estado cada 50 ms: si la ventana se cae, el ESP pone todo a cero en 200 ms.
  CONECTAR CONTROL (02-dic): pasa del teclado a un control de videojuego con su dongle (herramientas/rig/mando.py,
  reglas de docs/19): LB sostenido = hombre-presente, RT marcha, LT frena, B sentido, stick izq. rueda, Y pito,
  START arrastre/trabajo; hidráulica en el stick der. y la cruceta. Necesita pygame (py -m pip install pygame).
  Con el control, ESPACIO sigue parando (y bloquea hasta el arranque en cero) y M sigue marcando.
Log en herramientas/rig/logs/teleop_wasd_<fecha>.log.
"""
import datetime as dt
import math
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox

import serial

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "percepcion"))
from odometria import CENTRO_184, GRADOS_184, LADO_MOTRIZ, avanzar_rueda   # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mando import NEUTRO, QUIETO_MS, Control, Reglas   # noqa: E402
# La recta de la rueda (ang del ESP = 0x184 / 100). MT 122, 01-dic, con tiza: -1.3 (+-0.3). MT 118 (23-nov): +1.20 a ojo,
# que es el CENTRO_184 de odometria.py. Si se cambia de equipo, se cambia acá.
RECTA = -1.30

PUERTO = sys.argv[1] if len(sys.argv) > 1 else "COM6"
ANG_MIN, ANG_MAX = -100.0, 78.0          # A/D y los botones normales (manejar lejos de los topes)
TOPE_MIN, TOPE_MAX = -115.0, 95.0
# 09-dic: los 11 giros de campo/giros_odometria/LEEME.md (G1–G11), para correrlos desde la ventana con el control (A = RUN).
# (nombre, rueda: δ desde la recta | "corto" | "largo" | "receta", segundos a 0.12 m/s, giro predicho, para qué)
GIROS = [
    ("G1", 30, 5, "−11.0°", "arco suave"), ("G2", -30, 5, "+11.0°", "arco suave, el otro lado"),
    ("G3", 30, 10, "−21.1°", "¿escala con el tiempo?"), ("G4", 15, 10, "−10.9°", "poco ángulo"),
    ("G5", -15, 10, "+11°", "poco ángulo, el otro lado"), ("G6", 60, 10, "−36.6°", "cerca del giro en el lugar"),
    ("G7", -60, 10, "+37°", "ídem, el otro lado"), ("G8", "corto", 10, "−41.6°", "e: tope corto"),
    ("G9", "largo", 10, "+41.0°", "e: tope largo"), ("G10", "corto", 20, "−81.6°", "casi 90°"),
    ("G11", "receta", None, "−90.0°", "la vuelta del pasillo"),
]
# 09-dic: la grabación de la hidráulica, guiada en la ventana. maje mueve con el CONTROL (mando ACTIVO con X, LB
# sostenido, equipo quieto); la ventana dice qué hacer y con qué; A = empiezo / terminé (como el Enter de grabar_can).
# El ESP vuelca las tramas que cambian ('D1') y todo queda en el log; después: analizar_hidraulica.py <log>.
HIDR_PASOS = [("referencia", "NO TOQUES NADA", "—")]
for _n in (1, 2):
    HIDR_PASOS += [
        ("subir %d" % _n, "SUBÍ las uñas un poco (~20 cm) y soltá", "stick DERECHO hacia ARRIBA"),
        ("bajar %d" % _n, "BAJÁ las uñas lo mismo y soltá", "stick DERECHO hacia ABAJO"),
        ("pantografo adelante %d" % _n, "PANTÓGRAFO ADELANTE un tramo y soltá (tiene retraso: esperá que pare)",
         "CRUCETA ↑"),
        ("pantografo atras %d" % _n, "PANTÓGRAFO ATRÁS hasta donde estaba y soltá (esperá que pare)", "CRUCETA ↓"),
        ("desplazador a %d" % _n, "DESPLAZADOR para un lado y soltá (anotá para qué lado fue)", "stick DERECHO a un LADO"),
        ("desplazador b %d" % _n, "DESPLAZADOR de vuelta al centro y soltá", "stick DERECHO al OTRO lado"),
        ("puntas arriba %d" % _n, "PUNTAS ARRIBA (inclinación) un poco y soltá", "CRUCETA →"),
        ("puntas abajo %d" % _n, "PUNTAS ABAJO hasta donde estaban y soltá", "CRUCETA ←"),
    ]
HIDR_PASOS += [("referencia final", "NO TOQUES NADA", "—")]
TOPE_CORTO_ANG, TOPE_LARGO_ANG = 79.5, -101.0   # 07-dic, MT 122: topes +80.0 / −101.5 (un poco adentro para que llegue)
V_PRUEBA = 0.12                                  # m/s supuestos por la tabla: los segundos se pasan a metros de rueda
FRENO_M = 0.046                                  # 01-dic: a 0.12 m/s sigue ~4.6 cm de rueda al soltar: se suelta antes        # 07-dic: «buscar tope» (C3): pasa del recorte, el equipo traba y el ESP da SIN_RESP
GIRO_GPS = 20.0                     # grados de RUEDA por segundo mientras se mantiene A o D

# tecla: (texto en pantalla, fila, columna)
TECLAS = {
    "q": ("Q\nuñas ↑", 0, 0), "w": ("W\nmarcha ↑", 0, 1), "e": ("E\nuñas ↓", 0, 2),
    "a": ("A\nrueda ←", 1, 0), "s": ("S\nmarcha ↓", 1, 1), "d": ("D\nrueda →", 1, 2),
    "u": ("U\npantóg. adel.", 0, 4), "i": ("I\npuntas ↑", 0, 5), "o": ("O\npantóg. atrás", 0, 6),
    "j": ("J\ndesplaz. ←", 1, 4), "k": ("K\npuntas ↓", 1, 5), "l": ("L\ndesplaz. →", 1, 6),
    "h": ("H\npito", 1, 3),
}
BOTON_B5 = {"j": 8, "l": 4, "k": 1, "i": 2}   # N, S, y las puntas: 09-dic, el bit 2 (E) las sube y el 1 (W) las baja

aqui = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(aqui, "logs"), exist_ok=True)
log = open(os.path.join(aqui, "logs", "teleop_wasd_%s.log" % dt.datetime.now().strftime("%Y%m%d-%H%M%S")),
           "w", encoding="utf-8")

ser = serial.Serial()
ser.port, ser.baudrate, ser.timeout = PUERTO, 115200, 0.2
ser.dtr = ser.rts = False
ser.open()
entrada = queue.Queue()
vivo = True


def lector():
    while vivo:
        try:
            l = ser.readline().decode("utf-8", "replace").strip()
        except Exception as e:
            entrada.put("EV GUI: se cortó el USB (%s)" % e)
            return
        if l:
            log.write("%s %s\n" % (dt.datetime.now().strftime("%H:%M:%S.%f")[:-3], l))
            entrada.put(l)


threading.Thread(target=lector, daemon=True).start()


def mandar(t):
    try:
        ser.write((t + "\n").encode())
    except Exception:
        pass
    if not t.startswith("L "):
        log.write(">>> %s %s\n" % (dt.datetime.now().strftime("%H:%M:%S.%f")[:-3], t))


# 09-dic: la silueta del equipo en su marco (x hacia las uñas, y a la izquierda), APROXIMADA: culo a 1.93 del eje de carga
# (medido 07-dic), capó 1.065, patas 1.315 en sus últimos 0.48 m; la punta de las patas a +0.18 (medido 09-dic).
# 10-dic: la silueta de campo/giros_odometria/giros.html (culo en ARCO, de la ficha, xpiv 1.929), con la punta de
# las patas en +0.18 (medida 09-dic). La de antes era un rectángulo con el culo en esquina: le daba 15 cm de más al
# barrido del G11 (−6.6 cm de margen en vez de los +8 de la receta).
SILUETA = [(-1.738, 0.532), (-0.219, 0.532), (-0.219, 0.657), (0.18, 0.657), (0.18, -0.657), (-0.219, -0.657), (-0.219, -0.532), (-1.738, -0.532), (-1.74, -0.532), (-1.748, -0.532), (-1.756, -0.531), (-1.763, -0.53), (-1.771, -0.529), (-1.779, -0.527), (-1.786, -0.524), (-1.793, -0.521), (-1.8, -0.518), (-1.807, -0.515), (-1.814, -0.511), (-1.82, -0.507), (-1.827, -0.502), (-1.833, -0.497), (-1.838, -0.492), (-1.844, -0.486), (-1.849, -0.481), (-1.854, -0.475), (-1.858, -0.468), (-1.863, -0.462), (-1.867, -0.455), (-1.87, -0.448), (-1.873, -0.44), (-1.876, -0.433), (-1.879, -0.425), (-1.881, -0.415), (-1.889, -0.381), (-1.895, -0.348), (-1.902, -0.315), (-1.907, -0.281), (-1.912, -0.247), (-1.916, -0.214), (-1.92, -0.18), (-1.923, -0.146), (-1.925, -0.112), (-1.927, -0.078), (-1.929, -0.044), (-1.929, -0.011), (-1.929, 0.023), (-1.928, 0.057), (-1.927, 0.091), (-1.925, 0.125), (-1.922, 0.159), (-1.919, 0.193), (-1.915, 0.226), (-1.91, 0.26), (-1.905, 0.294), (-1.899, 0.327), (-1.893, 0.361), (-1.886, 0.394), (-1.88, 0.42), (-1.878, 0.428), (-1.875, 0.435), (-1.872, 0.443), (-1.869, 0.45), (-1.865, 0.457), (-1.861, 0.464), (-1.857, 0.471), (-1.852, 0.477), (-1.847, 0.483), (-1.842, 0.489), (-1.836, 0.494), (-1.83, 0.499), (-1.824, 0.504), (-1.818, 0.508), (-1.812, 0.512), (-1.805, 0.516), (-1.798, 0.52), (-1.791, 0.523), (-1.783, 0.525), (-1.776, 0.527), (-1.768, 0.529), (-1.76, 0.531), (-1.752, 0.532), (-1.744, 0.532)]


# 10-dic: el pasillo del G11 en el marco del inicio (x hacia la bahía, y a la izquierda), de giros.html (RECETA):
# eje del pasillo a 0.549 detrás del eje de carga, caras de poste a ±1.50, postes de 12 cm cada 2.47 (el primero en
# x_mundo 10.41, con x_mundo = 11.147 − y), la cara del cubo 6 cm detrás de la del poste, en la luz de la bahía.
P_XC, P_MEDIA, P_POSTE, P_PASO, P_REC = -0.549, 1.50, 0.12, 2.47, 0.06
P_POSTE0, P_XMUNDO = 10.41, 11.147
# las uñas (retraídas): punta a 3 cm pasada la cara del poste al empezar (como arranca la receta), 1.20 de largo,
# dos de 0.10 con 0.73 por fuera
UNA_PUNTA = P_XC + P_MEDIA + 0.03
UNAS = [[(0.261, 0.365), (0.841, 0.365), (0.841, 0.235), (0.261, 0.235)], [(0.261, -0.365), (0.841, -0.365), (0.841, -0.235), (0.261, -0.235)]]   # 10-dic: uñas del 122 (1.06, no 1.20): la punta 14 cm más atrás, a 11 cm ANTES de la cara de la bahía


def postes_y():
    """Los tramos en y (marco del inicio) que ocupan los postes, de cada lado."""
    out = []
    for j in range(-4, 5):
        xw = P_POSTE0 + j * P_PASO
        out.append((P_XMUNDO - xw - P_POSTE, P_XMUNDO - xw))
    return out


def trayectoria_giro(g):
    """Poses (x, y, θ) del medio del eje de carga previstas para la prueba g, con el modelo de odometria.py."""
    poses = [(0.0, 0.0, 0.0)]

    def andar(delta_deg, ds, hasta):
        d = LADO_MOTRIZ * math.radians(delta_deg)
        for _ in range(3000):
            if hasta(poses[-1]):
                return
            poses.append(avanzar_rueda(poses[-1], ds, d, 1.0))

    if g[1] == "receta":
        andar(0.0, -0.005, lambda q: q[0] <= -0.07)
        andar(-96.6, -0.005, lambda q: math.degrees(q[2]) <= -90.0)
        return poses, len(poses) - 1
    dg = (TOPE_CORTO_ANG - RECTA) if g[1] == "corto" else (TOPE_LARGO_ANG - RECTA) if g[1] == "largo" else g[1]
    n = int(round(0.12 * g[2] / 0.005))
    for _ in range(n):
        poses.append(avanzar_rueda(poses[-1], 0.005, LADO_MOTRIZ * math.radians(dg), 1.0))
    return poses, len(poses) - 1


class VentanaGiro:
    """La gráfica del giro elegido: grilla en metros, la trayectoria prevista del medio del eje de carga, la silueta al
    empezar (gris) y al terminar la ida (verde), y la pose en vivo durante la prueba (roja)."""

    def __init__(self, padre):
        self.w = tk.Toplevel(padre)
        self.w.title("giro")
        self.w.configure(bg="#1e2228")
        self.c = tk.Canvas(self.w, width=640, height=640, bg="#11151a", highlightthickness=0)
        self.c.pack(padx=6, pady=6)
        self.g = None
        self.w.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.viva = True

    def cerrar(self):
        self.viva = False
        self.w.destroy()

    def poner(self, g):
        self.g = g
        self.poses, self.i_fin = trayectoria_giro(g)
        pts = []
        for q in (self.poses[0], self.poses[self.i_fin]):
            pts += self.silueta(q)
        pts += [(q[0], q[1]) for q in self.poses]
        if g[1] == "receta":                      # que entren las dos caras del pasillo
            pts += [(P_XC + P_MEDIA + 0.15, 0.0), (P_XC - P_MEDIA - 0.15, 0.0)]
            y_postes = [y for par in postes_y() for y in par if -2.2 < y < 1.0]   # los dos postes de la bahía
            pts += [(0.0, y) for y in y_postes]
        xs, ys = [p_[0] for p_ in pts], [p_[1] for p_ in pts]
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        lado = max(max(xs) - min(xs), max(ys) - min(ys)) + 1.0
        self.esc = 600 / lado
        self.cx, self.cy = cx, cy
        self.w.title("giro %s · rueda %s · predicho %s" % (g[0], g[1], g[3]))
        self.dibujar(None)

    @staticmethod
    def mover(q, pts):
        x, y, th = q
        c, s_ = math.cos(th), math.sin(th)
        return [(x + px * c - py * s_, y + px * s_ + py * c) for px, py in pts]

    def margen_pasillo(self):
        """Lo más cerca que pasa el chasis del pasillo en todo el giro (cm), con la regla de giros.html: frente a un poste
        manda la cara del poste (±1.50); en la luz de la bahía, la cara del cubo (6 cm más allá). Devuelve (cm, y)."""
        def en_luz(y):
            o = ((P_XMUNDO - y - P_POSTE0) % P_PASO + P_PASO) % P_PASO
            return o >= P_POSTE
        m, donde = 9.0, 0.0
        for q in self.poses[::2]:
            for x, y in self.silueta(q):
                lim = (P_MEDIA + (P_REC if en_luz(y) else 0.0)) - abs(x - P_XC)
                if lim < m:
                    m, donde = lim, y
        return 100 * m, donde

    @staticmethod
    def silueta(q):
        x, y, th = q
        c, s_ = math.cos(th), math.sin(th)
        return [(x + px * c - py * s_, y + px * s_ + py * c) for px, py in SILUETA]

    def a_px(self, x, y):
        # la pantalla con x hacia ARRIBA (hacia las uñas al empezar) e y a la IZQUIERDA, como mirando desde arriba
        return 320 - (y - self.cy) * self.esc, 320 - (x - self.cx) * self.esc

    def dibujar(self, viva):
        if not self.viva or self.g is None:
            return
        c = self.c
        c.delete("all")
        paso = 0.5 if 600 / self.esc < 8 else 1.0
        x0, x1 = self.cx - 320 / self.esc, self.cx + 320 / self.esc
        y0, y1 = self.cy - 320 / self.esc, self.cy + 320 / self.esc
        k = math.floor(x0 / paso)
        while k * paso <= x1:
            v = k * paso
            _, py = self.a_px(v, 0)
            c.create_line(0, py, 640, py, fill="#2f3742" if abs(v - round(v)) > 1e-6 else "#46505e")
            c.create_text(4, py - 7, text="%+.1f" % v, fill="#7d8896", anchor="w", font=("Consolas", 8))
            k += 1
        k = math.floor(y0 / paso)
        while k * paso <= y1:
            v = k * paso
            px, _ = self.a_px(0, v)
            c.create_line(px, 0, px, 640, fill="#2f3742" if abs(v - round(v)) > 1e-6 else "#46505e")
            c.create_text(px + 2, 632, text="%+.1f" % v, fill="#7d8896", anchor="w", font=("Consolas", 8))
            k += 1
        c.create_text(320, 10, text="metros · arriba = hacia las uñas al empezar · cuadro de %.1f m" % paso,
                      fill="#9aa4b1", font=("Segoe UI", 9))

        if self.g[1] == "receta":
            col_p = "#d9b97a"
            for sgn, nombre in ((1, "cara del rack (la bahía)"), (-1, "cara de enfrente · pasillo 3.00 m")):
                xf = P_XC + sgn * P_MEDIA
                a = self.a_px(xf, 20); b = self.a_px(xf, -20)
                c.create_line(a[0], a[1], b[0], b[1], fill=col_p, width=2)
                for y0, y1 in postes_y():           # los postes, 12 cm de hondo hacia el rack
                    p1 = self.a_px(xf, y0); p2 = self.a_px(xf + sgn * P_POSTE, y1)
                    c.create_rectangle(p1[0], p1[1], p2[0], p2[1], fill=col_p, outline="")
                tx, ty = self.a_px(xf + sgn * 0.22, self.cy)
                c.create_text(tx, ty, text=nombre, fill=col_p, font=("Segoe UI", 9, "bold"))
            # la cara del cubo, 6 cm detrás de la del poste, en la luz de la bahía
            ps = sorted(postes_y())
            for sgn in (1, -1):
                for (a0, a1), (b0, b1) in zip(ps, ps[1:]):
                    xc = P_XC + sgn * (P_MEDIA + P_REC)
                    p1 = self.a_px(xc, a1); p2 = self.a_px(xc, b0)
                    c.create_line(p1[0], p1[1], p2[0], p2[1], fill=col_p, dash=(3, 3))
            m1, _ = self.margen_pasillo()
            c.create_text(320, 42, text="margen del chasis al pasillo en todo el giro: %.1f cm (la receta da 8; en la luz de "
                          "la bahía cuenta la cara del cubo)" % m1, fill="#ffd54f" if m1 > 3 else "#ef5350",
                          font=("Segoe UI", 9, "bold"))

        def sil(q, col, ancho=2, guion=None):
            pts = [v for p_ in self.silueta(q) for v in self.a_px(*p_)]
            c.create_polygon(pts, outline=col, fill="", width=ancho, dash=guion)
            for una in UNAS:                         # las uñas, finitas
                pu = [v for p_ in self.mover(q, una) for v in self.a_px(*p_)]
                c.create_polygon(pu, outline=col, fill="", width=1, dash=guion)
            ax, ay = self.a_px(q[0], q[1])
            fx, fy = self.a_px(q[0] + 0.5 * math.cos(q[2]), q[1] + 0.5 * math.sin(q[2]))
            c.create_line(ax, ay, fx, fy, fill=col, arrow="last", width=2)

        sil(self.poses[0], "#7d8896", 2, (4, 3))
        sil(self.poses[self.i_fin], "#4caf50")
        tr = [v for q in self.poses for v in self.a_px(q[0], q[1])]
        if len(tr) >= 4:
            c.create_line(tr, fill="#4fc3f7", width=2)
        if viva is not None:
            sil(viva, "#ef5350", 3)
            vx, vy = self.a_px(viva[0], viva[1])
            c.create_oval(vx - 4, vy - 4, vx + 4, vy + 4, fill="#ef5350", outline="")
        fin = self.poses[self.i_fin]
        c.create_text(320, 26, text="previsto: giro %+.1f° · eje (%+.3f, %+.3f) m   |   gris = inicio · verde = fin · "
                      "rojo = en vivo" % (math.degrees(fin[2]), fin[0], fin[1]), fill="#d6dde6", font=("Segoe UI", 9))


class Ventana:
    def __init__(self, r):
        self.r = r
        self.teclas = set()
        self.pie_pedido = False          # 04-dic: el pedal emulado (P alterna; con el control, LB sostenido)
        self.soltando = {}
        self.ang = None
        self.obj = None
        self.ultimo = None
        r.title("Teleop por teclado · %s" % PUERTO)
        r.configure(bg="#1e2228")

        top = tk.Frame(r, bg="#1e2228"); top.pack(fill="x", padx=10, pady=8)
        self.bArmar = tk.Button(top, text="ARMAR (llave en OFF)", font=("Segoe UI", 12, "bold"), bg="#2e7d32",
                                fg="white", command=self.armar, takefocus=0)
        self.bArmar.pack(side="left")
        self.lCan = tk.Label(top, text="CAN: —", fg="#f0b429", bg="#1e2228", font=("Segoe UI", 14, "bold"))
        self.lCan.pack(side="left", padx=16)
        self.bControl = tk.Button(top, text="CONECTAR CONTROL", font=("Segoe UI", 11, "bold"), bg="#1565c0",
                                  fg="white", command=self.control, takefocus=0)
        self.bControl.pack(side="right")
        self.ctl = self.reglas = None
        self.quieto = False
        self.e_ctl, self.s_ctl, self.t_reabrir = dict(NEUTRO), None, 0

        mid = tk.Frame(r, bg="#1e2228"); mid.pack(padx=10)
        self.c = tk.Canvas(mid, width=380, height=230, bg="#2a2f37", highlightthickness=0)
        self.c.pack(side="left")
        teclado = tk.Frame(mid, bg="#1e2228"); teclado.pack(side="left", padx=12)
        self.fTeclado = teclado
        self.cm = tk.Canvas(mid, width=560, height=285, bg="#2a2f37", highlightthickness=0)   # el control (oculto)
        self.k = {}
        for k, (txt, fila, col) in TECLAS.items():
            l = tk.Label(teclado, text=txt, width=10, height=3, font=("Segoe UI", 9, "bold"), bg="#3c444f", fg="white")
            l.grid(row=fila, column=col, padx=2, pady=2)
            self.k[k] = l
        tk.Label(teclado, text="", width=2, bg="#1e2228").grid(row=0, column=3)

        f = tk.Frame(r, bg="#1e2228"); f.pack(fill="x", padx=10, pady=4)
        self.vel = self.slider(f, "marcha (W/S)", 60)
        self.elev = self.slider(f, "uñas (Q/E)", 80)
        self.pant = self.slider(f, "pantógrafo (U/O)", 80)
        g = tk.Frame(r, bg="#1e2228"); g.pack(fill="x", padx=10)
        self.wUnas = tk.BooleanVar(value=True)
        tk.Checkbutton(g, text="W = hacia las uñas", variable=self.wUnas, bg="#1e2228", fg="white",
                       selectcolor="#1e2228", activebackground="#1e2228", takefocus=0).pack(side="left")
        tk.Button(g, text="rueda recta (%+.1f°)" % RECTA, command=lambda: self.ponerObj(RECTA), takefocus=0).pack(side="left", padx=8)
        tk.Button(g, text="invertir timón", command=lambda: mandar("S"), takefocus=0).pack(side="left")
        tk.Button(g, text="odometría a 0", command=lambda: mandar("Z"), takefocus=0).pack(side="left", padx=8)
        self.lOdo = tk.Label(g, text="distancia —", fg="#4fc3f7", bg="#1e2228", font=("Consolas", 16, "bold"))
        self.lOdo.pack(side="left", padx=8)
        # 24-nov: la rueda a los ángulos de las pruebas de giro (en unidades del 0x184 / 100: el centro es +1.2)
        h = tk.Frame(r, bg="#1e2228"); h.pack(fill="x", padx=10, pady=2)
        tk.Label(h, text="rueda a:", fg="#9aa4b1", bg="#1e2228").pack(side="left")
        # las recetas son δ (desde la recta) de analisis/giro_opciones.py; el botón manda ang = RECTA + δ
        for txt, a in (("%+.1f recta MT 122" % RECTA, RECTA), ("buscar tope corto (+95)", TOPE_MAX), ("buscar tope largo (−115)", TOPE_MIN),
                       ("receta %+.1f (δ −96.6)" % (RECTA - 96.6), RECTA - 96.6), ("receta %+.1f (δ +74.9)" % (RECTA + 74.9), RECTA + 74.9),
                       ("arco %+.1f (δ +30)" % (RECTA + 30.0), RECTA + 30.0)):
            tk.Button(h, text=txt, command=lambda a=a: self.ponerObj(a), takefocus=0).pack(side="left", padx=3)
        tk.Button(h, text="MARCA (M)", bg="#6a1b9a", fg="white", command=self.marca, takefocus=0).pack(side="left", padx=12)
        self.lPose = tk.Label(r, text="desde la marca —", fg="#ce93d8", bg="#1e2228", font=("Consolas", 14, "bold"))
        self.lPose.pack(pady=2)
        self.pose, self.dist_ant, self.ang_ant, self.n_marca = (0.0, 0.0, 0.0), None, None, 0

        tk.Button(r, text="PARAR  (espacio) — el paro de verdad es levantar el pie / el interruptor del pedal",
                  font=("Segoe UI", 12, "bold"), bg="#c62828", fg="white", command=self.parar,
                  takefocus=0).pack(fill="x", padx=10, pady=6)
        fp = tk.Frame(r, bg="#1e2228"); fp.pack(fill="x", padx=10)
        tk.Button(fp, text="REARMAR PEDAL (R)", bg="#2e7d32", fg="white", command=self.rearmar,
                  takefocus=0).pack(side="left")
        tk.Button(fp, text="PISAR / SOLTAR PEDAL (P)", bg="#6d4c41", fg="white", command=self.pedal,
                  takefocus=0).pack(side="left", padx=8)
        self.lPie = tk.Label(fp, text="PEDAL: —", fg="#f0b429", bg="#1e2228", font=("Segoe UI", 13, "bold"))
        self.lPie.pack(side="left", padx=12)
        fg = tk.Frame(r, bg="#1e2228"); fg.pack(fill="x", padx=10, pady=(4, 0))
        tk.Label(fg, text="prueba:", fg="#9aa4b1", bg="#1e2228").pack(side="left")
        # 09-dic: el giro previsto se calcula con el modelo y los datos del 122 (recta, topes); la tabla de la guía era del 118
        self.opciones = ["%s · rueda %s · %s · gira %+.1f° · %s" % (
            g[0], ("δ%+d" % g[1]) if isinstance(g[1], int) else g[1], ("%.2f m" % (0.12 * g[2])) if g[2] else "S 7 cm + 90°",
            math.degrees((lambda pz: pz[0][pz[1]][2])(trayectoria_giro(g))), g[4]) for g in GIROS]
        self.opciones.append("HIDRÁULICA · grabar si el bus dice dónde están las uñas (vos movés con el control)")
        self.vPrueba = tk.StringVar(value=self.opciones[0])
        self.vGiro = None
        self.vPrueba.trace_add("write", lambda *a: self.mostrar_giro())
        om = tk.OptionMenu(fg, self.vPrueba, *self.opciones); om.configure(takefocus=0, width=40); om.pack(side="left")
        tk.Button(fg, text="RUN / SIGUIENTE (A)", bg="#1565c0", fg="white", font=("Segoe UI", 10, "bold"),
                  command=self.run_a, takefocus=0).pack(side="left", padx=8)
        tk.Button(fg, text="CANCELAR", bg="#555", fg="white", command=lambda: self.abortar("cancelada"),
                  takefocus=0).pack(side="left")
        self.lPrueba = tk.Label(fg, text="prueba: elegí una y A (o RUN)", fg="#80deea", bg="#1e2228",
                                font=("Segoe UI", 11, "bold"), wraplength=760, justify="left", anchor="w")
        self.lPrueba.pack(side="left", padx=10, fill="x", expand=True)   # 09-dic: a la derecha de CANCELAR
        self.pr = None
        self.camino_T = self.vel_T = 0.0
        self.tim_T, self.pie_T, self.paro_T, self.park_T = "?", "?", 0, "?"
        fm = tk.Frame(r, bg="#1e2228"); fm.pack(fill="x", padx=10)          # 09-dic: «quieto» y los números en un renglón
        self.lMando = tk.Label(fm, text="", fg="#f0b429", bg="#1e2228", font=("Consolas", 12, "bold"))
        self.lMando.pack(side="left")
        self.lNum = tk.Label(fm, text="", fg="white", bg="#1e2228", font=("Consolas", 10))
        self.lNum.pack(side="right")
        self.t = tk.Text(r, width=150, height=6, bg="#11151a", fg="#d6dde6", font=("Consolas", 9))
        self.t.pack(padx=10, pady=(2, 8), fill="x")

        r.bind("<KeyPress>", self.abajo)
        r.bind("<KeyRelease>", self.arriba)
        r.bind("<space>", lambda e: self.parar())
        r.bind("<m>", lambda e: self.marca())
        r.bind("<M>", lambda e: self.marca())
        r.bind("<FocusOut>", lambda e: self.perder_foco() if e.widget is r else None)
        for k in ("p", "P"):
            r.bind("<%s>" % k, lambda e: self.pedal())
        for k in ("r", "R"):
            r.bind("<%s>" % k, lambda e: self.rearmar())
        r.protocol("WM_DELETE_WINDOW", self.cerrar)
        r.focus_force()
        self.tic()

    def slider(self, padre, texto, ini):
        fr = tk.Frame(padre, bg="#1e2228"); fr.pack(side="left", padx=8)
        tk.Label(fr, text=texto, fg="#9aa4b1", bg="#1e2228").pack()
        s = tk.Scale(fr, from_=10, to=255, orient="horizontal", length=200, bg="#1e2228", fg="white",
                     highlightthickness=0, takefocus=0)
        s.set(ini)
        s.pack()
        return s

    # ---- teclado (antirrebote del autorepetir de Windows/Linux) ----
    def abajo(self, e):
        k = e.keysym.lower()
        if k in TECLAS and not self.ctl:
            self.teclas.add(k)
            self.soltando.pop(k, None)

    def arriba(self, e):
        k = e.keysym.lower()
        if k in TECLAS:
            self.soltando[k] = True
            self.r.after(40, lambda: self.soltar(k))

    def soltar(self, k):
        if self.soltando.pop(k, None):
            self.teclas.discard(k)

    # ---- acciones ----
    def armar(self):
        if messagebox.askyesno("Armar", "¿La llave está en OFF?\n\nDespués de armar, subí la llave y esperá "
                                        "«OPERACIONAL».\n\nPedal: si está el EMULADO, después de OPERACIONAL apretá "
                                        "R (rearmar) y P (pisar, con la marcha en 0); el paro es su INTERRUPTOR. "
                                        "Si está el pedal real, parado en el pedal."):
            mandar("A")
            self.bArmar.configure(text="ARMADO", bg="#555", state="disabled")
        self.r.focus_force()

    def ponerObj(self, a):
        if self.ang is None:
            self.escribir("sin 0x184: no se puede girar la rueda")
            return
        lo, hi = (TOPE_MIN, TOPE_MAX) if a in (TOPE_MIN, TOPE_MAX) else (ANG_MIN, ANG_MAX)
        self.obj = max(lo, min(hi, a))
        if a in (TOPE_MIN, TOPE_MAX):
            self.escribir("buscando el tope: la rueda va hasta trabarse; anotá el ángulo donde queda (SIN RESPUESTA es normal)")

    def marca(self, cero=True):
        self.n_marca += 1
        log.write(">>> %s MARCA %d\n" % (dt.datetime.now().strftime("%H:%M:%S.%f")[:-3], self.n_marca))
        if cero:
            self.pose = (0.0, 0.0, 0.0)
        self.escribir("MARCA %d%s" % (self.n_marca, ": odometría de la marca en cero" if cero else ""))

    # ---- las pruebas (09-dic): G1–G11 con A = RUN / siguiente paso ----
    def mostrar_giro(self):
        i = self.opciones.index(self.vPrueba.get())
        if i >= len(GIROS):
            return
        g = GIROS[i]
        if self.vGiro is None or not self.vGiro.viva:
            self.vGiro = VentanaGiro(self.r)
        self.vGiro.poner(g)
        self.r.focus_force()

    def run_a(self):
        if self.pr is not None and self.pr.get("tipo") == "hidr":
            self.a_hidr()
            return
        if self.pr is None and self.opciones.index(self.vPrueba.get()) >= len(GIROS):
            self.pr = dict(tipo="hidr", k=0, fase="ESPERA_INI")
            mandar("D1")
            log.write(">>> %s HIDRAULICA EMPIEZA\n" % dt.datetime.now().strftime("%H:%M:%S.%f")[:-3])
            self.escribir("HIDRÁULICA: el ESP vuelca las tramas que cambian; A = empiezo / terminé en cada paso")
            return
        if self.pr is None:
            self.mostrar_giro()
            i = self.opciones.index(self.vPrueba.get())
            g = GIROS[i]
            if g[1] == "receta":
                ang = RECTA
            else:
                ang = TOPE_CORTO_ANG if g[1] == "corto" else TOPE_LARGO_ANG if g[1] == "largo" else RECTA + g[1]
            self.pr = dict(g=g, fase="RUEDA", ang=ang, t=0.0, quieto_t=None)
            self.obj = ang
            self.escribir("PRUEBA %s: rueda a %+.1f con el equipo quieto" % (g[0], ang))
            return
        f = self.pr["fase"]
        if f.startswith("ESPERA_"):
            self.pr["fase"] = f[len("ESPERA_"):]
            self.pr["c0"] = self.camino_T
            if self.pr["fase"] in ("IDA", "RETRO"):
                self.marca(cero=True)                 # I1/D1: la pose desde acá
            elif self.pr["fase"] == "VUELTA":
                self.marca(cero=False)          # 09-dic: la pose sigue desde I1 (la gráfica y el final quedan en el marco del inicio)
        elif f in ("FIN", "ABORTADA"):
            self.pr = None
            self.lPrueba.configure(text="prueba: elegí una y A (o RUN)", fg="#80deea")

    def freno(self):
        """Metros de rueda que sigue el equipo al soltar, según la velocidad de ahora. 01-dic: 4.6 cm a 0.12 m/s, 29 cm a
        0.38; 09-dic: G1 a 0.34 m/s se pasó 25 cm con el 4.6 fijo. ~2·v², nunca menos de 4.6 cm."""
        return max(FRENO_M, 2.0 * self.vel_T * self.vel_T)

    def a_hidr(self):
        pr = self.pr
        h = dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        if pr["fase"] == "ESPERA_INI":
            clave = HIDR_PASOS[pr["k"]][0]
            log.write(">>> %s INICIO %d %s\n" % (h, pr["k"] + 1, clave))
            pr["fase"] = "EN_CURSO"
        elif pr["fase"] == "EN_CURSO":
            clave = HIDR_PASOS[pr["k"]][0]
            log.write(">>> %s FIN %d %s\n" % (h, pr["k"] + 1, clave))
            pr["k"] += 1
            if pr["k"] >= len(HIDR_PASOS):
                pr["fase"] = "FIN"
                mandar("D0")
                self.escribir("HIDRÁULICA terminada. Log: %s" % log.name)
            else:
                pr["fase"] = "ESPERA_INI"
        elif pr["fase"] in ("FIN", "ABORTADA"):
            self.pr = None
            self.lPrueba.configure(text="prueba: elegí una y A (o RUN)", fg="#80deea")

    def paso_hidr(self):
        pr = self.pr
        n = len(HIDR_PASOS)
        if pr["fase"] in ("FIN", "ABORTADA"):
            txt = ("HIDRÁULICA %s. Pasame el log: %s · A = salir" % (
                "TERMINADA" if pr["fase"] == "FIN" else "ABORTADA (%s)" % pr.get("msg", ""), os.path.basename(log.name)))
            self.lPrueba.configure(text=txt, fg="#4caf50" if pr["fase"] == "FIN" else "#ef5350")
            return
        clave, que, con = HIDR_PASOS[pr["k"]]
        activo = self.reglas.activo if (self.ctl and self.reglas) else False
        aviso = "" if (self.ctl and activo) else "   (conectá el control y activá el mando con X; LB sostenido)"
        if pr["fase"] == "ESPERA_INI":
            txt = "HIDRÁULICA %d/%d · %s · con: %s · equipo quieto.   A = EMPIEZO%s" % (pr["k"] + 1, n, que, con, aviso)
        else:
            txt = "HIDRÁULICA %d/%d · GRABANDO: %s · con: %s.   Cuando haya PARADO del todo: A = TERMINÉ" % (
                pr["k"] + 1, n, que, con)
        self.lPrueba.configure(text=txt, fg="#ffd54f" if pr["fase"] == "EN_CURSO" else "#80deea")

    def abortar(self, porque):
        if self.pr is not None and self.pr.get("tipo") == "hidr" and self.pr["fase"] not in ("FIN", "ABORTADA"):
            self.pr["fase"] = "ABORTADA"
            self.pr["msg"] = porque
            mandar("D0")
            self.escribir("HIDRÁULICA ABORTADA: %s" % porque)
            return
        if self.pr is not None and self.pr["fase"] not in ("FIN", "ABORTADA"):
            self.pr["fase"] = "ABORTADA"
            self.pr["msg"] = porque
            self.escribir("PRUEBA ABORTADA: %s" % porque)
        elif self.pr is not None:
            self.pr = None

    def paso_prueba(self, sm):
        """Un tick de la prueba: devuelve la marcha a mandar (con su signo) y deja el texto en pantalla."""
        pr, g = self.pr, self.pr["g"]
        f, V = pr["fase"], int(self.vel.get())
        d = 0.12 * g[2] if g[2] else 0.0
        x, y, th = self.pose
        thd = math.degrees(th)
        anda = f in ("IDA", "VUELTA", "RETRO", "GIRO", "VGIRO", "AVANCE")
        if anda:
            emu = self.paro_T > 2000
            if emu and self.pie_T != "PISADO":
                self.abortar("el pedal no está PISADO (%s): sostené LB" % self.pie_T)
            elif self.ctl and self.e_ctl and self.e_ctl.get("lt", 0) > 0.05:
                self.abortar("LT (frenar)")
            elif self.park_T == "SI":
                self.abortar("el PARKING está puesto (quitalo en la pantalla)")
            elif self.tim_T in ("SIGNO_MAL", "SIN_184"):
                self.abortar("timón: %s" % self.tim_T)
        f = pr["fase"]
        m, txt, col = 0, "", "#80deea"
        llego = self.ang is not None and abs(self.ang - pr["ang"]) < 0.8

        def parar_y(sig, msg):
            q = abs(self.vel_T) < 0.005
            pr["quieto_t"] = (pr["quieto_t"] or time.time()) if q else None
            if q and time.time() - pr["quieto_t"] > 0.6:
                pr["fase"] = sig
                if msg:
                    self.escribir(msg)

        if f == "RUEDA":
            self.obj = pr["ang"]
            txt = "%s · poniendo la rueda en %+.1f (equipo quieto)…" % (g[0], pr["ang"])
            if llego:
                pr["fase"] = "ESPERA_" + ("RETRO" if g[1] == "receta" else "IDA")
        elif f == "ESPERA_IDA":
            txt = ("%s · rueda en %+.1f. Marcá I1/D1 con tiza. LB sostenido (pedal) y A = AVANZAR %.2f m de rueda "
                   "(predicho: gira %s)" % (g[0], self.ang or 0, d, g[3]))
        elif f == "IDA":
            m = V * sm
            hecho = self.camino_T - pr["c0"]
            txt = "%s · AVANZANDO %.2f / %.2f m · giro %+.1f° · LT o soltar LB = parar" % (g[0], hecho, d, thd)
            if hecho >= d - self.freno():
                pr["fase"] = "PARA_IDA"
        elif f == "PARA_IDA":
            txt = "%s · frenando…" % g[0]
            parar_y("ESPERA_VUELTA", "%s ida: giro %+.2f°, eje (%+.3f, %+.3f) m" % (g[0], thd, x, y))
        elif f == "ESPERA_VUELTA":
            txt = ("%s · IDA: giro %+.2f° (predicho %s), eje %+.3f / %+.3f m. Marcá I2/D2. A = VOLVER los mismos %.2f m "
                   "sin tocar la rueda" % (g[0], thd, g[3], x, y, d))
        elif f == "VUELTA" and g[1] != "receta":
            m = -V * sm
            hecho = self.camino_T - pr["c0"]
            txt = "%s · VOLVIENDO %.2f / %.2f m · LT o soltar LB = parar" % (g[0], hecho, d)
            if hecho >= d - self.freno():
                pr["fase"] = "PARA_VUELTA"
        elif f == "PARA_VUELTA":
            txt = "%s · frenando…" % g[0]
            parar_y("FIN", None)
            if pr["fase"] == "FIN":
                self.marca(cero=False)
        # ---- G11: la receta del pasillo ----
        elif f == "ESPERA_RETRO":
            txt = ("G11 · rueda recta. Cara de la bahía a 0.77 m de la punta de las PATAS (uñas del 122: la punta 11 cm antes de la línea). Marcá I1/D1. LB y A = "
                   "RETROCEDER 7 cm")
        elif f == "RETRO":
            m = -V * sm
            txt = "G11 · retrocediendo: avance %+.3f m (suelta en −0.025)" % x
            if x <= -0.025:
                pr["fase"] = "PARA_RETRO"
        elif f == "PARA_RETRO":
            txt = "G11 · frenando…"
            parar_y("RUEDA2", "G11 retroceso: avance %+.3f m" % x)
        elif f == "RUEDA2":
            pr["ang"] = RECTA - 96.6
            self.obj = pr["ang"]
            txt = "G11 · rueda a la receta %+.1f (δ −96.6), equipo quieto…" % pr["ang"]
            if self.ang is not None and abs(self.ang - pr["ang"]) < 0.8:
                pr["fase"] = "ESPERA_GIRO"
        elif f == "ESPERA_GIRO":
            txt = "G11 · rueda en %+.1f. LB y A = GIRAR retrocediendo hasta −90° (suelta en −88.4)" % (self.ang or 0)
        elif f == "GIRO":
            m = -V * sm
            txt = "G11 · GIRANDO: %+.1f° (suelta en −88.4) · eje (%+.3f, %+.3f)" % (thd, x, y)
            if thd > 5:
                self.abortar("gira al revés (%+.1f°): ¿LADO_MOTRIZ / el signo?" % thd)
            elif thd <= -88.4:
                pr["fase"] = "PARA_GIRO"
        elif f == "PARA_GIRO":
            txt = "G11 · frenando…"
            parar_y("ESPERA_VUELTA", "G11 giro: %+.2f°, eje (%+.3f, %+.3f) m" % (thd, x, y))
        elif f == "VUELTA":                       # G11: la vuelta, avanzando hasta el giro 0
            m = V * sm
            txt = "G11 · VOLVIENDO: %+.1f° (suelta en −1.6)" % thd
            if thd >= -1.6:
                pr["fase"] = "PARA_VGIRO"
        elif f == "PARA_VGIRO":
            txt = "G11 · frenando…"
            parar_y("RUEDA3", None)
        elif f == "RUEDA3":
            pr["ang"] = RECTA
            self.obj = RECTA
            txt = "G11 · rueda recta, equipo quieto…"
            if self.ang is not None and abs(self.ang - RECTA) < 0.8:
                pr["fase"] = "ESPERA_AVANCE"
        elif f == "ESPERA_AVANCE":
            txt = "G11 · rueda recta. LB y A = AVANZAR los 7 cm (suelta en −0.045)"
        elif f == "AVANCE":
            m = V * sm
            txt = "G11 · avanzando: avance %+.3f m" % x
            if x >= -0.045:
                pr["fase"] = "PARA_AVANCE"
        elif f == "PARA_AVANCE":
            txt = "G11 · frenando…"
            parar_y("FIN", None)
            if pr["fase"] == "FIN":
                self.marca(cero=False)
        elif f == "FIN":
            txt = ("%s · TERMINADA: giro %+.2f°, eje (%+.3f, %+.3f) m. Marcá I3/D3 (tienen que caer sobre I1/D1) y "
                   "medí las seis distancias. A = otra prueba" % (g[0], thd, x, y))
            col = "#4caf50"
        elif f == "ABORTADA":
            txt = "%s · ABORTADA: %s. A = salir" % (g[0], pr.get("msg", ""))
            col = "#ef5350"
        if f in ("ESPERA_VUELTA",) and g[1] != "receta":
            pass
        if self.pr is not None and pr["fase"] not in ("RUEDA", "RUEDA2", "RUEDA3"):
            self.obj = pr["ang"]                     # la rueda quieta en su ángulo durante toda la prueba
        self.lPrueba.configure(text=txt, fg=col)
        if self.vGiro is not None and self.vGiro.viva:
            en_vivo = pr["fase"] not in ("RUEDA", "ESPERA_IDA", "ESPERA_RETRO", "ABORTADA") or pr.get("c0") is not None
            self.vGiro.dibujar(self.pose if en_vivo and pr.get("c0") is not None else None)
        return m

    def integrar(self, kv):
        """La pose desde la última marca, con lo que manda el ESP: dist (m de rueda, integrado a 50 Hz en el ESP) y
        ang (0x184 / 100). Misma cinemática que percepcion/odometria.py (entre ejes 1.688, motriz corrida 0.325)."""
        try:
            dist, ang = float(kv["dist"]), float(kv["ang"])
        except (KeyError, ValueError):
            return
        if kv.get("hz184", "0") == "0":
            return
        if self.dist_ant is not None:
            ds = dist - self.dist_ant
            if abs(ds) < 0.5:                                   # «odometría a 0» en el ESP: se salta
                a = 0.5 * (ang + self.ang_ant)
                d = LADO_MOTRIZ * math.radians(a - RECTA)
                self.pose = avanzar_rueda(self.pose, ds, d, 1.0)
        self.dist_ant, self.ang_ant = dist, ang
        x, y, th = self.pose
        self.lPose.configure(text="desde la MARCA %d:  giro %+6.1f°   avance %+.3f m   de lado %+.3f m   "
                                  "medio del eje de carga movido %.1f cm" % (self.n_marca, math.degrees(th), x, y,
                                                                             100 * math.hypot(x, y)))

    # ---- el pedal emulado (04-dic) ----
    def pedal(self):
        if self.ctl:
            self.escribir("con el control, el pedal es LB sostenido")
            return
        self.pie_pedido = not self.pie_pedido
        self.escribir("pedal: pido %s" % ("PISAR (si la marcha está en 0)" if self.pie_pedido else "SOLTAR"))

    def rearmar(self):
        self.pie_pedido = False
        mandar("L m=0 y=0 p=0 b=0 h=0 r=- e=0")     # el ESP rearma solo con el pedido suelto
        mandar("R")

    def perder_foco(self):
        self.teclas.clear()
        self.pie_pedido = False

    def parar(self):
        self.abortar("PARAR (espacio)")
        self.pie_pedido = False
        self.teclas.clear()
        self.obj = None
        if self.reglas:
            self.reglas.bloquear("PARAR")

    # ---- el control de videojuego (mando.py) ----
    def control(self):
        if self.ctl:                                   # volver al teclado
            self.ctl = self.reglas = None
            self.cm.pack_forget()
            self.fTeclado.pack(side="left", padx=12)
            self.bControl.configure(text="CONECTAR CONTROL", bg="#1565c0")
            self.escribir("de vuelta al TECLADO")
            self.r.focus_force()
            return
        c = Control()
        ok, txt = c.abrir()
        if not ok:
            messagebox.showwarning("Control", txt)
            self.escribir(txt.split("\n")[0])
            self.r.focus_force()
            return
        self.teclas.clear()
        self.ctl, self.reglas = c, Reglas()
        self.fTeclado.pack_forget()
        self.cm.pack(side="left", padx=12)
        self.bControl.configure(text="VOLVER AL TECLADO", bg="#555")
        self.escribir(txt)
        if c.crudo:
            messagebox.showwarning("Control sin verificar", txt)
        self.escribir("arranque en cero: gatillos y sticks sueltos, después LB apretado desde suelto")
        self.r.focus_force()

    def leer_control(self, vmax, elev, pant):
        """Lee el control y aplica las reglas. Devuelve (m, y, p, b, h) y mueve self.obj con el stick."""
        e = self.ctl.leer()
        if e is None:
            if not self.reglas.bloqueado or self.reglas.por != "se desconectó":
                self.escribir("SE DESCONECTÓ EL CONTROL: todo a 0. Si vuelve, arranque en cero otra vez")
            self.reglas.bloquear("se desconectó")
            e = dict(NEUTRO)
            self.t_reabrir += 1
            if self.t_reabrir % 20 == 0 and self.ctl.reabrir():      # cada ~1 s
                self.escribir("volvió el control: %s" % self.ctl.nombre)
        s = self.reglas.paso(e, self.quieto, vmax, elev, pant)
        if s["giro"] and self.ang is not None:
            if self.obj is None:
                self.obj = self.ang
            self.obj = max(ANG_MIN, min(ANG_MAX, self.obj + s["giro"]))
        if self.reglas.aviso:
            self.escribir(self.reglas.aviso)
        self.e_ctl, self.s_ctl = e, s
        return s["m"], s["y"], s["p"], s["b"], s["h"]

    def dibujar_control(self):
        """07-dic: el control entero en pantalla. Cada mando con su función; amarillo = apretado, verde = lo que de
        verdad se manda (la hidráulica solo detenido, el stick derecho por su eje dominante, la cruceta sin diagonales)."""
        c, e, s = self.cm, self.e_ctl, self.s_ctl
        c.delete("all")
        if not s:
            return
        AMA, VER, GRI, OSC, TXT = "#f0b429", "#4caf50", "#3c444f", "#2a2f37", "#9aa4b1"
        bloq = self.reglas.bloqueado
        y, pp, b = s["y"], s["p"], s["b"]

        def boton(x0, y0, w, h, txt, apretado, activo=None):
            col = VER if activo else (AMA if apretado else GRI)
            c.create_rectangle(x0, y0, x0 + w, y0 + h, fill=col, outline="")
            c.create_text(x0 + w / 2, y0 + h / 2, text=txt, fill="black" if (apretado or activo) else "white",
                          font=("Segoe UI", 8, "bold"), justify="center")

        def barra(x0, y0, val, txt, col):
            c.create_rectangle(x0, y0, x0 + 150, y0 + 18, outline="#5b6573")
            c.create_rectangle(x0, y0, x0 + 150 * max(0.0, min(1.0, val)), y0 + 18, fill=col, outline="")
            c.create_text(x0 + 75, y0 + 9, text="%s %3d %%" % (txt, round(100 * val)), fill="white",
                          font=("Segoe UI", 8, "bold"))

        c.create_text(280, 10, text=self.ctl.nombre[:70], fill=TXT)
        # hombros y gatillos
        boton(10, 22, 160, 34, "LB  hombre-presente\n+ PEDAL (sostenido)", e["lb"], e["lb"] and not bloq)
        boton(390, 22, 160, 34, "RB  libre", False)
        barra(10, 62, e["lt"], "LT  FRENA", "#ef5350")
        barra(400, 62, e["rt"], "RT  MARCHA", VER)
        # sticks
        for cx, sx, sy, t1, t2 in ((95, e["lx"], e["ly"], "stick izq. ←→", "RUEDA (la mueve y queda)"),
                                   (500, e["rx"], e["ry"], "stick der. ↑↓ UÑAS", "←→ DESPLAZADOR")):
            c.create_oval(cx - 34, 150 - 34, cx + 34, 150 + 34, outline="#5b6573", width=2)
            c.create_line(cx - 34, 150, cx + 34, 150, fill="#3c444f")
            c.create_line(cx, 150 - 34, cx, 150 + 34, fill="#3c444f")
            c.create_oval(cx + 30 * sx - 7, 150 + 30 * sy - 7, cx + 30 * sx + 7, 150 + 30 * sy + 7,
                          fill="#4fc3f7", outline="")
            c.create_text(cx, 196, text=t1, fill=TXT, font=("Segoe UI", 8))
            c.create_text(cx, 209, text=t2, fill=TXT, font=("Segoe UI", 8))
        act = []
        if y: act.append("UÑAS %s" % ("ABAJO" if y > 0 else "ARRIBA"))
        if b & 8: act.append("DESPLAZ (stick →)")
        if b & 4: act.append("DESPLAZ (stick ←)")
        c.create_text(500, 222, text=" · ".join(act), fill=VER, font=("Segoe UI", 8, "bold"))
        # cruceta
        cx, cy, k = 228, 150, 30
        boton(cx - 26, cy - k - 22, 52, 30, "↑\npantóg. adel.", e["dy"] > 0, pp > 0)
        boton(cx - 26, cy + k - 8, 52, 30, "↓\npantóg. atrás", e["dy"] < 0, pp < 0)
        boton(cx - 26 - 56, cy - 15, 52, 30, "←\npuntas ↓", e["dx"] < 0, bool(b & 1))
        boton(cx + 30, cy - 15, 52, 30, "→\npuntas ↑", e["dx"] > 0, bool(b & 2))
        c.create_text(cx, cy, text="cruceta", fill=TXT, font=("Segoe UI", 7))
        # botones de la derecha
        bx, by = 322, 112
        boton(bx + 30, by - 4, 60, 26, "Y  pito", e["y"], s["h"] > 0)
        boton(bx, by + 26, 60, 26, "X  libre", False)
        boton(bx + 62, by + 26, 60, 26, "B  sentido", e["b"])
        boton(bx + 30, by + 56, 60, 26, "A  libre", False)
        boton(250, 22, 70, 26, "BACK libre", False)
        boton(325, 22, 60, 26, "START\nmodo", e["start"])
        # estado
        c.create_text(280, 236, text="sentido: %s   ·   modo: %s   ·   %s" % (
            "HACIA LAS UÑAS" if self.reglas.sentido > 0 else "OPUESTO A LAS UÑAS",
            "TRABAJO" if self.reglas.trabajo else "ARRASTRE (½)", "detenido" if self.quieto else "EN MARCHA"),
            fill="white", font=("Segoe UI", 9, "bold"))
        c.create_text(280, 254, text="B y START solo detenido y con los gatillos en 0 · la hidráulica solo detenido",
                      fill=TXT, font=("Segoe UI", 8))
        c.create_text(280, 274, text=s["estado"][:90], fill="#ef5350" if bloq else VER, font=("Segoe UI", 9, "bold"))

    def escribir(self, s):
        self.t.insert("end", "%s  %s\n" % (dt.datetime.now().strftime("%H:%M:%S"), s))
        self.t.see("end")

    def dibujar(self):
        c = self.c
        c.delete("all")
        cx, cy, R = 190, 210, 160
        c.create_text(cx, 14, text="RUEDA · roja = medida (0x184) · verde = objetivo", fill="#9aa4b1")
        c.create_arc(cx - R, cy - R, cx + R, cy + R, start=0, extent=180, style="arc", outline="#5b6573", width=3)
        for a in (-90, -45, 0, 45, 90):
            t = math.radians(90 - a)
            c.create_line(cx + (R - 12) * math.cos(t), cy - (R - 12) * math.sin(t), cx + R * math.cos(t),
                          cy - R * math.sin(t), fill="#9aa4b1", width=2)
            c.create_text(cx + (R + 14) * math.cos(t), cy - (R + 14) * math.sin(t), text="%+d" % a if a else "0",
                          fill="#9aa4b1")
        for v, color, w in ((self.obj, "#4caf50", 4), (self.ang, "#ef5350", 7)):
            if v is not None:
                t = math.radians(90 - max(-105, min(105, v)))
                c.create_line(cx, cy, cx + (R - 20) * math.cos(t), cy - (R - 20) * math.sin(t), fill=color, width=w)
        c.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, fill="#ddd", outline="")

    @staticmethod
    def eje(t, mas, menos, v):
        if mas in t and menos not in t:
            return v
        if menos in t and mas not in t:
            return -v
        return 0

    def tic(self):
        t = self.teclas
        sm = 1 if self.wUnas.get() else -1
        if self.ctl:
            m, y, p, b, h = self.leer_control(int(self.vel.get()), int(self.elev.get()), int(self.pant.get()))
            m *= sm
        else:
            m = self.eje(t, "w", "s", int(self.vel.get())) * sm
            y = self.eje(t, "e", "q", int(self.elev.get()))      # + = joystick adelante = uñas ABAJO
            p = self.eje(t, "u", "o", int(self.pant.get()))      # + = palanca adelante
            b = 0
            for k, bit in BOTON_B5.items():
                if k in t:
                    b |= bit
            h = 1 if "h" in t else 0
        if ("a" in t) != ("d" in t) and self.ang is not None:
            if self.obj is None:
                self.obj = self.ang
            self.obj = max(ANG_MIN, min(ANG_MAX, self.obj + GIRO_GPS * 0.05 * (-1 if "a" in t else 1)))
        if self.ctl and self.reglas and self.reglas.a_flanco:
            self.run_a()
        if self.pr is not None and self.pr.get("tipo") == "hidr":
            self.paso_hidr()                           # maje maneja la hidráulica con el control; la ventana solo guía
        elif self.pr is not None:                      # 09-dic: la prueba manda la marcha y la rueda; nada más se mueve
            mp = self.paso_prueba(sm)
            if self.pr is not None and self.pr["fase"] not in ("FIN", "ABORTADA"):
                m, y, p, b, h = mp, 0, 0, 0, 0
            # 10-dic: TERMINADA o ABORTADA: el mando vuelve a maje aunque no haya apretado A (antes quedaba en 0)
        if self.ctl:                                   # con el control: LB sostenido y sin bloqueo
            e_pie = 1 if (self.e_ctl and self.e_ctl.get("lb") and self.reglas and not self.reglas.bloqueado) else 0
        else:
            e_pie = 1 if self.pie_pedido else 0
        linea = "L m=%d y=%d p=%d b=%d h=%d r=%s e=%d" % (m, y, p, b, h, "-" if self.obj is None else "%.1f" % self.obj,
                                                           e_pie)
        mandar(linea)
        clave = (m, y, p, b, h, e_pie)
        if clave != self.ultimo:
            log.write(">>> %s %s\n" % (dt.datetime.now().strftime("%H:%M:%S.%f")[:-3], linea))
            self.ultimo = clave
        for k, l in self.k.items():
            l.configure(bg="#f0b429" if k in t else "#3c444f", fg="black" if k in t else "white")
        partes = []
        if m: partes.append("MARCHA %s %d" % ("hacia las uñas" if m > 0 else "opuesto a las uñas", abs(m)))
        if y: partes.append("UÑAS %s %d" % ("ABAJO" if y > 0 else "ARRIBA", abs(y)))
        if p: partes.append("PANTÓGRAFO %s %d" % ("ADELANTE" if p > 0 else "ATRÁS", abs(p)))
        for bit, nom in ((8, "DESPLAZ ←"), (4, "DESPLAZ →"), (1, "PUNTAS ↓"), (2, "PUNTAS ↑")):
            if b & bit: partes.append(nom)
        if h: partes.append("PITO")
        if ("a" in t) != ("d" in t): partes.append("RUEDA %s" % ("←" if "a" in t else "→"))
        if m and self.park_T == "SI":               # 10-dic: 282 tics con marcha y pedal pisado, quieto: era el parking
            partes.insert(0, "¡PARKING PUESTO: NO ANDA! (quitalo en la pantalla)")
        self.lMando.configure(text="  ·  ".join(partes) if partes else "quieto",
                              fg="#ef5350" if (m and self.park_T == "SI") else "#f0b429")

        while not entrada.empty():
            l = entrada.get()
            if l.startswith("C "):                     # volcado de tramas: solo al log
                continue
            if not l.startswith("T "):
                self.escribir(l)
                continue
            kv = dict(x.split("=", 1) for x in l[2:].split() if "=" in x)
            self.integrar(kv)
            try:
                self.ang = float(kv["ang"]) if kv.get("hz184", "0") != "0" else None
            except (KeyError, ValueError):
                pass
            can, tim = kv.get("can", "?"), kv.get("tim", "?")
            pie = kv.get("pie")
            if pie:
                col = {"PISADO": "#4caf50", "SUELTO": "#f0b429", "DISPARADO": "#e53935"}.get(pie, "white")
                self.lPie.configure(text="PEDAL: %s%s   paro %s mV     TORTUGA: %s   PARKING: %s" % (
                    pie, "  (R para rearmar)" if pie == "DISPARADO" else "", kv.get("paro", "?"),
                    kv.get("tortuga", "?"), kv.get("parking", "?")), fg=col)
                if pie == "DISPARADO":
                    self.pie_pedido = False
            if tim in ("SIGNO_MAL", "SIN_RESP", "SIN_184"):
                self.obj = None
            self.lCan.configure(text="CAN: %s%s" % (can, "" if kv.get("arm") == "1" else " (sin armar)"),
                                fg="#4caf50" if can == "OPERACIONAL" else "#f0b429")
            # 01-dic: el ESP puede venir armado de otro programa (recta_auto.py): no hace falta volver a armar
            if kv.get("arm") == "1":
                self.bArmar.configure(text="ARMADO", bg="#555", state="disabled")
            else:
                self.bArmar.configure(text="ARMAR (llave en OFF)", bg="#2e7d32", state="normal")
            try:
                self.quieto = abs(float(kv["vel"])) < QUIETO_MS and kv.get("can") == "OPERACIONAL"
                self.vel_T, self.camino_T = float(kv["vel"]), float(kv["camino"])
                self.tim_T, self.pie_T = kv.get("tim", "?"), kv.get("pie", "?")
                self.park_T = kv.get("parking", "?")
                self.paro_T = int(kv.get("paro", "0") or 0)
            except (KeyError, ValueError):
                self.quieto = False
            try:
                self.lOdo.configure(text="distancia %+.3f m · camino %.3f m · %+.2f m/s" % (
                    float(kv["dist"]), float(kv["camino"]), float(kv["vel"])))
            except (KeyError, ValueError):
                pass
            self.lNum.configure(text="0x182 = %s   rueda %s°  objetivo %s°  timón %s   0x184 %s Hz   TEC %s REC %s bus %s" % (
                " ".join(kv.get("x182", "")[i:i + 2] for i in range(0, 16, 2)), kv.get("ang"), kv.get("obj"), tim,
                kv.get("hz184"), kv.get("tec"), kv.get("rec"), kv.get("bus")))
        self.dibujar()
        if self.ctl:
            self.dibujar_control()
        if vivo:
            self.r.after(50, self.tic)

    def cerrar(self):
        global vivo
        mandar("L m=0 y=0 p=0 b=0 h=0 r=- e=0")      # 04-dic: suelta el pedal emulado
        # 01-dic: ya NO se manda X al cerrar. El ESP sigue armado como nodo 2 (con el 0x182 en cero por el watchdog de
        # 200 ms) para que otro programa (recta_auto.py) o esta misma ventana lo retomen sin ciclar la llave.
        vivo = False
        try:
            ser.close()
        except Exception:
            pass
        log.close()
        self.r.destroy()


raiz = tk.Tk()
Ventana(raiz)
raiz.mainloop()
