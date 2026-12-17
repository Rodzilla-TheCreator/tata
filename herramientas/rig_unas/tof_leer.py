"""tof_leer.py · graba lo que manda tof_unas.ino, con la hora de la laptop (17-dic-2026).

    py tof_leer.py COM7 tof_1.csv

Columnas: hora de la laptop (s, epoch), ms del ESP, mm, estado (0 = válida). Ctrl+C para terminar.
"""
import sys, time, serial

def main():
    puerto, salida = sys.argv[1], sys.argv[2]
    with serial.Serial(puerto, 115200, timeout=1) as s, open(salida, 'w') as f:
        f.write('t_laptop,ms_esp,mm,estado\n')
        n = 0
        try:
            while True:
                l = s.readline().decode(errors='replace').strip()
                if not l.startswith('TOF,'):
                    continue
                partes = l.split(',')
                if len(partes) != 4 or partes[1] == 'ERROR':
                    print(l); continue
                f.write(f'{time.time():.3f},{partes[1]},{partes[2]},{partes[3]}\n')
                n += 1
                if n % 25 == 0:
                    print(f'{partes[2]} mm  (estado {partes[3]})', end='\r')
        except KeyboardInterrupt:
            print(f'\n{n} medidas en {salida}')

if __name__ == '__main__':
    main()
