#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TaTa · tof.py — encargo L §2 (17-dic-2026): la ToF de la extensión del pantógrafo (VL53L1X en el costado del carro,
mirando a una banderita en el costado de la placa de las uñas; herramientas/rig_unas/LEEME.md).

    python3 sim-gazebo/tof.py --cono [--margen 0.05] [--bandera 0.06]   # ¿qué ve el cono de 15° en todo el recorrido?
    python3 sim-gazebo/tof.py --flexion                                 # la punta a 7 m: cuánto se equivoca la extensión
    python3 sim-gazebo/tof.py --prueba                                  # el modelo del sensor contra sí mismo

EL MODELO (SUPUESTO, lo mide el banco de rig_unas): ruido σ 5 mm a 1 m (crece con la distancia, mínimo 2 mm), una
medida cada 40 ms (25 Hz), 40 ms de retraso entre la medida y que el programa la tiene, 2 % de medidas inválidas
(estado ≠ 0), y el cero calibrado con flexómetro a ±3 mm (el control de rig_unas pide ±1 cm).
"""
import math
import sys

import numpy as np

PERIODO = 0.040
RETRASO = 0.040
SIGMA_1M = 0.005
SIGMA_MIN = 0.002
P_INVALIDA = 0.02
CERO_SIGMA = 0.003
GAP0 = 0.03                    # SUPUESTO: la banderita a 3 cm de la ToF con el pantógrafo retraído
EXT_MAX = 1.067
CONO = 15.0                    # ° completos, ROI 4×4 (27° con 16×16; ST)


class ToF:
    """La VL53L1X: leer(t, ext_verdad) devuelve las medidas NUEVAS que el programa recibe en este tick, [(t_medida,
    ext o None)]. ext = la distancia medida − GAP0 − el cero calibrado (lo que el programa cree de la extensión)."""

    def __init__(self, rng, muerta=False, sigma_1m=SIGMA_1M, p_invalida=P_INVALIDA):
        self.rng = rng
        self.muerta = muerta
        self.sigma_1m, self.p_inv = sigma_1m, p_invalida
        self.cero = CERO_SIGMA * rng.standard_normal()       # el error de calibración del cero (fijo en la corrida)
        self.t_sig = rng.uniform(0, PERIODO)
        self.cola = []                                        # (t_entrega, t_medida, valor)

    def leer(self, t, ext):
        while self.t_sig <= t:
            d = GAP0 + ext
            if self.muerta or self.rng.uniform() < self.p_inv:
                v = None
            else:
                v = ext + self.cero + max(SIGMA_MIN, self.sigma_1m * d) * self.rng.standard_normal()
            self.cola.append((self.t_sig + RETRASO, self.t_sig, v))
            self.t_sig += PERIODO
        nuevas = [(tm, v) for te, tm, v in self.cola if te <= t]
        self.cola = [c for c in self.cola if c[0] > t]
        return nuevas


class Extension:
    """Lo que el programa hace con la ToF: la extensión filtrada (mediana de las 3 últimas válidas), la velocidad (recta
    por mínimos cuadrados en la última ventana) y cuánto hace que no llega una válida."""

    def __init__(self, ventana=0.40):
        self.buf = []
        self.ventana = ventana
        self.t_valida = None

    def meter(self, muestras):
        for tm, v in muestras:
            if v is not None:
                self.buf.append((tm, v))
                self.t_valida = tm
        if self.buf:
            t_ult = self.buf[-1][0]
            self.buf = [b for b in self.buf if b[0] >= t_ult - 1.5]

    def valor(self):
        if not self.buf:
            return None
        return float(np.median([v for _, v in self.buf[-3:]]))

    def velocidad(self, t_ahora=None):
        """(m/s, n): la pendiente en la última ventana; None si hay menos de 6 medidas."""
        if not self.buf:
            return None, 0
        t_ult = self.buf[-1][0]
        w = [(t, v) for t, v in self.buf if t >= t_ult - self.ventana]
        if len(w) < 6:
            return None, len(w)
        t, v = np.array(w).T
        a = np.polyfit(t - t.mean(), v, 1)[0]
        return float(a), len(w)

    def sin_datos(self, t):
        return None if self.t_valida is None else t - self.t_valida


# ── §2.2 el cono ──────────────────────────────────────────────────────────────────────────────────────────────────
def cono(margen=0.05, bandera=0.06, ap=0.004, tijeras_alto=None):
    """El cono de CONO° desde la ToF, a lo largo de la extensión. margen: cuánto queda la ToF (su eje) por fuera de la
    envolvente de los brazos (en el plano horizontal, de lado). bandera: el lado de la banderita (cuadrada). ap: el radio
    de la apertura del sensor. Devuelve las filas (ext, distancia, radio del cono, ¿entra un brazo?, fracción del cono
    que tapa la banderita)."""
    th = math.radians(CONO / 2)
    filas = []
    for ext in np.linspace(0, EXT_MAX, 12):
        d = GAP0 + ext
        r = ap + d * math.tan(th)
        # el brazo más afuera está a `margen` del eje, en todo el tramo entre el carro y la placa (los brazos de una tijera
        # horizontal van de punta a punta de la envolvente y se cruzan: siempre hay brazo junto al borde, a cualquier
        # distancia de 0 a d). Entra si el cono, en algún punto antes de la banderita, pasa el borde
        entra = r > margen
        x_entra = (margen - ap) / math.tan(th) if margen > ap else 0.0
        # la fracción del cono (un círculo de radio r a la distancia d) que tapa la banderita
        frac = min(1.0, bandera ** 2 / (math.pi * r ** 2))
        filas.append((ext, d, r, entra, x_entra, frac))
    return filas


def imprimir_cono(margen, bandera):
    print(f'  ToF con su eje a {100 * margen:.0f} cm por fuera de los brazos, banderita de {100 * bandera:.0f} cm, '
          f'cono de {CONO:.0f}° (ROI 4×4), {100 * GAP0:.0f} cm retraído')
    print('     ext m  dist m  radio cm  ¿brazo en el cono?  banderita / cono')
    for ext, d, r, entra, x_entra, frac in cono(margen, bandera):
        print(f'     {ext:5.2f}  {d:5.2f}    {100 * r:5.1f}    {"SÍ, desde " + format(x_entra, ".2f") + " m" if entra else "no":18s}'
              f'  {100 * frac:5.1f} %')
    th = math.radians(CONO / 2)
    d_max = GAP0 + EXT_MAX
    print(f'  Para que ningún brazo entre en todo el recorrido: el eje a ≥ {100 * (0.004 + d_max * math.tan(th)):.1f} cm'
          f' por fuera de la envolvente (de lado o por encima).')
    print(f'  Para que la banderita llene el cono extendido: ≥ {100 * 2 * (0.004 + d_max * math.tan(th)):.0f} cm de lado '
          f'(con {100 * bandera:.0f} cm llena el {100 * min(1, bandera ** 2 / (math.pi * (0.004 + d_max * math.tan(th)) ** 2)):.0f} %).')


# ── §2.4 la flexión del mástil ────────────────────────────────────────────────────────────────────────────────────
NIVELES = {'N1': 0.082, 'N2': 2.627, 'N3': 4.007, 'N5': 6.767}   # el agarre, CLAUDE.md
DORSO, UNA_L = 0.219, 1.20


def flexion(h, cargado, ext=EXT_MAX, k_carga=0.02, modelo='base'):
    """SUPUESTO del encargo: el carro se corre hacia adelante k·h (2 cm por metro con 1 t, la mitad vacío).
    modelo 'base': el mástil es rígido y gira en su pie (lo único que da un corrimiento lineal con h): ángulo k, el
      mismo a cualquier altura (también en N1: es el pie, las ruedas y el chasis que ceden).
    modelo 'viga': el mástil se dobla como una viga en voladizo con la carga en la punta: corrimiento ∝ h³, igualado al
      supuesto en N5 (6.77 m), y el ángulo en la punta 1.5 · corrimiento / h.
    Devuelve (corrimiento del carro, ángulo rad, adelante de la punta, caída de la punta) respecto de la geometría."""
    k = k_carga * (1.0 if cargado else 0.5)
    if modelo == 'base':
        dx, ang = k * h, k
    else:
        h5 = NIVELES['N5']
        dx = k * h5 * (h / h5) ** 3
        ang = 1.5 * dx / h if h > 0 else 0.0
    brazo = DORSO + ext + UNA_L                       # del mástil a la punta de la uña
    # la placa de las uñas cuelga del carro: girada ang, la punta baja brazo·sin(ang) y apenas se corre en x
    return dx, ang, dx - brazo * (1 - math.cos(ang)), brazo * math.sin(ang)


def imprimir_flexion():
    print('  La extensión medida en el carro (ToF) contra dónde está de verdad la punta de las uñas, pantógrafo afuera')
    print('  (SUPUESTO: el carro se corre 2 cm por metro de altura con 1 t, la mitad vacío)')
    for modelo in ('base', 'viga'):
        print(f'  modelo «{modelo}»: ' + ('el mástil gira en su pie (lineal con h, como el supuesto)' if modelo == 'base'
                                          else 'viga en voladizo, corrimiento ∝ h³, igual al supuesto en N5'))
        print('     nivel   h m    cargado: adelante / caída de la punta    vacío: adelante / caída')
        for n, h in NIVELES.items():
            c = flexion(h, True, modelo=modelo)
            v = flexion(h, False, modelo=modelo)
            print(f'     {n:5s} {h:5.2f}        {100 * c[2]:5.1f} cm / {100 * c[3]:4.1f} cm  ({math.degrees(c[1]):.2f}°)'
                  f'        {100 * v[2]:5.1f} cm / {100 * v[3]:4.1f} cm')


def prueba():
    """El modelo contra sí mismo: el ruido, la tasa, las inválidas y el retraso son los pedidos."""
    rng = np.random.default_rng(0)
    s = ToF(rng)
    t, out = 0.0, []
    while t < 200:
        for tm, v in s.leer(t, 1.0):
            out.append((t, tm, v))
        t += 0.05
    v = np.array([x[2] for x in out if x[2] is not None])
    inv = sum(x[2] is None for x in out) / len(out)
    ret = np.array([x[0] - x[1] for x in out])
    print(f'  {len(out) / 200:.1f} Hz · inválidas {100 * inv:.1f} % · σ {1000 * v.std():.1f} mm a 1.03 m · '
          f'cero {1000 * (v.mean() - 1.0):+.1f} mm (el error de calibración de esta corrida: {1000 * s.cero:+.1f}) · '
          f'retraso medio {1000 * ret.mean():.0f} ms (40 + la espera al tick de 50)')


if __name__ == '__main__':
    if '--cono' in sys.argv:
        m = float(sys.argv[sys.argv.index('--margen') + 1]) if '--margen' in sys.argv else None
        b = float(sys.argv[sys.argv.index('--bandera') + 1]) if '--bandera' in sys.argv else 0.06
        for mm in ([m] if m is not None else [0.05, 0.15]):
            imprimir_cono(mm, b)
            print()
    elif '--flexion' in sys.argv:
        imprimir_flexion()
    elif '--prueba' in sys.argv:
        prueba()
    else:
        print(__doc__)
