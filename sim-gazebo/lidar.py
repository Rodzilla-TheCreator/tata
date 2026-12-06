#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · lidar.py — el Unitree L2 en la simulación del turno (06-dic-2026, Claude local de superspeed).

    python3 sim-gazebo/lidar.py --prueba          # el turno de nucleo.py con la llave LIDAR (L2 geométrico)
    python3 sim-gazebo/lidar.py --prueba --hasta 200
    python3 sim-gazebo/lidar.py --imperfecto      # (G paso 5) el mundo ≠ el mapa, personas, altura y reparto vertical
    python3 sim-gazebo/lidar.py --prueba-gazebo   # el gpu_lidar en Gazebo (sin ventana): poses sueltas, ICP y postes

QUÉ HACE.
  · El MAPA en planta sale del propio mundo de Gazebo (mundo/pasillo.sdf): cada caja de los modelos quietos (racks,
    cubos de relleno, paredes) que corta la banda de alturas Z_BANDA es un rectángulo; sus lados son el mapa. Así el
    mapa es lo mismo que renderiza Gazebo. No entran los cubos del turno (se mueven) ni las marcas (planos).
  · El L2 GEOMÉTRICO (sin Gazebo): un corte horizontal a Z_CORTE con 720 rayos (0.5°), alcance 30 m, ruido 2 cm,
    desde el techo de la jaula (MONTAJE_X, supuesto). Lo tapan la torre y, cargado, el cubo en las uñas. Es una
    simplificación del 3D: en el pasillo las caras son verticales, así que un corte representa la banda.
  · LOCALIZAR: ICP punto-a-línea (Gauss-Newton en x, y, θ) del escaneo contra el mapa, arrancando de lo que cree el
    EKF. La covarianza sale de JᵀJ inflada (los puntos de una misma cara no son independientes) con un piso. Entra al
    EKF como una pose, con update_aruco (H = [I₃ 0]): la misma compuerta y la misma red de seguridad (si 10 seguidas
    contradicen al filtro, reabre). Con update_lineal, sin esa red, «solo LiDAR» se perdía en el primer segundo: la
    predicción con el timón MANDADO se separa 4° de la real en 0.1 s y la compuerta rechaza todo. Llave LIDAR.
  · CONTAR POSTES: sin mapa ni posición, solo con el escaneo girado con el rumbo que cree el EKF: los postes son grupos
    de 6–18 cm sobre la cara más cercana del rack; cada vez que uno pasa de un lado al otro del L2, cuenta. Se compara con la verdad (cuántos postes hay detrás del L2). Es la «máquina de estados que no se
    pierde» de sim/linea.html: si el conteo y el EKF no coinciden, PARA.
CONTROL: el mundo de verdad corrido 5 cm a lo largo respecto del mapa → el error tiene que crecer ~5 cm.
"""
import math
import os
import re
import sys

for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '1')          # muchos procesos en paralelo: un hilo cada uno
import numpy as np                          # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import nucleo as N                                             # noqa: E402
from nucleo import DT, REQ_LAT, GIROS                          # noqa: E402
from ekf import envolver                                       # noqa: E402

MUNDO = os.path.join(AQUI, 'mundo', 'pasillo.sdf')
Z_BANDA = (0.5, 1.5)          # m: lo que se usa del 3D (en Gazebo); el corte geométrico va a Z_CORTE
Z_CORTE = 1.0
ALTURA_L2 = 2.3               # SUPUESTO (no medido): sobre la jaula del techo (H_TECHO 2.413 en el mundo)
MONTAJE_X = -0.95             # SUPUESTO: centro del techo, respecto del eje de carga (+ hacia las uñas)
N_RAYOS, ALCANCE, RUIDO = 720, 30.0, 0.02
V_FOV = (-48.0, 48.0)         # ° · el L2 da 96° de vertical; cómo se reparten respecto del horizonte depende de cómo se
                              # monte (SUPUESTO: centrado). A 2.3 m, −41° alcanza la cara del rack a 1 m de alto
HZ_LIDAR = 10
NO_MAPA = ('edr', 'rueda', 'carro', 'fantasma', 'lineas')
# lo que tapa en el propio equipo (marco del equipo): la torre, y el cubo cargado
TORRE = (-0.25, -0.05, -0.43, 0.43)      # x0, x1, y0, y1 (a_mast ≈ 0 en el mundo: la torre va justo detrás del eje de carga)
CUBO = (0.0, 1.25, -0.52, 0.52)


# ── el mapa, del SDF ──────────────────────────────────────────────────────────────────────────────────────────
def _pose(txt):
    v = [float(a) for a in txt.split()]
    return v + [0.0] * (6 - len(v))


def rectangulos(ruta=MUNDO, banda=(Z_CORTE - 0.01, Z_CORTE + 0.01)):
    """[(cx, cy, sx, sy, yaw)] de las cajas quietas que cortan la banda de alturas."""
    s = open(ruta, encoding='utf-8').read()
    out = []
    for m in re.finditer(r"<model name='([^']+)'>(.*?)</model>", s, re.S):
        nombre, cuerpo = m.group(1), m.group(2)
        if nombre.startswith(NO_MAPA) or nombre.startswith('ibc_') or '<static>true</static>' not in cuerpo:
            continue
        mp = re.match(r"\s*<static>true</static>\s*<pose>([^<]+)</pose>", cuerpo)
        MX, MY, MZ, _, _, MYAW = _pose(mp.group(1)) if mp else [0.0] * 6
        for v in re.finditer(r"<visual name='[^']*'><pose>([^<]+)</pose><geometry><box><size>([^<]+)</size>", cuerpo):
            x, y, z, _, _, yaw = _pose(v.group(1))
            sx, sy, sz = (float(a) for a in v.group(2).split())
            c, sn = math.cos(MYAW), math.sin(MYAW)
            wx, wy, wz = MX + x * c - y * sn, MY + x * sn + y * c, MZ + z
            if wz - sz / 2 <= banda[1] and wz + sz / 2 >= banda[0]:
                out.append((wx, wy, sx, sy, MYAW + yaw))
    return out


def segmentos(rects, dx=0.0, dy=0.0):
    """Los lados de los rectángulos: array (M, 4) [ax, ay, bx, by]."""
    S = []
    for cx, cy, sx, sy, yaw in rects:
        c, s = math.cos(yaw), math.sin(yaw)
        esq = [(cx + dx + a * c - b * s, cy + dy + a * s + b * c)
               for a, b in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
        for i in range(4):
            S.append(esq[i] + esq[(i + 1) % 4])
    return np.array(S)


def _rect_local(pose, r):
    x0, x1, y0, y1 = r
    c, s = math.cos(pose[2]), math.sin(pose[2])
    pts = [(pose[0] + a * c - b * s, pose[1] + a * s + b * c) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return np.array([pts[i] + pts[(i + 1) % 4] for i in range(4)])


# ── el L2 geométrico ──────────────────────────────────────────────────────────────────────────────────────────
def r_min_banda(altura=ALTURA_L2, v_fov=V_FOV, banda=Z_BANDA):
    """(06-dic, noche) Desde qué distancia el L2 ve la banda de alturas: el rayo más bajo (v_fov[0]) toca el borde de
    arriba de la banda a esa distancia; más cerca, la cara se ve solo por encima de la banda."""
    if v_fov[0] >= 0:
        return math.inf
    return max(0.0, altura - banda[1]) / math.tan(math.radians(-v_fov[0]))


def escanear(pose, segs, rng, cargado=False, n=N_RAYOS, r_min=0.0):
    """Rayos desde el L2 contra los segmentos del mundo (y lo que tapa el equipo). Devuelve los puntos en el marco
    del L2 (x hacia las uñas), con ruido de rango. r_min: más cerca no ve la banda (r_min_banda)."""
    c, s = math.cos(pose[2]), math.sin(pose[2])
    ox, oy = pose[0] + MONTAJE_X * c, pose[1] + MONTAJE_X * s
    tapan = [_rect_local(pose, TORRE)] + ([_rect_local(pose, CUBO)] if cargado else [])
    S = np.vstack([segs] + tapan)
    propio = np.zeros(len(S), bool)
    propio[len(segs):] = True
    ang = np.linspace(-math.pi, math.pi, n, endpoint=False) + pose[2]
    dx, dy = np.cos(ang)[:, None], np.sin(ang)[:, None]
    ax, ay, bx, by = (S[:, k][None, :] for k in range(4))
    ex, ey = bx - ax, by - ay
    den = dx * ey - dy * ex
    with np.errstate(divide='ignore', invalid='ignore'):
        t = ((ax - ox) * ey - (ay - oy) * ex) / den           # distancia por el rayo
        u = ((ax - ox) * dy - (ay - oy) * dx) / den           # dónde del segmento
    ok = (np.abs(den) > 1e-12) & (t > 0.05) & (u >= 0) & (u <= 1)
    t = np.where(ok, t, np.inf)
    j = np.argmin(t, axis=1)
    r = t[np.arange(n), j]
    vale = np.isfinite(r) & (r <= ALCANCE) & (r >= r_min) & ~propio[j]
    r = r[vale] + RUIDO * rng.standard_normal(vale.sum())
    a = ang[vale] - pose[2]
    return np.c_[r * np.cos(a), r * np.sin(a)]


# ── ICP punto-a-línea ─────────────────────────────────────────────────────────────────────────────────────────
def _cercanos(P, S):
    """Para cada punto, el segmento más cercano: (distancia firmada a su recta, normal, distancia al segmento)."""
    ax, ay, bx, by = (S[:, k][None, :] for k in range(4))
    ex, ey = bx - ax, by - ay
    L2 = ex * ex + ey * ey
    px, py = P[:, 0:1], P[:, 1:2]
    u = np.clip(((px - ax) * ex + (py - ay) * ey) / L2, 0, 1)
    qx, qy = ax + u * ex, ay + u * ey
    d = np.hypot(px - qx, py - qy)
    j = np.argmin(d, axis=1)
    i = np.arange(len(P))
    L = np.sqrt(L2[0, j])
    nx, ny = -ey[0, j] / L, ex[0, j] / L
    res = (P[:, 0] - ax[0, j]) * nx + (P[:, 1] - ay[0, j]) * ny
    return res, np.c_[nx, ny], d[i, j]


def icp(scan, pose0, S, iters=10, corte=(0.30, 0.15, 0.08), inflar=20.0):
    """Pose del EKF (eje de carga) que mejor pone el escaneo sobre el mapa. Devuelve (pose, cov, n_puntos) o None."""
    x, y, th = pose0
    cx = np.r_[scan[:, 0] + MONTAJE_X]                  # el escaneo, en el marco del equipo (eje de carga)
    cy = scan[:, 1]
    cerca = np.minimum(np.hypot(S[:, 0] - x, S[:, 1] - y), np.hypot(S[:, 2] - x, S[:, 3] - y)) < 15.0
    S = S[cerca | (np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]) > 10.0)]     # (los lados largos, siempre)
    for it in range(iters):
        c, s = math.cos(th), math.sin(th)
        P = np.c_[x + cx * c - cy * s, y + cx * s + cy * c]
        res, n, d = _cercanos(P, S)
        lim = corte[min(it // 3, len(corte) - 1)]
        m = d < lim
        if m.sum() < 30:
            return None
        dPdth = np.c_[-(P[:, 1] - y), P[:, 0] - x]
        J = np.c_[n, (n * dPdth).sum(axis=1)][m]
        r = res[m]
        H = J.T @ J
        try:
            dlt = -np.linalg.solve(H + 1e-9 * np.eye(3), J.T @ r)
        except np.linalg.LinAlgError:
            return None
        x, y, th = x + dlt[0], y + dlt[1], th + dlt[2]
        if np.abs(dlt[:2]).max() < 1e-4 and abs(dlt[2]) < 1e-5:
            break
    if np.linalg.cond(H) > 1e8:                          # degenerado: una sola cara, o casi
        return None
    cov = RUIDO ** 2 * inflar * np.linalg.inv(H)
    cov += np.diag([0.004, 0.004, math.radians(0.1)]) ** 2      # piso
    return np.array([x, y, envolver(th)]), cov, int(m.sum())


# ── contar postes, solo con el escaneo ────────────────────────────────────────────────────────────────────────
class Contador:
    def __init__(self, postes_x, x_l2):
        self.postes = np.array(postes_x) + 0.06                  # centro del poste
        self.n = int((self.postes < x_l2).sum())                 # arranca sabiendo cuántos tiene detrás
        self.ult = None

    @staticmethod
    def postes_en(scan):
        """x (escaneo ya girado al marco del pasillo, origen en el L2) de los postes vistos. Por lado: la cara más cercana
        (percentil 5 de |y|) es la de los postes; en una franja que toma también la cara de los IBC (6 cm más
        adentro), los puntos se agrupan por huecos de > 4 cm: un IBC da un grupo de ~1 m, un poste uno de 12 cm (hasta
        24: en 3D también se ven sus costados, de 8 cm de fondo).
        Solo en |x| < 1.6 m: más lejos los puntos quedan a > 4 cm entre sí y la cara se parte; y el poste tiene que
        estar a |x| < 1.0 y en la cara de los postes (|y| mediana < cara + 3 cm), no en la del IBC."""
        out = []
        for lado in (1, -1):
            ly = lado * scan[:, 1]
            m = (ly > 0.8) & (ly < 2.4) & (np.abs(scan[:, 0]) < 1.6)
            if m.sum() < 10:
                continue
            yf = np.percentile(ly[m], 5)
            f = m & (ly > yf - 0.05) & (ly < yf + 0.13)
            o = np.argsort(scan[f, 0])
            xs, ys = scan[f, 0][o], ly[f][o]
            if len(xs) < 3:
                continue
            cortes = np.where(np.diff(xs) > 0.04)[0] + 1
            for g, gy in zip(np.split(xs, cortes), np.split(ys, cortes)):
                c = (g[0] + g[-1]) / 2
                if 0.06 <= g[-1] - g[0] <= 0.24 and len(g) >= 4 and abs(c) < 1.0 and np.median(gy) < yf + 0.03:
                    out.append(float(c))
        return out

    def paso(self, scan, th):
        """th: el rumbo que cree el EKF (sabe el rumbo a < 1°): gira el escaneo al marco del pasillo. No usa ni el
        mapa ni la posición."""
        c, s = math.cos(th), math.sin(th)
        P = np.c_[scan[:, 0] * c - scan[:, 1] * s, scan[:, 0] * s + scan[:, 1] * c]
        ps = self.postes_en(P)
        cerca = [p for p in ps if abs(p) < 0.8]
        if not cerca:
            self.ult = None
            return
        p = min(cerca, key=abs)
        if self.ult is not None and abs(p - self.ult) < 0.3 and (self.ult > 0) != (p > 0):
            self.n += 1 if self.ult > 0 else -1
        self.ult = p

    def verdad(self, x_l2):
        return int((self.postes < x_l2).sum())


# ── el turno con la llave LIDAR ───────────────────────────────────────────────────────────────────────────────
# ── el mundo que no es el mapa (G paso 5) ─────────────────────────────────────────────────────────────────────
def mundo_imperfecto(rects, rng):
    """El almacén de verdad no es el SDF: postes corridos al azar (σ 1 cm, hasta ±2 cm a lo largo; ±1 cm la cara),
    un 20 % de los IBC del relleno sacados, otro 20 % agregados en lugares vacíos, y uno corrido 10 cm."""
    ibc = [r for r in rects if abs(r[2] - 1.0) < 0.01 and abs(r[3] - 1.2) < 0.01]
    out = []
    for r in rects:
        if r in ibc:
            continue
        if r[2] < 0.2 and r[3] < 0.2:                                 # un poste
            dx = float(np.clip(0.01 * rng.standard_normal(), -0.02, 0.02))
            dy = float(np.clip(0.005 * rng.standard_normal(), -0.01, 0.01))
            out.append((r[0] + dx, r[1] + dy) + tuple(r[2:]))
        else:
            out.append(r)
    n = len(ibc)
    quitar = set(rng.permutation(n)[:round(0.2 * n)].tolist())
    quedan = [ibc[i] for i in range(n) if i not in quitar]
    k = int(rng.integers(len(quedan)))
    quedan[k] = (quedan[k][0] + 0.10,) + tuple(quedan[k][1:])         # uno corrido 10 cm
    ocupados = {(round(r[0], 1), round(r[1], 1)) for r in ibc}
    nuevos = []
    for _ in range(200):
        if len(nuevos) >= round(0.2 * n):
            break
        b = ibc[int(rng.integers(n))]
        x = b[0] + 2.47 * int(rng.choice([-2, -1, 1, 2]))
        if (round(x, 1), round(b[1], 1)) not in ocupados and 0.5 < x < 40.5:
            ocupados.add((round(x, 1), round(b[1], 1)))
            nuevos.append((x,) + tuple(b[1:]))
    return out + quedan + nuevos


def personas(t, q, postes_x, cara_y=1.5):
    """Dos personas (cilindro de 0.4 m, como un cuadrado): una parada al lado de un poste del lado L (x ~15), y otra
    caminando a 0.8 m/s de punta a punta del pasillo por el carril de enfrente del equipo (y ∓1.0)."""
    px = min(postes_x, key=lambda x: abs(x - 15.0)) + 0.35
    lado = -1.0 if q[1] > 0 else 1.0
    L = 35.0
    u = (0.8 * t) % (2 * L)
    xw = 3.0 + (u if u < L else 2 * L - u)
    return [(px, cara_y - 0.25, 0.4, 0.4, 0.0), (xw, lado * 1.0, 0.4, 0.4, 0.0)]


def correr(D, odo, aruco, lidar, semillas=(0, 1, 2), hasta=None, real_dx=0.0, crudo=False, imperfecto=False,
           con_personas=False, r_min=0.0):
    rects = rectangulos()
    S_mapa, S_real = segmentos(rects), segmentos(rects, dx=real_dx)
    import supervisor as SV
    perdidos, rechazos = [], []
    plan0 = N.Plan(D)
    hasta = hasta or plan0.T_FIN
    lleg, e_est, m_min, choque = [], 0.0, 9.0, 0
    e_giro, e_resto, alias, n_icp, falla_icp, cont_mal, cont_n = [], [], 0, 0, 0, 0, 0
    for sem in semillas:
        c = N.Corrida(D, odo, aruco, sem)
        c.est.lidar = lidar                            # con el LiDAR solo, el ejecutor también usa lo que cree
        rng_l = np.random.default_rng(1000 + sem)       # el L2 con su propio azar: lo demás sale igual que nucleo.py
        if imperfecto:
            S_real = segmentos(mundo_imperfecto(rects, np.random.default_rng(2000 + sem)), dx=real_dx)
        q = c.planta.q
        cont = Contador(D['geo']['postes'], q[0] + MONTAJE_X * math.cos(q[2]))
        sup = SV.Supervisor(None, D['geo']['postes'], MONTAJE_X, vigila=(5,))
        k, ant, seguidos = 0, None, 0
        while c.ejec.S_t() < hasta and not c.ejec.fin and c.t < 3 * hasta:
            r = c.paso()
            k += 1
            if aruco and k % 5 == 0:
                for nom, mid, z, R in N.aruco_geometrico(c.planta.q, c.M, c.cams, c.rng):
                    c.est.marca(z, R)
            if k % (50 // HZ_LIDAR) == 0:
                q = c.planta.q
                S_ahora = S_real if not con_personas else np.vstack(
                    [S_real, segmentos(personas(c.t, q, D['geo']['postes']))])
                scan = escanear(q, S_ahora, rng_l, cargado=r['c'], r_min=r_min)
                cont.paso(scan, c.est.pose[2] if c.est.activo else q[2])
                if c.est.activo:
                    sup.conteo(c.t, cont, c.est.pose)
                cont_n += 1
                seguidos = seguidos + 1 if cont.n != cont.verdad(q[0] + MONTAJE_X * math.cos(q[2])) else 0
                cont_mal += seguidos > 2                    # (en el cruce mismo puede ir un escaneo atrasado)
                if lidar:
                    res = icp(scan, c.est.pose, S_mapa)
                    n_icp += 1
                    if res is None:
                        falla_icp += 1
                    else:
                        z, R, _ = res
                        alias += math.hypot(z[0] - q[0], z[1] - q[1]) > 1.0
                        c.est.ekf.update_aruco(z, R)       # una pose, como una marca: misma compuerta y red de seguridad
            q, e = c.planta.q, c.est.pose
            ee = math.hypot(q[0] - e[0], q[1] - e[1])
            e_est = max(e_est, ee)
            (e_giro if r['etapa'] in GIROS + ('APROXIMA', 'RETROCEDE') else e_resto).append(ee)
            if k % 5 == 0:
                m = c.margen(c.planta.q, r['c'], r['etapa'])[0]
                m_min = min(m_min, m)
                choque += m < 0
            if r['etapa'] == 'EXTIENDE' and ant != 'EXTIENDE':
                lleg.append(c.llegada(r) + (math.degrees(envolver(e[2] - q[2])),))
            ant = r['etapa']
        perdidos.append(sup.t if sup.perdido else None)
        rech = getattr(c.est.ekf, 'rechazadas', 0)
        rechazos.append(rech)
    cr = dict(lleg=lleg, e_est=e_est, m_min=m_min, choque=choque, e_giro=e_giro, e_resto=e_resto, alias=alias,
              n_icp=n_icp, falla_icp=falla_icp, cont_mal=cont_mal, cont_n=cont_n, perdidos=perdidos,
              rechazos=sum(rechazos))
    return cr if crudo else resumir([cr])


def resumir(crs):
    L = np.array(sum((c['lleg'] for c in crs), []))
    e_giro = sum((c['e_giro'] for c in crs), [])
    e_resto = sum((c['e_resto'] for c in crs), [])
    tot = lambda k: sum(c[k] for c in crs)                       # noqa: E731
    return dict(lat_max=100 * L[:, 0].max(), lat_med=100 * np.median(L[:, 0]), fuera=int((L[:, 0] > REQ_LAT).sum()),
                n=len(L), punta_max=100 * L[:, 1].max(), rumbo_max=L[:, 2].max(), rumbo_cree_max=np.abs(L[:, 3]).max(),
                cree_max=100 * max(c['e_est'] for c in crs), giro_p95=100 * np.percentile(e_giro, 95),
                resto_p95=100 * np.percentile(e_resto, 95), margen_min=100 * min(c['m_min'] for c in crs),
                choque=tot('choque'), alias=tot('alias'), n_icp=tot('n_icp'), falla_icp=tot('falla_icp'),
                cont_mal=tot('cont_mal'), cont_n=tot('cont_n'),
                perdidos=sum((c.get('perdidos', []) for c in crs), []), rechazos=tot('rechazos') if 'rechazos' in crs[0] else 0)


def _uno(args):
    nombre, odo, aruco, lidar, dx, sem, hasta = args
    return nombre, sem, correr(N.cargar(), odo, aruco, lidar, (sem,), hasta, dx, crudo=True)


CASOS = [('odometría + ArUco', True, True, False, 0.0), ('odometría + LiDAR', True, False, True, 0.0),
         ('odometría + LiDAR + ArUco', True, True, True, 0.0), ('solo LiDAR', False, False, True, 0.0),
         ('CONTROL mundo 5 cm corrido a lo largo (odo + LiDAR)', True, False, True, 0.05)]


def _uno_imp(args):
    nombre, kw, sem = args
    return nombre, sem, correr(N.cargar(), True, False, True, (sem,), kw.pop('hasta', None), kw.pop('dx', 0.0),
                               crudo=True, **kw)


def prueba_imperfecto(semillas=(0, 1, 2), hasta=None):
    """G paso 5: odometría + LiDAR con un mundo que no es el mapa. La altura y el reparto vertical entran como el
    alcance mínimo de la banda (r_min_banda)."""
    from multiprocessing import Pool
    global ALTURA_L2
    casos = []
    for nombre, imp, pers, alt, fov, dx in (
            ('CONTROL mundo = mapa, L2 a 2.30, ±48° (lo de hoy)', False, False, 2.30, (-48, 48), 0.0),
            ('mundo = mapa, L2 a 2.44, ±48°', False, False, 2.44, (-48, 48), 0.0),
            ('postes/caras/IBC ≠ mapa, 2.44, ±48°', True, False, 2.44, (-48, 48), 0.0),
            ('≠ mapa + 2 personas, 2.44, ±48°', True, True, 2.44, (-48, 48), 0.0),
            ('≠ mapa + personas, 2.44, invertido (−90°/+6°)', True, True, 2.44, (-90, 6), 0.0),
            ('≠ mapa + personas, 2.44, derecho (−6°/+90°)', True, True, 2.44, (-6, 90), 0.0),
            ('CONTROL ≠ mapa + personas, mundo 5 cm corrido', True, True, 2.44, (-48, 48), 0.05)):
        rm = r_min_banda(alt, fov)
        casos.append((f"{nombre} [r_min {rm:.2f} m]", dict(imperfecto=imp, con_personas=pers, r_min=rm, dx=dx,
                                                            hasta=hasta)))
    trabajos = [(n, dict(kw), s) for n, kw in casos for s in semillas]
    with Pool(min(len(trabajos), max(1, os.cpu_count() - 2))) as pool:
        crudos = pool.map(_uno_imp, trabajos)
    for nombre, _ in casos:
        f = resumir([cr for n, _, cr in crudos if n == nombre])
        print(f"  {nombre:62s} fuera de ±4.5 {f['fuera']}/{f['n']} · uñas máx {f['lat_max']:5.1f} cm · cree vs real máx "
              f"{f['cree_max']:6.1f} cm (p95 giro {f['giro_p95']:.1f}, resto {f['resto_p95']:.1f}) · ICP sin resultado "
              f"{f['falla_icp']}/{f['n_icp']} · rechazados por el EKF {f['rechazos']} · alias {f['alias']} · conteo "
              f"errado {f['cont_mal']} · PERDIDO {sum(p is not None for p in f['perdidos'])}/{len(f['perdidos'])}"
              f"{'' if not any(f['perdidos']) else ' (a los ' + ', '.join(f'{p:.0f}' for p in f['perdidos'] if p) + ' s)'}",
              flush=True)


def prueba(hasta=None, semillas=(0, 1, 2), casos=CASOS):
    from multiprocessing import Pool
    rects = rectangulos()
    print(f"mapa: {len(rects)} cajas del mundo cortan z = {Z_CORTE} m → {4 * len(rects)} segmentos · L2 a {ALTURA_L2} m "
          f"(supuesto), {N_RAYOS} rayos, {HZ_LIDAR} Hz, ruido {100 * RUIDO:.0f} cm · {len(semillas)} semillas", flush=True)
    trabajos = [c + (sem, hasta) for c in casos for sem in semillas]
    with Pool(min(len(trabajos), max(1, os.cpu_count() - 2))) as pool:
        crudos = pool.map(_uno, trabajos)
    filas = []
    for nombre, *_ in casos:
        f = resumir([cr for n, _, cr in crudos if n == nombre])
        f['nombre'] = nombre
        filas.append(f)
        print(f"  {nombre:52s} uñas: máx {f['lat_max']:5.1f} cm, mediana {f['lat_med']:4.1f}, fuera {f['fuera']}/{f['n']} · "
              f"punta máx {f['punta_max']:4.1f} · rumbo máx {f['rumbo_max']:.2f}° (cree vs real {f['rumbo_cree_max']:.2f}°) · "
              f"cree vs real máx {f['cree_max']:5.1f} cm, p95 giro/alineación {f['giro_p95']:.1f}, p95 resto {f['resto_p95']:.1f} · "
              f"margen mín {f['margen_min']:5.1f} · ICP {f['n_icp']} ({f['falla_icp']} sin converger, {f['alias']} a > 1 m) · "
              f"conteo de postes errado {f['cont_mal']}/{f['cont_n']}", flush=True)
    return filas


# ── con Gazebo: el gpu_lidar de verdad ───────────────────────────────────────────────────────────────────────
MUNDO_LIDAR = os.path.join(AQUI, 'mundo', 'pasillo_lidar.sdf')
CUERPO = (-1.98, 0.05, -0.68, 0.68)     # lo que es del propio equipo (marco del equipo): se descarta. Solo el chasis y la
                                        # torre: las uñas van por debajo de la banda. (Con una caja que llegaba hasta las
                                        # puntas, a 90° en la bahía cortaba la cara del rack y dejaba falsos postes)


def nube_a_corte(msg, banda=Z_BANDA, voxel=0.03):
    """PointCloudPacked del gpu_lidar → puntos (x, y) en el marco del L2, de la banda de alturas, sin el propio equipo,
    raleados a una grilla de 3 cm."""
    off = {f.name: f.offset for f in msg.field}
    n = msg.width * msg.height
    a = np.frombuffer(msg.data, dtype=np.uint8).reshape(n, msg.point_step)
    xyz = np.stack([a[:, off[k]:off[k] + 4].copy().view(np.float32)[:, 0] for k in ('x', 'y', 'z')], axis=1)
    ok = np.isfinite(xyz).all(axis=1) & (np.linalg.norm(xyz, axis=1) < ALCANCE - 0.05)
    xyz = xyz[ok]
    z = xyz[:, 2] + ALTURA_L2
    xv = xyz[:, 0] + MONTAJE_X
    propio = (xv > CUERPO[0]) & (xv < CUERPO[1]) & (xyz[:, 1] > CUERPO[2]) & (xyz[:, 1] < CUERPO[3])
    m = (z > banda[0]) & (z < banda[1]) & ~propio
    P = xyz[m, :2]
    if len(P) == 0 or not voxel:
        return P
    _, i = np.unique(np.floor(P / voxel).astype(np.int64), axis=0, return_index=True)
    return P[i]


def prueba_gazebo(casos=None, semilla=0):
    """Pone el equipo en poses (tránsito, giro, alineación), toma la nube del gpu_lidar, la corta a la banda y hace ICP
    desde una pose corrida (±25 cm, ±3°). Compara con el L2 geométrico en la misma pose y cuenta postes."""
    import time
    import correr as C
    import generar_mundo
    from gz.msgs10.pointcloud_packed_pb2 import PointCloudPacked
    generar_mundo.main(lidar=True, nombre='pasillo_lidar.sdf')
    D = N.cargar()
    C.MUNDO = MUNDO_LIDAR
    gz = C.Gazebo(D, lanzar=True, headless=True)
    ult = {}

    def llega(msg):
        ult['t'], ult['msg'] = time.time(), msg
    gz.node.subscribe(PointCloudPacked, '/tata/lidar/points', llega)
    # los cubos del turno, donde arrancan: estorbo que el mapa NO tiene
    cubos = [(c['x'], c['y'], z, c['th'], 0.0) for c, z in zip(D['cubos'], gz._alturas_cubos(D))]
    S = segmentos(rectangulos(MUNDO_LIDAR))
    rng = np.random.default_rng(semilla)
    if casos is None:
        casos = []
        for x in (6.0, 11.3, 16.9, 21.7, 27.2, 33.5):              # tránsito, por el centro y por los carriles
            casos += [((x, 0.0, 0.0), 'tránsito'), ((x + 0.4, 0.35, math.pi), 'tránsito'), ((x - 0.3, -0.35, 0.03), 'tránsito')]
        for x in (8.9, 14.8, 26.3, 31.4):                           # el giro a la bahía y la alineación
            casos += [((x, 0.42, math.pi / 4), 'giro 45°'), ((x, 0.55, math.pi / 2), 'alineado en la bahía L'),
                      ((x, -0.55, -math.pi / 2), 'alineado en la bahía R')]
    P_postes = np.array(D['geo']['postes']) + 0.06
    filas = []
    for q, que in casos:
        gz.escena(q, 0.0, dict(h=0.05, ext=0.0, ibc='nada', inc=0.0), 0.0, None, cubos)
        t_puesto = time.time() + 0.5
        while time.time() - t_puesto < 5.0 and ult.get('t', 0) < t_puesto:
            time.sleep(0.05)
        if ult.get('t', 0) < t_puesto:
            print('  (no llega la nube del L2)')
            continue
        corte = nube_a_corte(ult['msg'])
        crudo = nube_a_corte(ult['msg'], voxel=None)            # para contar postes: sin ralear
        p0 = np.array(q) + np.r_[rng.uniform(-0.25, 0.25, 2), math.radians(rng.uniform(-3, 3))]
        res = icp(corte, p0, S)
        geo = icp(escanear(q, S, rng), p0, S)
        xl = q[0] + MONTAJE_X * math.cos(q[2])
        cth, sth = math.cos(q[2]), math.sin(q[2])
        rot = np.c_[crudo[:, 0] * cth - crudo[:, 1] * sth, crudo[:, 0] * sth + crudo[:, 1] * cth]
        vistos = Contador.postes_en(rot)
        reales = [p - xl for p in P_postes if abs(p - xl) < 0.8]
        bien = sum(1 for v in vistos if any(abs(v - (p - xl)) < 0.05 for p in P_postes))   # (el detector mira hasta 1.0 m)
        if res is None:
            print(f"  {que:24s} {q}: {len(corte)} puntos, ICP no converge")
            filas.append((que, np.nan, np.nan, np.nan, len(corte), bien, len(vistos), len(reales)))
            continue
        z, R, n = res
        e = z - np.array(q)
        eg = geo[0] - np.array(q) if geo else np.full(3, np.nan)
        filas.append((que, math.hypot(e[0], e[1]), abs(math.degrees(envolver(e[2]))), math.hypot(eg[0], eg[1]),
                      len(corte), bien, len(vistos), len(reales)))
        print(f"  {que:24s} ({q[0]:5.2f}, {q[1]:+.2f}, {math.degrees(q[2]):5.1f}°): {len(corte):5d} puntos en la banda, "
              f"ICP error {100 * math.hypot(e[0], e[1]):4.1f} cm ({100 * e[0]:+.1f}, {100 * e[1]:+.1f}), "
              f"{math.degrees(envolver(e[2])):+.2f}° · σ que dice {100 * math.sqrt(R[0, 0]):.1f}/{100 * math.sqrt(R[1, 1]):.1f} cm · "
              f"geométrico {100 * math.hypot(eg[0], eg[1]):4.1f} cm · postes: {bien} bien de {len(vistos)} vistos (a < 1 m), "
              f"{len(reales)} reales a < 0.8 m", flush=True)
    gz.cerrar()
    F = [f for f in filas if np.isfinite(f[1])]
    if F:
        E = np.array([f[1:4] for f in F], float)
        print(f"PRUEBA LIDAR: {len(F)} de {len(filas)} poses · ICP con Gazebo: error mediana {100 * np.median(E[:, 0]):.1f} cm, "
              f"máx {100 * E[:, 0].max():.1f} · rumbo mediana {np.median(E[:, 1]):.2f}°, máx {E[:, 1].max():.2f}° · "
              f"geométrico: mediana {100 * np.nanmedian(E[:, 2]):.1f} cm, máx {100 * np.nanmax(E[:, 2]):.1f}")
        for que in dict.fromkeys(f[0] for f in F):
            G = np.array([f[1:3] for f in F if f[0] == que])
            print(f"   {que:24s} máx {100 * G[:, 0].max():4.1f} cm, {G[:, 1].max():.2f}°")
    return filas


if __name__ == '__main__':
    if '--prueba-gazebo' in sys.argv:
        prueba_gazebo()
    elif '--imperfecto' in sys.argv:
        h = float(sys.argv[sys.argv.index('--hasta') + 1]) if '--hasta' in sys.argv else None
        prueba_imperfecto(hasta=h)
    elif '--prueba' in sys.argv:
        h = float(sys.argv[sys.argv.index('--hasta') + 1]) if '--hasta' in sys.argv else None
        prueba(h)
    else:
        print(__doc__)
