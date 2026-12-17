#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · lector_rethink.py — encargo L §3 (17-dic-2026): lo que se graba en RETHINK con el rig de las uñas
(herramientas/rig_unas/), juntado en un CSV por toma.

    python3 percepcion/lector_rethink.py --video toma_1.avi --tof toma_1_tof.csv --salida <carpeta>/toma_1 \\
        (--calib calib_unas_720x576.npz | --hfov 50) --h 0.20 --montaje-y 0.235 --yaw <el medido con --giro> \\
        [--campo] [--bus escucha_equipo_<...>.log] [--cada 1]

QUÉ HACE
  1. La hora de cada cuadro.
     - Con `grabar_unas.py` (lo que se usa): `<video>_cuadros.csv` trae la hora de la laptop de cada cuadro, al
       llegar, y la ToF va con el mismo reloj. Falta solo la demora de la capturadora (constante): se busca en 0–0.4 s.
     - Sin él (ffmpeg suelto): la fecha del archivo (la última escritura ≈ el último cuadro) y 25 fps; la búsqueda
       pasa a ±2 s, y eso es FRÁGIL (ver abajo).
     La búsqueda: los BORDES LEJANOS de cada salida del pantógrafo (cuando arranca a salir y cuando termina de volver,
     la cámara a ~1.25 m de la base): el «zoom» del video (la divergencia del flujo óptico, un solo campo, fuera de las
     uñas) contra la velocidad de la ToF, las dos normalizadas a su meseta. Cerca de la base el flujo óptico se rompe y la
     parada en el tope sale ~0.25 s antes: esos bordes no se usan.
     La palmada (tapar el lente 1 s) la ve SOLO el video: la ToF mira una banderita a 3 cm. Se informa, no sincroniza.
     LO QUE SE PROBÓ Y NO SIRVIÓ (prueba sintética, video_sintetico.py): (a) correlacionar la velocidad de la ToF con el
     zoom en todo el video: 0.31 s de error (un escalón de velocidad correlaciona plano, y el acercamiento con la marcha
     también hace zoom); (b) distancia + extensión constante mientras sale: la cámara de fábrica (sobre una uña, girada)
     pierde el par a los pocos cm (13 cuadros), 0.77 s de error. (b) queda como CONTROL cuando hay par. (c) Los bordes
     con la fecha del archivo y ±2 s: 0.02 s en general, pero con la ToF de OTRA grabación uno de tres casos salió
     «confiable» y 1.4 s mal (tomó el acercamiento con la marcha por el pantógrafo): por eso grabar_unas.py.
  2. Las tomas: cada salida del pantógrafo (la ToF pasa de 15 cm) es una toma o una dejada. La ventana va de 15 s antes
     a 3 s después de que vuelve.
  3. Por cada cuadro de la ventana: la extensión de la ToF (interpolada entre válidas, con la edad de la más cercana), y
     lo que lee camara_unas.detectar (con el montaje de la cámara de fábrica y, con --campo, un solo campo).
  --bus: el log de grabar_can.py (LISTEN_ONLY). Trae los ms del ESP; se pasa a la hora de la laptop con la primera
     «>>> MARCA» (al segundo: ±1 s). Saca la marcha (0x188 b2–b3, × 6.48e-4 m/s) y la rueda (0x184 b2–b3, × 0.01°),
     int16 little-endian como el resto de CANopen (SUPUESTO).

SALIDA: <salida>_<k>.csv por toma (t_laptop, cuadro, ext_m, ext_edad_s, huecos, lateral_cm, altura_cm, rumbo_grados,
distancia_m, tipo, [v_ms, rueda_grados]) y <salida>_resumen.md.
"""
import csv
import datetime as dt
import math
import os
import re
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camara_unas as CU                                      # noqa: E402

EXT_TOMA = 0.15
ANTES, DESPUES = 15.0, 3.0
HOLGURA = 2.0


# ── las fuentes ───────────────────────────────────────────────────────────────────────────────────────────────────
def leer_tof(ruta):
    """[(t_laptop, ext_mm o None)] de tof_leer.py (t_laptop, ms_esp, mm, estado). La extensión = mm − la lectura
    retraída (la mediana del 5 % más bajo de las válidas: el pantógrafo pasa casi todo el tiempo adentro)."""
    t, mm, ok = [], [], []
    with open(ruta, encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            t.append(float(r['t_laptop']))
            mm.append(float(r['mm']))
            ok.append(int(r['estado']) == 0)
    t, mm, ok = np.array(t), np.array(mm), np.array(ok)
    cero = float(np.median(np.sort(mm[ok])[:max(5, ok.sum() // 20)]))
    return t, np.where(ok, (mm - cero) / 1000.0, np.nan), cero


def leer_video(ruta, campo=False, cada=1):
    """Generador de (índice, imagen BGR). campo: un solo campo (camara_unas.desentrelazar)."""
    import cv2
    cap = cv2.VideoCapture(ruta)
    k = 0
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        if k % cada == 0:
            yield k, (CU.desentrelazar(bgr, 0) if campo else bgr)
        k += 1
    cap.release()


def senales_video(ruta, mascara=None, escala=0.25):
    """Por cuadro: el brillo medio y la divergencia del flujo óptico (1/cuadro) fuera de las uñas. Con un solo campo
    (sin peines)."""
    import cv2
    lum, div = [], []
    prev = None
    for k, bgr in leer_video(ruta, campo=True):
        g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        lum.append(float(g.mean()))
        s = cv2.resize(g, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)
        if prev is None:
            div.append(0.0)
        else:
            fl = cv2.calcOpticalFlowFarneback(prev, s, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            dudx = np.gradient(fl[..., 0], axis=1)
            dvdy = np.gradient(fl[..., 1], axis=0)
            dv = dudx + dvdy
            m = np.ones(dv.shape, bool) if mascara is None else \
                cv2.resize(mascara, (dv.shape[1], dv.shape[0]), interpolation=cv2.INTER_NEAREST) == 0
            textura = cv2.Sobel(s, cv2.CV_32F, 1, 0) ** 2 + cv2.Sobel(s, cv2.CV_32F, 0, 1) ** 2
            m &= textura > 50
            div.append(float(np.median(dv[m])) if m.sum() > 50 else 0.0)
        prev = s
    return np.array(lum), np.array(div)


def palmada(lum, fps):
    """El primer tramo de ≥ 0.4 s con el brillo < 30 % de la mediana: (cuadro donde empieza, donde termina) o None."""
    osc = lum < 0.3 * np.median(lum)
    k = 0
    while k < len(osc):
        if osc[k]:
            j = k
            while j < len(osc) and osc[j]:
                j += 1
            if (j - k) / fps >= 0.4:
                return k, j
            k = j
        k += 1
    return None


RETRASO_TOF = 0.045             # s: la medida de la VL53L1X llega a la laptop ~40 ms (el presupuesto de 33 ms) + el USB


def _vel_tof(t_tof, ext, dt_=0.01, suave=0.12):
    ok = ~np.isnan(ext)
    tv, ev = t_tof[ok], ext[ok]
    tg = np.arange(tv[0], tv[-1], dt_)
    eg = np.interp(tg, tv, ev)
    n = max(1, int(suave / dt_))
    eg = np.convolve(eg, np.ones(n) / n, mode='same')
    return tg, np.gradient(eg, dt_)


def sincronizar_por_bordes(div, base, t_tof, ext, tt, busca=(-2.0, 2.0)):
    """El desfase δ (la hora del cuadro k = base[k] + δ) por los BORDES LEJANOS de cada salida del pantógrafo: cuando
    arranca a salir y cuando termina de volver. En [−1, +1.5] s alrededor de cada uno se compara la velocidad de la ToF
    normalizada (la meseta = 1) con la divergencia del video normalizada igual; el δ de menor diferencia cuadrática.
    Devuelve dict(d, costo, costo_02 = el mejor a ≥ 0.2 s, n) o None."""
    ok = ~np.isnan(ext)
    if ok.sum() < 20 or not tt:
        return None
    tg, vg = _vel_tof(t_tof, ext)
    ds_ = np.convolve(div, np.ones(3) / 3, mode='same')
    bordes = []
    for t_s, t_v, _ in tt:
        bordes += [(t_s - 1.0, t_s + 1.5, +1), (t_v - 1.5, t_v + 1.0, -1)]
    res = []
    for d in np.arange(busca[0], busca[1] + 1e-9, 0.005):
        tl = base + d
        err, m_tot = 0.0, 0
        for a_, b_, sg in bordes:
            m = (tl >= a_) & (tl <= b_)
            if m.sum() < 15:
                continue
            v = sg * np.interp(tl[m], tg, vg)
            x = sg * ds_[m]
            pv, px = np.percentile(v, 90), np.percentile(x, 90)
            if pv < 0.05 or px <= 1e-6:
                continue
            err += float(np.sum((np.clip(v / pv, -0.5, 1.5) - np.clip(x / px, -0.5, 1.5)) ** 2))
            m_tot += int(m.sum())
        res.append((d, err / m_tot if m_tot else np.inf, m_tot))
    ds = np.array([r[0] for r in res])
    c = np.array([r[1] for r in res])
    if not np.isfinite(c).any():
        return None
    k = int(np.argmin(c))
    lejos = (np.abs(ds - ds[k]) >= 0.2) & np.isfinite(c)
    return dict(d=float(ds[k]), costo=float(c[k]), costo_02=float(c[lejos].min()) if lejos.any() else np.inf,
                n=res[k][2])


def sincronizar_por_distancia(det, base, t_tof, ext, busca=(-2.0, 2.0), d_min=0.40):
    """CONTROL: el δ que hace mínima la dispersión (MAD) de distancia + extensión en los cuadros con la base a la vista
    mientras la extensión cambia. None si en ningún δ hay ≥ 8 cuadros con ≥ 15 cm de recorrido."""
    ok = ~np.isnan(ext)
    tv, ev = t_tof[ok], ext[ok]
    ks = np.array([k for k, r in det.items() if r and r['n'] == 2 and r['distancia'] > d_min], int)
    if len(ks) < 8:
        return None
    dd = np.array([det[k]['distancia'] for k in ks])
    res = []
    for d in np.arange(busca[0], busca[1] + 1e-9, 0.005):
        e = np.interp(base[ks] + d, tv, ev)
        m = (e > 0.02) & (e < ev.max() - 0.02)
        if m.sum() < 8 or np.ptp(e[m]) < 0.15:
            res.append((d, np.inf, 0))
            continue
        x = dd[m] + e[m]
        res.append((d, float(1.4826 * np.median(np.abs(x - np.median(x)))), int(m.sum())))
    ds = np.array([r[0] for r in res])
    sg = np.array([r[1] for r in res])
    if not np.isfinite(sg).any():
        return None
    k = int(np.argmin(sg))
    lejos = (np.abs(ds - ds[k]) >= 0.2) & np.isfinite(sg)
    return dict(d=float(ds[k]), sigma=float(sg[k]), n=res[k][2], sigma_02=float(sg[lejos].min()) if lejos.any() else np.inf)


COSTO_MAX = 0.06                # calibrado con la prueba sintética: la buena 0.029; la ToF de otra grabación ≥ 0.10


def confiable_borde(b, busca):
    """Confiable: costo bajo, el mínimo no pegado al borde de la búsqueda (si lo está, la verdad cae afuera) y que se
    destaque (×1.5 a ±0.2 s). Con la fecha del archivo (±2 s) esto NO alcanza: la ToF de otra grabación corrida −6 s
    pasó (costo 0.038, ×2.2) tomando el acercamiento con la marcha por el pantógrafo."""
    return (b is not None and b['costo'] < COSTO_MAX and b['costo_02'] > 1.5 * b['costo']
            and busca[0] + 0.01 < b['d'] < busca[1] - 0.01)


TRAMA = re.compile(r"^\s*(\d+)\s+(?:EXT|   )\s([0-9A-F]{3})\s+\d?\s*((?:[0-9A-F]{2}\s*)+)")
MARCA = re.compile(r">>> MARCA t=(\d+) · (\d\d):(\d\d):(\d\d)")


def leer_bus(ruta):
    """{'188': [(t_laptop, crudo)], '184': [...]}: los int16 de b2–b3. La hora sale de la primera marca y la fecha del
    nombre del archivo (escucha_equipo_AAAAMMDD-hhmmss.log)."""
    fecha = re.search(r'(\d{8})-\d{6}', os.path.basename(ruta))
    dia = dt.datetime.strptime(fecha.group(1), '%Y%m%d') if fecha else dt.datetime.now()
    filas, base = [], None
    with open(ruta, encoding='utf-8', errors='replace') as fh:
        for l in fh:
            m = MARCA.search(l)
            if m and base is None:
                hh = dia.replace(hour=int(m.group(2)), minute=int(m.group(3)), second=int(m.group(4)))
                base = (int(m.group(1)), hh.timestamp())
                continue
            m = TRAMA.match(l)
            if m and m.group(2) in ('188', '184'):
                b = bytes.fromhex(m.group(3).replace(' ', ''))
                if len(b) >= 4:
                    filas.append((int(m.group(1)), m.group(2), int.from_bytes(b[2:4], 'little', signed=True)))
    if base is None:
        return None
    out = {'188': [], '184': []}
    for ms, i, v in filas:
        out[i].append((base[1] + (ms - base[0]) / 1000.0, v))
    return out


# ── las tomas ─────────────────────────────────────────────────────────────────────────────────────────────────────
def tomas(t_tof, ext):
    """Cada salida del pantógrafo: [(t_sale, t_vuelve, ext máx)]."""
    ok = ~np.isnan(ext)
    t, e = t_tof[ok], ext[ok]
    afuera = e > EXT_TOMA
    out = []
    k = 0
    while k < len(afuera):
        if afuera[k]:
            j = k
            while j < len(afuera) and afuera[j]:
                j += 1
            # el comienzo de verdad: hacia atrás hasta que se movió menos de 1 cm de la lectura retraída
            a = k
            while a > 0 and e[a - 1] > 0.01:
                a -= 1
            b = j - 1
            while b < len(e) - 1 and e[b + 1] > 0.01:
                b += 1
            out.append((float(t[a]), float(t[b]), float(e[k:j].max())))
            k = j
        k += 1
    return out


def ext_en(t_tof, ext, t):
    ok = ~np.isnan(ext)
    tv, ev = t_tof[ok], ext[ok]
    i = np.searchsorted(tv, t)
    edad = min(abs(t - tv[max(0, i - 1)]), abs(tv[min(len(tv) - 1, i)] - t))
    return float(np.interp(t, tv, ev)), float(edad)


def horas_de_cuadros(a, n_cuadros, fps):
    """(base, de dónde, búsqueda): base[k] = la hora de la laptop del cuadro k antes de la demora."""
    ruta = a.cuadros or (os.path.splitext(a.video)[0] + '_cuadros.csv')
    if os.path.exists(ruta):
        with open(ruta, encoding='utf-8') as fh:
            t = np.array([float(r['t_laptop']) for r in csv.DictReader(fh)])
        if len(t) >= n_cuadros:
            return t[:n_cuadros], f'`{os.path.basename(ruta)}` (grabar_unas.py)', (-0.40, 0.02)
    t_fin = a.t_fin if a.t_fin is not None else os.path.getmtime(a.video)
    return t_fin - (n_cuadros - 1 - np.arange(n_cuadros)) / fps, 'la fecha del archivo (FRÁGIL)', (-2.0, 2.0)


def procesar(a):
    import cv2
    t_tof, ext, cero = leer_tof(a.tof)
    t_tof = t_tof - a.retraso_tof                       # la hora de la MEDIDA, no la de llegada
    cap = cv2.VideoCapture(a.video)
    n_cuadros = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    if a.calib:
        d = np.load(a.calib, allow_pickle=True)
        K, dist = d['camera_matrix'], d['dist_coeffs'].ravel()
    else:
        fx = (w / 2) / math.tan(math.radians(a.hfov / 2))
        K, dist = np.array([[fx, 0, w / 2], [0, fx * a.fy_fx, h / 2], [0, 0, 1.0]]), np.zeros(5)
    montaje = dict(y=a.montaje_y, yaw=a.yaw)
    # la máscara de las uñas en la imagen física (para la divergencia: las uñas van con la cámara, no fluyen)
    Kv = CU.montaje_virtual(np.zeros((h, w), np.uint8), K, a.yaw)[1]
    mu_v = CU.mascara_unas((h, w), Kv, np.zeros(5), a.h, a.montaje_y)
    if a.yaw:
        Hinv = np.linalg.inv(Kv @ _rot(a.yaw) @ np.linalg.inv(K))
        mu = cv2.warpPerspective(mu_v, Hinv, (w, h), flags=cv2.INTER_NEAREST)
    else:
        mu = mu_v
    mu = cv2.dilate(mu, np.ones((15, 15), np.uint8))
    # 1 · la hora de cada cuadro
    base, origen, busca = horas_de_cuadros(a, n_cuadros, a.fps)
    lum, div = senales_video(a.video, mu)
    pal = palmada(lum, a.fps)
    bus = leer_bus(a.bus) if a.bus else None
    tt = tomas(t_tof, ext)
    os.makedirs(os.path.dirname(os.path.abspath(a.salida)), exist_ok=True)
    det_por_cuadro = _detecciones(a, K, dist, montaje, base, tt, busca)
    borde = None if a.sin_sincronizar else sincronizar_por_bordes(div, base, t_tof, ext, tt, busca)
    fino = None if a.sin_sincronizar else sincronizar_por_distancia(det_por_cuadro, base, t_tof, ext, busca)
    ok_borde = confiable_borde(borde, busca)
    d_usado = borde['d'] if ok_borde else 0.0
    tk = base + d_usado
    ventanas = [(t_s - ANTES, t_v + DESPUES) for t_s, t_v, _ in tt]
    resumen = []
    for j, ((t_s, t_v, e_max), (x, y)) in enumerate(zip(tt, ventanas), 1):
        ruta = f'{a.salida}_{j}.csv'
        filas_dist = []
        mide = None
        with open(ruta, 'w', newline='', encoding='utf-8') as fh:
            wr = csv.writer(fh)
            cab = ['t_laptop', 'cuadro', 'ext_m', 'ext_edad_s', 'huecos', 'lateral_cm', 'altura_cm', 'rumbo_grados',
                   'distancia_m', 'tipo']
            if bus:
                cab += ['v_ms', 'rueda_grados']
            wr.writerow(cab)
            for k in sorted(det_por_cuadro):
                t = tk[k]
                if not (x <= t <= y):
                    continue
                e, edad = ext_en(t_tof, ext, t)
                r = det_por_cuadro[k]
                fila = [f'{t:.3f}', k, f'{e:.4f}', f'{edad:.3f}', 0 if not r else r['n']]
                fila += ['', '', '', '', ''] if not r else [f"{100 * r['lateral']:.2f}", f"{100 * r['altura']:.2f}",
                                                             f"{r['rumbo']:.3f}", f"{r['distancia']:.4f}", r.get('tipo', '')]
                if bus:
                    fila += _bus_en(bus, t)
                wr.writerow(fila)
                if r and t < t_s:
                    mide = (t, r)                  # la última lectura con el pantógrafo adentro
                if r and t_s <= t and e > 0.02 and r['distancia'] > 0.40:
                    filas_dist.append(r['distancia'] + e)
        disp = float(np.std(filas_dist)) if len(filas_dist) >= 3 else None
        resumen.append((j, t_s, t_v, e_max, mide, disp, len(filas_dist), ruta))
    with open(f'{a.salida}_resumen.md', 'w', encoding='utf-8') as fh:
        def p(x=''):
            print(x)
            fh.write(x + '\n')
        p(f'# {os.path.basename(a.video)} + {os.path.basename(a.tof)}' + (f' + {os.path.basename(a.bus)}' if a.bus else ''))
        p()
        p(f'- {n_cuadros} cuadros; la hora de cada uno: {origen}; la ToF retraída lee {cero:.0f} mm (el cero), corrida '
          f'{1000 * a.retraso_tof:.0f} ms (la demora)')
        if borde:
            p(f'- por los bordes del pantógrafo: demora {borde["d"]:+.3f} s (costo {borde["costo"]:.3f}, a ±0.2 s '
              f'{borde["costo_02"]:.3f}, {borde["n"]} cuadros)'
              + ('' if ok_borde else ' **← NO CONFIABLE: no se usa**'))
        else:
            p('- por los bordes del pantógrafo: no se pudo (¿salió el pantógrafo?)')
        p('- control, distancia + extensión: ' + ('no hay par a la vista mientras sale' if not fino else
          f'{fino["d"]:+.3f} s (dispersión {100 * fino["sigma"]:.2f} cm en {fino["n"]} cuadros, a ±0.2 s '
          f'{100 * fino["sigma_02"]:.2f} cm)'))
        p(f'- **la demora usada: {d_usado:+.3f} s**')
        p(f'- palmada: ' + ('no se vio' if pal is None else
                            f'cuadros {pal[0]}–{pal[1]} (hora {tk[pal[0]]:.2f}, {tk[pal[0]] - tk[0]:.2f} s del comienzo)'))
        p(f'- tomas (salidas del pantógrafo): {len(tt)}')
        for j, t_s, t_v, e_max, mide, disp, nd, ruta in resumen:
            m = ('sin lectura antes de extender' if mide is None else
                 f"antes de extender ({mide[0] - t_s:+.1f} s): lateral {100 * mide[1]['lateral']:+.1f} cm, altura "
                 f"{100 * mide[1]['altura']:+.1f} cm, rumbo {mide[1]['rumbo']:+.2f}°, distancia {mide[1]['distancia']:.3f} m"
                 f" ({mide[1].get('tipo', '')})")
            p(f'  {j}. {t_s - tk[0]:.1f}–{t_v - tk[0]:.1f} s del video, ext máx {e_max:.3f} m · {m} · distancia + '
              'extensión ' + ('—' if disp is None else f'σ {100 * disp:.1f} cm en {nd} cuadros') +
              f' · `{os.path.basename(ruta)}`')
    return dict(d=d_usado, base=base, origen=origen, borde=borde, fino=fino, palmada=pal, tomas=resumen, tk=tk)


def _detecciones(a, K, dist, montaje, base, tt, busca):
    """{cuadro: detectar(...)} en las ventanas de las tomas (con la búsqueda de holgura), con caché al lado de la salida."""
    import cv2
    import pickle
    clave = (os.path.abspath(a.video), os.path.getsize(a.video), a.campo, a.cada, a.h, a.montaje_y, a.yaw, a.hfov,
             a.calib, round(float(base[0]), 1))
    cache = f'{a.salida}_det.pkl'
    if os.path.exists(cache):
        with open(cache, 'rb') as fh:
            c = pickle.load(fh)
        if c.get('clave') == clave:
            return c['det']
    ventanas = [(t_s - ANTES + busca[0], t_v + DESPUES + busca[1]) for t_s, t_v, _ in tt]
    det = {}
    for k, img in leer_video(a.video, campo=a.campo, cada=a.cada):
        if not any(x <= base[k] <= y for x, y in ventanas):
            continue
        det[k] = CU.detectar(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), K, dist, a.h, montaje=montaje)
    with open(cache, 'wb') as fh:
        pickle.dump(dict(clave=clave, det=det), fh)
    return det


def _rot(yaw_g):
    th = -math.radians(yaw_g)
    return np.array([[math.cos(th), 0, math.sin(th)], [0, 1, 0], [-math.sin(th), 0, math.cos(th)]])


def _bus_en(bus, t):
    out = []
    for i, conv in (('188', lambda c: c * 6.48e-4), ('184', lambda c: c * 0.01)):
        s = bus.get(i) or []
        if not s:
            out.append('')
            continue
        ts = np.array([x[0] for x in s])
        k = int(np.clip(np.searchsorted(ts, t), 0, len(s) - 1))
        out.append(f'{conv(s[k][1]):.4f}' if abs(ts[k] - t) < 0.5 else '')
    return out


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--video', required=True)
    ap.add_argument('--tof', required=True)
    ap.add_argument('--cuadros', default=None, help='la hora de cada cuadro (grabar_unas.py); por omisión <video>_cuadros.csv')
    ap.add_argument('--salida', required=True, help='prefijo: <salida>_<k>.csv y <salida>_resumen.md')
    ap.add_argument('--calib', default=None)
    ap.add_argument('--hfov', type=float, default=50.0)
    ap.add_argument('--fy-fx', type=float, default=16 / 15, help='sin --calib: PAL 4:3 en 720×576 → 16/15')
    ap.add_argument('--h', type=float, default=0.20)
    ap.add_argument('--montaje-y', type=float, default=0.235)
    ap.add_argument('--yaw', type=float, default=-10.0, help='MEDIDO con camara_unas.py --giro (1° = 2.2 cm de lateral)')
    ap.add_argument('--campo', action='store_true', help='un solo campo (en movimiento)')
    ap.add_argument('--bus', default=None)
    ap.add_argument('--cada', type=int, default=1)
    ap.add_argument('--fps', type=float, default=25.0)
    ap.add_argument('--retraso-tof', type=float, default=RETRASO_TOF)
    ap.add_argument('--t-fin', type=float, default=None, help='sin _cuadros.csv: la hora del último cuadro (si no, la fecha)')
    ap.add_argument('--sin-sincronizar', action='store_true', help='CONTROL: sin afinar la demora')
    return procesar(ap.parse_args(argv))


if __name__ == '__main__':
    main()
