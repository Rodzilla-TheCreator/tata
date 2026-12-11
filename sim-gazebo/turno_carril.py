#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · turno_carril.py — el turno de sim/sim_datos.json, pero por el CARRIL de la bahía, siguiendo la línea (06-dic-2026).

    python3 sim-gazebo/turno_carril.py --cortes     # los cortes con las maniobras de los dos sentidos → mundo/linea.json
    python3 sim-gazebo/turno_carril.py --plan       # el plan: pasos, metros, segundos

POR QUÉ HACE FALTA. El turno de sim/sim_datos.json va por el carril central, donde la línea no sirve. Este es el mismo
turno (los mismos 4 pedidos, los mismos huecos) yendo por las líneas de ±0.349 como sim/linea.html. Pero el turno usa
los DOS sentidos, y la página solo el de las uñas hacia +x (θ = 0):
  · la zona de DESCARGA (x 0–3.07, lado R) solo se alcanza con las uñas hacia −x (θ = π): con θ = 0, antes de girar el
    culo queda 0.5 m detrás de la pared del principio;
  · la zona de CARGA (x 38.08–41.13, lado R) solo con las uñas hacia +x (θ = 0): con θ = π el culo pasa la pared del fondo.
  Para cambiar de sentido el turno real hace una VUELTA en la bahía R7 (x 19.18): entra 90° con una receta y sale en
  reversa con la otra. Acá igual: VUELTA = girar 90° hacia R7 con la receta de ese lado, y salir en reversa con la del
  otro lado del equipo (sin los 7 cm: los dos giros se encuentran en el mismo punto).
  Con θ = π el lado L del pasillo queda a la DERECHA del equipo: la receta es la otra (−96.6° ↔ +74.9°).
LAS LÍNEAS se cortan donde pasa una rueda en CUALQUIER maniobra posible: cada bahía a/b de los dos lados EN LOS DOS
SENTIDOS, las dos zonas, la VUELTA en R7 y los cambios de carril. Los cambios van solo en la zona del hueco (x 20.5–23.1):
la zona de «entrada» de sim/linea.html (2.6 m antes del primer poste) está detrás de la pared en el mundo del DXF.
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import linea as LN                                            # noqa: E402
from linea import (BAHIAS, CINTA, DELTA, HX, LARGO, FONDO, MARGEN, PASO_S, RUEDAS, YCAR, cambio, correr,   # noqa: E402
                   slot_x, tramo)
import nucleo as N                                            # noqa: E402
from ekf import envolver                                      # noqa: E402

RAD = math.radians
X0 = 3.07                                    # marco de sim_datos.json = marco de linea.html + X0
SALIDA = os.path.join(AQUI, 'mundo', 'linea.json')
SALIDA_HTML = os.path.join(AQUI, 'mundo', 'linea_html.json')
ZONA_CAMBIO = (HX[0] + HX[1]) / 2            # el hueco (marco linea.html)
SLOT_DESCARGA = 1.535 - X0                   # donde el turno deja en la zona de descarga (cubo «principio»)
SLOT_CARGA = 39.605 - X0                     # donde toma en la zona de carga
SLOT_VUELTA = BAHIAS[6]['x0'] + (BAHIAS[6]['x1'] - BAHIAS[6]['x0']) / 2    # el medio de R7 (19.18 en el turno)
DS_CAMBIO = 30.0
V_TRANSITO, V_APROX, V_GIRO, V_CORTO = 1.0, 0.3, 0.3, 0.1
# 06-dic, noche (ENCARGO_CAMARA_LINEA.md): la cámara de línea no puede ir en el medio del eje de carga. Va al COSTADO
# del capó, en (x_c, ±y_c) del marco del equipo, y lee el piso en (x_c, ±y_p). Layouts:
#   'eje'  el sensor de antes (0, 0) y las líneas del carril (YCAR): la referencia
#   'A'    dos cámaras (izquierda y derecha) y UNA línea por carril, del lado del rack: y = YCAR ± y_p
#   'B'    una cámara (izquierda) y DOS líneas por carril: YCAR + y_p (yendo a +x) y YCAR − y_p (yendo a −x)
#   'C'    dos cámaras y UNA línea por carril, del lado del CENTRO: y = YCAR ∓ y_p (≈ ∓0.33). No estaba en el encargo:
#          salió de los cortes. La del lado del rack (A) pierde el 83–85 % de la cinta, porque los giros a TODAS las
#          bahías barren esa franja; la del centro, lo mismo que la del eje (~60 %)
# G paso 7 (fotos del MT 122): en x −1.0 caía en la ventana de la batería (los dos costados); va en la columna fija
# del bastidor, x −0.25 a −0.65. Lo de antes: −1.0 (`--xc -1.0` lo reproduce)
CAMARA_X, CAMARA_YP = -0.45, 0.68


def soporte(xc, yc, lado=0.06):
    """El borde de la caja de 6 × 6 cm del soporte de la cámara (supuesto), centrada en (x_c, y_c), cada 1 cm."""
    u = np.linspace(-lado / 2, lado / 2, 7)
    return np.vstack([np.c_[xc + u, np.full(7, yc - lado / 2)], np.c_[xc + u, np.full(7, yc + lado / 2)],
                      np.c_[np.full(7, xc - lado / 2), yc + u], np.c_[np.full(7, xc + lado / 2), yc + u]])


# H (07-dic): la franja amarilla que ya está pintada en RETHINK, al pie de cada cara de rack (franja.py). La lee una
# cámara OBLICUA en la columna fija (x_c, ±0.68), mirando hacia afuera: el punto que lee está en el centro de la franja,
# a y_f + w/2 − |YCAR| del eje. Sin cortes de ruedas: la franja es PINTURA (si una rueda la pisa, se gasta, no se
# despega), y además ninguna la pisa con y_f ≥ 1.34. La franja solo existe donde hay rack (no en el hueco ni las zonas).
FRANJA_YF, FRANJA_W = 1.42, 0.10                  # SIN MEDIR (franja.py)


def layout(nombre='eje', xc=CAMARA_X, yp=CAMARA_YP, yf=FRANJA_YF):
    if nombre == 'F':
        yc = yf + FRANJA_W / 2
        d = yc - YCAR['L']
        return dict(ys={'L': yc, 'R': -yc}, cams=[(xc, d), (xc, -d)], montaje=[(xc, CAMARA_YP), (xc, -CAMARA_YP)],
                    falla='R', franja=True)
    if nombre == 'eje':
        return dict(ys=dict(YCAR), cams=[(0.0, 0.0)], falla='R')
    if nombre == 'A':
        return dict(ys={'L': YCAR['L'] + yp, 'R': YCAR['R'] - yp}, cams=[(xc, yp), (xc, -yp)], falla='R')
    if nombre == 'C':
        return dict(ys={'L': YCAR['L'] - yp, 'R': YCAR['R'] + yp}, cams=[(xc, yp), (xc, -yp)], falla='R')
    if nombre == 'B':
        return dict(ys={'L+': YCAR['L'] + yp, 'L-': YCAR['L'] - yp, 'R+': YCAR['R'] + yp, 'R-': YCAR['R'] - yp},
                    cams=[(xc, yp)], falla='R-')         # carril R hacia −x: la cámara izquierda lee −y_p
    raise ValueError(nombre)


TRAMO_MIN = 0.10            # dos cortes a menos de esto se unen. (Con 1 cm, como linea.html, quedó una tira de 11 mm entre
                            # dos cortes que el sensor salta a 1 m/s y 50 Hz: el supervisor la esperaba y paraba sin falla)


def lado_equipo(lado_mundo, th):
    """El lado del EQUIPO (para la receta) que mira al lado del pasillo, según hacia dónde van las uñas."""
    if math.cos(th) > 0:
        return lado_mundo
    return 'R' if lado_mundo == 'L' else 'L'


def giro(lado_eq, sen=1):
    return dict(d=DELTA[lado_eq], sen=sen, giro=90)


def x_inicio(slot, lado_mundo, th, con_7cm=True):
    """La x del carril desde donde se arranca el giro para que el eje termine en el slot."""
    le = lado_equipo(lado_mundo, th)
    ts = [giro(le)] + ([dict(d=0, sen=1, s=0.07)] if con_7cm else [])
    return slot - correr((0.0, 0.0, th), ts)[1][0]


# ── los cortes, con todas las maniobras posibles ──────────────────────────────────────────────────────────────
def maniobras():
    man = []
    for th in (0.0, math.pi):
        for lado in 'LR':
            for b in BAHIAS:
                for s in 'ab':
                    sl = slot_x(b['n'], s)
                    x0 = x_inicio(sl, lado, th)
                    le = lado_equipo(lado, th)
                    man.append((f"{lado}{b['n']}{s} θ{int(round(math.degrees(th)))}",
                                correr((x0, YCAR[lado], th), [giro(le), dict(d=0, sen=1, s=0.07)])[0]))
    man.append(('descarga θ180', correr((x_inicio(SLOT_DESCARGA, 'R', math.pi), YCAR['R'], math.pi),
                                         [giro('L'), dict(d=0, sen=1, s=0.07)])[0]))
    man.append(('carga θ0', correr((x_inicio(SLOT_CARGA, 'R', 0.0), YCAR['R'], 0.0), [giro('R'), dict(d=0, sen=1, s=0.07)])[0]))
    for th in (0.0, math.pi):                                  # la VUELTA en R7, desde los dos sentidos
        le = lado_equipo('R', th)
        otro = 'R' if le == 'L' else 'L'
        x0 = x_inicio(SLOT_VUELTA, 'R', th, con_7cm=False)
        man.append((f'vuelta R7 θ{int(round(math.degrees(th)))}',
                    correr((x0, YCAR['R'], th), [giro(le), dict(d=DELTA[otro], sen=-1, giro=90)])[0]))
    for de, a in (('L', 'R'), ('R', 'L')):
        for sen in (1, -1):
            ts = cambio(de, a, sen, DS_CAMBIO)
            rel = correr((0, 0, 0), ts)[1]
            man.append((f'cambio {de}→{a}', correr((ZONA_CAMBIO - rel[0] / 2, YCAR[de], 0.0), ts)[0]))
    return man


def cortes_de(man, ys=None):
    ys = ys or YCAR
    cortes = {l: [] for l in ys}
    for _, poses in man:
        P = np.array(poses)
        for _, wx_, wy_, ancho in RUEDAS:
            c, s = np.cos(P[:, 2]), np.sin(P[:, 2])
            wx = P[:, 0] + wx_ * c - wy_ * s
            wy = P[:, 1] + wx_ * s + wy_ * c
            rad = ancho / 2 + CINTA / 2 + MARGEN
            for l in ys:
                m = np.abs(wy - ys[l]) < rad
                cortes[l] += [[x - rad, x + rad] for x in wx[m]]
    for l in ys:
        v, u = sorted(cortes[l]), []
        for c in v:
            if u and c[0] <= u[-1][1] + TRAMO_MIN:      # una tira de cinta de menos de 10 cm no se pega ni se ve
                u[-1][1] = max(u[-1][1], c[1])
            else:
                u.append(list(c))
        cortes[l] = u
    return cortes


TRAMO = (-X0 + 0.05, LARGO + FONDO - 0.05)                      # del principio (pared) al fondo, marco linea.html


def resumen(cortes, nombre, ys=None):
    largo = TRAMO[1] - TRAMO[0]
    out = {}
    for l in (ys or YCAR):
        cs = [c for c in cortes[l] if c[1] > TRAMO[0] and c[0] < TRAMO[1]]
        perd = sum(min(b, TRAMO[1]) - max(a, TRAMO[0]) for a, b in cs)
        trozos = []
        x = TRAMO[0]
        for a, b in cs:
            if a > x:
                trozos.append(a - x)
            x = max(x, b)
        if TRAMO[1] > x:
            trozos.append(TRAMO[1] - x)
        print(f"  {nombre}: línea {l} (y {(ys or YCAR)[l]:+.3f}): {len(cs)} cortes · se pierde el {100 * perd / largo:.0f} % "
              f"de {largo:.1f} m · tramos de cinta: mediana {100 * np.median(trozos):.0f} cm, "
              f"{sum(t < 0.15 for t in trozos)} de < 15 cm")
        out[l] = dict(cortes=len(cs), perdida=perd / largo, mediana=float(np.median(trozos)))
    return out


def escribir(cortes, ruta, regla, ys=None):
    ys = ys or YCAR
    out = dict(generado=f'sim-gazebo/turno_carril.py (06-dic-2026): {regla}', marco='sim/sim_datos.json (x = x_linea + X0)',
               X0=X0, cinta=CINTA, margen=MARGEN, x_desde=TRAMO[0] + X0, x_hasta=TRAMO[1] + X0,
               lineas={l: dict(y=round(ys[l], 4), cortes=[[round(a + X0, 4), round(b + X0, 4)] for a, b in cortes[l]])
                       for l in ys})
    with open(ruta, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)


# ── el plan ───────────────────────────────────────────────────────────────────────────────────────────────────
class Planificador:
    """Arma las filas S (t, x, y, θ, δ, sentido, v, etapa, cargado) para nucleo.Plan, en el marco de sim_datos.json."""

    def __init__(self, p0, lado):
        self.S, self.s_acum = [], []
        self.t, self.p, self.d, self.s, self.c = 0.0, tuple(p0), 0.0, 0.0, 0
        self.lado = lado
        self.llegadas, self.eventos = [], []

    def fila(self, sen, v, etapa):
        x, y, th = self.p
        self.S.append([round(self.t, 4), x + X0, y, th, self.d, sen, v, etapa, self.c])
        self.s_acum.append(self.s)

    def quieto(self, etapa, dur, d_fin=None):
        self.fila(0, 0.0, etapa)
        self.t += dur
        if d_fin is not None:
            self.d = RAD(d_fin)

    def rueda(self, d_fin):
        dur = abs(RAD(d_fin) - self.d) / RAD(50) + 0.3
        if dur > 0.31:
            self.quieto('RUEDA', dur, d_fin)

    def mover(self, t, v, etapa, cada=0.05):
        poses = tramo(self.p, t)
        if not poses:
            return
        self.d = RAD(t['d'])
        k = max(1, int(round(cada / PASO_S)))
        idx = list(range(0, len(poses), k))
        if idx[-1] != len(poses) - 1:
            idx.append(len(poses) - 1)
        prev = -1
        for i in idx:
            self.fila(t['sen'], t['sen'] * v, etapa)
            n = i - prev
            self.t += n * PASO_S / v
            self.s += n * PASO_S
            self.p = poses[i]
            prev = i
        self.p = (self.p[0], self.p[1], envolver(self.p[2]))

    def ir_a(self, xa):
        """Por la línea hasta x = xa (marco linea.html), adelante o atrás según hacia dónde miran las uñas."""
        x, _, th = self.p
        dx = (xa - x) * (1 if math.cos(th) > 0 else -1)          # lo que hay que andar, en el sentido de las uñas
        if abs(dx) < 1e-4:
            return
        self.rueda(0)
        sen = 1 if dx > 0 else -1
        if abs(dx) > 0.4:
            self.mover(dict(d=0, sen=sen, s=abs(dx) - 0.4), V_TRANSITO, 'TRANSITO', 0.25)
        self.mover(dict(d=0, sen=sen, s=min(0.4, abs(dx))), V_APROX, 'TRANSITO', 0.05)
        self.p = (xa, YCAR[self.lado], round(self.p[2] / math.pi) * math.pi)

    def bahia(self, lado, slot, accion, nombre):
        assert lado == self.lado, (lado, self.lado)
        th = self.p[2]
        le = lado_equipo(lado, th)
        self.ir_a(x_inicio(slot, lado, th))
        self.rueda(DELTA[le])
        self.mover(giro(le), V_GIRO, 'GIRO', 0.03)
        self.rueda(0)
        self.mover(dict(d=0, sen=1, s=0.07), V_CORTO, 'APROXIMA', 0.01)
        self.llegadas.append((nombre, self.p))
        self.quieto('ELEVA', 0.5)
        self.quieto('EXTIENDE', 2.0)
        if accion == 'toma':
            self.quieto('TOMA', 1.0)
            self.c = 1
        else:
            self.quieto('DEPOSITA', 1.0)
            self.c = 0
        self.quieto('RETRAE', 1.0)
        self.mover(dict(d=0, sen=-1, s=0.07), V_CORTO, 'RETROCEDE', 0.01)
        self.rueda(DELTA[le])
        self.mover(giro(le, -1), V_GIRO, 'DESGIRA', 0.03)
        self.p = (self.p[0], YCAR[lado], round(self.p[2] / math.pi) * math.pi)
        self.eventos.append(f'{accion} {nombre}')

    def vuelta(self):
        assert self.lado == 'R'
        th = self.p[2]
        le = lado_equipo('R', th)
        otro = 'R' if le == 'L' else 'L'
        self.ir_a(x_inicio(SLOT_VUELTA, 'R', th, con_7cm=False))
        self.rueda(DELTA[le])
        self.mover(giro(le), V_GIRO, 'VUELTA', 0.03)
        self.rueda(DELTA[otro])
        self.mover(dict(d=DELTA[otro], sen=-1, giro=90), V_GIRO, 'VUELTA', 0.03)
        self.p = (self.p[0], YCAR['R'], round(self.p[2] / math.pi) * math.pi)
        self.eventos.append(f'vuelta R7 → θ {math.degrees(self.p[2]) % 360:.0f}°')

    def cambio(self, a, x_destino):
        assert math.cos(self.p[2]) > 0, 'los cambios de carril, con las uñas hacia +x'
        de = self.lado
        sen = 1 if x_destino >= ZONA_CAMBIO else -1
        ts = cambio(de, a, sen, DS_CAMBIO)
        rel = correr((0, 0, 0), ts)[1]
        self.ir_a(ZONA_CAMBIO - rel[0] / 2)
        for t in ts:
            self.rueda(t['d'])
            self.mover(t, V_APROX, 'CAMBIO', 0.05)
        self.lado = a
        self.p = (self.p[0], YCAR[a], 0.0)
        self.eventos.append(f'cambio {de}→{a}')

    def cerrar(self, D):
        self.rueda(0)
        self.quieto('LIBRE', 1.0)
        self.fila(0, 0.0, 'LIBRE')
        D2 = dict(D)
        D2['S'] = self.S
        D2['V'] = [[0.0, 0.0, 0.0, 0, 'LIBRE', 0.0], [self.S[-1][0], 0.0, 0.0, 0, 'LIBRE', 0.0]]
        return D2, np.array(self.s_acum)


def plan_turno(D):
    """Los 4 pedidos del turno (sim_datos.json): 1 sale R5a → descarga; 2 entra carga → L11b; 3 sale R9b → descarga;
    4 entra carga → L3a. Arranca donde el turno (x 9.3, uñas hacia −x), pero sobre la línea R."""
    P = Planificador((9.305 - X0, YCAR['R'], math.pi), 'R')
    P.bahia('R', slot_x(5, 'a'), 'toma', 'R5a')
    P.bahia('R', SLOT_DESCARGA, 'deja', 'descarga')
    P.vuelta()
    P.bahia('R', SLOT_CARGA, 'toma', 'carga')
    P.cambio('L', slot_x(11, 'b'))
    P.bahia('L', slot_x(11, 'b'), 'deja', 'L11b')
    P.cambio('R', slot_x(9, 'b'))
    P.bahia('R', slot_x(9, 'b'), 'toma', 'R9b')
    P.vuelta()
    P.bahia('R', SLOT_DESCARGA, 'deja', 'descarga')
    P.vuelta()
    P.bahia('R', SLOT_CARGA, 'toma', 'carga')
    P.cambio('L', slot_x(3, 'a'))
    P.bahia('L', slot_x(3, 'a'), 'deja', 'L3a')
    D2, s = P.cerrar(D)
    return D2, s, P


_MAN = []


# ── la marca frente a cada bahía (G paso 2) ─────────────────────────────────────────────────────────────────────
# Al terminar el giro a una bahía, el eje queda en (slot, ±0.479) mirando al rack (los dos sentidos dan lo mismo), y
# las dos cámaras del costado en (slot ∓ y_p, ∓(0.479 + x_c)): a 1.0 m del eje hacia el centro. Una marca corta
# pintada ahí (3 cm a lo largo del pasillo × 10 cm de largo) da el corrimiento a lo largo del pasillo y el rumbo. Una por
# slot: de los dos lados posibles, la que menos pisan las ruedas (ver la nota de huellas en resultados_superspeed.md).
MARCA_LX, MARCA_LY = 0.03, 0.10
SIG_MARCA_X, SIG_MARCA_TH = 0.005, math.radians(0.5)          # supuestos
_MARCAS = {}


def _ruedas_mundo(man):
    from linea import RUEDAS
    P = np.vstack([np.array(m) for m in man])
    W = []
    for _, wx_, wy_, ancho in RUEDAS:
        c, s = np.cos(P[:, 2]), np.sin(P[:, 2])
        W.append(np.c_[P[:, 0] + wx_ * c - wy_ * s, P[:, 1] + wx_ * s + wy_ * c, np.full(len(P), ancho)])
    return np.vstack(W)


def holgura_marca(W, mx, my):
    """La menor distancia (m) de una rueda (disco de max(ancho, 12 cm)) a la marca; < 0: la pisa."""
    dx = np.maximum(np.abs(W[:, 0] - mx) - MARCA_LX / 2, 0)
    dy = np.maximum(np.abs(W[:, 1] - my) - MARCA_LY / 2, 0)
    return float((np.hypot(dx, dy) - np.maximum(W[:, 2], 0.12) / 2).min())


def marcas(xc=CAMARA_X, yp=CAMARA_YP):
    """[(x, y, slot, nombre, holgura)] en el marco de linea.html, una por slot."""
    k = (xc, yp)
    if k not in _MARCAS:
        if not _MAN:
            _MAN.append(maniobras())
        man = [p for _, p in _MAN[0]]
        for lado in 'LR':                                    # y el tránsito recto por los dos carriles, los dos sentidos
            for th in (0.0, math.pi):
                man.append([(x, YCAR[lado], th) for x in np.arange(TRAMO[0], TRAMO[1], 0.02)])
        W = _ruedas_mundo(man)
        out = []
        for lado in 'LR':
            sg = 1 if lado == 'L' else -1
            y_eje = YCAR[lado] + sg * 0.13                   # donde termina el eje (receta y_c ±0.13)
            my = y_eje + sg * xc                             # la cámara, x_c hacia el centro
            slots = [(slot_x(b['n'], sl), f"{lado}{b['n']}{sl}") for b in BAHIAS for sl in 'ab']
            if lado == 'R':                                  # y las dos zonas (lado R)
                slots += [(SLOT_DESCARGA, 'descarga'), (SLOT_CARGA, 'carga')]
            for x, nom in slots:
                cand = [(holgura_marca(W, x + d, my), x + d) for d in (-yp, yp)]
                h, mx = max(cand)
                out.append((mx, my, x, nom, h))
        _MARCAS[k] = out
    return _MARCAS[k]


def cortes_franja(ys):
    """La franja de RETHINK no tiene cortes de ruedas: solo falta donde no hay rack (supuesto: el hueco y las zonas)."""
    P = LN.POSTES
    sin = [[TRAMO[0] - 1, P[0]], [P[LN.N1] + LN.POSTE, P[LN.N1 + 1]], [P[-1] + LN.POSTE, TRAMO[1] + 1]]
    return {l: [list(c) for c in sin] for l in ys}


def cortes_turno(ys=None):
    if not _MAN:
        _MAN.append(maniobras())
    return cortes_de(_MAN[0], ys)


# ── el turno por carril, con las llaves, el supervisor y fallas ───────────────────────────────────────────────
def correr_turno(odo=True, aruco=False, linea=True, lidar=False, semilla=0, sup=False, falla=None, real_dx=0.0,
                 real_dy=0.0, hasta=None, t_falla=200.0, icp=True, lay='eje', xc=CAMARA_X, yp=CAMARA_YP,
                 brazo_mal=False, marca=False, marca_dx=0.0, prot=False, prot_dx=0.0, sin_bordes=False,
                 borrada=0.0, yf=FRANJA_YF, yf_real=None, unas=None, piv=None, escala=None, marca_ventana=0.05, infla=True, unas_antes=False):
    """marca (G paso 2): lee la marca frente a la bahía al terminar el giro (layout con cámaras al costado).
    marca_dx: la marca de VERDAD pintada corrida (el control)."""
    """falla: None · 'patina' o 'patina:1.10' (a los t_falla s de plan, en tránsito, el equipo se corre 40 cm, o lo que
    diga, sin que la rueda lo mida) · 'cinta_rota' (la cinta de verdad tiene un hueco de 25 cm, en x 3.75–4.00, que el mapa no tiene) ·
    'cinta_tapada' (el primer corte de la línea R pasado x = 15 se volvió a tapar con cinta)."""
    import lidar as LD
    import supervisor as SV
    D = N.cargar()
    D2, s_acum, P = plan_turno(D)
    L_ = layout(lay, xc, yp, yf)
    ys = L_['ys']
    franja = L_.get('franja', False)
    cortes = cortes_franja(ys) if franja else cortes_turno(ys)
    mapa = LN.Linea(cortes, X0, ys=ys)
    if franja and yf_real is not None:          # el control: la franja de verdad en otro lado que la del mapa
        real_dy += yf_real - yf
    real = LN.Linea(cortes, X0, dx=real_dx, dy=real_dy, ys=ys)
    if franja and borrada > 0:                  # un tramo de franja gastado del todo, que el mapa no tiene: en la
        cr = {l: [list(c) for c in cortes[l]] for l in ys}     # línea R, en x 7.0 del turno (tránsito hacia la descarga)
        cr['R'].append([7.0 - X0, 7.0 - X0 + borrada])
        cr['R'].sort()
        real = LN.Linea(cr, X0, dx=real_dx, dy=real_dy, ys=ys)
    if falla in ('cinta_rota', 'cinta_tapada'):
        lf = L_['falla']                         # la línea que se lee en el carril R yendo a −x (el principio del turno)
        cr = {l: [list(c) for c in cortes[l]] for l in ys}
        if falla == 'cinta_rota':                # un hueco nuevo de 25 cm en el medio del tramo de cinta más largo de
            v = sorted(cr[lf])                   # esa línea entre la descarga y R7 (x 2–19 del turno). (En 'eje': 3.49–4.25)
            tr = [(v[i][1], v[i + 1][0]) for i in range(len(v) - 1) if 2.0 - X0 < v[i][1] < 19.0 - X0]
            a, b = max(tr, key=lambda t: t[1] - t[0])
            cr[lf].append([(a + b) / 2 - 0.125, (a + b) / 2 + 0.125])
            cr[lf].sort()
        else:                                    # el primer corte de esa línea pasado x = 15 del turno, tapado
            k = next(i for i, c in enumerate(cr[lf]) if c[0] > 15.0 - X0)
            cr[lf].pop(k)
        real = LN.Linea(cr, X0, dx=real_dx, dy=real_dy, ys=ys)
    brazo = [(-x_, y_) for x_, y_ in L_['cams']] if brazo_mal else None
    c = LN.CorridaLinea(D2, s_acum, odo, aruco, linea, semilla, real, mapa, L_['cams'], brazo)
    if piv is not None:                          # K §7: el error de pivote del G11 (nucleo.PIVOTE_*)
        c.planta.pivote = piv or None
        c.planta.rng_piv = np.random.default_rng(77000 + semilla)
        if infla:                                # el filtro conoce el modelo del pivote (infla P en cada giro)
            c.est.q_piv = infla if isinstance(infla, dict) else (piv or None)
    esc_antes = N.ESCALA_VEL
    if escala is not None:
        N.ESCALA_VEL = escala
    if linea and lay != 'eje':                   # el soporte de cada cámara (6 × 6 cm, supuesto) se suma a la silueta
        c.margen = N.Margen(D2, extra=np.vstack([soporte(*cam) for cam in L_.get('montaje', L_['cams'])]))
    if franja and linea:
        mapa.dy_lee = real.dy_lee = 0.25         # la cámara oblicua ve el piso de ~0.86 a 1.58 del eje (franja.py)
        c.sensor.usa_bordes = not sin_bordes
    # H: los protectores naranja al pie de cada poste, uno por poste y por lado, los lee la misma cámara oblicua
    PX = np.array(D['geo']['postes']) + LN.POSTE / 2 if (franja and prot) else None
    n_prot, n_prot_rech, prot_visto = 0, 0, {}
    if lidar:
        c.est.lidar = icp                         # icp=False: el L2 solo cuenta postes (no localiza)
        S_mapa = LD.segmentos(LD.rectangulos())
        S_real = LD.segmentos(LD.rectangulos(), dx=real_dx)
        rng_l = np.random.default_rng(1000 + semilla)
    q0 = c.planta.q
    cont = LD.Contador(D['geo']['postes'], q0[0] + LD.MONTAJE_X * math.cos(q0[2])) if lidar else None
    S = SV.Supervisor(mapa if linea else None, D['geo']['postes'] if lidar else None,
                      vigila=((4, 5, 6) if sin_bordes else (2, 3, 4, 5, 6)) if franja else (1, 2, 3, 4, 5)) if sup else None
    if S is not None:
        orig = c.ejec.mando

        def mando(*a, **k):
            v, d, r = orig(*a, **k)
            return (0.0 if S.perdido else v), d, r
        c.ejec.mando = mando
    # (K §7: con la cámara oblicua de F el punto que lee está a d del eje, no a y_p)
    MK = np.array([(m[0] + X0, m[1]) for m in marcas(xc, L_['cams'][0][1] if franja else yp)]) if marca else None
    leida, n_marca, n_marca_rech, pisadas = {}, 0, 0, 0
    T = hasta or c.plan.T_FIN
    lleg, e_est, m_min, ant, k = [], 0.0, 9.0, None, 0
    hecho_falla, t_f, s_f, s_tot = False, None, None, 0.0
    lleg_desp, seg = [], {'+': [], '-': []}
    n_no_visto = n_corrige_rumbo = 0
    # K §7: lo que queda después del giro, quién lo corrige, el desplazador, la punta, y la salida
    pos_giro, salidas, abiertas, n_desp = [], [], [], 0
    e_giro = None
    choques_et = {}
    giros_m, m_blk, et_blk = [], 9.0, None                    # el margen mínimo de cada giro (GIRO/DESGIRA/VUELTA)
    rng_a = np.random.default_rng(31000 + semilla)
    n_antes = 0
    rng_u = np.random.default_rng(9000 + semilla)
    while not c.ejec.fin and c.t < 3 * T and c.ejec.S_t() < T:
        q_ant = c.planta.q
        r = c.paso()
        k += 1
        s_tot += math.hypot(c.planta.q[0] - q_ant[0], c.planta.q[1] - q_ant[1])
        if falla and falla.startswith('patina') and not hecho_falla and c.ejec.S_t() > t_falla \
                and r['etapa'] == 'TRANSITO' and abs(c.planta.v) > 0.5:
            x, y, th = c.planta.q
            salto = float(falla.split(':')[1]) if ':' in falla else 0.40
            c.planta.q = (x + salto * math.copysign(1, c.planta.v) * math.cos(th), y, th)
            hecho_falla, t_f, s_f = True, c.t, s_tot
        if falla in ('cinta_rota', 'cinta_tapada') and t_f is None:
            t_f, s_f = 0.0, 0.0
        if aruco and k % 5 == 0:
            for nom, mid, z, R in N.aruco_geometrico(c.planta.q, c.M, c.cams, c.rng):
                c.est.marca(z, R)
        if MK is not None and k % 5 == 0:
            q = c.planta.q
            if abs(math.cos(q[2])) < math.sin(math.radians(5)) and abs(c.planta.v) < 0.02:
                for ci, cam in enumerate(L_['cams']):
                    p = LN.punto(q, cam)
                    d = np.abs(MK[:, 0] + marca_dx - p[0]) + 0 * MK[:, 1]
                    j = int(np.argmin(d + 10 * (np.abs(MK[:, 1] - p[1]) > MARCA_LY / 2)))
                    if d[j] < marca_ventana and abs(MK[j, 1] - p[1]) < MARCA_LY / 2 and c.t - leida.get(j, -99) > 10:
                        leida[j] = c.t
                        e = c.est.ekf.x
                        xcf, ypf = (brazo or L_['cams'])[ci]
                        cs, sn = math.cos(e[2]), math.sin(e[2])
                        dxo = (MK[j, 0] + marca_dx) - p[0] + SIG_MARCA_X * c.rng.standard_normal()
                        z = np.array([MK[j, 0] - dxo, q[2] + SIG_MARCA_TH * c.rng.standard_normal()])
                        h = np.array([e[0] + xcf * cs - ypf * sn, e[2]])
                        H = [[1, 0, -xcf * sn - ypf * cs, 0, 0], [0, 0, 1, 0, 0]]
                        ok = c.est.ekf.update_no_lineal(z, h, H, np.diag([SIG_MARCA_X, SIG_MARCA_TH]) ** 2, angulo=(1,))
                        n_marca += 1
                        n_marca_rech += not ok
                        break
        if PX is not None and k % 5 == 0 and c.sensor.lect is not None and abs(math.cos(c.planta.q[2])) > 0.985:
            q = c.planta.q
            ci = c.sensor.cam
            p = LN.punto(q, L_['cams'][ci])
            lado = 'L' if p[1] > 0 else 'R'
            if not (lado == 'R' and (p[0] < 3.07 or p[0] > 38.08)):     # (en las zonas no hay rack)
                d = PX + prot_dx - p[0]
                j = int(np.argmin(np.abs(d)))
                if abs(d[j]) < 0.10 and c.t - prot_visto.get((lado, j), -99) > 5:   # ~en el centro de la imagen
                    prot_visto[(lado, j)] = c.t
                    e = c.est.ekf.x
                    xcf, ypf = (brazo or L_['cams'])[ci]
                    cs, sn = math.cos(e[2]), math.sin(e[2])
                    px_cree = e[0] + xcf * cs - ypf * sn
                    dxo = d[j] + 0.01 * c.rng.standard_normal()          # σ 1 cm, SUPUESTO
                    jm = int(np.argmin(np.abs(PX - (px_cree + dxo))))   # se asocia con el del mapa más cerca
                    if abs(PX[jm] - (px_cree + dxo)) < 0.5:
                        ok = c.est.ekf.update_no_lineal([PX[jm] - dxo], [px_cree], [[1, 0, -xcf * sn - ypf * cs, 0, 0]],
                                                        [[0.01 ** 2]])
                        n_prot += 1
                        n_prot_rech += not ok
                        if S is not None:
                            S.protector(c.t, ok, PX[jm])
        if lidar and k % 5 == 0:
            q = c.planta.q
            scan = LD.escanear(q, S_real, rng_l, cargado=r['c'])
            cont.paso(scan, c.est.pose[2])
            res = LD.icp(scan, c.est.pose, S_mapa) if icp else None
            if res is not None:
                c.est.ekf.update_aruco(res[0], res[1])
            if S is not None:
                S.conteo(c.t, cont, c.est.pose)
        if S is not None:
            S.linea(c.t, c.sensor, c.est.pose, r['etapa'], c.ds) if c.sensor else S.linea(c.t, _Nada, c.est.pose, r['etapa'], c.ds)
            if S.perdido and S.t is not None and c.t > S.t + 3.0:
                break
        q, e = c.planta.q, c.est.pose
        e_est = max(e_est, math.hypot(q[0] - e[0], q[1] - e[1]))
        if r['etapa'] == 'APROXIMA' and ant != 'APROXIMA':
            # terminó el giro a la bahía: r es dónde tenía que quedar el eje. lat = a lo largo del pasillo (lo que corrige
            # el desplazador), prof = hacia la bahía; real − plan y real − lo que cree, en el marco de la bahía
            cr_, sr_ = math.cos(r['th']), math.sin(r['th'])
            def _lp(ax, ay):
                return -sr_ * ax + cr_ * ay, cr_ * ax + sr_ * ay
            e_giro = dict(real=_lp(q[0] - r['x'], q[1] - r['y']), cree=_lp(q[0] - e[0], q[1] - e[1]),
                          rumbo=math.degrees(envolver(q[2] - r['th'])), rumbo_cree=math.degrees(envolver(q[2] - e[2])),
                          marcas0=n_marca)
            if unas and unas_antes and rng_a.random() <= unas.get('p_ve', 1.0):
                # K §7: la cámara de las uñas mide la bahía al TERMINAR EL GIRO (la punta a ~10 cm de la cara, antes de
                # APROXIMA): da la pose del equipo respecto del hueco (lado, distancia, rumbo), y como la bahía está en
                # el mapa, es una medición de pose para el EKF. Con eso el arrime de APROXIMA fija la profundidad y el
                # RETROCEDE vuelve al punto planeado del giro de salida. σ de I: 0.1 cm de lado, 0.4 de distancia, 0.2°
                sl, sp, st = unas['s_lat'], 0.004, math.radians(unas['s_rumbo'])
                cr_, sr_ = math.cos(r['th']), math.sin(r['th'])
                gl, gp, gt = rng_a.standard_normal(3)
                z = np.array([q[0] + cr_ * sp * gp - sr_ * sl * gl, q[1] + sr_ * sp * gp + cr_ * sl * gl, q[2] + st * gt])
                Rl = np.array([[cr_, -sr_], [sr_, cr_]]) @ np.diag([sp ** 2, sl ** 2]) @ np.array([[cr_, sr_], [-sr_, cr_]])
                R3 = np.zeros((3, 3)); R3[:2, :2] = Rl; R3[2, 2] = st ** 2
                ok = c.est.ekf.update_aruco(z, R3)
                n_antes += 1
                e_giro['antes_ok'] = ok
        if ant == 'DESGIRA' and r['etapa'] != 'DESGIRA' and not any(s_tot - a_['s0'] < 0.5 for a_ in abiertas):
            abiertas.append(dict(s0=s_tot, e0=(q[0] - e[0], q[1] - e[1]), lat=None, tot=None, x0=q[0]))
        for a_ in abiertas:
            ex_, ey_ = abs(q[0] - e[0]), abs(q[1] - e[1])
            ds_ = s_tot - a_['s0']
            if ey_ >= 0.01:
                a_['lat'] = None
            elif a_['lat'] is None:
                a_['lat'] = ds_
            if math.hypot(ex_, ey_) >= 0.02:
                a_['tot'] = None
            elif a_['tot'] is None:
                a_['tot'] = ds_
            if ds_ > 12.0 or (r['etapa'] == 'GIRO' and ds_ > 0.5):      # cerrada: hasta el próximo giro o 12 m
                a_['fin'] = ds_
        for a_ in [a_ for a_ in abiertas if 'fin' in a_]:
            salidas.append(a_)
            abiertas.remove(a_)
        if r['etapa'] == 'TRANSITO' and abs(c.planta.v) > 0.2:      # G paso 7: cree vs real de lado, por sentido
            seg['+' if c.planta.v > 0 else '-'].append(abs(q[1] - e[1]))   # + : uñas adelante · − : culo adelante
        if k % 5 == 0:
            m_ = c.margen(q, r['c'], 'APROXIMA' if r['etapa'] == 'ELEVA' else r['etapa'])
            m_min = min(m_min, m_[0])
            if r['etapa'] in N.GIROS:
                if et_blk != r['etapa']:
                    if et_blk is not None:
                        giros_m.append((et_blk, m_blk))
                    et_blk, m_blk = r['etapa'], 9.0
                m_blk = min(m_blk, m_[0])
            elif et_blk is not None and r['etapa'] not in ('RUEDA',):
                giros_m.append((et_blk, m_blk))
                et_blk, m_blk = None, 9.0
            if m_[0] < 0:                                             # K §7: dónde choca
                choques_et[r['etapa']] = min(choques_et.get(r['etapa'], 9.0), m_[0])
        if r['etapa'] == 'EXTIENDE' and ant != 'EXTIENDE' and e_giro is not None:
            cr, sr = math.cos(r['th']), math.sin(r['th'])
            ex_, ey_ = q[0] - r['x'], q[1] - r['y']
            lat_v = -sr * ex_ + cr * ey_
            prof_v = cr * ex_ + sr * ey_                              # + = más adentro de lo planeado
            if True:                                                  # K §7: antes de la cámara de las uñas
                tip = (q[0] + 0.981 * math.cos(q[2]), q[1] + 0.981 * math.sin(q[2]))
                cara = D['geo']['PASILLO'] / 2 + 0.06                 # la cara del cubo en el rack (retranqueo 6 cm)
                e = c.est.pose
                cree_ext = (-sr * (q[0] - e[0]) + cr * (q[1] - e[1]), cr * (q[0] - e[0]) + sr * (q[1] - e[1]))
                pos_giro.append(dict(e_giro, lat_ext=lat_v, prof_ext=prof_v, cree_ext=cree_ext, toma=not r['c'],
                                     marca=n_marca > e_giro['marcas0'], punta_cara=abs(tip[1]) - cara,
                                     rumbo_ext=math.degrees(envolver(q[2] - r['th']))))
                e_giro = None
                if abs(lat_v) > N.DESPLAZADOR:
                    n_desp += 1
        if r['etapa'] == 'EXTIENDE' and ant != 'EXTIENDE' and unas is not None:
            # I paso 4: la cámara de las uñas, antes de extender (la punta a 3 cm de la cara). Mide el hueco respecto de
            # las uñas: el desplazador corrige el lateral y, si el rumbo pasa de ±1°, el equipo gira sobre el eje de carga
            # antes de extender. Si no ve el par: HUECO_NO_VISTO, no extiende (se cuenta y no es llegada)
            cr, sr = math.cos(r['th']), math.sin(r['th'])
            ex_, ey_ = q[0] - r['x'], q[1] - r['y']
            lat_v = -sr * ex_ + cr * ey_                              # + = el equipo a la izquierda del hueco
            if rng_u.random() > unas.get('p_ve', 1.0):
                n_no_visto += 1
                ant = r['etapa']
                continue
            c.ejec.desplazador = max(-N.DESPLAZADOR, min(N.DESPLAZADOR, -(lat_v + unas['s_lat'] * rng_u.standard_normal())))
            e_rb = envolver(q[2] - r['th'])
            if abs(math.degrees(e_rb + math.radians(unas['s_rumbo']) * rng_u.standard_normal())) > 1.0:
                th_n = r['th'] + math.radians(unas['s_rumbo']) * rng_u.standard_normal()
                c.planta.q = (q[0], q[1], th_n)
                n_corrige_rumbo += 1
            q = c.planta.q
        if r['etapa'] == 'EXTIENDE' and ant != 'EXTIENDE':
            ll = c.llegada(r) + (abs(math.degrees(envolver(e[2] - q[2]))),)
            lleg.append(ll)
            if t_f is not None and c.t > t_f:
                lleg_desp.append(ll)
        ant = r['etapa']
    N.ESCALA_VEL = esc_antes
    if et_blk is not None:
        giros_m.append((et_blk, m_blk))
    out = dict(giros_m=giros_m, n_antes=n_antes, choques_et=choques_et, pos_giro=pos_giro, salidas=salidas + abiertas, n_desp=n_desp,
               pivotes=list(c.planta.pivotes) if hasattr(c.planta, 'pivotes') else [], no_visto=n_no_visto, corrige_rumbo=n_corrige_rumbo, lleg=lleg, lleg_desp=lleg_desp, e_est=e_est, m_min=m_min, t=c.t, fin=c.ejec.fin or c.ejec.S_t() >= T - 1e-6,
               t_falla=t_f,
               perdido=None if S is None else (S.estado, S.razon, S.t), s_falla=s_f, s_tot=s_tot,
               bordes=getattr(c.sensor, 'n_bordes', 0), bordes_rech=getattr(c.sensor, 'n_bordes_rechazados', 0),
               marcas=n_marca + n_prot, marcas_rech=n_marca_rech + n_prot_rech,
               seg={k_: np.array(v_) for k_, v_ in seg.items()},
               sin_asociar=getattr(c.sensor, 'n_sin_asociar', 0))
    if S is not None and S.perdido:
        out['s_hasta_parar'] = s_tot - (s_f or 0.0)
    return out


class _Nada:
    lect, evento = None, None


def _uno(args):
    nombre, kw = args
    return nombre, kw.get('semilla', 0), correr_turno(**kw)


def tabla(casos, semillas=(0, 1, 2), extra=None):
    from multiprocessing import Pool
    trabajos = [(n, dict(dict(extra or {}, **kw), semilla=s)) for n, kw in casos for s in semillas]
    with Pool(min(len(trabajos), max(1, os.cpu_count() - 2))) as pool:
        res = pool.map(_uno, trabajos)
    filas = []
    for n, kw in casos:
        rs = [r for nn, _, r in res if nn == n]
        L = np.array(sum((r['lleg'] for r in rs), [])).reshape(-1, 4)
        f = dict(nombre=n, n=len(L), fuera=int((L[:, 0] > N.REQ_LAT).sum()) if len(L) else 0,
                 lat_max=100 * L[:, 0].max() if len(L) else float('nan'),
                 lat_med=100 * np.median(L[:, 0]) if len(L) else float('nan'),
                 punta_max=100 * L[:, 1].max() if len(L) else float('nan'),
                 rumbo_cree=L[:, 3].max() if len(L) else float('nan'),
                 rumbo=L[:, 2].max() if len(L) else float('nan'),
                 marcas=np.mean([r['marcas'] for r in rs]), marcas_rech=sum(r['marcas_rech'] for r in rs),
                 cree_max=100 * max(r['e_est'] for r in rs), margen=100 * min(r['m_min'] for r in rs),
                 completos=sum(r['fin'] for r in rs), perdidos=[r['perdido'] for r in rs],
                 bordes=np.mean([r['bordes'] for r in rs]), bordes_rech=sum(r['bordes_rech'] for r in rs),
                 sin_asociar=sum(r['sin_asociar'] for r in rs), crudo=rs,
                 no_visto=sum(r.get('no_visto', 0) for r in rs), corrige_rumbo=sum(r.get('corrige_rumbo', 0) for r in rs))
        filas.append(f)
        print(f"  {n:46s} llegadas {f['n']:2d} · fuera de ±4.5 {f['fuera']} · uñas máx {f['lat_max']:5.1f} cm (mediana "
              f"{f['lat_med']:.1f}) · punta máx {f['punta_max']:5.1f} · cree vs real máx {f['cree_max']:6.1f} cm · "
              f"margen mín {f['margen']:6.1f} cm · turnos completos {f['completos']}/{len(rs)} · bordes por turno "
              f"{f['bordes']:.0f} (rechazados {f['bordes_rech']}, sin asociar {f['sin_asociar']}) · rumbo al llegar máx "
              f"{f['rumbo']:.2f}° (lo que cree vs real {f['rumbo_cree']:.2f}°)"
              + (f" · marcas leídas por turno {f['marcas']:.0f} (rechazadas {f['marcas_rech']})" if f['marcas'] else '')
              + (f" · cámara de uñas: HUECO_NO_VISTO {f['no_visto']}, corrigió rumbo {f['corrige_rumbo']}"
                 if f['no_visto'] or f['corrige_rumbo'] else '')
              + ''.join(f" · tránsito {nom_}: cree vs real de lado p95 {100 * np.percentile(v_, 95):.2f} / máx "
                        f"{100 * v_.max():.2f} cm" for k_, nom_ in (('+', 'uñas adelante'), ('-', 'culo adelante'))
                        for v_ in [np.concatenate([r['seg'][k_] for r in rs])] if len(v_)),
              flush=True)
        for r in rs:
            if r['perdido'] and r['perdido'][0] == 'PERDIDO':
                tf = r['t_falla']
                extra = '' if tf is None else (f" · {r['perdido'][2] - tf:.1f} s y {100 * r.get('s_hasta_parar', 0):.0f} cm "
                                                f"después de la falla")
                print(f"      PERDIDO a los {r['perdido'][2]:.1f} s: {r['perdido'][1]}{extra} · llegadas después de la "
                      f"falla: {len(r['lleg_desp'])}")
            elif r['t_falla'] is not None and r['t_falla'] > 0 or (r['t_falla'] == 0.0):
                ld = np.array(r['lleg_desp']).reshape(-1, 4)
                print(f"      sin PERDIDO · llegadas después de la falla: {len(ld)}, uñas máx "
                      f"{100 * ld[:, 0].max() if len(ld) else float('nan'):.1f} cm, punta máx "
                      f"{100 * ld[:, 1].max() if len(ld) else float('nan'):.1f} cm")
    return filas


if __name__ == '__main__':
    LAY = sys.argv[sys.argv.index('--lay') + 1] if '--lay' in sys.argv else 'eje'
    # G paso 7: --xc fija x_c (la columna fija del bastidor, −0.25 a −0.65; la batería ocupa ~−0.71 a −1.25)
    XC = float(sys.argv[sys.argv.index('--xc') + 1]) if '--xc' in sys.argv else CAMARA_X
    EXTRA = dict(lay=LAY, xc=XC)
    if '--layouts' in sys.argv:
        for lay in ('eje', 'A', 'B', 'C'):
            for yp in ((CAMARA_YP, 0.70) if lay != 'eje' else (0.0,)):
                L_ = layout(lay, yp=yp)
                resumen(cortes_turno(L_['ys']), f'{lay} y_p {yp:.2f}', L_['ys'])
    elif '--cortes' in sys.argv:
        c_html = LN.calcular_cortes()
        resumen(c_html, 'regla de linea.html (θ = 0, dos zonas)')
        # (mundo/linea_html.json lo escribe linea.py: uno solo escribe cada archivo)
        L_ = layout(LAY)
        c = cortes_turno(L_['ys'])
        resumen(c, f'turno, layout {LAY} (los dos sentidos, VUELTA, zona del hueco)', L_['ys'])
        escribir(c, SALIDA, f'las maniobras del turno por carril, en los dos sentidos; layout {LAY} '
                            f'(cámaras {L_["cams"]})', L_['ys'])
        print('→', SALIDA)
    elif '--prueba' in sys.argv:
        print('el turno por carril (3 semillas): las llaves', flush=True)
        tabla([('solo odometría', dict(odo=True, linea=False)),
               ('odometría + ArUco', dict(odo=True, aruco=True, linea=False)),
               ('odometría + línea', dict(odo=True, linea=True)),
               ('odometría + LiDAR', dict(odo=True, linea=False, lidar=True)),
               ('odometría + línea + LiDAR', dict(odo=True, linea=True, lidar=True)),
               ('odometría + línea + LiDAR + ArUco', dict(odo=True, aruco=True, linea=True, lidar=True)),
               ('CONTROL línea 5 cm de lado (odo + línea)', dict(odo=True, linea=True, real_dy=0.05)),
               ('CONTROL cortes 5 cm a lo largo (odo + línea)', dict(odo=True, linea=True, real_dx=0.05))]
              + ([('CONTROL brazo de palanca al revés (odo + línea)', dict(odo=True, linea=True, brazo_mal=True))]
                 if LAY != 'eje' else [])
              + ([('odometría + línea + marca', dict(odo=True, linea=True, marca=True)),
                  ('CONTROL marca corrida 5 cm (odo + línea + marca)', dict(odo=True, linea=True, marca=True,
                                                                         marca_dx=0.05))]
                 if '--marca' in sys.argv else []), extra=EXTRA)
    elif '--perdido' in sys.argv:
        print('PERDIDO: sin falla (no tiene que saltar) y con fallas (tiene que parar)', flush=True)
        tabla([('sin falla, odo + línea + supervisor', dict(linea=True, sup=True)),
               ('sin falla, odo + línea + LiDAR + supervisor', dict(linea=True, lidar=True, sup=True)),
               ('sin falla, odo + L2 SOLO CONTANDO + supervisor', dict(linea=False, lidar=True, icp=False, sup=True)),
               ('PATINA 40 cm, odo + línea, SIN supervisor', dict(linea=True, falla='patina')),
               ('PATINA 40 cm, odo + línea + supervisor', dict(linea=True, sup=True, falla='patina')),
               ('PATINA 40 cm, odo + LiDAR + supervisor', dict(linea=False, lidar=True, sup=True, falla='patina')),
               ('PATINA 1.10 m (alias IBC), odo + LiDAR + supervisor', dict(linea=False, lidar=True, sup=True,
                                                                          falla='patina:1.10')),
               ('PATINA 2.47 m (un poste), odo + LiDAR, SIN supervisor', dict(linea=False, lidar=True,
                                                                             falla='patina:2.47')),
               ('PATINA 2.47 m (un poste), odo + LiDAR + supervisor', dict(linea=False, lidar=True, sup=True,
                                                                           falla='patina:2.47')),
               ('CINTA ROTA, odo + línea + supervisor', dict(linea=True, sup=True, falla='cinta_rota')),
               ('CINTA TAPADA, odo + línea + supervisor', dict(linea=True, sup=True, falla='cinta_tapada'))],
              extra=EXTRA)
    elif '--plan' in sys.argv:
        D2, s, P = plan_turno(N.cargar())
        print(' · '.join(P.eventos))
        print(f"{len(D2['S'])} filas, {s[-1]:.1f} m de rueda, {D2['S'][-1][0]:.0f} s de plan (el turno de sim_datos.json: "
              f"{N.cargar()['S'][-1][0]:.0f} s)")
    else:
        print(__doc__)
