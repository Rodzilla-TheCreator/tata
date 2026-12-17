#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · unas_gz.py — la prueba del detector de huecos en Gazebo (encargo I paso 2, 07-dic-2026).

    python3 sim-gazebo/unas_gz.py --captura n1 [d lat dz rumbo]   →  captura_unas_<cam>.png
    python3 sim-gazebo/unas_gz.py --prueba [n] [variantes...]     →  la prueba con controles

Las poses: lo que deja la llegada (±5 cm de lado, ±2° de rumbo, ±3 cm de alto) a 0.2–1.26 m de la cámara a la cara de la
tarima. Con las uñas adentro (d < 1.23) el alto se acota a ±1.5 cm (si no, la uña atraviesa la base). Se compara contra la
verdad del mundo: lateral (el medio de los dos huecos respecto del medio de las uñas), altura (el fondo del hueco respecto
del fondo de la uña), rumbo y distancia (de la cámara a la cara).
"""
import json
import math
import os
import pickle
import subprocess
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, 'percepcion'))
import unas_mundo as UM                                       # noqa: E402
import camara_unas as CU                                      # noqa: E402

PARTICION = 'tata_unas'
ENTRADA = 0.022                  # el fondo de la uña sobre el fondo del hueco, al entrar (CLAUDE.md)


class Gz:
    def __init__(self, variante):
        os.environ['GZ_PARTITION'] = PARTICION
        from gz.transport13 import Node
        from gz.msgs10.boolean_pb2 import Boolean
        from gz.msgs10.image_pb2 import Image
        from gz.msgs10.pose_v_pb2 import Pose_V
        self.Boolean, self.Pose_V = Boolean, Pose_V
        ruta = UM.main(variante)
        with open(ruta.replace('.sdf', '.json'), encoding='utf-8') as fh:
            self.V = json.load(fh)
        self.proc = subprocess.Popen(['gz', 'sim', '-s', '-r', '--headless-rendering', ruta], cwd=os.path.dirname(ruta),
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     env=dict(os.environ, GZ_PARTITION=PARTICION), start_new_session=True)
        self.node = Node()
        self.ult = {}
        for nom in UM.CAMS:
            def cb(msg, nom=nom):
                a = np.frombuffer(msg.data, dtype=np.uint8)
                if a.size == msg.height * msg.width * 3:
                    self.ult[nom] = (time.time(), a.reshape(msg.height, msg.width, 3).copy())
            self.node.subscribe(Image, f'/tata/cam_unas_{nom}', cb)
        t0 = time.time()
        while time.time() - t0 < 120:
            if self.poner((-1.5, 0, self.V['zb'] + 0.122, 0)):
                break
            time.sleep(1.0)
        else:
            raise RuntimeError('Gazebo no contesta')

    def poner(self, q):
        req = self.Pose_V()
        p = req.pose.add()
        p.name = 'carro'
        p.position.x, p.position.y, p.position.z = float(q[0]), float(q[1]), float(q[2])
        p.orientation.w, p.orientation.z = math.cos(q[3] / 2), math.sin(q[3] / 2)
        try:
            ok, rep = self.node.request('/world/unas/set_pose_vector', req, self.Pose_V, self.Boolean, 500)
            return ok and rep.data
        except Exception:
            return False

    def tomar(self, q):
        self.poner(q)
        t0 = time.time() + 0.4
        while time.time() - t0 < 6 and min(self.ult.get(c, (0,))[0] for c in UM.CAMS) < t0:
            time.sleep(0.05)
        if min(self.ult.get(c, (0,))[0] for c in UM.CAMS) < t0:
            return None
        return {c: self.ult[c][1] for c in UM.CAMS}

    def cerrar(self):
        import signal
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
            self.proc.wait(10)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        time.sleep(1.0)


def marca_de(V):
    """I paso 3: la marca del mundo y su referencia (el punto que mide detectar: la cara x = 0, el medio de la POSICIÓN
    y = 0, la altura del fondo de la entrada) desde el centro de la marca. La posición, no el IBC: corrido5 lo prueba."""
    m = V['marca']
    return dict(id=m['id'], L=m['L'], ref=(0.0 - m['x'], 0.0 - m['y'], V['zb'] + UM.BASES['galva']['fondo'] - m['z']))


def pose_carro(V, d, lat, dz, rumbo_g):
    """La cámara a d de la cara (en el eje del carro), el medio de las uñas corrido lat (+y) respecto del medio del IBC,
    el fondo de la uña a ENTRADA + dz del fondo del hueco, girado rumbo. Devuelve la pose del carro en el mundo y la verdad
    en el marco de las uñas."""
    a = math.radians(rumbo_g)
    yc = next((i['y'] for i in V['ibcs'] if i['nombre'] == 'ibc'), 0.0)
    # la cámara sobre la recta que pasa por el medio de las uñas: su punto a d de la cara. El equipo llega a donde el
    # IBC TENDRÍA que estar (y = 0): si está corrido (corrido5), la verdad lo dice y el detector lo tiene que ver
    x = -d * math.cos(a)
    y = lat - d * math.sin(a)
    z = V.get('z_fondo', V['zb']) + ENTRADA + dz + UM.H_CAM          # K §6: sobre el fondo de la ENTRADA del tipo
    # la verdad, en el marco de las uñas (x adelante, y izquierda): el medio de los huecos (0 o yc, en la cara x = 0)
    dx, dy = 0.0 - x, yc - y
    c, s = math.cos(a), math.sin(a)
    # rumbo: el de la recta de la cara (del hueco derecho al izquierdo) en el marco de las uñas, + si el izquierdo queda
    # más lejos (el equipo girado a la izquierda respecto de la tarima: se corrige girando a la derecha)
    verdad = dict(lateral=-s * dx + c * dy, altura=-(ENTRADA + dz), rumbo=rumbo_g, distancia=c * dx + s * dy)
    return (x, y, z, a), verdad


def poses(n, semilla=0, retraido=False):
    rng = np.random.default_rng(semilla)
    out = []
    for k in range(n):
        # la mitad en la distancia que decide (la punta a 0–3 cm de la cara, antes de APROXIMA), el resto adentro
        d = rng.uniform(1.23, 1.26) if k % 2 == 0 else rng.uniform(0.20, 1.23)
        if retraido:        # (I paso 3) N1 con la marca en el poste: se mide ANTES de extender, 1.067 más atrás
            d = rng.uniform(1.23, 1.26) + 1.067
        dz = rng.uniform(-0.03, 0.03) if d >= 1.23 else rng.uniform(-0.015, 0.015)
        out.append((d, rng.uniform(-0.05, 0.05), dz, rng.uniform(-2, 2)))
    return out


T_CAMPO = 0.020                 # PAL 50 Hz: un campo cada 20 ms


def pal(r0, r1, rng=None, jpeg=90):
    """L (17-dic): la cámara analógica de fábrica, de dos rendiciones progresivas 720×576 a 20 ms: el sensor de ~640×480
    (se baja y se vuelve a subir), el CUADRO entrelazado (las filas pares del primer campo, las impares del segundo), el
    ancho de banda del video compuesto (σ 0.8 px en horizontal), ruido (σ 2) y el MJPEG de ffmpeg (-q:v 3 ≈ calidad 90)."""
    import cv2
    rng = rng or np.random.default_rng(0)
    out = []
    for r in (r0, r1):
        h, w = r.shape[:2]
        x = cv2.resize(cv2.resize(r, (640, 480), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_LINEAR)
        out.append(x)
    img = out[0].copy()
    img[1::2] = out[1][1::2]
    img = cv2.GaussianBlur(img.astype(np.float32), (0, 0), sigmaX=0.8, sigmaY=0.01)
    img = np.clip(img + rng.normal(0, 2.0, img.shape), 0, 255).astype(np.uint8)
    if jpeg:
        ok, b = cv2.imencode('.jpg', img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, jpeg])
        img = cv2.imdecode(b, cv2.IMREAD_COLOR)[..., ::-1].copy()
    return img


def correr(variante, n, semilla=0, guardar=None, mov=(0.0, 0.0, 0.0), control_yaw=False):
    """mov = (axial, lateral, vertical) m/s, en el marco de las uñas (L: la marcha o el pantógrafo acercando la cámara,
    el desplazador, la elevación): la segunda rendición va 20 ms después. La de fábrica se lee de tres maneras:
    'fabrica' (el cuadro entrelazado, verdad a la mitad de los dos campos), 'fabrica_campo' (un solo campo, el primero,
    verdad a t0) y, con control_yaw, 'fabrica_sin_yaw' (CONTROL: el cuadro con el montaje SIN el giro de 10°)."""
    gz = Gz(variante)
    filas = []
    rng = np.random.default_rng(100 + semilla)
    try:
        for k, (d, lat, dz, rb) in enumerate(poses(n, semilla, retraido=(variante == 'aruco_n1'))):
            q, ver = pose_carro(gz.V, d, lat, dz, rb)
            imgs = gz.tomar(q)
            if imgs is None:
                continue
            fila = dict(d=d, lat=lat, dz=dz, rumbo=rb, verdad=ver, det={}, ver={})
            if 'fabrica' in imgs:
                d1, l1, z1 = d - mov[0] * T_CAMPO, lat + mov[1] * T_CAMPO, dz + mov[2] * T_CAMPO
                q1, ver1 = pose_carro(gz.V, d1, l1, z1, rb)
                imgs1 = gz.tomar(q1) if any(mov) else imgs
                if imgs1 is None:
                    continue
                cuadro = pal(imgs['fabrica'], imgs1['fabrica'], rng)
                Kf, _, _ = UM.intrinsecos('fabrica')
                mf = UM.montaje('fabrica')
                fila['ver']['fabrica'] = {k_: 0.5 * (ver[k_] + ver1[k_]) for k_ in ver}
                fila['ver']['fabrica_campo'] = ver
                fila['det']['fabrica'] = CU.detectar(cuadro, Kf, np.zeros(5), UM.H_CAM, montaje=mf)
                fila['det']['fabrica_campo'] = CU.detectar(CU.desentrelazar(cuadro, 0), Kf, np.zeros(5), UM.H_CAM,
                                                           montaje=mf)
                if control_yaw:
                    fila['ver']['fabrica_sin_yaw'] = fila['ver']['fabrica']
                    fila['det']['fabrica_sin_yaw'] = CU.detectar(cuadro, Kf, np.zeros(5), UM.H_CAM,
                                                                 montaje=dict(mf, yaw=0.0))
                    # y con el giro equivocado 2° (8 en vez de 10): cuánto pesa no medirlo
                    fila['ver']['fabrica_yaw_2'] = fila['ver']['fabrica']
                    fila['det']['fabrica_yaw_2'] = CU.detectar(cuadro, Kf, np.zeros(5), UM.H_CAM,
                                                               montaje=dict(mf, yaw=mf['yaw'] + 2.0))
                if guardar:
                    import cv2
                    os.makedirs(guardar, exist_ok=True)
                    cv2.imwrite(os.path.join(guardar, f'{variante}_{k:03d}_fabrica_pal.png'),
                                cv2.cvtColor(cuadro, cv2.COLOR_RGB2BGR))
            for cam, img in imgs.items():
                if cam == 'fabrica':
                    continue
                K, w, h = UM.intrinsecos(cam)
                fila['det'][cam] = (CU.detectar_marca(img, K, np.zeros(5), UM.H_CAM, marca_de(gz.V))
                                    if variante.startswith('aruco') else CU.detectar(img, K, np.zeros(5), UM.H_CAM))
                if variante.startswith('aruco'):       # CONTROL: la misma marca sumando la referencia con su rotación
                    fila.setdefault('det_girar', {})[cam] = CU.detectar_marca(img, K, np.zeros(5), UM.H_CAM, marca_de(gz.V),
                                                                              girar=True)
                if guardar:
                    import cv2
                    os.makedirs(guardar, exist_ok=True)
                    cv2.imwrite(os.path.join(guardar, f'{variante}_{k:03d}_{cam}.png'), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
            filas.append(fila)
    finally:
        gz.cerrar()
    if guardar:
        with open(os.path.join(guardar, f'filas_{variante}.pkl'), 'wb') as fh:
            pickle.dump(filas, fh)
    return filas


def resumir(filas, cam, desplazo=0.0):
    """Por tramo de distancia: cuántas con los dos huecos, y los errores."""
    out = []
    for nom, a, b in (('1.23–1.26 (decide)', 1.23, 1.27), ('0.60–1.23', 0.60, 1.23), ('0.20–0.60', 0.20, 0.60),
                      ('2.30–2.33 (retraído)', 2.29, 2.34)):
        F = [f for f in filas if a <= f['d'] < b]
        dos = [f for f in F if f['det'][cam] and f['det'][cam]['n'] == 2]
        uno = [f for f in F if f['det'][cam] and f['det'][cam]['n'] == 1]
        e = {k: np.array([f['det'][cam][k] - f.get('ver', {}).get(cam, f['verdad'])[k] for f in dos])
             for k in ('lateral', 'altura', 'rumbo', 'distancia')}
        out.append(dict(tramo=nom, n=len(F), dos=len(dos), uno=len(uno), e=e))
    return out


def imprimir(variante, filas):
    for cam in (filas[0]['det'] if filas else UM.CAMS):
        print(f'  [{variante} · {cam}]')
        for r in resumir(filas, cam):
            txt = f"    {r['tramo']:20s} {r['dos']:3d}/{r['n']:<3d} con los dos huecos, {r['uno']:2d} con uno"
            if r['dos']:
                for k, u, esc in (('lateral', 'cm', 100), ('altura', 'cm', 100), ('rumbo', '°', 1), ('distancia', 'cm', 100)):
                    a = np.abs(r['e'][k]) * esc
                    txt += f" · {k[:3]} {np.median(r['e'][k]) * esc:+.1f}/{np.percentile(a, 95):.1f}/{a.max():.1f}{u}"
            print(txt)
        from collections import Counter
        tipos = Counter(f['det'][cam].get('tipo', '?') for f in filas if f['det'][cam])
        if tipos:
            print('    tipo elegido:', dict(tipos))


if __name__ == '__main__':
    if '--captura' in sys.argv:
        i = sys.argv.index('--captura')
        var = sys.argv[i + 1]
        args = [float(x) for x in sys.argv[i + 2:i + 6]] or [1.25, 0.0, 0.0, 0.0]
        gz = Gz(var)
        try:
            q, ver = pose_carro(gz.V, *args)
            imgs = gz.tomar(q)
        finally:
            gz.cerrar()
        import cv2
        for cam, img in imgs.items():
            if cam == 'fabrica':
                img = pal(img, img)
            cv2.imwrite(os.path.join(AQUI, f'captura_unas_{cam}.png'), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
            K, w, h = UM.intrinsecos(cam)
            print(cam, 'verdad', ver, '\n     detecta', CU.detectar(img, K, np.zeros(5), UM.H_CAM,
                                                                   montaje=UM.montaje(cam)))
            if var.startswith('aruco'):
                print('     marca  ', CU.detectar_marca(img, K, np.zeros(5), UM.H_CAM, marca_de(gz.V)))
    elif '--prueba' in sys.argv:
        i = sys.argv.index('--prueba')
        resto = sys.argv[i + 1:]
        n = int(resto[0]) if resto and resto[0].isdigit() else 100
        vs = [x for x in resto if not x.isdigit()] or list(UM.VARIANTES)
        for v in vs:
            filas = correr(v, n, guardar=os.environ.get('UNAS_GUARDAR'))
            imprimir(v, filas)
            if v.startswith('aruco'):
                print('  CONTROL, sumando la referencia con la rotación de la marca:')
                imprimir(v, [dict(f, det=f['det_girar']) for f in filas])
    else:
        print(__doc__)
