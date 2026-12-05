r"""Ruleaza un script Python si arata output-ul IMEDIAT in CMD, rand cu rand,
salvandu-l in acelasi timp intr-un fisier (pentru log-ul din .bat).

Folosit de bebe-metoda-1-ro-NOU.bat / bebe-metoda-1-en-NOU.bat:
    python ruleaza_live.py "<script.py>" "<fisier_output.txt>"
Intoarce acelasi cod de iesire ca scriptul rulat.
"""
import os
import subprocess
import sys


def main():
    if len(sys.argv) < 3:
        print('Folosire: ruleaza_live.py <script.py> <fisier_output.txt>')
        return 2
    script, iesire = sys.argv[1], sys.argv[2]
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUNBUFFERED='1')
    consola = sys.stdout.buffer
    with open(iesire, 'wb') as fisier:
        try:
            proc = subprocess.Popen([sys.executable, '-u', script], stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            mesaj = 'EROARE - Nu pot porni scriptul {}: {}\r\n'.format(script, e).encode('utf-8')
            consola.write(mesaj)
            fisier.write(mesaj)
            return 1
        try:
            for rand in iter(proc.stdout.readline, b''):
                consola.write(rand)
                consola.flush()
                fisier.write(rand)
            return proc.wait()
        except KeyboardInterrupt:
            proc.terminate()
            mesaj = b'\r\nEROARE - Script oprit cu Ctrl+C\r\n'
            consola.write(mesaj)
            fisier.write(mesaj)
            return 130


if __name__ == '__main__':
    sys.exit(main())
