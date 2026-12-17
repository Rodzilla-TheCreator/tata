"""grabar_unas.py · graba la cámara de las uñas y la ToF con el MISMO reloj (17-dic-2026, encargo L §3).

    py grabar_unas.py --cam 1 --tof COM7 --salida campo\\rethink\\2026-12-xx\\toma_1
    py grabar_unas.py --listar                    # qué cámaras abre OpenCV (la capturadora es una de ellas)

Escribe:
  <salida>.avi            el video crudo (MJPEG, 720×576 si la capturadora lo da)
  <salida>_cuadros.csv    cuadro, t_laptop: la hora de la laptop de CADA cuadro, al llegar
  <salida>_tof.csv        t_laptop, ms_esp, mm, estado (como tof_leer.py)

Por qué no ffmpeg + tof_leer.py por separado: el .avi de ffmpeg no lleva la hora de la laptop, y el lector
(percepcion/lector_rethink.py) tenía que adivinarla por el contenido. En la sim eso se confundió 1.4 s cuando el equipo se
acercaba con la marcha justo antes de sacar el pantógrafo. Con un solo reloj queda solo la demora de la capturadora
(constante, ~0.05–0.15 s), y el lector la afina con los arranques del pantógrafo en una ventana corta.

Ctrl+C para terminar. Solo lee: la cámara y la ToF. No toca el equipo.
"""
import argparse
import os
import sys
import threading
import time


def listar():
    import cv2
    for k in range(6):
        cap = cv2.VideoCapture(k, cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY)
        if cap.isOpened():
            ok, f = cap.read()
            print(k, 'abre', f.shape if ok else 'sin cuadro')
        cap.release()


def hilo_tof(puerto, ruta, parar, cuenta):
    import serial
    with serial.Serial(puerto, 115200, timeout=1) as s, open(ruta, 'w') as f:
        f.write('t_laptop,ms_esp,mm,estado\n')
        while not parar.is_set():
            l = s.readline().decode(errors='replace').strip()
            if not l.startswith('TOF,'):
                continue
            p = l.split(',')
            if len(p) != 4 or p[1] == 'ERROR':
                print(l)
                continue
            f.write(f'{time.time():.4f},{p[1]},{p[2]},{p[3]}\n')
            cuenta[0] += 1
            cuenta[1] = p[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cam', type=int, default=1)
    ap.add_argument('--res', default='720x576')
    ap.add_argument('--tof', default=None, help='el COM del ESP de la ToF (sin esto, solo video)')
    ap.add_argument('--salida', default=None)
    ap.add_argument('--listar', action='store_true')
    a = ap.parse_args()
    if a.listar:
        listar()
        return
    if not a.salida:
        sys.exit('falta --salida')
    import cv2
    os.makedirs(os.path.dirname(os.path.abspath(a.salida)) or '.', exist_ok=True)
    cap = cv2.VideoCapture(a.cam, cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY)
    w, h = (int(x) for x in a.res.split('x'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
    ok, f = cap.read()
    if not ok:
        sys.exit(f'la cámara {a.cam} no da cuadros (--listar)')
    h, w = f.shape[:2]
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    vw = cv2.VideoWriter(a.salida + '.avi', cv2.VideoWriter_fourcc(*'MJPG'), fps, (w, h))
    parar, cuenta = threading.Event(), [0, '']
    th = None
    if a.tof:
        th = threading.Thread(target=hilo_tof, args=(a.tof, a.salida + '_tof.csv', parar, cuenta), daemon=True)
        th.start()
    print(f'grabando {w}×{h} a {fps:.0f} fps en {a.salida}.avi' + (f' y la ToF de {a.tof}' if a.tof else ''))
    k = 0
    with open(a.salida + '_cuadros.csv', 'w') as fc:
        fc.write('cuadro,t_laptop\n')
        try:
            while True:
                ok, f = cap.read()
                t = time.time()
                if not ok:
                    print('la cámara dejó de dar cuadros')
                    break
                vw.write(f)
                fc.write(f'{k},{t:.4f}\n')
                k += 1
                if k % 25 == 0:
                    print(f'  {k} cuadros · ToF {cuenta[0]} medidas, última {cuenta[1]} mm', end='\r')
        except KeyboardInterrupt:
            pass
    parar.set()
    vw.release()
    cap.release()
    print(f'\n{k} cuadros, {cuenta[0]} medidas de la ToF')


if __name__ == '__main__':
    main()
