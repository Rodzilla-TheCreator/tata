#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · ciclo.py — el ciclo completo en el programa de campo: tomar en A, dejar en B (encargo K paso 4, docs/26 fase 4).

    python3 sim-gazebo/campo_linea.py --ciclo 0 2 --sim [--gz] [--sin-bus] [--semilla 0]
    python3 sim-gazebo/ciclo.py --aceptacion [--n 30] [--sin-bus] [--k-hid 1.0]
    python3 sim-gazebo/ciclo.py --controles

EL CICLO (A → B → A: el IBC va de A a B y vuelve, el mundo queda como estaba):
  toma en A · deja en B · toma en B · deja en A · vuelve a la cruz de salida

  en el pasillo  QUIETO → SIGUE (o REVERSA, la línea en marcha atrás) → FRENA → RUEDA → GIRA → ENDEREZA → APROXIMA
  toma           MIDE (la cámara de las uñas) → CORRIGE (desplazador, elevación; si el rumbo pasa de 1°, el equipo) →
                 MIDE otra vez (la cámara va con las uñas: hasta que quede) → EXTIENDE (al tope) → AVANZA (lo que pide la
                 distancia medida: ~16 cm) → SUBE 6 cm → INCLINA 4° → RETRAE → RETROCEDE → DESGIRA (la receta en reversa)
  deja           (la cámara no ve: el IBC la tapa) EXTIENDE → AVANZA → NIVELA → BAJA 6 cm → RETRAE → RETROCEDE → DESGIRA
  fallas         (percepcion/fsm_falla.py) PARO → FALLA, congelado; al rearmar, el deshacer (DESHACE_TOMA → RETRAE →
                 RETROCEDE → TRANSITO) y PARADA. HUECO_NO_VISTO (la cámara no ve el par tras 3 intentos): no extiende,
                 sale y PARADA. HUECO_OCUPADO (el pantógrafo se para antes, con la lectura del bus): deshace y PARADA con
                 el IBC en las uñas. PERDIDO en el traslado cargado: para.

LA HIDRÁULICA va por la misma línea L de teleop_wasd.ino (y elevación, p pantógrafo, b desplazador e inclinación). El
hueco que no está cerrado (docs/26 fase 3): ¿el bus da la altura del carro y la extensión del pantógrafo? Los dos casos:
  (a) con esa lectura (por defecto): la elevación y el pantógrafo con lazo cerrado sobre ella
  (b) --sin-bus: a tiempo, con lazo cerrado solo por la cámara de las uñas (antes de extender) y el tope del pantógrafo
LA PLANTA: velocidades de la ficha (sim/exportar.py) × k_hid, el error de las velocidades que el programa no conoce.

LO QUE SE CUENTA: ciclos completos, toques de las uñas al IBC (al entrar, al salir, al arrastrarlo), IBC dejado fuera de
±2 cm, empujones al IBC de una bahía ocupada, PERDIDO falsos.

SUPUESTOS (anotados): la base galvanizada de K §6 (la entrada 0.07–0.39 × 0.025–0.11), el desplazador a 0.08 m/s, la
banda muerta de la válvula (30 de 255), una demora de válvula de 0.15 s, la uña de 1.20 con el dorso a 0.219 del eje de
carga retraída, el IBC parado a ±1.5 cm de su lugar.
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, 'percepcion'))
import campo_linea as CL                                       # noqa: E402
import odometria as od                                         # noqa: E402
import fsm_falla as FF                                         # noqa: E402
from ekf import envolver                                       # noqa: E402

# ── la hidráulica (sim/exportar.py: ficha VDI del ETR 335d) ──
V_SUBE = (0.84, 0.55)          # m/s vacío / cargado
V_BAJA = (0.57, 0.53)
V_EMPUJE = (0.30, 0.28)
EXT_MAX = 1.067
V_INCLINA = 2.5                # °/s
INCL_MAX, INCL_MIN = 4.0, -3.0
V_DESPL = 0.08                 # SUPUESTO
DESPL_MAX = 0.12
BANDA = 30                     # SUPUESTO: la válvula no abre con menos de 30/255
TAU = 0.15                     # SUPUESTO: la demora de la válvula
# ── la geometría ──
UNA_L, UNA_W, UNA_T, UNA_Y = 1.20, 0.13, 0.036, 0.235
DORSO = 0.219                  # eje de carga → dorso de las uñas, retraído (VDI x)
CAM_ATRAS, H_CAM = 0.03, 0.15  # la cámara de las uñas: 3 cm detrás del dorso, 0.15 sobre el fondo de la uña (I/K §6)
ENTRADA = 0.022                # el fondo de la uña sobre el fondo de la entrada, al entrar
AGARRE = 0.06                  # lo que sube para tomar (CLAUDE.md)
INCLINA = 4.0
H_VIAJE = 0.05                 # el fondo de la uña al viajar vacío (sim/exportar.py)
IBC_FONDO = 1.20
# la entrada de la base galvanizada (K §6), en el plano de la cara: (y_cara, z) desde el piso de la base, la izquierda
ENTRADA_POLI = [(0.07, 0.025), (0.39, 0.025), (0.39, 0.11), (0.16, 0.11)]
FONDO_ENT, TECHO_ENT = 0.025, 0.11
# lo que da la cámara de las uñas (K §6, unas_gz.py con las bases de las fotos; se actualiza con la prueba)
# (07-dic noche, el detector por estructura sobre las bases de las fotos, a la distancia que decide: lateral ≤ 0.7 cm,
# altura ≤ 0.4, distancia ≤ 0.5, rumbo ≤ 1.3° salvo una mixta de 4.8; ve el par 13–19 de 20 según la base)
CAM_UNAS = dict(p_ve=0.80, lat=0.0015, alt=0.0010, dis=0.002, rumbo=0.4)


def _dentro(poly, p):
    """¿p dentro del polígono convexo (en sentido antihorario o horario)?"""
    s = None
    for k in range(len(poly)):
        (x0, y0), (x1, y1) = poly[k], poly[(k + 1) % len(poly)]
        c = (x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0)
        if abs(c) < 1e-12:
            continue
        if s is None:
            s = c > 0
        elif (c > 0) != s:
            return False
    return True


class FuenteCiclo(CL.FuenteSim):
    """La planta del ciclo: la de campo_linea (marcha, rueda, cámaras de la línea) + el carro, el pantógrafo, el
    desplazador, la inclinación, los IBC y la cámara de las uñas."""

    def __init__(self, sitio, verdad=None, pose0=(CL.X0, CL.YCAR, 0.0), semilla=0, gz=False, variante=None,
                 bahias=None, bus=True, gz_unas=False):
        super().__init__(sitio, verdad, pose0, semilla, gz, variante or 'taller_amarilla')
        V = self.V
        V.setdefault('k_hid', 1.0)
        self.bus = bus
        self.z = H_VIAJE               # el fondo de la uña (en el dorso), sobre el piso
        self.ext = 0.0
        self.s = 0.0                   # el desplazador (+ = izquierda del carro)
        self.incl = 0.0                # + = puntas arriba (inclinada hacia atrás)
        self.vel_h = np.zeros(4)       # la velocidad de cada actuador (con la demora de la válvula)
        self.hid = (0, 0, 0)
        self.toques, self.empujones, self.media_una = [], 0, 0
        self._en_toque = False
        self.t_paro = V.get('paro')    # (t, s): el pedal se suelta a t; maje lo rearma s después
        # los IBC: la cara en y_cara (hacia −y, al pasillo), su medio en x; z el piso de la base
        self.ibcs = []
        for b in (bahias or []):
            if b.get('ibc'):
                self.ibcs.append(dict(x=b['x'] + self.rng.uniform(-0.015, 0.015), y=b['y_cara'] + self.rng.uniform(-0.01, 0.01),
                                      z=0.0, presa=False, nombre=b['nombre']))
        self.gz_unas = None
        if gz_unas:
            import unas_gz as UG
            self.UG = UG
            self.gz_unas = UG.Gz('galva')

    # ── la geometría del carro ──
    def _ejes(self):
        x, y, th = self.q
        f = np.array([math.cos(th), math.sin(th)])
        l = np.array([-math.sin(th), math.cos(th)])
        dorso = np.array([x, y]) + (DORSO + self.ext) * f
        return f, l, dorso

    def _uña_en_cara(self, ibc, sy):
        """La uña sy (+1 izquierda del carro) donde cruza el plano de la cara del IBC: (y_cara, z del fondo) en el marco
        de la cara, y cuánto entró la punta (m)."""
        f, l, dorso = self._ejes()
        base = dorso + (sy * UNA_Y + self.s) * l
        if abs(f[1]) < 1e-6:
            return None
        u = (ibc['y'] - base[1]) / f[1]            # a qué distancia del dorso, sobre la uña, está la cara
        pen = UNA_L - u                            # lo que la punta pasó la cara
        px = base[0] + u * f[0]
        if abs(px - ibc['x']) > 0.5 + UNA_W:       # la uña no está frente a ESTE IBC (07-dic noche: el de B, a 4.9 m
            return None                            # de lado, contaba como tocado y hasta tomado desde A)
        zf = self.z + u * math.tan(math.radians(self.incl))
        return -(px - ibc['x']), zf - ibc['z'], pen, u

    def _choca(self, ibc):
        """¿Alguna uña toca la base al pasar por la cara? (el rectángulo de la uña fuera de la entrada)"""
        for sy in (1, -1):
            r = self._uña_en_cara(ibc, sy)
            if r is None:
                continue
            yc, zf, pen, u = r
            if pen <= 0 or u < 0:
                continue
            poly = ENTRADA_POLI if yc > 0 else [(-a, b) for a, b in ENTRADA_POLI]
            for dy in (-UNA_W / 2, UNA_W / 2):
                for dz in (0.0, UNA_T):
                    if not _dentro(poly, (yc + dy, zf + dz)):
                        return True
        return False

    def _choca_sin_techo(self, ibc):
        """¿Toca la base por los costados o por abajo? (el techo no cuenta: al subir, las uñas levantan por ahí)"""
        for sy in (1, -1):
            r = self._uña_en_cara(ibc, sy)
            if r is None:
                continue
            yc, zf, pen, u = r
            if pen <= 0 or u < 0:
                continue
            a, b = sorted(abs(p[0]) for p in ENTRADA_POLI[1:3])[0], None
            poly = ENTRADA_POLI if yc > 0 else [(-a_, b_) for a_, b_ in ENTRADA_POLI]
            # la entrada abierta para arriba: el mismo polígono con el techo a 1 m
            alto = [(p[0], p[1] if p[1] < TECHO_ENT - 1e-9 else 1.0) for p in poly]
            for dy in (-UNA_W / 2, UNA_W / 2):
                for dz in (0.0, UNA_T):
                    if not _dentro(alto, (yc + dy, zf + dz)):
                        return True
        return False

    def _pen(self, ibc):
        r = [self._uña_en_cara(ibc, sy) for sy in (1, -1)]
        r = [x for x in r if x is not None]
        return min(x[2] for x in r) if r else -1.0

    # ── un tick ──
    def mandar(self, m, r, e=0, y=0, p=0, b=0):
        super().mandar(m, r, e, y, p, b)

    def _paro(self):
        """El pedal suelto: V['paro'] = (t, s) a un tiempo, o V['paro_en'] = (estado, k, retraso, s): la k-ésima vez
        que el programa entra a ese estado, retraso s después, por s segundos (maje lo rearma a mano)."""
        pe = self.V.get('paro_en')
        if pe and self.t_paro is None and getattr(self, 'prog', None) is not None:
            reg = [t for t, e in self.prog.registro if e == pe[0]]
            if len(reg) >= pe[1]:
                self.t_paro = (reg[pe[1] - 1] + pe[2], pe[3])
        return self.t_paro is not None and self.t_paro[0] <= self.t < self.t_paro[0] + self.t_paro[1]

    def leer(self):
        if self._paro():                          # el pedal suelto: el ESP corta marcha e hidráulica
            self.cmd, self.hid = (0, None), (0, 0, 0)
            self.v = 0.0
        q0, ext0, s0 = self.q, self.ext, self.s
        obs = super().leer()
        self._hidraulica()
        self._ibcs(q0, ext0, s0)
        self.ext_max = max(getattr(self, 'ext_max', 0.0), self.ext)
        obs['pie'] = 'DISPARADO' if self._paro() else 'PISADO'
        if self.bus:
            obs['alt'] = self.z + 0.002 * self.rng.standard_normal()
            obs['ext'] = self.ext + 0.002 * self.rng.standard_normal()
        return obs

    def _hidraulica(self):
        y, p, b = self.hid
        k = self.V['k_hid']
        presa = any(i['presa'] and i['z'] > 0 for i in self.ibcs)
        frac = lambda c: max(0, abs(c) - BANDA) / (255 - BANDA)
        obj = np.zeros(4)
        if y:
            obj[0] = -math.copysign(frac(y) * (V_BAJA if y > 0 else V_SUBE)[presa] * k, y)
        if p:
            obj[1] = math.copysign(frac(p) * V_EMPUJE[presa] * k, p)
        obj[2] = (V_DESPL * k if b & 8 else 0) - (V_DESPL * k if b & 4 else 0)
        obj[3] = (V_INCLINA * k if b & 1 else 0) - (V_INCLINA * k if b & 2 else 0)
        self.vel_h += (obj - self.vel_h) * min(1.0, CL.DT / TAU)
        self.z = max(0.0, self.z + self.vel_h[0] * CL.DT)
        ext = min(EXT_MAX, max(0.0, self.ext + self.vel_h[1] * CL.DT))
        # el IBC que se lleva contra el de una bahía ocupada: el pantógrafo se para (el contacto)
        if ext > self.ext and self._contacto(ext):
            ext = self.ext                         # (con la lectura del bus el programa lo ve: se quedó quieto)
            self.contacto_ibc = True
        self.ext = ext
        self.s = min(DESPL_MAX, max(-DESPL_MAX, self.s + self.vel_h[2] * CL.DT))
        self.incl = min(INCL_MAX, max(INCL_MIN, self.incl + self.vel_h[3] * CL.DT))

    def _contacto(self, ext_nuevo):
        """¿El IBC que se lleva toca el de una bahía ocupada? (su cara de atrás contra la cara del otro)"""
        lleva = [i for i in self.ibcs if i['presa'] and i['z'] > 0]
        if not lleva:
            return False
        a = lleva[0]
        f, l, dorso = self._ejes()
        lejos = a['y'] + IBC_FONDO + (ext_nuevo - self.ext) * f[1]
        for o in self.ibcs:
            if o is a or o['presa']:
                continue
            if abs(o['x'] - a['x']) < 1.0 and lejos > o['y'] and a['y'] < o['y'] + IBC_FONDO:
                return True
        return False

    def _ibcs(self, q0, ext0, s0):
        """El IBC sigue a las uñas si está levantado; si no, ¿lo tocan, lo arrastran?"""
        f, l, dorso = self._ejes()
        toca = False
        lleva_otro = any(i['presa'] and i['z'] > 0 for i in self.ibcs)
        for i in self.ibcs:
            pen = self._pen(i)
            if i['presa']:
                # va sobre las uñas: el piso de la base a (techo de la uña − TECHO_ENT)
                z_uña_techo = self.z + UNA_T
                i['z'] = max(0.0, z_uña_techo - TECHO_ENT)
                if i['z'] <= 0.0:                 # apoyado: se suelta (dejado)
                    i['presa'] = False
                    i['z'] = 0.0
                else:
                    # (11-dic) el IBC va sobre las uñas: sigue al dorso Y al desplazador (antes solo al dorso: mover el
                    # desplazador cargado no lo movía; mientras no se mueva cargado, da lo mismo)
                    i['x'], i['y'] = (dorso + (i['rel'][1] + self.s) * l + i['rel'][0] * f).tolist()
                    # empuja a otro IBC (bahía ocupada, sin la lectura del pantógrafo: AVANZA con la marcha)
                    for o in self.ibcs:
                        if o is not i and not o['presa'] and abs(o['x'] - i['x']) < 1.0 \
                                and i['y'] + IBC_FONDO > o['y'] + 0.005 and i['y'] < o['y'] + IBC_FONDO:
                            if not o.get('empujado'):
                                self.empujones += 1
                            o['empujado'] = True
                            o['y'] = i['y'] + IBC_FONDO
                continue
            if pen <= 0 or lleva_otro:
                continue                           # (llevando uno, el contacto con otro es el de los IBC: _contacto)
            # ¿levantan la base? (el techo de la uña contra el techo de la entrada: eso es la toma, no un toque)
            # (con el contacto, no 1 mm después: si el tick caía justo en el contacto, contaba un toque; 1 de 30)
            if self.z + UNA_T >= i['z'] + TECHO_ENT - 0.002 and not self._choca_sin_techo(i):
                if pen >= 1.0:
                    i['presa'] = True
                    rel = np.array([i['x'], i['y']]) - dorso
                    i['rel'] = (float(rel @ f), float(rel @ l) - self.s)
                    i['z'] = self.z + UNA_T - TECHO_ENT
                    continue
                if not i.get('media'):
                    self.media_una += 1           # la levanta con media uña adentro: a un ángulo raro (una vez)
                i['media'] = True
                toca = True
            # las uñas adentro: ¿por la entrada?
            if self._choca(i):
                toca = True
        if toca and not self._en_toque:
            self.toques.append((round(self.t, 2), self.ext, self.z))
        self._en_toque = toca

    # ── la cámara de las uñas ──
    def ver_unas(self, encendida=True):
        """Lo que mide la cámara de las uñas ahora: dict(lateral, altura, rumbo, distancia) o None."""
        if not encendida or any(i['presa'] and i['z'] > 0 for i in self.ibcs):
            return None
        f, l, dorso = self._ejes()
        cam = dorso - CAM_ATRAS * f
        mejor = None
        for i in self.ibcs:
            c = np.array([i['x'], i['y']])
            dis = float((c - cam) @ f)
            lat = float((c - dorso) @ l) - self.s
            if not (0.35 < dis < 2.2) or abs(lat) > 0.30:
                continue
            dl = float((np.array([i['x'] - UNA_Y, i['y']]) - cam) @ f)
            dr = float((np.array([i['x'] + UNA_Y, i['y']]) - cam) @ f)
            rumbo = math.degrees(math.atan2(dl - dr, 2 * UNA_Y))
            alt = (i['z'] + FONDO_ENT) - self.z
            mejor = dict(lateral=lat, altura=alt, rumbo=rumbo, distancia=dis)
        if mejor is None:
            return None
        if self.gz_unas is not None:
            # Gazebo: la base galvanizada en la misma pose relativa, leída por camara_unas.detectar
            import camara_unas as CU
            import unas_mundo as UM
            q, ver = self.UG.pose_carro(self.gz_unas.V, mejor['distancia'], -mejor['lateral'],
                                        -mejor['altura'] - ENTRADA, mejor['rumbo'])
            imgs = self.gz_unas.tomar(q)
            if imgs is None:
                return None
            K, w, h = UM.intrinsecos('c920')
            # los rangos: lo que el PROGRAMA espera en MIDE (la cara a ~1.25 m tras APROXIMA, la entrada a −2.2 cm del
            # fondo de la uña ± 4.5), no la verdad
            r = CU.detectar(imgs['c920'], K, np.zeros(5), UM.H_CAM, d_rango=(1.10, 1.40),
                            alt_rango=(-ENTRADA - 0.045, -ENTRADA + 0.045))
            if r is None:
                return None
            # lo que el detector se equivocó contra la verdad de ese mundo, sumado a la verdad de acá
            return {k: mejor[k] + (r[k] - ver[k]) for k in ('lateral', 'altura', 'rumbo', 'distancia')}
        C = self.V.get('cam_unas', CAM_UNAS)
        if self.rng.uniform() > C['p_ve']:
            return None
        return dict(lateral=mejor['lateral'] + C['lat'] * self.rng.standard_normal(),
                    altura=mejor['altura'] + C['alt'] * self.rng.standard_normal(),
                    rumbo=mejor['rumbo'] + C['rumbo'] * self.rng.standard_normal(),
                    distancia=mejor['distancia'] + C['dis'] * self.rng.standard_normal())

    def cerrar(self):
        super().cerrar()
        if self.gz_unas is not None:
            self.gz_unas.cerrar()


# ═════════════════════════════════════════════════════════════════════════════════════════════════════════════
class ProgramaCiclo(CL.Programa):
    """El programa de campo con el ciclo. La percepción del pasillo es la de campo_linea; agrega la cámara de las uñas
    (por la fuente: ver_unas), la hidráulica y las fallas."""

    def __init__(self, sitio, x_slots, tareas, pose0=(CL.X0, CL.YCAR, 0.0), bus=True, ver_unas=None, **kw):
        super().__init__(sitio, pose0, 'L', x_slots[tareas[0][1]], **kw)
        self.x_slots = x_slots
        self.tareas = list(tareas) + [('vuelve', None)]
        self.k_tarea = 0
        self.bus = bus
        self.ver_unas = ver_unas
        self.z_est = H_VIAJE           # lo que el programa cree de la altura (sin bus: integrado a tiempo)
        self.ext_est = 0.0
        self.cargado = False
        self.h = dict(y=0, p=0, b=0)
        self.oz = self.op = self.ob = None     # las órdenes en curso: elevación, pantógrafo, botones
        self.intentos = 0
        self.med = None
        self.avanza = 0.0
        self.s_avanza = 0.0            # lo que entró con AVANZA (para sacarlo)
        self.s_mov = 0.0
        self.alt_toma0 = None
        self.g_z, self._dz_pedido, self._dz_ant = 1.0, None, 0.0     # (11-dic) la ganancia de la elevación sin bus
        self.desp_est = 0.0            # (11-dic) lo que el programa corrió el desplazador al tomar (para centrar al dejar)
        self.centra = os.environ.get('CICLO_CENTRA', '1') == '1'
        self.previo = None
        self.deshacer = []
        self.ext_parado = 0.0
        self.fallo = None
        self.registro = []
        self._d_sub = None
        self.g_rota = 1.0
        self._apuntar(x_slots[tareas[0][1]])

    def _apuntar(self, x_slot):
        """La x del giro y lo que falta de APROXIMA para esa bahía (como Programa.__init__)."""
        import linea as LN
        rel = LN.correr((0.0, 0.0, 0.0), [dict(d=CL.RECETA['L'], sen=1, giro=90), dict(d=0, sen=1, s=0.07)])[1]
        mio = self._giro_rel(CL.RECETA['L'])
        self.x_slot = x_slot
        self.x_giro = x_slot - mio[0]
        self.aprox = 0.07 + abs(rel[1]) - abs(mio[1])
        self.fin_esperado = (x_slot, self.y_car + rel[1], math.pi / 2)

    def _tarea(self):
        return self.tareas[self.k_tarea]

    def _alt(self, obs):
        return obs['alt'] if self.bus else self.z_est

    # ── la hidráulica: con la lectura del bus o a tiempo ──
    def _mover_z(self, obs, dz):
        """Mueve el fondo de la uña dz. Con bus: lazo cerrado sobre la lectura. Sin bus: a tiempo, con la velocidad de
        la ficha a 40 % de palanca (la demora de la válvula se compensa sola: entra y sale). True cuando terminó."""
        if self.oz is None:
            obj = self._alt(obs) + dz
            v = (V_SUBE if dz > 0 else V_BAJA)[self.cargado] * (120 - BANDA) / (255 - BANDA)
            self.oz = dict(obj=obj, t=abs(dz) / v, sg=1 if dz > 0 else -1)
        o = self.oz
        if abs(dz) < 0.0015 and not self.bus:
            self.h['y'] = 0
            return True
        if self.bus:
            # lazo proporcional que frena antes: la velocidad pedida ≤ error / (3 τ) (07-dic: cortando a 2 mm del objetivo
            # a toda velocidad, la demora de la válvula lo pasaba 3 cm y la uña raspaba el larguero al retraer)
            err = o['obj'] - obs['alt']
            if abs(err) < 0.002:
                self.h['y'] = 0
                return True
            vmax = (V_SUBE if err > 0 else V_BAJA)[self.cargado]
            v = min(0.4 * vmax, abs(err) / (3 * TAU))
            self.h['y'] = int(-math.copysign(BANDA + 5 + (255 - BANDA - 5) * v / vmax, err))
            return False
        if o['t'] <= 0:
            self.h['y'] = 0
            self.z_est = o['obj']
            return True
        self.h['y'] = -120 * o['sg']
        o['t'] -= CL.DT
        return False

    def _mover_ext(self, obs, afuera):
        """El pantógrafo al tope (afuera) o adentro. Con bus: hasta que la lectura llega, o 'PARADO' si se queda quieto
        antes (algo lo frena: la bahía ocupada). Sin bus: el tiempo de la ficha × 1.5 (el tope lo para)."""
        if self.op is None:
            self.op = dict(t=1.5 * EXT_MAX / V_EMPUJE[self.cargado], ult=None, quieto=0.0)
        o = self.op
        self.h['p'] = 255 if afuera else -255
        o['t'] -= CL.DT
        if self.bus:
            e = obs['ext']
            if (afuera and e >= EXT_MAX - 0.004) or (not afuera and e <= 0.004):
                self.h['p'] = 0
                self.ext_est = EXT_MAX if afuera else 0.0
                return True
            o['quieto'] = o['quieto'] + CL.DT if (o['ult'] is not None and abs(e - o['ult']) < 0.0015) else 0.0
            o['ult'] = e
            if afuera and o['quieto'] > 0.4 and e < EXT_MAX - 0.05:
                self.h['p'] = 0
                self.ext_parado = e
                return 'PARADO'
            return False
        if o['t'] <= 0:
            self.h['p'] = 0
            self.ext_est = EXT_MAX if afuera else 0.0
            return True
        return False

    def _bits(self, b, seg):
        """Un botón (b: bits) por seg segundos. True cuando terminó."""
        if self.ob is None:
            self.ob = dict(t=seg)
        if self.ob['t'] <= 0:
            self.h['b'] = 0
            return True
        self.h['b'] = b
        self.ob['t'] -= CL.DT
        return False

    def _cambiar(self, est, t):
        super()._cambiar(est, t)
        self.oz = self.op = self.ob = None
        self.h = dict(y=0, p=0, b=0)
        self.registro.append((round(t, 2), est))

    def _h(self):
        return dict(self.h)

    # ── un tick ──
    def paso(self, obs):
        t, vio = self._percibir(obs)
        if obs.get('pie') == 'DISPARADO' and self.estado not in ('FALLA', 'PARADA', 'PERDIDO', 'FIN'):
            self.previo = self.estado
            self.estado = 'FALLA'
            self.registro.append((round(t, 2), 'FALLA (pie)'))
        if self.estado == 'FALLA':
            if obs.get('pie') == 'DISPARADO':
                return 0, None, dict(y=0, p=0, b=0)
            # rearmado (a mano): el deshacer de fsm_falla, desde donde quedó
            ext = obs['ext'] if self.bus else (0.01 if self.previo in ('EXTIENDE', 'AVANZA', 'SUBE', 'INCLINA',
                                                                         'RETRAE', 'NIVELA', 'BAJA') else 0.0)
            paso_ff = {'EXTIENDE': 'EXTIENDE', 'AVANZA': 'TOMA', 'SUBE': 'TOMA', 'INCLINA': 'TOMA', 'RETRAE': 'RETRAE',
                       'MIDE': 'APROXIMA', 'CORRIGE': 'APROXIMA', 'ROTA': 'APROXIMA', 'ENDEREZA_ROTA': 'APROXIMA',
                       'PARA_ROTA': 'APROXIMA', 'CENTRA': 'APROXIMA',
                       'APROXIMA': 'APROXIMA', 'NIVELA': 'TOMA', 'BAJA': 'TOMA', 'RETROCEDE': 'RETROCEDE',
                       'DESGIRA': 'DESGIRA'}.get(self.previo, 'RECTA')
            alt = self._alt(obs) - H_VIAJE
            self.deshacer = FF.plan_deshacer(paso_ff, ext, max(0.0, alt) if alt > 0.003 else 0.0,
                                             self.alt_toma0 if self.previo == 'SUBE' else None)
            if 'RETROCEDE' not in self.deshacer and paso_ff == 'DESGIRA':
                self.deshacer.append('RETROCEDE')
            self.registro.append((round(t, 2), 'deshacer: ' + ' → '.join(self.deshacer)))
            self._siguiente_deshacer(t)
        return self._decidir(obs, t, vio)

    def _siguiente_deshacer(self, t):
        if not self.deshacer:
            self._cambiar('PARADA', t)
            return
        p = self.deshacer.pop(0)
        self._d_sub = None
        self._cambiar({'DESHACE_TOMA': 'D_TOMA', 'RETRAE': 'D_RETRAE', 'RETROCEDE': 'D_RETROCEDE',
                       'TRANSITO': 'D_TRANSITO'}[p], t)

    def _desgira(self, obs, th):
        """La receta en reversa: la rueda a −96.6 (quieto) y marcha atrás hasta rumbo 0 (sobre el carril). True al
        terminar."""
        r = self.recta + CL.RECETA['L'] * od.LADO_MOTRIZ
        if self._d_rueda is False:
            if abs(obs['ang'] - r) > 1.0:
                return False, 0, r
            self._d_rueda = True
        if envolver(th) <= 0.002:
            return True, 0, r
        return False, -(self.marcha_giro if envolver(th) > math.radians(2) else 25), r

    def _decidir(self, obs, t, vio):
        e = self.estado
        x, y, th, _, _ = self.ekf.x
        tarea, k = self._tarea()
        # ── el pasillo: lo de campo_linea, con REVERSA y sin FIN ──
        if e in ('QUIETO', 'SIGUE', 'FRENA', 'RUEDA', 'GIRA', 'ENDEREZA'):
            m, r = super()._decidir(obs, t, vio)
            if self.estado == 'APROXIMA':
                self.s_avanza = 0.0
            return m, r, self._h()
        if e in ('REVERSA', 'VUELVE'):
            # la línea en marcha atrás: la misma ley con el signo del rumbo cambiado (con v < 0 el lazo se invierte)
            sn = max(-math.sin(math.radians(10)), min(math.sin(math.radians(10)),
                                                    od.WB * (1.0 * (y - self.y_car) - 2.0 * th)))
            r = self.recta + math.degrees(math.asin(sn)) * od.LADO_MOTRIZ
            obj = CL.X0 if e == 'VUELVE' else self.x_giro
            falta = x - obj
            m = -int(round(min(self.marcha, max(25, falta * 2.0 * CL.M_POR_MS * 0.1))))
            if abs(y - self.y_car) > 0.30 or abs(envolver(th)) > math.radians(10):
                self._perder('se fue de la línea en reversa (30 cm o 10°)')
            if falta <= 0.005:
                self._cambiar('FIN' if e == 'VUELVE' else 'FRENA', t)
                m = 0
            return m, r, self._h()
        if e == 'APROXIMA':
            m, r = super()._decidir(obs, t, vio)
            if self.estado == 'FIN':                # llegó a la bahía: lo que sigue depende de la tarea
                self.intentos, self.sin_ver = 0, 0
                if tarea == 'toma':
                    self._cambiar('MIDE', t)
                elif self.centra and abs(self.desp_est) > 0.002:
                    self._cambiar('CENTRA', t)
                else:
                    self._cambiar('EXTIENDE', t)
                m = 0
            return m, r, self._h()
        r = self.recta
        # ── la toma: medir y corregir (la cámara va con las uñas: se mide otra vez después de cada corrección) ──
        if e == 'MIDE':
            if t - self.t_estado < 0.3:            # quieto, la imagen asentada
                return 0, r, self._h()
            med = self.ver_unas() if self.ver_unas else None
            if med is None:
                # 3 cuadros SEGUIDOS sin ver el par (antes contaba los intentos de centrar también: con una medida buena
                # y un cuadro perdido ya fallaba)
                self.sin_ver = getattr(self, 'sin_ver', 0) + 1
                if self.sin_ver >= 3:
                    self.razon = 'la cámara de las uñas no ve el par (3 veces): no extiende'
                    self.fallo = 'HUECO_NO_VISTO'
                    self.deshacer = ['RETROCEDE']
                    self._siguiente_deshacer(t)
                else:
                    self.t_estado = t
                return 0, r, self._h()
            self.sin_ver = 0
            self.intentos += 1
            self.med = med
            lat, dz, rb = med['lateral'], med['altura'] + ENTRADA, med['rumbo']
            self.registro.append((round(t, 2), f'mide lat {100 * lat:+.1f} dz {100 * dz:+.1f} cm rb {rb:+.2f}°'))
            if abs(lat) <= 0.006 and abs(dz) <= 0.005 and abs(rb) <= 1.0:
                # lo que falta meter con la marcha, por la distancia medida: la punta llega a 1.20 adentro
                self.avanza = med['distancia'] - CAM_ATRAS - EXT_MAX
                self._cambiar('EXTIENDE', t)
            elif self.intentos >= 6:
                self.razon = 'no se pudo centrar en 6 intentos: no extiende'
                self.fallo = 'HUECO_NO_VISTO'
                self.deshacer = ['RETROCEDE']
                self._siguiente_deshacer(t)
            elif abs(rb) > 1.0:
                # + = el hueco izquierdo más lejos: el equipo está girado a la izquierda, se corrige a la derecha.
                # La ganancia la cierra la cámara: en un giro chico en el lugar la odometría cuenta de menos (pedía 1.6°
                # y giraba 2.8, 07-dic noche); se compara lo pedido con lo que cambió el rumbo medido
                if getattr(self, '_rb_pedido', None):
                    logrado = self._rb_ant - rb
                    if abs(self._rb_pedido) > 0.5 and logrado * self._rb_pedido > 0:
                        self.g_rota = min(1.5, max(0.3, self.g_rota * self._rb_pedido / logrado))
                self._rb_ant, self._rb_pedido = rb, rb * self.g_rota
                self.giro_obj, self.th_rota0, self._th_prev = -math.radians(rb * self.g_rota), th, th
                self._cambiar('ROTA', t)
            else:
                self._cambiar('CORRIGE', t)
            return 0, r, self._h()
        if e == 'CORRIGE':
            lat, dz = self.med['lateral'], self.med['altura'] + ENTRADA
            hecho_b = self._bits(8 if lat > 0 else 4, abs(lat) / V_DESPL) if abs(lat) > 0.002 else True
            # (11-dic) sin bus la elevación va a tiempo y en los pulsos chicos se pasa ×2–3 (la demora y la banda de la
            # válvula): pedía −5 mm y movía +14, y no centraba en 6 intentos (5 de 30). Dos cosas: no se toca la altura
            # si ya está en tolerancia, y la ganancia la cierra la cámara (lo pedido contra lo que cambió el dz medido),
            # como el rumbo en ROTA
            if not self.bus:
                if self._dz_pedido is not None and abs(self._dz_pedido) > 0.002:
                    logrado = self._dz_ant - dz
                    if logrado * self._dz_pedido > 0:
                        self.g_z = min(1.5, max(0.2, self.g_z * self._dz_pedido / logrado))
                if self.oz is None:
                    self._dz_ant, self._dz_pedido = dz, (dz if abs(dz) > 0.005 else 0.0)
                dz_m = self._dz_pedido * self.g_z
                hecho_z = self._mover_z(obs, dz_m) if abs(self._dz_pedido) > 0.0015 else True
            else:
                hecho_z = self._mover_z(obs, dz) if abs(dz) > 0.0015 else True
            if hecho_b and hecho_z:
                if abs(lat) > 0.002:
                    self.desp_est += lat
                self._cambiar('MIDE', t)
            return 0, r, self._h()
        if e == 'CENTRA':
            # (11-dic, K paso 4) al DEJAR la cámara no ve (el IBC la tapa): el IBC va corrido en las uñas lo que se corrió
            # el desplazador al tomar (lo que estaba corrido en A + el error de llegada). Se vuelve al centro antes de
            # extender, así queda donde el equipo cree que está la bahía. Sin esto: 2 de 30 IBC a 2.2 y 2.8 cm
            d = self.desp_est
            if self._bits(4 if d > 0 else 8, abs(d) / V_DESPL):
                self.desp_est = 0.0
                self._cambiar('EXTIENDE', t)
            return 0, r, self._h()
        if e == 'ROTA':
            # girar en el lugar lo que dio el rumbo (la rueda a la receta); después la cámara mide otra vez
            r = self.recta + CL.RECETA['L'] * od.LADO_MOTRIZ
            if abs(obs['ang'] - r) > 1.0:
                return 0, r, self._h()
            # corta antes, lo que va a seguir girando por la inercia de la marcha (~0.35 s de su velocidad de giro): sin
            # esto pedía 1.6° y terminaba en −1.15, y oscilaba los 6 intentos (07-dic noche, 1 de 30 tomas)
            girado = abs(envolver(th - self.th_rota0))
            w = abs(envolver(th - getattr(self, '_th_prev', th))) / CL.DT
            self._th_prev = th
            if girado >= abs(self.giro_obj) - w * 0.35 - math.radians(0.05):
                self._cambiar('PARA_ROTA', t)
                return 0, r, self._h()
            return (25 if self.giro_obj > 0 else -25), r, self._h()     # (con la rueda a −96.6, marcha + gira a +θ)
        if e == 'PARA_ROTA':
            # quieto con la rueda donde está: enderezarla rodando todavía agregaba giro y corrimiento
            r = self.recta + CL.RECETA['L'] * od.LADO_MOTRIZ
            if abs(obs['vel']) < 0.002 and t - self.t_estado > 0.3:
                self._cambiar('ENDEREZA_ROTA', t)
            return 0, r, self._h()
        if e == 'ENDEREZA_ROTA':
            if abs(obs['ang'] - r) < 1.0 and t - self.t_estado > 0.3:
                self._cambiar('MIDE', t)
            return 0, r, self._h()
        # ── meter, levantar o dejar, sacar ──
        if e == 'EXTIENDE':
            res = self._mover_ext(obs, True)
            if res == 'PARADO':
                self.razon = f'HUECO_OCUPADO: el pantógrafo se paró a {self.ext_parado:.2f} m'
                self.fallo = 'HUECO_OCUPADO'
                self.deshacer = ['RETRAE', 'RETROCEDE']
                self._siguiente_deshacer(t)
            elif res:
                if tarea == 'deja':                 # la cámara no ve (el IBC la tapa): la cara del IBC a la cruz
                    self.avanza = CAM_ATRAS + UNA_L + 0.03 - CAM_ATRAS - EXT_MAX
                self._cambiar('AVANZA', t)
            return 0, r, self._h()
        if e == 'AVANZA':
            self.s_avanza += abs(obs['vel']) * CL.DT
            if self.s_avanza >= self.avanza:
                self.alt_toma0 = self._alt(obs)
                self._cambiar('SUBE' if tarea == 'toma' else 'NIVELA', t)
                return 0, r, self._h()
            return 25, r, self._h()
        if e == 'SUBE':
            if self._mover_z(obs, AGARRE):
                self.cargado = True
                self._cambiar('INCLINA', t)
            return 0, r, self._h()
        if e == 'INCLINA':
            if self._bits(1, 1.5 * INCLINA / V_INCLINA):            # al tope de 4°
                self._cambiar('RETRAE', t)
            return 0, r, self._h()
        if e == 'NIVELA':
            if self._bits(2, INCLINA / V_INCLINA):                  # a tiempo: de 4° a 0 (en 0 no hay tope)
                self._cambiar('BAJA', t)
            return 0, r, self._h()
        if e == 'BAJA':
            if self._mover_z(obs, -AGARRE):
                self.cargado = False
                self._cambiar('RETRAE', t)
            return 0, r, self._h()
        if e == 'RETRAE':
            if self._mover_ext(obs, False) is True:
                self.s_mov = 0.0
                self._cambiar('RETROCEDE', t)
            return 0, r, self._h()
        if e == 'RETROCEDE':
            self.s_mov += abs(obs['vel']) * CL.DT
            if self.s_mov >= self.s_avanza + self.aprox:
                self._d_rueda = False
                self._cambiar('DESGIRA', t)
                return 0, r, self._h()
            return -25, r, self._h()
        if e == 'DESGIRA':
            listo, m, r = self._desgira(obs, th)
            if listo:
                self._cambiar('ENDEREZA_SALE', t)
            return m, r, self._h()
        if e == 'ENDEREZA_SALE':
            if abs(obs['ang'] - r) < 1.0 and abs(obs['vel']) < 0.003 and t - self.t_estado > 0.5:
                self.k_tarea += 1
                tarea, k = self._tarea()
                if tarea == 'vuelve':
                    self._cambiar('VUELVE', t)
                else:
                    self._apuntar(self.x_slots[k])
                    self._cambiar('SIGUE' if self.x_giro > x + 0.02 else
                                  ('REVERSA' if self.x_giro < x - 0.02 else 'FRENA'), t)
            return 0, r, self._h()
        # ── el deshacer (fsm_falla) ──
        if e == 'D_TOMA':
            if self._mover_z(obs, self.alt_toma0 - self._alt(obs)):
                self._siguiente_deshacer(t)
            return 0, r, self._h()
        if e == 'D_RETRAE':
            if self._mover_ext(obs, False) is True:
                self._siguiente_deshacer(t)
            return 0, r, self._h()
        if e == 'D_RETROCEDE':
            # sale de la bahía (lo que entró: APROXIMA y lo de AVANZA) y desgira
            if self._d_sub is None:
                self._d_sub, self.s_mov = 'atras', 0.0
            if self._d_sub == 'atras':
                self.s_mov += abs(obs['vel']) * CL.DT
                if self.s_mov >= self.aprox + self.s_avanza:
                    self._d_sub, self._d_rueda = 'desgira', False
                    return 0, r, self._h()
                return -25, r, self._h()
            listo, m, r = self._desgira(obs, th)
            if listo:
                self._siguiente_deshacer(t)
            return m, r, self._h()
        if e == 'D_TRANSITO':
            if self._mover_z(obs, H_VIAJE - self._alt(obs)):
                self._siguiente_deshacer(t)
            return 0, r, self._h()
        return 0, None, dict(y=0, p=0, b=0)


# ═════════════════════════════════════════════════════════════════════════════════════════════════════════════
def bahias_taller(S, ks, ocupadas=()):
    """Las bahías del ciclo (el slot 'a' de cada una), con la y de la cara del IBC (la cruz + dorso + uña + 3 cm)."""
    P = CL.Programa(S, (CL.X0, CL.YCAR, 0.0), 'L', CL.bahia_taller(S, ks[0]))
    y_cara = P.fin_esperado[1] + DORSO + UNA_L + 0.03
    out = []
    for j, k in enumerate(ks):
        out.append(dict(nombre=f'b{k}', k=k, x=CL.bahia_taller(S, k), y_cara=y_cara, ibc=(j == 0) or (k in ocupadas)))
    return out


def un_ciclo(sitio='taller', ks=(0, 2), semilla=0, bus=True, k_hid=1.0, gz=False, gz_unas=False, verdad=None,
             tareas=None, ocupadas=(), unas_encendida=True, variante=None, t_max=1500.0, grabar=None):
    S = CL.cargar_sitio(sitio)
    B = bahias_taller(S, ks, ocupadas)
    rng = np.random.default_rng(1000 + semilla)
    p_ver = (CL.X0 + rng.uniform(-0.05, 0.05), CL.YCAR + rng.uniform(-0.02, 0.02), math.radians(rng.uniform(-1, 1)))
    v = dict(k_hid=k_hid)
    v.update(verdad or {})
    F = FuenteCiclo(S, v, p_ver, semilla, gz, variante, bahias=B, bus=bus, gz_unas=gz_unas)
    xs = {b['k']: b['x'] for b in B}
    tareas = tareas or [('toma', ks[0]), ('deja', ks[1]), ('toma', ks[1]), ('deja', ks[0])]
    P = ProgramaCiclo(S, xs, tareas, (CL.X0, CL.YCAR, 0.0), bus=bus,
                      ver_unas=(lambda: F.ver_unas(unas_encendida)))
    F.prog = P                                     # (solo para el PARO por estado: la planta no lee nada más del programa)
    if 'patina_en' in v:                           # (estado, k, metros): un patinazo la k-ésima vez que entra al estado
        pe = v['patina_en']
        orig_leer = F.leer

        def leer():
            reg = [t for t, e in P.registro if e == pe[0]]
            if 'patina' not in F.V and len(reg) >= pe[1]:
                F.V['patina'] = (F.t + 1.0, pe[2])
            return orig_leer()
        F.leer = leer
    try:
        CL.correr(F, P, grabar, t_max=t_max)
    finally:
        F.cerrar()
    # dónde quedó cada IBC contra su bahía
    fuera = []
    for i in F.ibcs:
        if i['presa'] and i['z'] > 0:
            continue
        b = min(B, key=lambda b: abs(b['x'] - i['x']))
        fuera.append((b['nombre'], round(100 * (i['x'] - b['x']), 1), round(100 * (i['y'] - b['y_cara']), 1)))
    hechas = sum(1 for t, e in P.registro if e == 'ENDEREZA_SALE')
    lleva = any(i['presa'] and i['z'] > 0 for i in F.ibcs)
    return dict(estado=P.estado, razon=P.razon, fallo=P.fallo, toques=len(F.toques), ext_max=F.ext_max,
                toques_det=F.toques[:3], empujones=F.empujones, lleva=lleva,
                contacto_ibc=getattr(F, 'contacto_ibc', False), media_una=F.media_una, ibcs=fuera, tareas=hechas,
                t=round(P.historia[-1][0], 1) if P.historia else 0.0, registro=P.registro)


def _uno(kw):
    try:
        r = un_ciclo(**kw)
    except Exception as ex:                       # una corrida que revienta se cuenta, no tumba la serie
        import traceback
        r = dict(estado='EXCEPCION', razon=repr(ex) + traceback.format_exc()[-300:], fallo=None, toques=0, ext_max=0,
                 toques_det=[], empujones=0, media_una=0, ibcs=[], tareas=0, t=0.0, registro=[])
    r['ult'] = [e for _, e in r.pop('registro', [])][-6:]
    return r


def serie(kws, jobs=None):
    """Varias corridas en paralelo (procesos): cada una es independiente (su semilla)."""
    jobs = jobs or int(os.environ.get('CICLO_JOBS', '0')) or max(1, (os.cpu_count() or 2) - 2)
    if jobs == 1:
        return [_uno(k) for k in kws]
    import multiprocessing as mp
    with mp.get_context('fork').Pool(jobs) as pool:
        return pool.map(_uno, kws, chunksize=1)


def resumen_control(rs, nombre):
    """Para los controles y las fallas: cómo terminó cada corrida (no se espera FIN)."""
    from collections import Counter
    c = Counter((r['estado'], r['fallo'] or '', 'extendió' if r['ext_max'] > 0.01 else 'no extendió',
                 f"toques {r['toques']}", f"emp {r['empujones']}", 'con IBC' if r.get('lleva') else 'sin IBC',
                 ' → '.join(r['ult'][-4:])) for r in rs)
    print(f'  {nombre}:', flush=True)
    for k, v in c.most_common():
        print(f'     {v:2d}× ', ' · '.join(x for x in k if x))
    return c


def resumen(rs, nombre):
    ok = [r for r in rs if r['estado'] == 'FIN' and r['toques'] == 0 and r['empujones'] == 0
          and all(abs(a) <= 2.0 and abs(b) <= 2.0 for _, a, b in r['ibcs'])]
    fuera = [x for r in rs for x in r['ibcs'] if abs(x[1]) > 2.0 or abs(x[2]) > 2.0]
    perd = [r for r in rs if r['estado'] == 'PERDIDO']
    dx = [abs(a) for r in rs for _, a, b in r['ibcs']]
    dy = [abs(b) for r in rs for _, a, b in r['ibcs']]
    print(f'  {nombre:42s} {len(ok):2d}/{len(rs)} ciclos completos y limpios · toques {sum(r["toques"] for r in rs)} · '
          f'empujones {sum(r["empujones"] for r in rs)} · IBC fuera de ±2 cm {len(fuera)} · PERDIDO {len(perd)} · '
          f'IBC x máx {max(dx or [0]):.1f} cm, y máx {max(dy or [0]):.1f} cm · '
          f't {np.median([r["t"] for r in rs]):.0f} s', flush=True)
    for r in rs:
        if r not in ok:
            print('     ', r['estado'], r['razon'], r['fallo'] or '', 'toques', r['toques_det'], 'emp', r['empujones'],
                  'ibcs', r['ibcs'], 'tareas', r['tareas'])
    return ok


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--aceptacion', action='store_true')
    ap.add_argument('--controles', action='store_true')
    ap.add_argument('--barrido', action='store_true', help='(b) sin bus: qué error de velocidad aguanta')
    ap.add_argument('--n', type=int, default=30)
    ap.add_argument('--sin-bus', action='store_true')
    ap.add_argument('--k-hid', type=float, default=1.0)
    ap.add_argument('--gz', action='store_true')
    ap.add_argument('--semilla', type=int, default=0)
    ap.add_argument('--uno', action='store_true')
    ap.add_argument('--sitio', default='taller')
    ap.add_argument('--ks', type=int, nargs=2, default=None, help='las dos bahías (taller 0 2; rethink 4 6)')
    a = ap.parse_args()
    KS = tuple(a.ks) if a.ks else ((4, 6) if a.sitio == 'rethink' else (0, 2))   # (11-dic)
    if a.uno:
        r = un_ciclo(semilla=a.semilla, bus=not a.sin_bus, k_hid=a.k_hid, gz=a.gz, gz_unas=a.gz)
        for x in r['registro']:
            print('   ', x)
        print({k: v for k, v in r.items() if k != 'registro'})
    elif a.aceptacion:
        rs = serie([dict(semilla=s, bus=not a.sin_bus, k_hid=a.k_hid, gz=a.gz, gz_unas=a.gz, sitio=a.sitio, ks=KS)
                    for s in range(a.n)], 1 if a.gz else None)
        resumen(rs, f'{a.sitio} {KS} · {"sin bus (b)" if a.sin_bus else "con bus (a)"} k_hid {a.k_hid}')
    elif a.barrido:
        for k in (0.5, 0.7, 0.85, 1.0, 1.15, 1.3, 1.5):
            rs = serie([dict(semilla=s, bus=False, k_hid=k) for s in range(a.n)])
            resumen(rs, f'sin bus (b), velocidad real × {k}')
    elif a.controles:
        n = a.n
        bus = not a.sin_bus
        resumen_control(serie([dict(semilla=s, bus=bus, unas_encendida=False, tareas=[('toma', 0)]) for s in range(n)]),
                'CONTROL cámara de las uñas apagada')
        resumen_control(serie([dict(semilla=s, bus=bus, tareas=[('toma', 0), ('deja', 2)], ocupadas=(2,)) for s in range(n)]),
                'HUECO_OCUPADO (B con un IBC)')
        for est, k in (('EXTIENDE', 1), ('SUBE', 1), ('RETRAE', 1), ('EXTIENDE', 2)):
            resumen_control(serie([dict(semilla=s, bus=bus, tareas=[('toma', 0), ('deja', 2)],
                                verdad=dict(paro_en=(est, k, 1.0, 4.0))) for s in range(n)]),
                    f'PARO 1 s después de entrar a {est} (vez {k}), rearme a los 4 s')
        resumen_control(serie([dict(semilla=s, bus=bus, tareas=[('toma', 0), ('deja', 2)],
                            verdad=dict(patina_en=('SIGUE', 2, 0.40))) for s in range(n)]),
                'PERDIDO cargado: patinazo de 40 cm en el traslado con el IBC')
    else:
        print(__doc__)
