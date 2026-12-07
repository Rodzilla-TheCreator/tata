#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
TaTa · tau_marcha.py — la inercia de la marcha (TAU_V) desde el log del teleop (encargo K paso 5, 07-dic-2026).

    py tau_marcha.py herramientas\rig\logs\teleop_wasd_20261209-101500.log     # cada escalón y el resumen
    py tau_marcha.py LOG --desde 10:15:00 --hasta 10:20:00                       # solo esa ventana
    py tau_marcha.py --prueba                                                    # se prueba a sí mismo, con controles

QUÉ MIDE. La sim (sim-gazebo/nucleo.py, campo_linea.py) supone que la velocidad sigue a la marcha mandada como un primer
orden: v += (K·m − v)·dt/TAU_V, con TAU_V = 0.30 s SUPUESTO. De eso depende cuánto antes frena el ejecutor (el rumbo al
llegar, el roce de la descarga: encargo G paso 3). Acá se mide.

EL ESCALÓN (ENSAYO.md, paso 2.4). En tortuga, rueda recta, piso libre 4 m adelante, maje en el pedal: W apretada 3 s y
soltar; quieto 3 s; otra vez. Cinco veces. W pone la marcha de golpe (y soltarla la vuelve a 0), así que en el log cada
subida y cada bajada de «m=» es un escalón.

CÓMO. Lee las líneas «hh:mm:ss.sss T ... m=<n> ... vel=<m/s> ...» que deja teleop_wasd.py (~10 por segundo). En cada
cambio de m ajusta, por mínimos cuadrados,
    v(t) = v0                                         t < t_escalón + L
    v(t) = v0 + (vf − v0)·(1 − exp(−(t − t_escalón − L)/τ))   después
con L el retardo (el bus, el controlador de tracción) y τ la constante. Da también vf/m (la ganancia: m/s por unidad de
marcha) y lo que va a la sim: TAU_V ≈ τ + L (el modelo de la sim no tiene retardo). Las bajadas (soltar W) frenan por
regeneración: se reportan aparte, NO son la misma τ.

LO QUE NO PUEDE. Con T cada 100 ms, una τ de 0.3 s tiene ~3 muestras en la subida: el escalón se repite cinco veces y se
da la mediana. Si τ sale < 0.15 s, el log no la resuelve (se dice). La vel del 0x188 tiene la escala del ESP (6.61e-4 en
el MT 122, ~7 % alta a 0.40 m/s el 01-dic): la ganancia hereda ese error, τ no (es una escala).
"""
import argparse
import math
import re
import sys

import numpy as np

T_RE = re.compile(r"^(\d\d):(\d\d):(\d\d(?:\.\d+)?) T .*?\bm=(-?\d+)\b.*?\bvel=(-?[\d.]+)")


def seg(h, m, s):
    return int(h) * 3600 + int(m) * 60 + float(s)


def leer(lineas, desde=None, hasta=None):
    t, m, v = [], [], []
    for ln in lineas:
        g = T_RE.match(ln.strip())
        if not g:
            continue
        ts = seg(g.group(1), g.group(2), g.group(3))
        if desde is not None and ts < desde or hasta is not None and ts > hasta:
            continue
        t.append(ts)
        m.append(int(g.group(4)))
        v.append(float(g.group(5)))
    t = np.array(t)
    if len(t) and (np.diff(t) < -43000).any():        # pasó la medianoche
        t = t + 86400 * np.cumsum(np.r_[0, np.diff(t) < -43000])
    return t, np.array(m), np.array(v)


def modelo(tt, v0, vf, tau, L):
    s = np.clip(tt - L, 0, None)
    return v0 + (vf - v0) * (1 - np.exp(-s / max(tau, 1e-3)))


def ajustar(tt, vv):
    """tt desde el escalón (s). Devuelve (v0, vf, tau, L, rms). Búsqueda en grilla de L y τ, y v0/vf lineales."""
    mejor = None
    for L in np.arange(0.0, 0.61, 0.02):
        for tau in np.exp(np.linspace(np.log(0.03), np.log(3.0), 80)):
            s = np.clip(tt - L, 0, None)
            f = 1 - np.exp(-s / tau)
            A = np.c_[1 - f, f]
            sol, *_ = np.linalg.lstsq(A, vv, rcond=None)
            r = float(np.sqrt(np.mean((A @ sol - vv) ** 2)))
            if mejor is None or r < mejor[4] - 1e-9:
                mejor = (float(sol[0]), float(sol[1]), float(tau), float(L), r)
    return mejor


def escalones(t, m, v, antes=0.6, despues=3.0):
    out = []
    cambios = np.nonzero(np.diff(m) != 0)[0] + 1
    for k, i in enumerate(cambios):
        ts = t[i - 1] + 0.5 * (t[i] - t[i - 1]) if i > 0 else t[i]
        fin = t[cambios[k + 1]] if k + 1 < len(cambios) else t[-1]
        sel = (t >= ts - antes) & (t <= min(ts + despues, fin))
        if sel.sum() < 8:
            continue
        tt, vv = t[sel] - ts, v[sel]
        m0, m1 = int(m[i - 1]), int(m[i])
        v0, vf, tau, L, rms = ajustar(tt, vv)
        cambio = abs(vf - v0)
        tipo = 'sube' if abs(m1) > abs(m0) else 'baja'
        out.append(dict(t=ts, m0=m0, m1=m1, tipo=tipo, v0=v0, vf=vf, tau=tau, L=L, rms=rms,
                        ganancia=(vf / m1 if m1 else float('nan')),
                        valido=cambio > 0.03 and rms < 0.35 * cambio and (tt > L + 3 * tau).sum() >= 3))
    return out


def informe(es, titulo=''):
    if titulo:
        print(titulo)
    for e in es:
        print(f"  {e['tipo']:4s} m {e['m0']:+4d} → {e['m1']:+4d}: v {e['v0']:+.3f} → {e['vf']:+.3f} m/s · τ {e['tau']:.2f} s · "
              f"L {e['L']:.2f} s · rms {1000 * e['rms']:.0f} mm/s{'' if e['valido'] else '  (DESCARTADO: poco cambio o no asentó)'}")
    res = {}
    for tipo in ('sube', 'baja'):
        ok = [e for e in es if e['tipo'] == tipo and e['valido']]
        if not ok:
            print(f"  {tipo}: ningún escalón válido")
            continue
        tau = float(np.median([e['tau'] for e in ok]))
        L = float(np.median([e['L'] for e in ok]))
        g = [e['ganancia'] for e in ok if e['m1']]
        res[tipo] = dict(tau=tau, L=L, n=len(ok), ganancia=float(np.median(g)) if g else float('nan'))
        nota = '  ← el log (10 Hz) no la resuelve bien: τ < 0.15 s' if tau < 0.15 else ''
        print(f"  {tipo.upper()}: {len(ok)} escalones · τ mediana {tau:.2f} s (de {min(e['tau'] for e in ok):.2f} a "
              f"{max(e['tau'] for e in ok):.2f}) · L {L:.2f} s · TAU_V para la sim ≈ τ + L = {tau + L:.2f} s"
              + (f" · ganancia {1000 * res[tipo]['ganancia']:.2f} mm/s por unidad de m" if tipo == 'sube' else '')
              + nota)
    return res


def sintetico(tau, L, k=0.0026, ruido=0.004, fase=0.0, semilla=0, m_val=120, n=5, responde=True):
    """Un log como el del teleop: W 3 s / suelto 3 s, n veces; T cada ~100 ms con jitter; la bajada con otra τ (0.5)."""
    rng = np.random.default_rng(semilla)
    dt = 0.002
    t, v, m_act, out = 0.0, 0.0, 0, []
    guion = []
    for i in range(n):
        guion += [(1.0 + 6 * i + fase, m_val), (4.0 + 6 * i + fase, 0)]
    hist = []
    prox = 0.05
    mm = 0
    while t < 6 * n + 2:
        for tg, val in guion:
            if abs(t - tg) < dt / 2:
                mm = val
        hist.append((t, mm))
        # el retardo: la planta ve m de hace L
        mL = mm
        for th, vh in reversed(hist):
            if th <= t - L:
                mL = vh
                break
        if len(hist) > 2000:
            hist = hist[-1500:]
        objetivo = k * mL if responde else 0.0
        tau_ef = tau if abs(objetivo) >= abs(v) else 0.5
        v += (objetivo - v) * dt / tau_ef
        if t >= prox:
            ts = t
            h, r = divmod(ts + 36000, 3600)
            mi, s = divmod(r, 60)
            out.append(f"{int(h):02d}:{int(mi):02d}:{s:06.3f} T can=OPERACIONAL arm=1 m={mm} x182=00 ang=-1.30 "
                       f"obj=- gps=0 tim=OK vel={v + ruido * rng.standard_normal():.3f} dist=0 camino=0")
            prox += 0.1 + rng.uniform(-0.01, 0.01)
        t += dt
    return out


def prueba():
    ok = True
    print('PRUEBA: un log sintético con τ y L conocidos tiene que dar esos (τ ± 0.06 s, L ± 0.06 s)')
    for tau, L in ((0.30, 0.10), (0.30, 0.0), (0.60, 0.15)):
        es = escalones(*leer(sintetico(tau, L)))
        r = informe(es)
        s = r.get('sube')
        bien = s is not None and abs(s['tau'] - tau) <= 0.06 and abs(s['L'] - L) <= 0.06
        print(f"  → τ {tau} / L {L}: {'bien' if bien else 'MAL'}\n")
        ok &= bien
    print('CONTROL: otra τ (0.8) tiene que dar 0.8, no 0.3 (la prueba mide, no devuelve un número fijo)')
    r = informe(escalones(*leer(sintetico(0.8, 0.1, semilla=3))))
    bien = 'sube' in r and abs(r['sube']['tau'] - 0.8) <= 0.12
    print(f"  → {'bien' if bien else 'MAL'}\n")
    ok &= bien
    print('CONTROL: escalones de m sin respuesta (el pie suelto) → ningún escalón válido, no una τ inventada')
    r = informe(escalones(*leer(sintetico(0.3, 0.1, responde=False, semilla=4))))
    bien = 'sube' not in r
    print(f"  → {'bien' if bien else 'MAL'}\n")
    ok &= bien
    print('RESULTADO:', 'PASA' if ok else 'FALLA')
    return ok


if __name__ == '__main__':
    for _f in (sys.stdout, sys.stderr):
        try:
            _f.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument('log', nargs='?')
    ap.add_argument('--desde', default=None, help='hh:mm:ss')
    ap.add_argument('--hasta', default=None, help='hh:mm:ss')
    ap.add_argument('--prueba', action='store_true')
    a = ap.parse_args()
    if a.prueba:
        sys.exit(0 if prueba() else 1)
    if not a.log:
        print(__doc__)
        sys.exit(0)
    hms = (lambda x: None if x is None else seg(*x.split(':')))
    with open(a.log, encoding='utf-8', errors='replace') as fh:
        t, m, v = leer(fh, hms(a.desde), hms(a.hasta))
    print(f'{len(t)} líneas T · {int((np.diff(m) != 0).sum())} cambios de m')
    informe(escalones(t, m, v), a.log)
