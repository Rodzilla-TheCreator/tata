r"""monitor_serie.py — monitor serie mínimo para Windows (04-dic-2026).

    python C:\Users\Rodz\tata\herramientas\rig\monitor_serie.py COM6 [115200]

Muestra lo que manda el ESP y le pasa cada tecla que apretás (n, v, r, ...). **Esc sale.**
Por qué existe: miniterm sale con Ctrl+] (no se escribe en teclado español) y en esta laptop se colgaba al arrancar
(platform.release() → consulta WMI). No resetea el ESP al abrir (DTR/RTS en bajo).
"""
import msvcrt
import sys
import threading

import serial

puerto = sys.argv[1] if len(sys.argv) > 1 else "COM6"
baud = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

s = serial.Serial()
s.port, s.baudrate, s.timeout = puerto, baud, 0.1
s.dtr = s.rts = False
s.open()
print("--- %s a %d · teclas van al ESP · Esc sale ---" % (puerto, baud))
vivo = True


def leer():
    while vivo:
        try:
            b = s.read(256)
        except serial.SerialException as e:
            print("\n--- se cortó el puerto: %s ---" % e)
            return
        if b:
            sys.stdout.write(b.decode(errors="replace"))
            sys.stdout.flush()


threading.Thread(target=leer, daemon=True).start()
try:
    while True:
        c = msvcrt.getwch()
        if c == "\x1b":
            break
        if c in ("\x00", "\xe0"):        # flechas y teclas de función: se descarta el segundo byte
            msvcrt.getwch()
            continue
        s.write(c.encode("utf-8"))
except KeyboardInterrupt:
    pass
vivo = False
s.close()
print("\n--- cerrado ---")
