r"""grabar_teleop.py — guion de grabación del bus con el ESP del teleop, CON EL PEDAL EMULADO PISADO. 09-dic-2026.

    python C:\Users\Rodz\tata\herramientas\rig\grabar_teleop.py COM6 [pantalla]

Para lo que escucha_can no puede: el parking de la pantalla no responde sin el pie en el pedal, y el pedal emulado solo
lo maneja teleop_wasd.ino. El script arma el ESP (o sigue si ya está armado y el equipo prendido), rearma y pisa el pedal
emulado (marcha SIEMPRE en 0: el equipo no se mueve), prende el volcado de tramas que cambian ('D1') y te guía paso a
paso (Enter = empiezo, acción, Enter = terminé). Al final busca qué byte del bus va y vuelve con cada botón.

El paro es el INTERRUPTOR del pedal emulado. Esc/Ctrl+C o cerrar: el ESP suelta el pedal por el watchdog (200 ms).
Log: herramientas/rig/logs/grabar_<guion>_<fecha>.log (las líneas C, T y las marcas).
"""
import datetime as dt, os, sys, threading, time
import serial

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

GUIONES = {
    "pantalla": [
        ("referencia", "No toques nada: Enter, contá 5, Enter. Escribí cómo están la TORTUGA y el PARKING en la pantalla"),
        ("tortuga 1", "Enter, apretá el botón de la TORTUGA una vez, contá 5, Enter. ¿Quedó prendida o apagada?"),
        ("tortuga 2", "Enter, apretá la TORTUGA otra vez, contá 5, Enter"),
        ("tortuga 3", "Enter, apretá la TORTUGA otra vez, contá 5, Enter"),
        ("tortuga 4", "Enter, apretá la TORTUGA otra vez (vuelve a como empezó), contá 5, Enter"),
        ("quieto medio", "No toques nada: Enter, contá 5, Enter"),
        ("parking 1", "Enter, apretá el botón del PARKING una vez, contá 5, Enter. ¿Quedó puesto o quitado?"),
        ("parking 2", "Enter, apretá el PARKING otra vez, contá 5, Enter"),
        ("parking 3", "Enter, apretá el PARKING otra vez, contá 5, Enter"),
        ("parking 4", "Enter, apretá el PARKING otra vez (vuelve a como empezó), contá 5, Enter"),
        ("referencia final", "No toques nada: Enter, contá 5, Enter"),
    ],
}
# 09-dic: ¿el bus dice dónde están las uñas? Pasos con ACCIÓN: el script manda el mando (marcha siempre 0) durante
# SEG segundos después de tu Enter, suelta, espera 2.5 s quieto y marca solo el FIN. Cada movimiento dos veces, ida y
# vuelta, para que un sensor de posición se vea ir y volver. y: + = uñas ABAJO, − = ARRIBA · p: + = pantógrafo ADELANTE
# · b: 8 N desplazador · 4 S desplazador (el otro lado) · 1 W puntas arriba · 2 E puntas abajo.
SEG = 1.5
_H = [("referencia", "No toques nada: Enter, contá 5, Enter", None)]
for n in (1, 2):
    _H += [
        ("subir %d" % n, "Enter: SUBE las uñas %.1f s" % SEG, dict(y=-80)),
        ("bajar %d" % n, "Enter: BAJA las uñas %.1f s (mirá que debajo no haya nada)" % SEG, dict(y=80)),
        ("pantografo adelante %d" % n, "Enter: el PANTÓGRAFO ADELANTE %.1f s (mirá el lugar enfrente de las uñas)" % SEG,
         dict(p=80)),
        ("pantografo atras %d" % n, "Enter: el PANTÓGRAFO ATRÁS %.1f s" % SEG, dict(p=-80)),
        ("desplazador N %d" % n, "Enter: el DESPLAZADOR para un lado (N) %.1f s. Anotá para qué lado fue" % SEG, dict(b=8)),
        ("desplazador S %d" % n, "Enter: el DESPLAZADOR para el otro lado (S) %.1f s" % SEG, dict(b=4)),
        ("puntas arriba %d" % n, "Enter: las PUNTAS ARRIBA (inclinación) %.1f s" % SEG, dict(b=1)),
        ("puntas abajo %d" % n, "Enter: las PUNTAS ABAJO %.1f s" % SEG, dict(b=2)),
    ]
_H += [("referencia final", "No toques nada: Enter, contá 5, Enter", None)]
GUIONES["hidraulica"] = _H

# los botones que se buscan: (nombre, paso de referencia, los 4 pasos que alternan)
BUSCAR = {"pantalla": [("TORTUGA", "referencia", ["tortuga 1", "tortuga 2", "tortuga 3", "tortuga 4"]),
                       ("PARKING", "quieto medio", ["parking 1", "parking 2", "parking 3", "parking 4"])]}

puerto = sys.argv[1] if len(sys.argv) > 1 else "COM6"
nombre = sys.argv[2] if len(sys.argv) > 2 else "pantalla"
if nombre not in GUIONES:
    sys.exit("No conozco el guion %r. Hay: %s" % (nombre, ", ".join(GUIONES)))
aqui = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(aqui, "logs"), exist_ok=True)
ruta = os.path.join(aqui, "logs", "grabar_%s_%s.log" % (nombre, dt.datetime.now().strftime("%Y%m%d-%H%M%S")))
log = open(ruta, "w", encoding="utf-8", buffering=1)


def hora():
    return dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]


ser = serial.Serial()
ser.port, ser.baudrate, ser.timeout = puerto, 115200, 0.2
ser.dtr = ser.rts = False
ser.open()
T, tT, vivo = {}, [0.0], True
cambios = []          # (t_pc, id, datos hex)


def lector():
    buf = b""
    while vivo:
        try:
            buf += ser.read(4096)
        except serial.SerialException:
            return
        while b"\n" in buf:
            l, buf = buf.split(b"\n", 1)
            l = l.decode(errors="ignore").strip()
            if not l:
                continue
            log.write("%s %s\n" % (hora(), l))
            if l.startswith("C "):
                p = l.split()
                if len(p) >= 3:
                    cambios.append((time.time(), p[2], p[3] if len(p) > 3 else ""))
            elif l.startswith("T "):
                d = dict(x.split("=", 1) for x in l[2:].split() if "=" in x)
                T.clear(); T.update(d); tT[0] = time.time()
            elif l.startswith("EV"):
                print("   ", l)


threading.Thread(target=lector, daemon=True).start()
PIE = [0]


def mandar(s):
    ser.write((s + "\n").encode())
    if not s.startswith("L "):
        log.write(">>> %s %s\n" % (hora(), s))


def latir(seg):
    t0 = time.time()
    while time.time() - t0 < seg:
        mandar("L m=0 y=0 p=0 b=0 h=0 r=- e=%d" % PIE[0])
        time.sleep(0.05)


def f(k, d=0.0):
    try:
        return float(T.get(k, d))
    except ValueError:
        return d


def esperar_enter():
    ev = threading.Event()
    threading.Thread(target=lambda: (input(), ev.set()), daemon=True).start()
    while not ev.is_set():
        latir(0.1)
        if PIE[0] and T.get("pie") == "DISPARADO":
            print("\n  !! El pedal se DISPARÓ (%s mV): ¿interruptor? Vuelvo a rearmar y pisar." % T.get("paro"))
            rearmar_y_pisar()


def rearmar_y_pisar():
    PIE[0] = 0
    latir(0.4)
    if T.get("pie") == "DISPARADO":
        mandar("R"); latir(0.6)
    if T.get("pie") != "SUELTO":
        print("  El pedal no rearma (pie=%s, paro %s mV). Revisá el interruptor y dale Enter." % (T.get("pie"), T.get("paro")))
        return False
    PIE[0] = 1
    latir(0.6)
    print("  Pedal: %s" % T.get("pie"))
    return T.get("pie") == "PISADO"


# ---- 1. el ESP y el equipo ----
t0 = time.time()
while not T:
    if time.time() - t0 > 3:
        sys.exit("No llegan líneas T del ESP: ¿teleop_wasd cargado? ¿la ventana del teleop sigue abierta?")
    time.sleep(0.1)
latir(0.5)
if T.get("arm") == "1" and T.get("can") == "OPERACIONAL" and f("hz184") > 0:
    print("\n  El ESP ya está armado y el equipo prendido: sigo sin ciclar la llave.")
else:
    mandar("X"); time.sleep(0.3)
    print("\n  Poné la LLAVE EN OFF y dale Enter.")
    esperar_enter()
    mandar("A")
    print("  ARMADO. Prendé la llave y esperá la pantalla (el equipo centra la rueda solo).")
    while not (T.get("can") == "OPERACIONAL" and f("hz184") > 0):
        latir(0.5)
    print("  CAN OPERACIONAL. Espero 10 s al centrado de la rueda...")
    latir(10)
if f("paro") < 2000:
    sys.exit("El emulador del pedal no tiene 5 V (paro %s mV): cerrá el interruptor y volvé a correr." % T.get("paro"))

# ---- 2. el pedal pisado y el volcado ----
print("\n  Piso el pedal emulado (la marcha queda en 0 todo el tiempo). El paro es su INTERRUPTOR.")
while not rearmar_y_pisar():
    esperar_enter()
mandar("D1")
latir(0.5)

# ---- 3. el guion ----
pasos = GUIONES[nombre]
ventanas = {}
print("\n  ==== guion %s: %d pasos (Enter = empiezo, acción, Enter = terminé) ====" % (nombre, len(pasos)))
for k, paso in enumerate(pasos, 1):
    clave, txt = paso[0], paso[1]
    accion = paso[2] if len(paso) > 2 else None
    print("\n  [%d/%d] %s" % (k, len(pasos), txt))
    esperar_enter()
    ti = time.time(); log.write(">>> %s INICIO %d %s\n" % (hora(), k, clave))
    if accion:
        if T.get("pie") != "PISADO":
            print("      el pedal no está PISADO (%s): lo rearmo" % T.get("pie"))
            rearmar_y_pisar()
        lin = "L m=0 y=%d p=%d b=%d h=0 r=- e=%%d" % (accion.get("y", 0), accion.get("p", 0), accion.get("b", 0))
        t0 = time.time()
        while time.time() - t0 < SEG:
            ser.write((lin % PIE[0] + "\n").encode())
            time.sleep(0.05)
        log.write(">>> %s SUELTA %d %s\n" % (hora(), k, clave))
        latir(2.5)
    else:
        print("      ... (Enter al terminar)")
        esperar_enter()
    tf = time.time(); log.write(">>> %s FIN %d %s\n" % (hora(), k, clave))
    ventanas[clave] = (ti, tf)
    latir(1.0)

mandar("D0")
PIE[0] = 0
latir(0.5)
vivo = False
time.sleep(0.2)
ser.close()
print("\n  Log: %s" % ruta)


# ---- 4. qué byte va y vuelve con cada botón ----
def estado_en(t):
    st = {}
    for tc, i, d in cambios:
        if tc > t:
            break
        st[i] = d
    return st


def byte(st, i, b):
    d = st.get(i, "")
    return d[2 * b:2 * b + 2] if len(d) >= 2 * b + 2 else None


if nombre == "hidraulica":
    # por cada movimiento: los bytes que quedan DISTINTOS después (posición) y que repiten el cambio las dos veces.
    # Lo que solo cambia mientras se manda (eco del mando) no queda: se compara antes de empezar con 2.5 s después.
    def cambio(clave):
        ti, tf = ventanas[clave]
        a, b = estado_en(ti - 0.2), estado_en(tf)
        r = {}
        for i in set(a) | set(b):
            for k in range(8):
                x, y = byte(a, i, k), byte(b, i, k)
                if x is not None and y is not None and x != y:
                    r[(i, k)] = (x, y)
        return r
    ruido = cambio("referencia") if "referencia" in ventanas else {}
    for mov in ("subir", "bajar", "pantografo adelante", "pantografo atras", "desplazador N", "desplazador S",
                "puntas arriba", "puntas abajo"):
        c1, c2 = cambio(mov + " 1"), cambio(mov + " 2")
        comunes = [(k, c1[k], c2[k]) for k in c1 if k in c2 and k not in ruido]
        print("\n  %s: %s" % (mov.upper(), "%d bytes cambian las dos veces" % len(comunes) if comunes else "NADA queda cambiado en el bus"))
        for (i, k), v1, v2 in sorted(comunes)[:10]:
            print("     id %s byte %d:  1ª %s→%s   2ª %s→%s" % (i, k, v1[0], v1[1], v2[0], v2[1]))
    print("\n  Lo que haya, lo reviso a mano en el log (los ids que mandan varios mensajes por turno engañan a este resumen).")

for boton, ref, alt in BUSCAR.get(nombre, []):
    if ref not in ventanas or any(a not in ventanas for a in alt):
        continue
    est = [estado_en(ventanas[ref][1])] + [estado_en(ventanas[a][1]) for a in alt]
    hits = []
    ids = set().union(*[set(e) for e in est])
    for i in sorted(ids):
        for b in range(8):
            v = [byte(e, i, b) for e in est]
            if None in v:
                continue
            # ref = paso 2 = paso 4  y  paso 1 = paso 3, distintos
            if v[0] == v[2] == v[4] and v[1] == v[3] and v[0] != v[1]:
                hits.append((i, b, v[0], v[1]))
    print("\n  %s: %s" % (boton, "%d candidatos" % len(hits) if hits else "NINGÚN byte va y vuelve con el botón"))
    for i, b, a, c in hits[:12]:
        x = int(a, 16) ^ int(c, 16)
        print("     id %s byte %d: %s <-> %s   (bits que cambian: %s)" % (i, b, a, c, format(x, "08b")))
