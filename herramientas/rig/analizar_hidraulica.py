r"""analizar_hidraulica.py — qué dice el bus de las uñas, desde un log de la grabación HIDRÁULICA del teleop. 09-dic-2026.

    python C:\Users\Rodz\tata\herramientas\rig\analizar_hidraulica.py C:\Users\Rodz\tata\herramientas\rig\logs\teleop_wasd_<fecha>.log

Lee las marcas «>>> hh INICIO k paso» / «FIN» y el volcado «C <ms> <id> <datos>» del ESP. Por cada movimiento (dos veces
cada uno) busca, por id y byte:
  · POSICIÓN: el valor de después (al FIN) es distinto del de antes (al INICIO) y el cambio se repite las dos veces;
  · SOLO MIENTRAS SE MUEVE: cambia dentro del paso pero vuelve al valor de antes (eco del mando, presión, corriente).
Se descarta lo que cambia en la referencia quieta. Los ids que alternan varios mensajes engañan: revisar a mano.
"""
import re
import sys
from collections import defaultdict

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def seg(h):
    a, b, c = h.split(":")
    return int(a) * 3600 + int(b) * 60 + float(c)


ruta = sys.argv[1]
marcas, C = {}, []
for l in open(ruta, encoding="utf-8", errors="ignore"):
    m = re.match(r">>> (\S+) (INICIO|FIN) (\d+) (.+)$", l.strip())
    if m:
        marcas.setdefault(m.group(4), {})[m.group(2)] = seg(m.group(1))
        continue
    m = re.match(r"(\S+) C \d+ (\w+) (\w*)", l)
    if m:
        C.append((seg(m.group(1)), m.group(2), m.group(3)))
C.sort()
if not marcas:
    sys.exit("No hay marcas INICIO/FIN en el log.")


def estado_en(t):
    st = {}
    for tc, i, d in C:
        if tc > t:
            break
        st[i] = d
    return st


def byte(st, i, k):
    d = st.get(i, "")
    return d[2 * k:2 * k + 2] if len(d) >= 2 * k + 2 else None


def valores_en(i, k, t0, t1):
    return {d[2 * k:2 * k + 2] for tc, ii, d in C if ii == i and t0 <= tc <= t1 and len(d) >= 2 * k + 2}


def analizar(clave):
    if clave not in marcas or "FIN" not in marcas[clave]:
        return None, None
    ti, tf = marcas[clave]["INICIO"], marcas[clave]["FIN"]
    a, b = estado_en(ti), estado_en(tf)
    pos, eco = {}, {}
    for i in set(a) | set(b):
        for k in range(8):
            x, y = byte(a, i, k), byte(b, i, k)
            if x is None or y is None:
                continue
            if x != y:
                pos[(i, k)] = (x, y)
            else:
                vs = valores_en(i, k, ti, tf)
                if len(vs - {x}) > 0:
                    eco[(i, k)] = sorted(vs)
    return pos, eco


ruido = set()
for r in ("referencia", "referencia final"):
    p_, e_ = analizar(r)
    if p_:
        ruido |= set(p_)
    if e_:
        ruido |= set(e_)
print("Log: %s · %d tramas volcadas · ruido en la referencia: %d bytes" % (ruta, len(C), len(ruido)))

movs = sorted({re.sub(r" \d+$", "", c) for c in marcas if c not in ("referencia", "referencia final")})
for mov in movs:
    p1, e1 = analizar(mov + " 1")
    p2, e2 = analizar(mov + " 2")
    if p1 is None or p2 is None:
        print("\n%s: falta alguna de las dos pasadas" % mov.upper())
        continue
    pos = [(k, p1[k], p2[k]) for k in p1 if k in p2 and k not in ruido]
    eco = [k for k in e1 if k in e2 and k not in ruido and k not in p1]
    print("\n%s" % mov.upper())
    print("  POSICIÓN (queda distinto, las dos veces): %s" % ("nada" if not pos else ""))
    for (i, k), v1, v2 in sorted(pos)[:10]:
        print("     id %s byte %d:  1ª %s→%s   2ª %s→%s" % (i, k, v1[0], v1[1], v2[0], v2[1]))
    print("  SOLO MIENTRAS SE MUEVE (las dos veces): %s" % ("nada" if not eco else ""))
    for i, k in sorted(eco)[:10]:
        print("     id %s byte %d:  %s" % (i, k, " ".join(e1[(i, k)][:6])))
