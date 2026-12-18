#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · campo_linea.py — el programa de campo del line follower (encargo J, 07-dic-2026). NO es otra simulación: es lo
que corre en la i3, con tres fuentes intercambiables y el mismo código en el medio (sin un solo «if sim»):

    python3 sim-gazebo/campo_linea.py --sim [--gz [--ventana]] [--sitio taller] [--semilla 0] [--grabar <carpeta>]
    py sim-gazebo\\campo_linea.py --equipo COM6 --sitio taller [--grabar <carpeta>]          # en la i3
    python3 sim-gazebo/campo_linea.py --repetir <carpeta>       # lo grabado, por el mismo programa: tiene que dar igual
    python3 sim-gazebo/campo_linea.py --aceptacion [--n 30]      # la prueba de aceptación del taller, en la sim
    python3 sim-gazebo/campo_linea.py --i3                       # ¿le alcanza a la i3? (CPU, latencia, 50 ms)
    python3 sim-gazebo/campo_linea.py --ciclo 0 2 --sim [--gz] [--sin-bus]   # el ciclo: toma en 0, deja en 2, y vuelta

| Pieza | --sim | --sim --gz | --equipo | --repetir |
|---|---|---|---|---|
| cámaras | geométricas: la franja proyectada con el montaje VERDADERO y leída con el CREÍDO | Gazebo (franja_mundo) | dos webcams (MJPG) | lo grabado |
| odometría | la planta (odometria.avanzar_rueda con escala, recta y e verdaderos) | la misma | líneas T del ESP | lo grabado |
| mando | la planta | la planta | «L m= r= e=» al ESP (teleop_wasd.ino), como recta_auto.py | — |

LO QUE HACE (la prueba de aceptación del taller, docs/26 fase 2, sin inserción):
  QUIETO   2 s quieto: ve la línea con la cámara de su lado y la pose no se mueve (si no, no arranca)
  SIGUE    sigue la franja (o la cinta) por el carril, contando los protectores (o las cajas), hasta la x del giro
  FRENA    marcha 0 hasta que la velocidad es 0
  RUEDA    la rueda a la receta (−96.6° si la bahía es la izquierda, +74.9° la derecha) con el equipo quieto
  GIRA     90° con la odometría (el EKF)
  ENDEREZA la rueda a 0
  APROXIMA 7 cm hacia el rack
  FIN      el eje de carga tendría que estar en la cruz de tiza
  PERDIDO  (supervisor) no ve la línea 0.5 m creyendo estar encima · 2 protectores seguidos rechazados · se fue 30 cm
           de la línea o 10° · sin líneas del ESP 0.5 s. Marcha 0 y no se mueve más: el rearme es manual (otra corrida)
El paro de verdad es el pedal (maje). Si este programa se cae, el watchdog del ESP pone todo en cero a los 200 ms.

EL MARCO es el del sitio (sitios/*.json): centro del pasillo y = 0, primer poste en x = 0, +x hacia el fondo; la pose
es la del medio del eje de carga.
"""
import json
import math
import os
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, 'percepcion'))
import camara_franja as CF                                     # noqa: E402
import odometria as od                                         # noqa: E402
from ekf import EKF, envolver                                  # noqa: E402

DT = 0.05                      # el programa late cada 50 ms (la línea L al ESP; el watchdog es de 200)
DT_CAM = 0.10                  # las cámaras, a 10 cuadros por segundo
M_POR_MS = 60 / 0.04           # unidades de marcha por m/s (01-dic: 60 en tortuga = 0.04 m/s)
RECETA = {'L': -96.6, 'R': 74.9}
YCAR = 0.349                   # el carril: el eje del equipo a ±0.349 del centro (linea.YCAR)
PARA_TODO = ('PERDIDO', 'FIN', 'FALLA', 'PARADA', 'HUECO_NO_VISTO')   # marcha, rueda e hidráulica en cero
TERMINA = ('PERDIDO', 'FIN', 'PARADA', 'HUECO_NO_VISTO')
X0 = -0.5                      # la cruz de salida: el eje de carga en x −0.5, la cámara (x −0.45) sobre la cinta (que empieza en −1.30)


def cargar_sitio(nombre):
    with open(os.path.join(AQUI, 'sitios', f'{nombre}.json'), encoding='utf-8') as fh:
        return json.load(fh)


def montaje_de(cam, lado):
    return CF.montaje(lado, cam['h'], cam['alfa_grados'], cam['x'], abs(cam['y']))


def calib(cam):
    d = np.load(os.path.join(RAIZ, cam['calib']), allow_pickle=True)
    return d['camera_matrix'], d['dist_coeffs'].ravel()


def cuadro(bgr, cinta='amarilla'):
    """Un cuadro de cámara → (jpg, lo que la etapa 1 saca de él). El cuadro pasa SIEMPRE por un JPEG (calidad 90), en
    vivo y al repetir: así lo que se graba es exactamente lo que se procesó, y la repetición da bit a bit lo mismo."""
    import cv2
    jpg = cv2.imencode('.jpg', bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()
    return jpg, etapa1(jpg, cinta)


def etapa1(jpg, cinta='amarilla'):
    import cv2
    rgb = cv2.cvtColor(cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    return dict(franja=CF.bordes_px(rgb, cinta), pies=CF.pies_px(rgb) if cinta == 'amarilla' else [])


# ══ las fuentes ════════════════════════════════════════════════════════════════════════════════════════════
class FuenteSim:
    """La planta: el equipo VERDADERO (escala, recta, e y montaje de cámaras que pueden no ser los del sitio) y lo que
    ven sus cámaras. gz=False: la franja proyectada con el montaje verdadero (etapa 1 sintética, píxeles); gz=True:
    imágenes de Gazebo (franja_mundo). La salida tiene la misma forma que la del equipo."""

    def __init__(self, sitio, verdad=None, pose0=(X0, YCAR, 0.0), semilla=0, gz=False, variante='taller_amarilla'):
        self.S = sitio
        v = dict(escala=1.0, recta=sitio['odometria']['recta_0x184_grados'], e=sitio['odometria']['e_motriz_m'],
                 cams={k: dict(c) for k, c in sitio['camaras'].items()}, ruido_ang=0.1, ruido_px=0.4)
        v.update(verdad or {})
        self.V = v
        self.rng = np.random.default_rng(semilla)
        self.q = tuple(pose0)
        self.t, self.v, self.dist = 0.0, 0.0, 0.0
        self.ang = v['recta']                         # la lectura del 0x184 con la rueda recta
        self.cmd = (0, None)
        self.K = {k: calib(c) for k, c in v['cams'].items()}
        self.mont = {k: montaje_de(c, k) for k, c in v['cams'].items()}
        self.t_cam = -1.0
        # (11-dic) Gazebo renderiza las cámaras en el montaje VERDADERO, como la etapa sintética. Antes las ponía siempre en
        # el nominal: con verdad_mal() el programa calibraba contra un montaje que no era el que se veía (rumbo 3.4°)
        self.gz = CF.Gz(variante, cams=(v['cams'] if verdad and 'cams' in verdad else None)) if gz else None
        self.linea = {} if v.get('sin_linea') else self._lineas()
        # los tramos sin línea DE VERDAD: los del sitio, salvo que la verdad diga otros (un IBC que nadie relevó)
        self.huecos = v.get('huecos') or {l['lado']: l.get('huecos', []) for l in sitio['lineas']}

    def _lineas(self):
        # (11-dic) dy_linea: la línea de VERDAD corrida hacia afuera (+) respecto de lo que dice el sitio, por lado. En
        # RETHINK la franja no está medida (1.35–1.47 de la foto): esto es cuánto cuesta no medirla
        dy = self.V.get('dy_linea', {})
        out = {}
        for l in self.S['lineas']:
            s = 1 if l['lado'] == 'L' else -1
            yi = abs(l['y_interior']) + dy.get(l['lado'], 0.0)
            out[l['lado']] = (s * yi, s * (yi + l['ancho']))
        return out

    def mandar(self, m, r, e=0, y=0, p=0, b=0):
        self.cmd = (m, r)
        self.hid = (int(y), int(p), int(b))

    def leer(self):
        """Avanza DT y devuelve lo que daría el equipo: t, dist, ang, vel y (cada DT_CAM) lo que ven las cámaras."""
        m, r = self.cmd
        v_obj = m / M_POR_MS
        self.v += (v_obj - self.v) * min(1.0, DT / 0.30)
        if r is not None:                             # el lazo del timón del ESP lleva el 0x184 a r, a 50 °/s
            d = r - self.ang
            self.ang += max(-50 * DT, min(50 * DT, d)) if abs(d) > 0.5 else 0.0
        delta = od.LADO_MOTRIZ * math.radians(self.ang - self.V['recta'])
        self.q = od.avanzar_rueda(self.q, self.v, delta, DT, e=self.V['e'])
        pt = self.V.get('patina')                     # (t, metros): la rueda patina; el equipo se corre sin que el ESP lo cuente
        if pt and pt[0] <= self.t < pt[0] + DT:
            x, y, th = self.q
            self.q = (x + pt[1] * math.cos(th), y + pt[1] * math.sin(th), th)
        self.dist += self.v * DT / self.V['escala']   # el ESP integra con SU escala (la verdadera es escala × eso)
        self.t += DT
        obs = dict(t=self.t, dist=self.dist, ang=self.ang + self.V['ruido_ang'] * self.rng.standard_normal(),
                   vel=self.v / self.V['escala'], can='OPERACIONAL', pix=None)
        if self.t - self.t_cam >= DT_CAM - 1e-9:
            self.t_cam = self.t
            obs['pix'] = self._camaras()
        return obs

    def _camaras(self):
        if self.gz is not None:
            imgs = self.gz.tomar(self.q)
            if imgs is None:                          # Gazebo no mandó cuadro: como una cámara que no entregó
                return {}
            out = {}
            for k in ('izq', 'der'):
                jpg, p = cuadro(imgs[k][:, :, ::-1].copy())
                p['jpg'] = jpg
                out[k] = p
            return out
        out = {}
        x, y, th = self.q
        c, s = math.cos(th), math.sin(th)
        for lado in ('izq', 'der'):
            K, dist = self.K[lado]
            R, C = self.mont[lado]
            # los dos bordes de las dos líneas, en el marco del equipo, a lo largo de la vista; proyectados con el
            # montaje VERDADERO: lo que la etapa 1 sacaría de la imagen
            us, vi, vo = [], [], []
            for L, (yi, ye) in self.linea.items():
                xs = np.linspace(-3, 3, 600)
                for a_, b_ in self.huecos.get(L, []):           # donde no hay línea que ver
                    xs = xs[(x + xs < a_) | (x + xs > b_)]
                pts_i = np.c_[x + xs, np.full_like(xs, yi)]
                pts_e = np.c_[x + xs, np.full_like(xs, ye)]
                a = [np.c_[(p[:, 0] - x) * c + (p[:, 1] - y) * s, -(p[:, 0] - x) * s + (p[:, 1] - y) * c,
                           np.zeros(len(p))] for p in (pts_i, pts_e)]
                pi_, pe_ = (CF.al_pixel(P, K, dist, R, C) for P in a)
                ok = np.all(np.isfinite(pi_), 1) & np.all(np.isfinite(pe_), 1)
                # delante de la cámara
                for P, idx in ((a[0], 0),):
                    Pc = (R @ (P - C).T).T
                    ok &= Pc[:, 2] > 0.05
                for k in range(0, 640, 4):
                    j = np.where(ok & (np.abs(pi_[:, 0] - k) < 2.6))[0]
                    if not len(j):
                        continue
                    j = j[0]
                    v1, v2 = sorted((pi_[j, 1], pe_[j, 1]))
                    if v2 < 0 or v1 > 480:
                        continue
                    us.append(float(k))
                    vi.append(max(-0.5, v1) + self.V['ruido_px'] * self.rng.standard_normal())
                    vo.append(min(480.5, v2) + self.V['ruido_px'] * self.rng.standard_normal())
            # los pies de los protectores / cajas
            pies = []
            lg = self.S['longitudinales']
            for L, (yi, ye) in self.linea.items():
                sL = 1 if L == 'L' else -1
                for xp in postes_x(self.S):
                    xs = xp + np.linspace(-lg['largo'] / 2, lg['largo'] / 2, 30)
                    P = np.c_[(xs - x) * c + (sL * lg['cara_y'] - y) * s, -(xs - x) * s + (sL * lg['cara_y'] - y) * c,
                              np.zeros(30)]
                    Pc = (R @ (P - C).T).T
                    if (Pc[:, 2] < 0.05).any():
                        continue
                    px = CF.al_pixel(P, K, dist, R, C)
                    if not np.isfinite(px).all() or (px[:, 0] < 2).any() or (px[:, 0] > 638).any() or (px[:, 1] < 0).any() or (px[:, 1] > 478).any():
                        continue
                    pies.append((px[:, 0], px[:, 1] + self.V['ruido_px'] * self.rng.standard_normal(30)))
            out[lado] = dict(franja=(np.array(us), np.array(vi), np.array(vo)), pies=pies)
        return out

    def cerrar(self):
        if self.gz is not None:
            self.gz.cerrar()


def postes_x(S):
    """La x del medio de cada poste (o caja) del sitio."""
    p = S['postes']
    xs = []
    x0 = p['x0']
    for inicio, n in p['tramos']:
        xs += [inicio + k * p['paso'] + 0.06 for k in range(n + 1)]
    return np.array(xs)


class FuenteEquipo:
    """El equipo de verdad: el ESP con teleop_wasd.ino (líneas T, «L m= r= e=», como herramientas/rig/recta_auto.py) y
    las dos webcams. Sin probar contra el fierro (07-dic): lo que se pudo probar es que habla el mismo protocolo que
    recta_auto.py, que sí anduvo el 01-dic."""

    def __init__(self, sitio, puerto, cams=(0, 1)):
        import cv2
        import serial
        import threading
        self.S = sitio
        self.ser = serial.Serial()                # DTR/RTS en bajo ANTES de abrir: el ESP no se reinicia (recta_auto.py)
        self.ser.port, self.ser.baudrate, self.ser.timeout = puerto, 115200, 0.2
        self.ser.dtr = self.ser.rts = False
        try:
            self.ser.open()
        except OSError:                           # un pty (el ESP falso de las pruebas) no tiene DTR
            self.ser = serial.Serial(puerto, 115200, timeout=0.2, dsrdtr=False, rtscts=False)
        self.T, self.tT = {}, 0.0
        self.vivo = True
        threading.Thread(target=self._lector, daemon=True).start()
        api = cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY
        self.caps = {}
        self.parar = threading.Event()
        for lado, idx in zip(('izq', 'der'), cams):
            cap = cv2.VideoCapture(idx, api)
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
            cap.set(cv2.CAP_PROP_FOCUS, sitio['camaras'][lado].get('foco', 30))
            self.caps[lado] = cap
        # cada cámara en su hilo, que se queda con el último cuadro: cap.read() espera el próximo cuadro (~34 ms a 30
        # cps, medido en superspeed), y dos lecturas seguidas en el lazo de 50 ms atrasarían la línea al ESP
        self.ult = {}
        self.hilos = []
        for lado, cap in self.caps.items():
            h = threading.Thread(target=self._camara, args=(lado, cap), daemon=True)
            h.start()
            self.hilos.append(h)
        # el ESP tiene que estar ARMADO y el CAN OPERACIONAL (como deja el equipo teleop_wasd.py o recta_auto.py): este
        # programa no arma ni cicla la llave
        t0 = time.time()
        while not self.T:
            if time.time() - t0 > 3:
                self.cerrar()
                sys.exit('No llegan líneas T del ESP: ¿teleop_wasd cargado? ¿la ventana del teleop sigue abierta?')
            time.sleep(0.1)
        time.sleep(0.5)
        if not (self.T.get('arm') == '1' and self.T.get('can') == 'OPERACIONAL' and float(self.T.get('hz184', 0)) > 0):
            self.cerrar()
            sys.exit(f"El ESP no está armado con el equipo prendido (arm={self.T.get('arm')} can={self.T.get('can')} "
                     f"hz184={self.T.get('hz184')}). Armalo con recta_auto.py (X, llave OFF, A, llave ON) y volvé.")
        self.mandar_crudo('Z')                    # la odometría del ESP a cero
        for _ in range(10):
            self.mandar(0, None)
            time.sleep(0.05)
        print('  Pedal REAL: maje arriba del pedal, nadie a menos de 2.5 m.')
        print('  Tiza: la cruz de SALIDA bajo el medio del eje de carga. Enter = arranco. Durante: Enter = PARAR.')
        listo = threading.Event()
        threading.Thread(target=lambda: (input(), listo.set()), daemon=True).start()
        while not listo.is_set():
            self.mandar(0, None)
            time.sleep(0.05)
        self.parar = threading.Event()
        threading.Thread(target=lambda: (input(), self.parar.set()), daemon=True).start()
        self.t0 = time.time()
        self.t_cam = -1.0
        self.cinta = 'negra' if sitio['lineas'][0]['color'] == 'negra' else 'amarilla'

    def _camara(self, lado, cap):
        while self.vivo:
            ok, bgr = cap.read()
            if ok:
                self.ult[lado] = (time.time(), bgr)

    def _lector(self):
        buf = b''
        while self.vivo:
            try:
                buf += self.ser.read(512)
            except Exception:
                return
            while b'\n' in buf:
                l, buf = buf.split(b'\n', 1)
                l = l.decode(errors='ignore').strip()
                if l.startswith('T '):
                    d = dict(p.split('=', 1) for p in l[2:].split() if '=' in p)
                    self.T, self.tT = d, time.time()

    def mandar_crudo(self, txt):
        self.ser.write((txt + '\n').encode())

    def mandar(self, m, r, e=0, y=0, p=0, b=0):
        # y: elevación (+ = uñas ABAJO), p: pantógrafo (+ = afuera), b: bits N 8 / S 4 (desplazador izq / der),
        # E 2 / W 1 (puntas abajo / arriba) — teleop_wasd.ino
        rr = '-' if r is None else f'{r:.2f}'
        self.ser.write(f'L m={int(m)} y={int(y)} p={int(p)} b={int(b) & 15} h=0 r={rr} e={int(e)}\n'.encode())

    def leer(self):
        time.sleep(max(0.0, DT - ((time.time() - self.t0) % DT)))
        t = time.time() - self.t0
        T = dict(self.T)
        f = lambda k: float(T.get(k, 'nan'))
        obs = dict(t=t, dist=f('dist'), ang=f('ang'), vel=f('vel'), can=T.get('can'),
                   viejo=time.time() - self.tT > 0.5, parar=self.parar.is_set(), pix=None)
        if t - self.t_cam >= DT_CAM:
            import cv2
            self.t_cam = t
            pix = {}
            for lado in self.caps:
                t_c, bgr = self.ult.pop(lado, (0.0, None))
                if bgr is None or time.time() - t_c > 0.2:     # sin cuadro nuevo: esa cámara no entrega
                    continue
                jpg, p = cuadro(bgr, self.cinta)
                p['jpg'] = jpg
                pix[lado] = p
            obs['pix'] = pix
        return obs

    def cerrar(self):
        self.mandar(0, None)
        self.vivo = False
        for h in getattr(self, 'hilos', []):     # que suelten cap.read() antes de liberar (si no, core al salir)
            h.join(1.0)
        for c in self.caps.values():
            c.release()
        if self.ser.is_open:
            self.ser.close()


class FuenteRepeticion:
    """Lo grabado con --grabar: cada tick (t, dist, ang, vel y los píxeles de la etapa 1, o los cuadros si se
    guardaron), en orden. mandar() solo anota, para comparar con lo que se mandó en el equipo."""

    def __init__(self, carpeta, cinta='amarilla'):
        with open(os.path.join(carpeta, 'ticks.jsonl'), encoding='utf-8') as fh:
            self.ticks = [json.loads(l) for l in fh]
        self.k = 0
        self.mandado = []
        self.carpeta = carpeta
        self.cinta = cinta

    def mandar(self, m, r, e=0):
        self.mandado.append((m, None if r is None else round(r, 4)))

    def leer(self):
        if self.k >= len(self.ticks):
            return None
        d = dict(self.ticks[self.k])
        self.k += 1
        if d.get('pix') is not None:
            pix = {}
            for lado, p in d['pix'].items():
                if 'cuadro' in p:                     # con el cuadro grabado: la etapa 1 se corre de nuevo sobre él
                    with open(os.path.join(self.carpeta, 'cuadros', p['cuadro']), 'rb') as fj:
                        pix[lado] = etapa1(fj.read(), self.cinta)
                else:                                 # sin cuadros (--sim geométrica): lo que dio la etapa 1
                    pix[lado] = dict(franja=tuple(np.array(a) for a in p['franja']),
                                     pies=[(np.array(a), np.array(b)) for a, b in p['pies']])
            d['pix'] = pix
        return d

    def cerrar(self):
        pass


# ══ el programa ═════════════════════════════════════════════════════════════════════════════════════════════
class Programa:
    """El mismo con cualquier fuente. Estima la pose (EKF: odometría + franja + protectores), decide (la FSM de la
    prueba de aceptación) y manda (marcha y rueda)."""

    def __init__(self, sitio, pose0=(X0, YCAR, 0.0), lado_bahia='L', x_slot=None, marcha=150, marcha_giro=60):
        self.S = sitio
        o = sitio['odometria']
        self.recta, self.e = o['recta_0x184_grados'], o['e_motriz_m']
        self.ekf = EKF(pose0, np.diag([0.03, 0.03, math.radians(1.0)]) ** 2, rueda=True, e=self.e)
        self.K = {k: calib(c) for k, c in sitio['camaras'].items()}
        self.mont = {k: montaje_de(c, k) for k, c in sitio['camaras'].items()}
        self.cinta = 'negra' if sitio['lineas'][0]['color'] == 'negra' else 'amarilla'
        self.ancho = sitio['lineas'][0]['ancho']
        self.lineas = {l['lado']: (1 if l['lado'] == 'L' else -1) * abs(l['y_interior']) for l in sitio['lineas']}
        # los tramos conocidos donde la línea no se ve (borrada, tapada por un IBC): se relevan en el sitio
        self.huecos = {l['lado']: l.get('huecos', []) for l in sitio['lineas']}
        self.PX = postes_x(sitio)
        self.cara = sitio['longitudinales']['cara_y']
        self.lado_bahia = lado_bahia
        self.x_slot = x_slot
        self.y_car = pose0[1]
        self.marcha, self.marcha_giro = marcha, marcha_giro
        self.estado, self.razon = 'QUIETO', ''
        self.t_estado = None
        self.dist_ant = None
        self.sin_linea = 0.0
        self.rech_seguidos = 0
        self.contados = set()
        self.visto = {}
        self.t_actual = 0.0
        self.th0 = None
        self.s_aprox = 0.0
        self.historia = []
        self.n_lat = self.n_prot = self.n_rech = 0
        import linea as LN
        # dónde arrancar el giro para que el eje termine en el slot: la receta + 7 cm (turno_carril.x_inicio)
        # la cruz de tiza: donde termina el eje con el modelo de serie (e 0.325)
        rel = LN.correr((0.0, 0.0, 0.0), [dict(d=RECETA[lado_bahia], sen=1, giro=90), dict(d=0, sen=1, s=0.07)])[1]
        # dónde arrancar el giro: con la e DEL SITIO (la calibrada), que mueve el eje distinto en el giro
        mio = self._giro_rel(RECETA[lado_bahia])
        self.x_giro = None if x_slot is None else x_slot - mio[0]
        # y lo que falta hacia el rack lo pone APROXIMA (con otra e el giro deja el eje más cerca o más lejos)
        self.aprox = 0.07 + abs(rel[1]) - abs(mio[1])
        self.fin_esperado = None if x_slot is None else (x_slot, self.y_car + rel[1], math.copysign(math.pi / 2, rel[1]))

    def _giro_rel(self, d_grados):
        """(x, y) del eje de carga tras girar 90° con la rueda a d_grados y avanzar 7 cm, con la e y el WB del sitio."""
        p, dl = (0.0, 0.0, 0.0), math.radians(d_grados)
        while abs(p[2]) < math.pi / 2:
            p = od.avanzar_rueda(p, 0.001, dl, 1.0, e=self.e)
        p = od.avanzar_rueda(p, 0.07, 0.0, 1.0, e=self.e)
        return p

    # ── la percepción ──
    def _franja(self, lado, f):
        K, dist = self.K[lado]
        R, C = self.mont[lado]
        det = CF.ajustar_franja(*f, lado, K, dist, R, C, self.cinta, self.ancho)
        if det is None:
            return False
        x, y, th, _, _ = self.ekf.x
        c, s = math.cos(th), math.sin(th)
        L = 'L' if (lado == 'izq') == (c > 0) else 'R'
        Ys = self.lineas[L]
        sy = 1 if lado == 'izq' else -1
        xc = C[0]
        if abs(c) < 0.5:
            return False
        h_y = (Ys - y - xc * s) / c
        z = np.array([sy * det['y_in'], det['th']])
        h = np.array([h_y, math.atan(math.tan(-th))])
        dh_dth = (-xc * c * c + (Ys - y - xc * s) * s) / (c * c)
        H = [[0, -1 / c, dh_dth, 0, 0], [0, 0, -1, 0, 0]]
        self.n_lat += 1
        self.ekf.update_no_lineal(z, h, H, np.diag([0.004, math.radians(1.0)]) ** 2, angulo=(1,))
        return True

    def _pies(self, lado, pies):
        K, dist = self.K[lado]
        R, C = self.mont[lado]
        for xd, Lp in CF.ajustar_pies(pies, K, dist, R, C, self.S['longitudinales'].get('largo')):
            x, y, th, _, _ = self.ekf.x
            c, s = math.cos(th), math.sin(th)
            L = 'L' if (lado == 'izq') == (c > 0) else 'R'
            Yp = (1 if L == 'L' else -1) * self.cara
            hs = (self.PX - x) * c + (Yp - y) * s
            j = int(np.argmin(np.abs(hs - xd)))
            if abs(hs[j] - xd) > 0.5:
                continue
            H = [[-c, -s, -(self.PX[j] - x) * s + (Yp - y) * c, 0, 0]]
            ok = self.ekf.update_no_lineal([xd], [hs[j]], H, [[0.01 ** 2]])
            self.n_prot += 1
            self.n_rech += not ok
            self.rech_seguidos = 0 if ok else self.rech_seguidos + 1
            if ok:
                self.contados.add((L, j))
                self.visto[(L, j)] = self.t_actual
            if self.rech_seguidos >= 2:
                self._perder('2 protectores seguidos rechazados (¿patinó?)')

    def _perder(self, razon):
        if self.estado not in ('PERDIDO', 'FIN'):
            self.estado, self.razon = 'PERDIDO', razon

    def _cambiar(self, est, t):
        self.estado, self.t_estado = est, t

    # ── un tick ──
    def paso(self, obs):
        t, vio = self._percibir(obs)
        return self._decidir(obs, t, vio)

    def _percibir(self, obs):
        """La pose: EKF con la odometría, la franja y los protectores; y el supervisor de SIGUE. (K paso 4: separado de
        _decidir para que el ciclo, ciclo.py, use la misma percepción con más estados.)"""
        t = obs['t']
        self.t_actual = t
        if self.t_estado is None:
            self.t_estado = t
        if obs.get('parar'):
            self._perder('parado a mano (Enter)')
        if obs.get('viejo') or obs.get('can') not in (None, 'OPERACIONAL'):
            self._perder('sin líneas del ESP o CAN caído')
        delta = od.LADO_MOTRIZ * math.radians(obs['ang'] - self.recta)
        if self.dist_ant is not None:
            ds = obs['dist'] - self.dist_ant
            self.ekf.predict(ds / DT, delta, DT)
        self.dist_ant = obs['dist']
        vio = False
        if obs.get('pix'):
            for lado, p in obs['pix'].items():
                vio |= self._franja(lado, p['franja'])
                # los protectores, solo a lo largo del pasillo (girando, el pie se ve de costado y no vale)
                if p.get('pies') and self.estado in ('QUIETO', 'SIGUE', 'FRENA') \
                        and abs(math.cos(self.ekf.x[2])) > 0.985:
                    self._pies(lado, p['pies'])
        x, y, th, _, _ = self.ekf.x
        # supervisor: en SIGUE la línea tiene que verse
        if self.estado == 'SIGUE' and obs.get('pix') is not None:
            xcam = x + self.mont['izq'][1][0] * math.cos(th)
            L = 'L' if math.cos(th) > 0 else 'R'
            en_hueco = any(a - 0.35 <= xcam <= b + 0.35 for a, b in self.huecos.get(L, []))
            self.sin_linea = 0.0 if (vio or en_hueco) else self.sin_linea + abs(obs['vel']) * DT_CAM
            if self.sin_linea > 0.5:
                self._perder(f'no ve la línea hace {100 * self.sin_linea:.0f} cm')
            if abs(y - self.y_car) > 0.30 or abs(envolver(th)) > math.radians(10):
                self._perder('se fue de la línea (30 cm o 10°)')
        return t, vio

    def _decidir(self, obs, t, vio):
        x, y, th, _, _ = self.ekf.x
        m, r = 0, None
        e = self.estado
        if e == 'QUIETO':
            r = None
            if t - self.t_estado > 2.0:
                if vio or self.n_lat > 5:
                    self._cambiar('SIGUE', t)
                else:
                    self._perder('quieto: no ve la línea')
        elif e == 'SIGUE':
            # sin δ = WB (K1 (y − y_car) + K2 θ), como recta_auto.py (crítico, se asienta en ~3 m)
            sn = max(-math.sin(math.radians(10)), min(math.sin(math.radians(10)),
                                                    od.WB * (1.0 * (y - self.y_car) + 2.0 * th)))
            r = self.recta + math.degrees(math.asin(sn)) * od.LADO_MOTRIZ
            falta = self.x_giro - x if self.x_giro is not None else 9e9
            v = min(self.marcha, max(25, falta * 2.0 * M_POR_MS * 0.1))     # frena al acercarse
            m = int(round(v))
            if falta <= 0.005:
                self._cambiar('FRENA', t)
                m = 0
        elif e == 'FRENA':
            # al frenar, la caja de la bahía tiene que estar a la vista de la cámara del lado de la línea y aceptada:
            # si no, la x está mal (un patinazo entre cajas no se ve de otra forma)
            if abs(obs['vel']) < 0.003 and t - self.t_estado > 1.0:
                xcam = x + self.mont['izq'][1][0] * math.cos(th)
                j = int(np.argmin(np.abs(self.PX - xcam)))
                if self.visto.get((self.lado_bahia, j), -1) >= self.t_estado:
                    self._cambiar('RUEDA', t)
                else:
                    self._perder(f'al frenar no ve la caja {j} de la bahía')
        elif e == 'RUEDA':
            r = self.recta + RECETA[self.lado_bahia] * od.LADO_MOTRIZ
            if abs(obs['ang'] - r) < 1.0 and t - self.t_estado > 0.5:
                self.th0 = th
                self._cambiar('GIRA', t)
        elif e == 'GIRA':
            r = self.recta + RECETA[self.lado_bahia] * od.LADO_MOTRIZ
            girado = abs(envolver(th - self.th0))
            m = self.marcha_giro if girado < math.radians(88) else 25
            if girado >= math.radians(90) - 0.002:
                m = 0
                self._cambiar('ENDEREZA', t)
        elif e == 'ENDEREZA':
            r = self.recta
            if abs(obs['ang'] - r) < 1.0 and abs(obs['vel']) < 0.003 and t - self.t_estado > 0.5:
                self.s_aprox = 0.0
                self._cambiar('APROXIMA', t)
        elif e == 'APROXIMA':
            r = self.recta
            self.s_aprox += abs(obs['vel']) * DT
            m = 25 if self.s_aprox < self.aprox else 0
            if self.s_aprox >= self.aprox:
                self._cambiar('FIN', t)
        self.historia.append((t, self.estado, x, y, th, m, r))
        return int(m), r


# ══ correr ═════════════════════════════════════════════════════════════════════════════════════════════════
def correr(fuente, prog, grabar=None, t_max=400.0):
    fh = None
    if grabar:
        os.makedirs(grabar, exist_ok=True)
        fh = open(os.path.join(grabar, 'ticks.jsonl'), 'w', encoding='utf-8')
    mandado = []
    while True:
        obs = fuente.leer()
        if obs is None:
            break
        res = prog.paso(obs)
        m, r = res[0], res[1]
        hid = res[2] if len(res) > 2 else {}
        if prog.estado in PARA_TODO:
            m, r, hid = 0, None, {}
        fuente.mandar(m, r, **hid)
        mandado.append((m, None if r is None else round(r, 4)))
        if fh:
            d = {k: v for k, v in obs.items() if k != 'pix'}
            d['pix'] = None if obs.get('pix') is None else {
                lado: dict(franja=[np.asarray(a).tolist() for a in p['franja']],
                           pies=[(np.asarray(a).tolist(), np.asarray(b).tolist()) for a, b in p['pies']])
                for lado, p in obs['pix'].items()}
            if obs.get('pix'):
                for lado, p in obs['pix'].items():
                    if 'jpg' in p:                   # el cuadro mismo: la repetición vuelve a correr la etapa 1
                        os.makedirs(os.path.join(grabar, 'cuadros'), exist_ok=True)
                        nom = f'{len(mandado):06d}_{lado}.jpg'
                        with open(os.path.join(grabar, 'cuadros', nom), 'wb') as fj:
                            fj.write(p['jpg'])
                        d['pix'][lado]['cuadro'] = nom
            d['mando'] = [m, r] + ([hid] if hid else [])
            fh.write(json.dumps(d) + '\n')
        if prog.estado in TERMINA or obs['t'] > t_max:
            for _ in range(10):                      # unos ticks más con marcha 0
                o2 = fuente.leer()
                if o2 is None:
                    break
                fuente.mandar(0, None)
            break
    if fh:
        fh.close()
    return mandado


def bahia_taller(S, k=1):
    """La bahía de prueba: entre las cajas (postes) k y k + 1, el slot 'a' (como linea.slot_x)."""
    px = postes_x(S) - 0.06
    x0 = px[k] + 0.12
    return x0 + (2.35 - 2) / 3 + 0.5


def verdad_mal(S):
    """El equipo de verdad, distinto de lo que dice el sitio (J paso 3): cada cámara corrida 2 cm, inclinada 3° y con 1 cm
    de altura de diferencia; la marcha 1.5 % corrida, la recta del 0x184 0.6° y la motriz 2.5 cm."""
    c = json.loads(json.dumps(S['camaras']))
    c['izq'].update(y=c['izq']['y'] + 0.02, alfa_grados=c['izq']['alfa_grados'] + 3, h=c['izq']['h'] + 0.01)
    c['der'].update(y=c['der']['y'] + 0.02, alfa_grados=c['der']['alfa_grados'] - 3, h=c['der']['h'] - 0.01)
    o = S['odometria']
    return dict(cams=c, escala=1.015, recta=o['recta_0x184_grados'] + 0.6, e=o['e_motriz_m'] - 0.025)


def una(sitio='taller', semilla=0, verdad=None, gz=False, grabar=None, calibrado=None, ruido_ini=True, bahia=1,
        variante=None):
    S = cargar_sitio(sitio)
    if calibrado:
        S = json.loads(json.dumps(S))
        for k, v in calibrado.items():
            if k == 'camaras':
                for lado, c in v.items():
                    S['camaras'][lado].update(c)
            else:
                S['odometria'][k] = v
    rng = np.random.default_rng(1000 + semilla)
    p_ver = (X0 + (rng.uniform(-0.05, 0.05) if ruido_ini else 0), YCAR + (rng.uniform(-0.02, 0.02) if ruido_ini else 0),
             math.radians(rng.uniform(-1, 1)) if ruido_ini else 0.0)
    xs = bahia_taller(S, bahia)
    F = FuenteSim(S, verdad, p_ver, semilla, gz, variante or ('rethink' if sitio == 'rethink' else 'taller_amarilla'))
    P = Programa(S, (X0, YCAR, 0.0), 'L', xs)
    try:
        correr(F, P, grabar)
    finally:
        F.cerrar()
    xe, ye, the = P.fin_esperado
    x, y, th = F.q
    return dict(estado=P.estado, razon=P.razon, dx=x - xe, dy=y - ye, dth=math.degrees(envolver(th - the)),
                cree=(P.ekf.x[0] - x, P.ekf.x[1] - y), contados=len(P.contados), n_prot=P.n_prot, n_rech=P.n_rech,
                t=P.historia[-1][0])


def rendimiento(segundos=20.0, camaras=None):
    """¿Le alcanza a la i3? Lo que cuesta un segundo de programa en UN núcleo: decodificar 2 × 10 MJPG, la etapa 1 en
    cada uno y 20 pasos del programa. Con camaras=(0, 1) además abre las dos webcams de verdad a 640×480 MJPG y mide
    cuántos cuadros por segundo entregan y cada cuánto (el retraso, desde que se pide)."""
    import cv2
    cv2.setNumThreads(1)
    if hasattr(os, 'sched_setaffinity'):
        os.sched_setaffinity(0, {0})
    img = cv2.imread(os.path.join(AQUI, 'captura_franja_rethink.png'))
    img = cv2.resize(img, (640, 480)) if img.shape[1] != 640 else img
    jp = cv2.imencode('.jpg', img)[1]
    n, t0 = 0, time.perf_counter()
    while time.perf_counter() - t0 < 3.0:
        rgb = cv2.cvtColor(cv2.imdecode(jp, 1), cv2.COLOR_BGR2RGB)
        CF.bordes_px(rgb)
        CF.pies_px(rgb)
        n += 1
    por_cuadro = (time.perf_counter() - t0) / n
    print(f'un núcleo: {1000 * por_cuadro:.1f} ms por cuadro (decodificar + franja + protectores) → 2 cámaras × 10 cps = '
          f'{100 * 20 * por_cuadro:.0f} % de un núcleo')
    if camaras:
        api = cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY
        caps = []
        for i in camaras:
            c = cv2.VideoCapture(i, api)
            c.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
            c.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            c.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            caps.append(c)
        lat, t0, k = [], time.time(), 0
        while time.time() - t0 < segundos:
            for c in caps:
                a = time.perf_counter()
                ok, bgr = c.read()
                if ok:
                    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                    CF.bordes_px(rgb)
                    CF.pies_px(rgb)
                lat.append(time.perf_counter() - a)
            k += 1
        lat = np.array(lat)
        print(f'{len(caps)} cámaras: {k / segundos:.1f} vueltas/s · leer + detectar mediana {1000 * np.median(lat):.0f} ms, '
              f'p95 {1000 * np.percentile(lat, 95):.0f} ms · el programa necesita 10 vueltas/s y el ESP una línea cada 50 ms')
        for c in caps:
            c.release()


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--sim', action='store_true')
    ap.add_argument('--gz', action='store_true')
    ap.add_argument('--ventana', action='store_true', help='(con --gz) Gazebo con ventana, para verlo (lanzar.sh --linea)')
    ap.add_argument('--equipo', default=None, help='el puerto del ESP (COM6)')
    ap.add_argument('--repetir', default=None)
    ap.add_argument('--sitio', default='taller')
    ap.add_argument('--semilla', type=int, default=0)
    ap.add_argument('--grabar', default=None)
    ap.add_argument('--bahia', type=int, default=1, help='la bahía de prueba: entre los postes k y k + 1')
    ap.add_argument('--i3', action='store_true', help='¿le alcanza a la i3? (con --camaras 0 1, también las webcams)')
    ap.add_argument('--camaras', type=int, nargs='*', default=None)
    ap.add_argument('--mal', action='store_true', help='(sim) el equipo verdadero distinto del sitio: verdad_mal()')
    ap.add_argument('--ciclo', type=int, nargs=2, default=None, metavar=('A', 'B'),
                    help='(sim) el ciclo completo: toma en la bahía A, deja en B, y vuelta (ciclo.py)')
    ap.add_argument('--sin-bus', action='store_true', help='(con --ciclo) sin la lectura de altura y pantógrafo')
    a = ap.parse_args()
    if a.ventana:
        CF.VENTANA = True
    if a.ciclo:
        import ciclo as CI
        r = CI.un_ciclo(sitio=a.sitio, ks=tuple(a.ciclo), semilla=a.semilla, bus=not a.sin_bus, gz=a.gz, gz_unas=a.gz)
        for t_, e_ in r.pop('registro'):
            print(f'  {t_:8.2f}  {e_}')
        print(r)
    elif a.i3:
        rendimiento(camaras=a.camaras)
    elif a.sim:
        print(una(a.sitio, a.semilla, verdad=verdad_mal(cargar_sitio(a.sitio)) if a.mal else None, gz=a.gz,
                  grabar=a.grabar, bahia=a.bahia))
    elif a.repetir:
        S = cargar_sitio(json.load(open(os.path.join(a.repetir, 'meta.json')))['sitio']) if os.path.exists(
            os.path.join(a.repetir, 'meta.json')) else cargar_sitio(a.sitio)
        F = FuenteRepeticion(a.repetir)
        P = Programa(S, (X0, YCAR, 0.0), 'L', bahia_taller(S, a.bahia))
        correr(F, P)
        orig = [(t['mando'][0], None if t['mando'][1] is None else round(t['mando'][1], 4)) for t in F.ticks]
        rep = F.mandado
        n = min(len(orig), len(rep))
        iguales = sum(1 for i in range(n) if orig[i][0] == rep[i][0] and orig[i][1] == rep[i][1])
        print(f'{n} ticks · mando igual en {iguales} ({"BIT A BIT" if iguales == n else "DISTINTO"}) · estado {P.estado}')
    elif a.equipo:
        S = cargar_sitio(a.sitio)
        F = FuenteEquipo(S, a.equipo, tuple(a.camaras) if a.camaras else (0, 1))
        P = Programa(S, (X0, YCAR, 0.0), 'L', bahia_taller(S, a.bahia))
        try:
            correr(F, P, a.grabar)
        finally:
            F.cerrar()
        print('estado', P.estado, P.razon, flush=True)
        os._exit(0)          # el hilo que espera el Enter de PARAR sigue en input(): sin esto Python aborta al cerrar
    else:
        print(__doc__)
