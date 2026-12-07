#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · supervisor.py — la máquina de estados que no se pierde: PERDIDO (06-dic-2026).

Lo de sim/linea.html, en código: el equipo sabe qué TIENE que ver y cuándo, y si no lo ve, PARA. No adivina, no
re-localiza solo: el rearme es manual (como el del watchdog de docs/10). Estados: OK → PERDIDO (con la razón).

Qué vigila (cada una se puede apagar):
  1. CORTE INESPERADO: el sensor de línea cruza un borde de corte y en el mapa no hay ninguno del mismo tipo a ±30 cm de
     donde cree que está (linea.SensorLinea ya no lo usa; acá además se para).
  2. CORTE A DESTIEMPO: hay un borde a ±30 cm, pero el filtro lo rechaza (está a más de ~3σ de donde lo espera).
     Dos seguidos → PERDIDO (uno solo puede ser ruido).
  3. CORTE QUE NO LLEGÓ: mientras el sensor sigue su línea, lo que cree pasa por encima de un borde del mapa y el sensor
     no lo cruza en 30 cm → PERDIDO.
  4. NO ENCUENTRA LA LÍNEA: en tránsito, cree estar sobre una línea (a < 4 cm, rumbo < 10°) y el sensor no la ve
     durante 0.5 m → PERDIDO.
  6. PROTECTORES A DESTIEMPO (H, 07-dic): con la franja de RETHINK, la cámara oblicua lee el protector naranja de cada
     poste; si el filtro rechaza dos seguidos (están a más de ~3σ de donde los espera) → PERDIDO. Sin esta, un patinazo
     de 40 cm en tránsito se come los protectores y el equipo llega 40 cm corrido.
  5. POSTES: el conteo del LiDAR (lidar.Contador, sin mapa) no coincide con los postes que, según lo que cree, quedaron
     detrás del L2, durante más de 3 escaneos y lejos (> 15 cm) de un poste → PERDIDO.
"""
import math

import numpy as np

VENTANA = 0.30
DESTIEMPO_SEGUIDOS = 2
SIN_LINEA_M = 0.5
POSTES_SEGUIDOS = 3


class Supervisor:
    def __init__(self, mapa_linea=None, postes_x=None, montaje_x=-0.95, vigila=(1, 2, 3, 4, 5, 6)):
        self.mapa = mapa_linea
        self.postes = None if postes_x is None else np.array(postes_x) + 0.06
        self.montaje_x = montaje_x
        self.vigila = set(vigila)
        self.estado, self.razon, self.t = 'OK', '', None
        self.s = 0.0                     # metros andados (lo que cree)
        self.x_ant = None                # x que cree, en el paso anterior, mientras sigue la línea
        self.pend = {}                   # bordes que cree haber pasado y el sensor todavía no cruzó: clave → x
        self.visto = {}                  # clave → s cuando el sensor lo cruzó
        self.destiempo = 0
        self.sin_linea = 0.0
        self.postes_mal = 0
        self.prot_mal = 0

    @property
    def perdido(self):
        return self.estado == 'PERDIDO'

    def _perder(self, t, razon):
        if not self.perdido:
            self.estado, self.razon, self.t = 'PERDIDO', razon, t

    # ── la línea ──
    def linea(self, t, sensor, pose_cree, etapa, ds):
        """Después de sensor.paso(): sensor.lect (lo que ve ahora) y sensor.evento (si cruzó un borde)."""
        self.s += abs(ds)
        if self.mapa is None:
            return
        ev = sensor.evento
        if ev is not None:
            if ev[0] == 'sin_asociar' and 1 in self.vigila:
                self._perder(t, f'corte inesperado en la línea {ev[1]} (ninguno a ±30 cm de x {ev[4]:.2f})')
            elif ev[0] == 'borde':
                _, l, tipo, j, xe, ok = ev
                clave = (l, tipo, j)
                self.visto[clave] = self.s
                self.pend.pop(clave, None)
                self.destiempo = 0 if ok else self.destiempo + 1
                if self.destiempo >= DESTIEMPO_SEGUIDOS and 2 in self.vigila:
                    self._perder(t, f'cortes a destiempo en la línea {l} (x {xe:.2f}): el filtro no los espera ahí')
        th = pose_cree[2]
        # el punto que lee la cámara activa (06-dic, noche: la cámara al costado no lee en el eje de carga)
        pts = sensor.puntos_cree(pose_cree) if hasattr(sensor, 'puntos_cree') else [pose_cree[:2]]
        x, y = pts[sensor.cam] if getattr(sensor, 'cam', None) is not None else pts[0]
        lect = sensor.lect
        if lect is None:
            self.x_ant = None
            self.pend.clear()
        else:
            l = lect[0]
            if self.x_ant is not None and 3 in self.vigila:
                lo, hi = min(self.x_ant, x), max(self.x_ant, x)
                for tipo, col in (('ini', 0), ('fin', 1)):
                    b = self.mapa.c[l][:, col]
                    for j in np.where((b > lo) & (b <= hi))[0]:
                        clave = (l, tipo, int(j))
                        if self.s - self.visto.get(clave, -9.0) > 0.6:
                            self.pend[clave] = (float(b[j]), math.copysign(1, self.x_ant - b[j]))
            self.x_ant = x
            for clave, (xb, antes) in list(self.pend.items()):
                if math.copysign(1, x - xb) == antes:       # volvió a cruzarlo hacia atrás (para y vuelve): ya no se espera
                    del self.pend[clave]
                elif abs(x - xb) > VENTANA:
                    self._perder(t, f'el corte de x {xb:.2f} (línea {clave[0]}) no llegó: ya cree estar {100 * abs(x - xb):.0f} cm más allá')
                    break
        # 4. no encuentra la línea
        if 4 in self.vigila and etapa == 'TRANSITO' and abs(math.cos(th)) > math.cos(math.radians(10)):
            # (H, 07-dic) «no la ve» es también leer dentro de un hueco que el MAPA no tiene (franja borrada): con la
            # franja pintada la regla 1 va apagada (un tramo gastado no es un corte) y es esta la que para, a los 0.5 m
            cerca = [l for l in self.mapa.y for p in pts if abs(p[1] - self.mapa.y[l]) < 0.04
                     and not ((p[0] >= self.mapa.c[l][:, 0]) & (p[0] <= self.mapa.c[l][:, 1])).any()]
            if cerca and (lect is None or lect[2]):
                self.sin_linea += abs(ds)
                if self.sin_linea > SIN_LINEA_M:
                    self._perder(t, f'no encuentra la línea {cerca[0]}: {100 * self.sin_linea:.0f} cm creyendo estar encima')
            else:
                self.sin_linea = 0.0
        else:
            self.sin_linea = 0.0

    # ── los protectores naranja (la franja de RETHINK) ──
    def protector(self, t, ok, x):
        if 6 not in self.vigila:
            return
        self.prot_mal = 0 if ok else self.prot_mal + 1
        if self.prot_mal >= DESTIEMPO_SEGUIDOS:
            self._perder(t, f'protectores a destiempo (x {x:.2f}): el filtro no los espera ahí')

    # ── los postes ──
    def conteo(self, t, contador, pose_cree):
        if self.postes is None or contador is None or 5 not in self.vigila:
            return
        x_l2 = pose_cree[0] + self.montaje_x * math.cos(pose_cree[2])
        esperado = int((self.postes < x_l2).sum())
        cerca = np.min(np.abs(self.postes - x_l2)) < 0.15
        if contador.n != esperado and not cerca:
            self.postes_mal += 1
            if self.postes_mal > POSTES_SEGUIDOS:
                self._perder(t, f'el LiDAR contó {contador.n} postes detrás y lo que cree dice {esperado}')
        else:
            self.postes_mal = 0
