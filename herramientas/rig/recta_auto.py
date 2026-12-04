"""recta_auto.py — recta automática CON CORRECCIÓN POR ODOMETRÍA, sobre teleop_wasd.ino. 01-dic-2026.

    python C:\\Users\\Rodz\\tata\\herramientas\\rig\\recta_auto.py COM6 [--metros 3] [--marcha 60] [--atras]

Integra la pose (x, y, θ) del medio del eje de carga con el modelo de percepcion/odometria.py (avanzar_rueda:
WB 1.688, motriz corrida e, δ = LADO_MOTRIZ · (ang − recta)), con el avance de la rueda (dist del ESP, 0x188) y el
ángulo de la rueda (0x184). Corrige para volver a la recta y = 0, θ = 0 (marco: x = la recta, y a la izquierda
mirando del culo hacia las uñas, θ antihorario):

    sin δ = WB · (K1·y + K2·σ·θ)      σ = signo de la marcha · δ recortado a ±MAX_DELTA

Con dθ/ds = −σ·sin δ / WB y dy/ds = σ·θ queda y'' = −K1·y − K2·y' en metros recorridos: K1 = 1, K2 = 2 es
amortiguado crítico, se asienta en ~3 m y no depende de la velocidad.

OJO: corrige lo que la ODOMETRÍA cree. Si la recta del 0x184 (--recta, +1.20° del 23-nov, a ojo) está mal, el equipo
se curva de verdad mientras la odometría ve una recta. Eso es lo que mide esta prueba (T1 de
campo/giros_odometria/LEEME.md): tiza al principio y al final, y comparar con la x, y, θ que imprime.

El operador va PARADO EN EL PEDAL: el pedal es el paro. Este script además para (marcha 0) si:
  Enter · llega a los metros · se desvía más de 30 cm o 10° · la rueda se va más de 14° de la recta · el timón
  reporta falla · se corta el ESP (sin línea T 0.5 s) · el CAN deja de estar OPERACIONAL · 8 s sin moverse · 180 s.
Si el script muere, el watchdog del ESP pone el 0x182 en cero a los 200 ms.

Marcha + = hacia las uñas (como la W de la ventana). --atras = opuesto a las uñas.
Log: herramientas/rig/logs/recta_auto_<fecha>.log (líneas T, comandos y la pose).
"""
import argparse, datetime as dt, math, os, sys, threading, time
import serial

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

aqui = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(aqui, "..", "..", "percepcion"))
import odometria as od  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("puerto")
ap.add_argument("--metros", type=float, default=3.0)
ap.add_argument("--marcha", type=int, default=100)      # de 255; 01-dic: 60 en tortuga = 0.04 m/s
ap.add_argument("--atras", action="store_true")
ap.add_argument("--recta", type=float, default=-1.30,   # MT 122, 01-dic (tiza). El MT 118 (23-nov): +1.20 a ojo
                help="ang del ESP (crudo/100) con la rueda recta; 1.20 del 23-nov")
ap.add_argument("--k1", type=float, default=1.0)
ap.add_argument("--k2", type=float, default=2.0)
ap.add_argument("--max-delta", type=float, default=10.0)
ap.add_argument("--escala", type=float, default=1.0,      # 01-dic: la escala de este equipo (0.905) ya va en el ESP (6.61e-4); esto es por si cambia
                help="multiplica el avance del 0x188 (el ESP integra con 7.30e-4 del 23-nov, OTRO equipo); "
                     "lo da odometria_log.py con la tiza")
ap.add_argument("--culo", type=float, default=1.93,
                help="medio del eje de carga -> centro del culo, m (1.93 derivado, CLAUDE.md; medirlo)")
a = ap.parse_args()
if not (0 < a.marcha <= 120):
    sys.exit("marcha entre 1 y 120 (de 255; tope puesto a mano para las pruebas)")
M = -a.marcha if a.atras else a.marcha
SIGMA = -1 if a.atras else 1

os.makedirs(os.path.join(aqui, "logs"), exist_ok=True)
log = open(os.path.join(aqui, "logs", "recta_auto_%s.log" % dt.datetime.now().strftime("%Y%m%d-%H%M%S")),
           "w", encoding="utf-8", buffering=1)
log.write("# recta_auto %s\n" % vars(a))


def hora():
    return dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]


ser = serial.Serial()
ser.port, ser.baudrate, ser.timeout = a.puerto, 115200, 0.2
ser.dtr = ser.rts = False
ser.open()

T = {}                 # última línea T
tT = [0.0]
pose = [0.0, 0.0, 0.0]  # x, y, θ del medio del eje de carga
odo = {"on": False, "dist": None}
vivo = True


def delta_de(ang):
    return od.LADO_MOTRIZ * math.radians(ang - a.recta)


def lector():
    buf = b""
    while vivo:
        try:
            buf += ser.read(512)
        except serial.SerialException:
            return
        while b"\n" in buf:
            l, buf = buf.split(b"\n", 1)
            l = l.decode(errors="ignore").strip()
            if not l:
                continue
            log.write("%s %s\n" % (hora(), l))
            if l.startswith("T "):
                d = {}
                for p in l[2:].split():
                    if "=" in p:
                        k, v = p.split("=", 1)
                        d[k] = v
                try:
                    dist, ang = float(d.get("dist")), float(d.get("ang"))
                except (TypeError, ValueError):
                    dist = ang = None
                if odo["on"] and dist is not None and not math.isnan(ang):
                    if odo["dist"] is not None:
                        pose[:] = od.avanzar_rueda(tuple(pose), (dist - odo["dist"]) * a.escala, delta_de(ang), 1.0)
                    odo["dist"] = dist
                T.clear(); T.update(d); tT[0] = time.time()
            elif l.startswith("EV"):
                print("\n   ", l)


threading.Thread(target=lector, daemon=True).start()


def mandar(s):
    ser.write((s + "\n").encode())
    log.write(">>> %s %s\n" % (hora(), s))


def f(k, defecto=0.0):
    try:
        return float(T.get(k, defecto))
    except ValueError:
        return defecto


def latir(m, r, segundos, hasta=None):
    """manda L cada 50 ms durante 'segundos' o hasta que hasta() sea verdadero"""
    t0 = time.time()
    while time.time() - t0 < segundos:
        mandar("L m=%d y=0 p=0 b=0 h=0 r=%s e=%d" % (m, r, PIE[0]))
        if hasta and hasta():
            return True
        time.sleep(0.05)
    return False


RECTA = "%.2f" % a.recta
PIE = [0]          # 04-dic: pedido del pedal emulado (e= en la línea L); solo se pisa si hay emulador (paro > 2000 mV)


def esperar_enter():
    """espera Enter sin dejar de latir (si no, el watchdog del ESP suelta el timón)"""
    ev = threading.Event()
    threading.Thread(target=lambda: (input(), ev.set()), daemon=True).start()
    while not ev.is_set():
        latir(0, "-", 0.1)          # sin objetivo: el timón quieto (el equipo centra la rueda solo)


# ---- 1. el ESP y el bus ----
t0 = time.time()
while not T:
    if time.time() - t0 > 3:
        sys.exit("No llegan líneas T del ESP: ¿teleop_wasd cargado? ¿la ventana del teleop sigue abierta?")
    time.sleep(0.1)
time.sleep(0.5)          # que lleguen un par de líneas T frescas (hz184 se cuenta por segundo)
VIVO = T.get("arm") == "1" and T.get("can") == "OPERACIONAL" and f("hz184") > 0
if VIVO:
    # 01-dic: el ESP ya está armado y el equipo prendido (p. ej. recién se cerró la ventana del teleop): se sigue
    # sin ciclar la llave. El equipo ya hizo su vuelta de centrado al prender.
    print("\n  El ESP ya está armado y el equipo prendido (0x184 a %s Hz): sigo sin ciclar la llave." % T.get("hz184"))
else:
    # Armado viejo con la llave apagada (01-dic, hz184=0): no volvería a anunciarse como nodo 2 al prender.
    # X lo desarma; A con la llave en OFF lo arma limpio.
    mandar("X")
    time.sleep(0.3)
    print("\n  Poné la LLAVE EN OFF y dale Enter.")
    esperar_enter()
    mandar("A")
    print("  ARMADO. Prendé la llave y esperá la pantalla.")
    print("  Esperando can=OPERACIONAL con tramas del equipo ...")
    while not (T.get("can") == "OPERACIONAL" and f("hz184") > 0):
        latir(0, "-", 0.5)
    print("  CAN OPERACIONAL.")
t_op = time.time()

# ---- 2. el equipo centra la rueda solo ----
# 01-dic: 5 s después de OPERACIONAL, node 4 lleva la rueda a ~+40° y la vuelve al centro, sin mando (12:51:09,
# 13:22:04, 13:30:43; y el 23-nov 13:13:48). Se espera a que termine, sin tocar el timón.
if not VIVO:
    print("  Esperando que el equipo centre la rueda solo (sube a ~40° y vuelve) ...")
ang0 = f("ang"); hubo_vuelta = False; quieto = [time.time(), f("ang")]
while not VIVO:
    latir(0, "-", 0.2)
    ang = f("ang")
    if abs(ang - ang0) > 10:
        hubo_vuelta = True
    if abs(ang - quieto[1]) > 0.3:
        quieto[:] = [time.time(), ang]
    estable = time.time() - quieto[0] > 1.5
    if hubo_vuelta and estable:
        break
    if not hubo_vuelta and estable and time.time() - t_op > 15:
        print("  (no vi la vuelta de centrado en 15 s; sigo con la rueda donde está)")
        break
print("  Rueda: ang=%s (la recta del modelo es %s)" % (T.get("ang"), RECTA))

# ---- 3. arranque ----
mandar("Z")
latir(0, "-", 0.5)
pose[:] = [0.0, 0.0, 0.0]; odo["dist"] = None; odo["on"] = True
print("\n  =====================================================================")
print("  %.2f m, marcha %d %s, siguiendo la recta con la odometría." %
      (a.metros, a.marcha, "OPUESTO a las uñas" if a.atras else "HACIA LAS UÑAS"))
USA_PEDAL = f("paro") > 2000 and "pie" in T      # 04-dic: el emulador del pedal está conectado y con 5 V
if USA_PEDAL:
    print("  Pedal EMULADO (paro %s mV): lo pisa el script en la cuenta y lo suelta al parar." % T.get("paro"))
    if T.get("pie") == "DISPARADO":
        mandar("R"); latir(0, "-", 0.6)
        if T.get("pie") != "SUELTO":
            latir(0, "-", 0.3)
            sys.exit("El pedal no rearmó (pie=%s): mirá el EV de arriba." % T.get("pie"))
        print("  Pedal rearmado: SUELTO.")
    print("  El paro es el INTERRUPTOR del pedal: tenelo en la mano.")
else:
    print("  Pedal real (sin emulador o sin 5 V en el emulador): subite al pedal.")
print("  Marcá con tiza dónde están AHORA las dos ruedas de carga (I y D).")
print("  Enter = arranco (3 s de cuenta). Durante la marcha: Enter = PARAR. El pedal siempre manda.")
print("  =====================================================================")
esperar_enter()
parar_ya = threading.Event()
threading.Thread(target=lambda: (input(), parar_ya.set()), daemon=True).start()
PIE[0] = 1 if USA_PEDAL else 0              # se pisa con la marcha en 0 (el ESP no pisa con marcha)
for n in (3, 2, 1):
    print("   %d ..." % n)
    latir(0, "-", 1.0)
    if parar_ya.is_set():
        PIE[0] = 0; latir(0, "-", 0.5); sys.exit("Cancelado antes de arrancar.")
if USA_PEDAL and T.get("pie") != "PISADO":
    PIE[0] = 0; latir(0, "-", 0.5)
    sys.exit("El pedal no pisó (pie=%s, paro %s mV): mirá el EV de arriba. No arranco." % (T.get("pie"), T.get("paro")))

SMAX = math.sin(math.radians(a.max_delta))
motivo = None
log.write(">>> %s ARRANCA metros=%.2f marcha=%d recta=%.2f k1=%.2f k2=%.2f escala=%.4f\n" %
          (hora(), a.metros, M, a.recta, a.k1, a.k2, a.escala))
log.write(">>> %s MARCA 1\n" % hora())   # para odometria_log.py --marca 1 --tiza ... (el tramo va hasta el final)
t_ini = time.time(); t_mov = None
while True:
    x, y, th = pose
    s = max(-SMAX, min(SMAX, od.WB * (a.k1 * y + a.k2 * SIGMA * th)))
    d_cmd = math.asin(s)
    r = a.recta + math.degrees(d_cmd) * od.LADO_MOTRIZ
    mandar("L m=%d y=0 p=0 b=0 h=0 r=%.2f e=%d" % (M, r, PIE[0]))
    log.write("POSE %s x=%.3f y=%.3f th=%.2f dcmd=%.2f\n" % (hora(), x, y, math.degrees(th), math.degrees(d_cmd)))
    v = f("vel"); ang = f("ang")
    if abs(v) > 0.02:
        t_mov = t_mov or time.time()
    if parar_ya.is_set():
        motivo = "Enter"
    elif SIGMA * x >= a.metros:
        motivo = "llegó a x = %.3f m" % x
    elif abs(y) > 0.30 or abs(th) > math.radians(10):
        motivo = "desvío grande (y %.0f cm, θ %.1f°)" % (y * 100, math.degrees(th))
    elif abs(ang - a.recta) > 14:
        motivo = "rueda a %.1f° de la recta" % (ang - a.recta)
    elif T.get("tim") in ("SIGNO_MAL", "SIN_184"):      # SIN_RESP no corta: el script vuelve a mandar el objetivo
        motivo = "timón: %s" % T.get("tim")
    elif time.time() - tT[0] > 0.5:
        motivo = "sin líneas del ESP"
    elif T.get("can") != "OPERACIONAL":
        motivo = "CAN %s" % T.get("can")
    elif USA_PEDAL and T.get("pie") != "PISADO":
        motivo = "pedal %s (paro %s mV)" % (T.get("pie"), T.get("paro"))
    elif t_mov is None and time.time() - t_ini > 8:      # 23-nov: de la orden a moverse tardaba 1.7–2.0 s
        motivo = "8 s sin moverse (¿pedal?)"
    elif time.time() - t_ini > 180:      # 01-dic: 40 s cortó a 1.6 m (marcha 60 en tortuga = 0.04 m/s)
        motivo = "180 s"
    if motivo:
        break
    print("\r   x %+.3f m  y %+5.1f cm  θ %+5.2f°  rueda %+5.1f° (pido %+5.1f)  vel %+.2f m/s   " %
          (x, y * 100, math.degrees(th), ang - a.recta, r - a.recta, v), end="", flush=True)
    time.sleep(0.05)

x_corte = pose[0]
log.write(">>> %s PARA (%s) x=%.3f vel=%.3f\n" % (hora(), motivo, x_corte, f("vel")))
print("\n\n  PARO: %s · x al cortar %+.3f m a %+.3f m/s" % (motivo, x_corte, f("vel")))
latir(0, "-", 3.0, lambda: abs(f("vel")) < 0.005 and time.time() - tT[0] < 0.3)
PIE[0] = 0                                    # el pedal se suelta ya parado
latir(0, "-", 0.5)
x, y, th = pose
# el centro del culo: a a.culo detrás del medio del eje de carga, sobre el eje del equipo
cx = x - a.culo * math.cos(th) + a.culo
cy = y - a.culo * math.sin(th)
print("  DETENIDO, según la odometría:")
print("     medio del eje de carga: avanzó %+.3f m · lateral %+.1f cm (+ = izquierda mirando hacia las uñas)" % (x, y * 100))
print("     centro del culo (a %.2f m del eje): avanzó %+.3f m · lateral %+.1f cm" % (a.culo, cx, cy * 100))
print("     rumbo %+.2f° · frenó en %.3f m · camino %s m" % (math.degrees(th), abs(x - x_corte), T.get("camino")))
print("  Medí con el flexómetro: cuánto avanzó la marca del culo y cuánto se corrió de lado (contra un hilo o una")
print("  línea de tiza que siga la recta de salida).")
log.write(">>> %s FIN x=%.3f y=%.3f th=%.2f culo_x=%.3f culo_y=%.3f camino=%s\n" %
          (hora(), x, y, math.degrees(th), cx, cy, T.get("camino")))
mandar("L m=0 y=0 p=0 b=0 h=0 r=-")
vivo = False
time.sleep(0.2)
ser.close()
