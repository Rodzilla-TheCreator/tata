#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · linea.py — la línea de carril con cortes en el turno de nucleo.py (06-dic-2026, Claude local de superspeed).

    python3 sim-gazebo/linea.py --cortes      # calcula los cortes (la regla de sim/linea.html) y escribe mundo/linea_html.json
    python3 sim-gazebo/linea.py --prueba      # el recorrido por un carril con entradas a 4 bahías, con las llaves

QUÉ ES. Lo de sim/linea.html dentro de la simulación del turno: dos líneas de carril a ±0.349 m del centro (donde la
receta del pasillo arranca el giro), cinta de 5 cm, cortadas donde pasa una rueda en alguna maniobra (cada bahía a/b de
los dos lados, y los cambios de carril en las dos zonas). Marco de sim/sim_datos.json: x = x_linea.html + X0 (3.07).

EL SENSOR (en el medio del eje de carga, la pose del EKF):
  · si está a < 8 cm de su línea, con el rumbo a < 30° de ella y fuera de un corte, da el DESVÍO LATERAL (σ 3 mm) y el
    RUMBO respecto de la línea (σ 1°, SUPUESTO: una cámara mirando al piso ve ~20 cm de cinta; 3 mm en 20 cm ≈ 1°). 10 Hz.
  · al cruzar un borde de corte estando en su línea, da una MARCA DE X CONOCIDA (σ 1 cm). Se asocia con el borde del mapa
    del mismo tipo (entra al corte / sale del corte) más cercano a lo que cree; si no hay uno a < 30 cm, no se usa (la
    máquina de estados de sim/linea.html diría PERDIDO). La x del borde se lleva a la pose de este paso con lo que el
    equipo avanzó desde el cruce (< 2 cm a 1 m/s y 50 Hz: es lo que haría un sensor rápido con su marca de tiempo).
  Las dos entran al EKF con ekf.update_lineal (percepcion/prueba_ekf_linea.py, con controles).

EL RECORRIDO. El turno de sim/sim_datos.json viaja por el carril central: la línea ahí no sirve. Esto es la «prueba
simple» del encargo: ida por el carril L con entradas (la receta: rueda −96.6°, W 90°, 7 cm) a 4 bahías del lado L, y
vuelta en reversa al arranque. El mismo recorrido con: solo odometría · odometría + ArUco · odometría + línea ·
odometría + línea + ArUco. Controles: la línea de verdad corrida 5 cm de lado, o los cortes corridos 5 cm a lo largo,
respecto de donde el mapa los cree: el error tiene que crecer ~5 cm.
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import nucleo as N                                             # noqa: E402
from nucleo import DT, REQ_LAT                                 # noqa: E402
from odometria import E, WB                                    # noqa: E402
from ekf import envolver                                       # noqa: E402

RAD = math.radians
SALIDA = os.path.join(AQUI, 'mundo', 'linea_html.json')     # (mundo/linea.json es la del turno: turno_carril.py)

# ── el pasillo B en el marco de sim/linea.html (primer poste en x = 0) ──────────────────────────────────────────
MEDIA, POSTE, PASO, BAHIA, N1, HUECO, N2, FONDO = 1.50, 0.12, 2.47, 2.35, 7, 2.66, 6, 3.05
POSTES = [k * PASO for k in range(N1 + 1)]
X2 = N1 * PASO + POSTE + HUECO
POSTES += [X2 + k * PASO for k in range(N2 + 1)]
BAHIAS = [dict(n=i + 1, x0=POSTES[i] + POSTE, x1=POSTES[i + 1]) for i in range(N1)]
BAHIAS += [dict(n=N1 + 1 + j, x0=POSTES[N1 + 1 + j] + POSTE, x1=POSTES[N1 + 2 + j]) for j in range(N2)]
LARGO = POSTES[-1] + POSTE
HX = (POSTES[N1] + POSTE, POSTES[N1 + 1])
CINTA, MARGEN = 0.05, 0.02
RUEDAS = [('motriz', -WB, E, 0.14), ('apoyo', -WB, -E, 0.10), ('carga izq.', 0.0, 0.5945, 0.08),
          ('carga der.', 0.0, -0.5945, 0.08)]
DELTA = {'L': -96.6, 'R': 74.9}
PASO_S = 0.01

# el sensor
SENSOR_DY, SENSOR_COS = 0.08, math.cos(RAD(30))
SIG_LAT, SIG_TH, SIG_X = 0.003, RAD(1.0), 0.01
VENTANA_CORTE = 0.30


def slot_x(n, s):
    b, hol = BAHIAS[n - 1], (BAHIA - 2) / 3
    return b['x0'] + hol + 0.5 if s == 'a' else b['x0'] + 2 * hol + 1.5


def paso(p, ds, d):
    dth = -(ds / WB) * math.sin(d)
    dse = ds * (math.cos(d) - (E / WB) * math.sin(d))
    tm = p[2] + dth / 2
    return (p[0] + dse * math.cos(tm), p[1] + dse * math.sin(tm), p[2] + dth)


def tramo(p0, t):
    """t: dict(d=°, sen=±1, s=m | giro=°). Devuelve las poses cada 1 cm de rueda (como sim/linea.html)."""
    d, h = RAD(t['d']), PASO_S * t['sen']
    p, s, g, out = tuple(p0), 0.0, 0.0, []
    while True:
        if 's' in t and s >= t['s'] - 1e-9:
            break
        if 'giro' in t and g >= RAD(t['giro']) - 1e-9:
            break
        hh = h
        if 's' in t and s + abs(h) > t['s']:
            hh = (t['s'] - s) * t['sen']
        if 'giro' in t:
            dg = abs(hh / WB * math.sin(d))
            if g + dg > RAD(t['giro']):
                hh *= (RAD(t['giro']) - g) / dg
        p = paso(p, hh, d)
        s += abs(hh)
        g += abs(hh / WB * math.sin(d))
        out.append(p)
    return out


def correr(p0, ts):
    p, todas = tuple(p0), []
    for t in ts:
        r = tramo(p, t)
        if r:
            todas += r
            p = r[-1]
    return todas, p


def entra(lado):
    return [dict(d=DELTA[lado], sen=1, giro=90), dict(d=0, sen=1, s=0.07)]


REL = {l: correr((0, 0, 0), entra(l))[1] for l in 'LR'}
YCAR = {'L': (MEDIA + 0.03 - 0.981) - REL['L'][1], 'R': -(MEDIA + 0.03 - 0.981) - REL['R'][1]}


def x_giro(n, s, lado):
    return slot_x(n, s) - REL[lado][0]


def cambio(de, a, sen, ds):
    dy = YCAR[a] - YCAR[de]
    best = None
    for sg in (1, -1):
        def f(phi):
            return correr((0, 0, 0), [dict(d=sg * ds, sen=sen, giro=phi), dict(d=-sg * ds, sen=sen, giro=phi)])[1][1]
        if np.sign(f(10)) != np.sign(dy):
            continue
        lo, hi = 0.5, 80.0
        for _ in range(40):
            m = (lo + hi) / 2
            if abs(f(m)) < abs(dy):
                lo = m
            else:
                hi = m
        best = (sg, (lo + hi) / 2)
    sg, phi = best
    return [dict(d=sg * ds, sen=sen, giro=phi), dict(d=-sg * ds, sen=sen, giro=phi)]


def zonas():
    return [(-2.6, 'entrada'), ((HX[0] + HX[1]) / 2, 'hueco')]


def a_mundo(p, q):
    c, s = math.cos(p[2]), math.sin(p[2])
    return p[0] + q[0] * c - q[1] * s, p[1] + q[0] * s + q[1] * c


def calcular_cortes(ds_cambio=30.0):
    """Los cortes de cada línea, en el marco de sim/linea.html: {L: [[x0, x1], ...], R: ...}."""
    man = []
    for lado in 'LR':
        for b in BAHIAS:
            for s in 'ab':
                x0 = x_giro(b['n'], s, lado)
                man.append(correr((x0, YCAR[lado], 0.0), entra(lado))[0])
    for zx, _ in zonas():
        for de, a in (('L', 'R'), ('R', 'L')):
            for sen in (1, -1):
                ts = cambio(de, a, sen, ds_cambio)
                rel = correr((0, 0, 0), ts)[1]
                man.append(correr((zx - rel[0] / 2, YCAR[de], 0.0), ts)[0])
    cortes = {'L': [], 'R': []}
    for poses in man:
        P = np.array(poses)
        for _, wx_, wy_, ancho in RUEDAS:
            c, s = np.cos(P[:, 2]), np.sin(P[:, 2])
            wx = P[:, 0] + wx_ * c - wy_ * s
            wy = P[:, 1] + wx_ * s + wy_ * c
            rad = ancho / 2 + CINTA / 2 + MARGEN
            for l in 'LR':
                m = np.abs(wy - YCAR[l]) < rad
                cortes[l] += [[x - rad, x + rad] for x in wx[m]]
    for l in 'LR':
        v, u = sorted(cortes[l]), []
        for c in v:
            if u and c[0] <= u[-1][1] + 0.01:
                u[-1][1] = max(u[-1][1], c[1])
            else:
                u.append(list(c))
        cortes[l] = u
    return cortes


def escribir_json(cortes, X0):
    tramo_x = (-4.5, LARGO + FONDO - 0.3)
    out = dict(generado='sim-gazebo/linea.py (06-dic-2026), la regla de sim/linea.html', marco='sim/sim_datos.json (x = x_linea + X0)',
               X0=X0, cinta=CINTA, margen=MARGEN, x_desde=tramo_x[0] + X0, x_hasta=tramo_x[1] + X0,
               lineas={l: dict(y=round(YCAR[l], 4), cortes=[[round(a + X0, 4), round(b + X0, 4)] for a, b in cortes[l]])
                       for l in 'LR'})
    with open(SALIDA, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    return out


def resumen_cortes(cortes):
    tramo_x = (-4.5, LARGO + FONDO - 0.3)
    largo = tramo_x[1] - tramo_x[0]
    for l in 'LR':
        cs = cortes[l]
        perd = sum(min(b, tramo_x[1]) - max(a, tramo_x[0]) for a, b in cs)
        anchos = [b - a for a, b in cs]
        print(f"  línea {l}: y = {YCAR[l]:+.3f} · {len(cs)} cortes, ancho mediana {100 * np.median(anchos):.0f} cm "
              f"(máx {100 * max(anchos):.0f}) · se pierde el {100 * perd / largo:.0f} % de {largo:.1f} m")


# ── la línea en el mundo: la del mapa y la de verdad (pueden diferir: los controles) ─────────────────────────
class Linea:
    def __init__(self, cortes, X0, dy=0.0, dx=0.0, ys=None):
        """ys: {nombre: y} de cada línea (por omisión las dos de linea.html, YCAR). (06-dic, noche: la cámara al
        costado usa otras líneas, ver turno_carril.LAYOUTS.)"""
        ys = ys or YCAR
        self.dy_lee = SENSOR_DY              # (H, 07-dic) la cámara oblicua de la franja ve ±25 cm de lado
        self.y = {l: ys[l] + dy for l in ys}
        self.c = {l: np.array(cortes[l]).reshape(-1, 2) + X0 + dx for l in ys}

    def lee(self, x, y, th):
        """(línea, desvío, en_corte) si el punto que lee el sensor está sobre alguna línea; None si no."""
        if abs(math.cos(th)) < SENSOR_COS:
            return None
        for l in self.y:
            dy = y - self.y[l]
            if abs(dy) < self.dy_lee:
                c = self.c[l]
                en = bool(((x >= c[:, 0]) & (x <= c[:, 1])).any())
                return l, dy, en
        return None

    def bordes(self, l, tipo):
        """tipo 'ini': donde empieza un corte (el hueco está a x mayor); 'fin': donde termina."""
        return self.c[l][:, 0] if tipo == 'ini' else self.c[l][:, 1]

    def borde_entre(self, l, x0, x1):
        """El borde de corte de la línea l que está entre x0 y x1 (el que cruzó el sensor)."""
        lo, hi = min(x0, x1), max(x0, x1)
        for col in (0, 1):
            b = self.c[l][:, col]
            m = (b >= lo) & (b <= hi)
            if m.any():
                return float(b[m][0])
        return None


def punto(q, cam):
    """El punto del piso que lee una cámara (x_c, y_p) del marco del equipo, en el mundo."""
    xc, yp = cam
    c, s = math.cos(q[2]), math.sin(q[2])
    return q[0] + xc * c - yp * s, q[1] + xc * s + yp * c


class SensorLinea:
    """Lee la línea de VERDAD, mide con el MAPA. Lleva la cuenta de lo que pasó.
    camaras: los puntos del piso que lee cada cámara, (x_c, y_p) en el marco del equipo. (0, 0) es el sensor del medio
    del eje de carga de antes; (06-dic, noche) la cámara al costado lee lejos del eje y su medición depende del rumbo
    (brazo de palanca): ekf.update_no_lineal. brazo_filtro: lo que el FILTRO cree del brazo (el control lo pone mal)."""

    def __init__(self, real, mapa, rng, camaras=((0.0, 0.0),), brazo_filtro=None):
        self.real, self.mapa, self.rng = real, mapa, rng
        self.camaras = [tuple(c) for c in camaras]
        self.brazo = [tuple(c) for c in (brazo_filtro or camaras)]
        self.ant = None
        self.usa_bordes = True               # (H) False: la franja sin nada longitudinal (ni sus puntas)
        self.n_lat = self.n_bordes = self.n_sin_asociar = self.n_rechazos = 0
        self.lect, self.evento, self.cam = None, None, None

    def puntos_cree(self, pose):
        return [punto(pose, c) for c in self.brazo]

    def paso(self, q, q_ant, ekf, lateral=True):
        lect, cam = None, None
        for i, c in enumerate(self.camaras):
            p = punto(q, c)
            lect = self.real.lee(p[0], p[1], q[2])
            if lect is not None:
                cam = i
                break
        x, y, th = ekf.x[0], ekf.x[1], ekf.x[2]
        cs, sn = math.cos(th), math.sin(th)
        if lect is not None:
            xc, yp = self.brazo[cam]
            p_real = punto(q, self.camaras[cam])
            if lateral and not lect[2]:
                l, dy, _ = lect
                th_l = 0.0 if math.cos(q[2]) > 0 else math.pi
                z = np.array([self.mapa.y[l] + dy + SIG_LAT * self.rng.standard_normal(),
                              envolver(q[2] - th_l) + th_l + SIG_TH * self.rng.standard_normal()])
                if xc == 0.0 and yp == 0.0:            # el sensor del eje: lineal, exactamente como antes
                    ok = ekf.update_lineal(z, [[0, 1, 0, 0, 0], [0, 0, 1, 0, 0]], np.diag([SIG_LAT, SIG_TH]) ** 2,
                                           angulo=(1,))
                else:
                    h = np.array([y + xc * sn + yp * cs, th])
                    H = [[0, 1, xc * cs - yp * sn, 0, 0], [0, 0, 1, 0, 0]]
                    ok = ekf.update_no_lineal(z, h, H, np.diag([SIG_LAT, SIG_TH]) ** 2, angulo=(1,))
                self.n_lat += 1
                self.n_rechazos += not ok
        ant, self.ant = self.ant, (lect, cam)
        self.lect, self.evento, self.cam = lect, None, cam
        if not self.usa_bordes:
            return
        if lect is None or ant is None or ant[0] is None or ant[1] != cam or lect[0] != ant[0][0] or lect[2] == ant[0][2]:
            return
        # cruzó un borde de corte estando en su línea
        l = lect[0]
        pa = punto(q_ant, self.camaras[cam])
        x_real = self.real.borde_entre(l, pa[0], p_real[0])
        if x_real is None:
            return
        avanza = p_real[0] - pa[0]
        tipo = 'ini' if (avanza > 0) == lect[2] else 'fin'
        cand = self.mapa.bordes(l, tipo)
        x, th = ekf.x[0], ekf.x[2]              # después de la lateral de este mismo paso (con brazo, la mueve)
        cs, sn = math.cos(th), math.sin(th)
        px_cree = x + xc * cs - yp * sn
        xe = px_cree - (p_real[0] - x_real)              # dónde cree que estaba el punto al cruzar
        j = int(np.argmin(np.abs(cand - xe)))
        if abs(cand[j] - xe) > VENTANA_CORTE:
            self.n_sin_asociar += 1
            self.evento = ('sin_asociar', l, tipo, None, xe)
            return
        z = cand[j] + (p_real[0] - x_real) + SIG_X * self.rng.standard_normal()
        if xc == 0.0 and yp == 0.0:
            ok = ekf.update_lineal([z], [[1, 0, 0, 0, 0]], [[SIG_X ** 2]])
        else:
            ok = ekf.update_no_lineal([z], [px_cree], [[1, 0, -xc * sn - yp * cs, 0, 0]], [[SIG_X ** 2]])
        self.n_bordes += 1
        self.n_rechazos += not ok
        self.n_bordes_rechazados = getattr(self, 'n_bordes_rechazados', 0) + (not ok)
        self.evento = ('borde', l, tipo, j, xe, ok)


# ── el recorrido: ida por un carril con entradas a bahías de su lado, vuelta en reversa ─────────────────────
V_TRANSITO, V_APROX, V_GIRO, V_CORTO = 1.0, 0.3, 0.3, 0.1


def plan_carril(D, lado='L', bahias=((2, 'a'), (5, 'b'), (9, 'a'), (12, 'b')), x_ini=-0.47):
    """Devuelve (D2, s): D2 como sim_datos.json (S, V) para nucleo.Plan, y s la distancia de rueda acumulada."""
    X0 = D['geo']['X0']
    S, s_acum = [], []
    est = dict(t=0.0, p=(x_ini, YCAR[lado], 0.0), d=0.0, s=0.0)

    def fila(sen, v, etapa):
        p = est['p']
        S.append([round(est['t'], 4), p[0] + X0, p[1], p[2], est['d'], sen, v, etapa, 0])
        s_acum.append(est['s'])

    def quieto(etapa, dur, d_fin=None):
        fila(0, 0.0, etapa)
        est['t'] += dur
        if d_fin is not None:
            est['d'] = RAD(d_fin)

    def rueda(d_fin):
        dur = abs(RAD(d_fin) - est['d']) / RAD(50) + 0.3
        if dur > 0.31:
            quieto('RUEDA', dur, d_fin)

    def mover(t, v, etapa, cada=0.05):
        poses = tramo(est['p'], t)
        sen = t['sen']
        est['d'] = RAD(t['d'])
        k = max(1, int(round(cada / PASO_S)))
        idx = list(range(0, len(poses), k))
        if not idx or idx[-1] != len(poses) - 1:
            idx.append(len(poses) - 1)
        prev = -1
        for i in idx:
            fila(sen, sen * v, etapa)
            n = i - prev
            est['t'] += n * PASO_S / v
            est['s'] += n * PASO_S
            est['p'] = poses[i]
            prev = i

    def sigue(xa, cada=0.25):
        dx = xa - est['p'][0]
        if abs(dx) < 1e-4:
            return
        sen = 1 if dx > 0 else -1
        if abs(dx) > 0.4:
            mover(dict(d=0, sen=sen, s=abs(dx) - 0.4), V_TRANSITO, 'TRANSITO', cada)
        mover(dict(d=0, sen=sen, s=min(0.4, abs(dx))), V_APROX, 'TRANSITO', 0.05)

    llegadas = []
    for n, s in bahias:
        xg = x_giro(n, s, lado)
        rueda(0)
        sigue(xg)
        rueda(DELTA[lado])
        mover(dict(d=DELTA[lado], sen=1, giro=90), V_GIRO, 'GIRO', 0.03)
        rueda(0)
        mover(dict(d=0, sen=1, s=0.07), V_CORTO, 'APROXIMA', 0.01)
        llegadas.append((n, s, est['p']))
        quieto('ELEVA', 0.5)                 # (la altura del hueco; además separa el arrime de EXTIENDE)
        quieto('EXTIENDE', 2.0)
        quieto('RETRAE', 1.0)
        mover(dict(d=0, sen=-1, s=0.07), V_CORTO, 'RETROCEDE', 0.01)
        rueda(DELTA[lado])
        mover(dict(d=DELTA[lado], sen=-1, giro=90), V_GIRO, 'DESGIRA', 0.03)
        est['p'] = (est['p'][0], est['p'][1], envolver(est['p'][2]))
    rueda(0)
    sigue(x_ini)
    quieto('LIBRE', 1.0)
    fila(0, 0.0, 'LIBRE')
    D2 = dict(D)
    D2['S'], D2['V'] = S, [[0.0, 0.0, 0.0, 0, 'LIBRE', 0.0], [S[-1][0], 0.0, 0.0, 0, 'LIBRE', 0.0]]
    return D2, np.array(s_acum), llegadas


# ── la corrida, con las llaves ────────────────────────────────────────────────────────────────────────────────
class CorridaLinea(N.Corrida):
    def __init__(self, D2, s_acum, odo, aruco, linea, semilla=0, real=None, mapa=None, camaras=((0.0, 0.0),),
                 brazo_filtro=None):
        super().__init__(D2, odo, aruco, semilla)
        self.ejec.s = s_acum                    # la distancia de rueda exacta del plan (no la de v·dt)
        self.linea = linea
        self.sensor = SensorLinea(real, mapa, self.rng, camaras, brazo_filtro) if linea else None
        if linea:
            self.est.ekf.update_lineal  # noqa: B018 (existe)

    def paso(self, dt=DT):
        q_ant = self.planta.q
        r = super().paso(dt)
        self.k = getattr(self, 'k', 0) + 1
        if self.sensor is not None:
            self.sensor.paso(self.planta.q, q_ant, self.est.ekf, lateral=self.k % 5 == 0)
        return r


def correr_modo(D2, s_acum, odo, aruco, linea, semillas=(0, 1, 2), real=None, mapa=None):
    lleg, e_plan, e_est, choque, m_min, cuentas, firmados = [], 0.0, 0.0, 0, 9.0, [], []
    for sem in semillas:
        c = CorridaLinea(D2, s_acum, odo, aruco, linea, sem, real, mapa)
        T = c.plan.T_FIN
        k, ant = 0, None
        while not c.ejec.fin and c.t < 3 * T:
            r = c.paso()
            k += 1
            if aruco and k % 5 == 0:
                for nom, mid, z, R in N.aruco_geometrico(c.planta.q, c.M, c.cams, c.rng):
                    c.est.marca(z, R)
            ep, ee = c.errores(r)
            e_plan, e_est = max(e_plan, ep), max(e_est, ee)
            if k % 5 == 0:
                et = 'APROXIMA' if r['etapa'] == 'ELEVA' else r['etapa']     # ELEVA: las uñas ya están en la luz
                m = c.margen(c.planta.q, r['c'], et)[0]
                m_min = min(m_min, m)
                choque += m < 0
            if r['etapa'] == 'EXTIENDE' and ant != 'EXTIENDE':
                lleg.append(c.llegada(r))
                q = c.planta.q
                firmados.append((q[0] - r['x'], q[1] - r['y']))      # el equipo (sin el desplazador) vs el plan
            ant = r['etapa']
        if c.sensor:
            cuentas.append((c.sensor.n_lat, c.sensor.n_bordes, c.sensor.n_sin_asociar, c.sensor.n_rechazos))
    L = np.array(lleg)
    return dict(lat_max=100 * L[:, 0].max(), lat_med=100 * np.median(L[:, 0]), fuera=int((L[:, 0] > REQ_LAT).sum()),
                n=len(L), punta_max=100 * L[:, 1].max(), rumbo_max=L[:, 2].max(), desvio_max=100 * e_plan,
                cree_max=100 * e_est, choque=choque, margen_min=100 * m_min, cuentas=cuentas,
                firm=np.array(firmados))


def prueba(semillas=(0, 1, 2)):
    D = N.cargar()
    X0 = D['geo']['X0']
    cortes = calcular_cortes()
    escribir_json(cortes, X0)
    D2, s_acum, llegadas = plan_carril(D)
    mapa = Linea(cortes, X0)
    print(f"recorrido: carril L, bahías {', '.join(f'L{n}{s}' for n, s, _ in llegadas)}, {s_acum[-1]:.1f} m de rueda, "
          f"{D2['S'][-1][0]:.0f} s de plan · {len(semillas)} semillas")
    filas = []
    casos = [('solo odometría', True, False, False, None), ('odometría + ArUco', True, True, False, None),
             ('odometría + línea', True, False, True, None), ('odometría + línea + ArUco', True, True, True, None),
             ('CONTROL línea corrida 5 cm de lado', True, False, True, Linea(cortes, X0, dy=0.05)),
             ('CONTROL cortes corridos 5 cm a lo largo', True, False, True, Linea(cortes, X0, dx=0.05))]
    for nombre, odo, aruco, linea, real in casos:
        f = correr_modo(D2, s_acum, odo, aruco, linea, semillas, real or mapa, mapa)
        f['nombre'] = nombre
        filas.append(f)
        extra = ''
        if f['cuentas']:
            c = np.array(f['cuentas']).mean(axis=0)
            extra = f" · por corrida: {c[0]:.0f} lecturas de línea, {c[1]:.0f} bordes, {c[2]:.0f} sin asociar, {c[3]:.0f} rechazos"
        fm = f['firm'].mean(axis=0) * 100
        print(f"  {nombre:40s} uñas vs hueco: máx {f['lat_max']:5.1f} cm, mediana {f['lat_med']:4.1f}, fuera {f['fuera']}/{f['n']} · "
              f"punta máx {f['punta_max']:4.1f} · rumbo máx {f['rumbo_max']:.2f}° · cree vs real máx {f['cree_max']:5.1f} cm · "
              f"margen mín {f['margen_min']:5.1f} cm · llegada media (x, y) ({fm[0]:+.1f}, {fm[1]:+.1f}) cm{extra}", flush=True)
    return filas


if __name__ == '__main__':
    if '--cortes' in sys.argv:
        c = calcular_cortes()
        resumen_cortes(c)
        escribir_json(c, N.cargar()['geo']['X0'])
        print('→', SALIDA)
    elif '--prueba' in sys.argv:
        prueba()
    else:
        print(__doc__)
