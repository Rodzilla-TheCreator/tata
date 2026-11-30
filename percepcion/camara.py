#!/usr/bin/env python3
"""
camara.py — abrir una webcam igual en Windows y en Linux, a una resolución fija (30-nov-2026).

Lo usan calibrar_camara.py y detector_aruco.py. Existe por dos trampas:
  - En Windows, OpenCV abre por defecto con MSMF, que tarda y a veces ignora la resolución pedida. Con DirectShow
    (CAP_DSHOW) y MJPG las webcams USB dan 1280x720 o 1920x1080 a buen fps.
  - La calibración vale SOLO para la resolución con que se hizo: si el detector abre la cámara a otra, fx/cx/cy
    no corresponden y la distancia sale mal. Por eso los dos piden --res y el detector compara con la del .npz.

    python camara.py --listar          # qué cámaras hay (índices 0–5) y a qué resolución abren
"""
import argparse
import platform
import sys

import cv2


def parse_res(s):
    """'640x480' → (640, 480); None o '' → None (lo que dé la cámara)."""
    if not s:
        return None
    w, h = s.lower().split("x")
    return int(w), int(h)


def abrir(camara, res=None, mjpg=True):
    """Abre la cámara (índice o ruta) y le pide `res` (ancho, alto). Devuelve (cap, (w, h) real)."""
    idx = int(camara) if str(camara).isdigit() else camara
    if platform.system() == "Windows" and isinstance(idx, int):
        cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(idx)
    if not cap.isOpened():
        return None, None
    if mjpg:
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    if res:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, res[0])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, res[1])
    ok, frame = False, None
    for _ in range(10):                      # las primeras imágenes a veces salen negras o con la resolución vieja
        ok, frame = cap.read()
    if not ok or frame is None:
        cap.release()
        return None, None
    h, w = frame.shape[:2]
    if res and (w, h) != tuple(res):
        print(f"OJO: se pidió {res[0]}x{res[1]} y la cámara entrega {w}x{h}. Se sigue con {w}x{h}.")
    return cap, (w, h)


def listar(n=6):
    try:                                     # sin los avisos de OpenCV por cada índice que no existe
        cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_SILENT)
    except AttributeError:
        pass
    print(f"{'índice':>6}  resolución por defecto  ·  pidiendo 1280x720  ·  pidiendo 640x480")
    for i in range(n):
        filas = []
        for res in (None, (1280, 720), (640, 480)):
            cap, tam = abrir(i, res)
            filas.append("—" if cap is None else f"{tam[0]}x{tam[1]}")
            if cap is not None:
                cap.release()
        if filas[0] != "—":
            print(f"{i:>6}  {filas[0]:>22}  ·  {filas[1]:>17}  ·  {filas[2]:>16}")
    print("Para saber cuál es cuál: python calibrar_camara.py --camara N --solo-ver (se ve la imagen, Q sale)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--listar", action="store_true")
    a = ap.parse_args()
    if a.listar or len(sys.argv) == 1:
        listar()
