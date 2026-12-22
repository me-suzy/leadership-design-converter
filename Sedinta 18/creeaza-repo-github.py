r"""Creeaza un repository NOU pe GitHub si urca in el un folder cu toate fisierele si subfolderele.

Se deschide o fereastra care te intreaba:
  - calea folderului (scrii calea sau apesi "Alege...")
  - numele repository-ului
  - descrierea (optional) si daca e Privat sau Public

Ce face:
  1. copiaza folderul intr-un folder temporar, FARA niciun subfolder .git (de la orice nivel);
  2. face acolo un repository git cu toate fisierele;
  3. creeaza repository-ul pe GitHub (cu "gh") si urca fisierele;
  4. sterge folderul temporar. Folderul tau ramane neatins.

Fisierele mai mari de 100 MB sunt sarite (GitHub nu le accepta) si apar in lista din fereastra.

Cerinte: git si GitHub CLI (gh) instalate, iar "gh auth login" facut o data.
Pornire: dublu-clic pe fisier sau  python creeaza-repo-github.py
"""
import os
import queue
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading

LIMITA_GITHUB = 100 * 1024 * 1024        # GitHub refuza fisierele peste 100 MB
AVERTIZARE = 50 * 1024 * 1024            # peste 50 MB GitHub doar avertizeaza
EXCLUSE = {'.git'}                       # foldere (sau fisiere .git din submodule) care nu se copiaza
FARA_CONSOLA = 0x08000000 if os.name == 'nt' else 0


# ----------------------------------------------------------------------------- utilitare
def cale_lunga(p):
    """Pe Windows, prefixul pentru cai lungi permite cai mai lungi de 260 de caractere."""
    p = os.path.abspath(p)
    if os.name == 'nt' and not p.startswith('\\\\?\\'):
        return '\\\\?\\' + p
    return p


def ruleaza(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', creationflags=FARA_CONSOLA)
    return r.returncode, (r.stdout or '').strip(), (r.stderr or '').strip()


def nume_valid(nume):
    """GitHub accepta doar litere, cifre, '.', '-' si '_' (spatiile devin '-')."""
    nume = re.sub(r'[^A-Za-z0-9._-]+', '-', nume.strip())
    return nume.strip('-.')


def sterge_folder(p):
    def _fa_scriibil(func, cale, _):
        try:
            os.chmod(cale, stat.S_IWRITE)
            func(cale)
        except Exception:
            pass
    shutil.rmtree(cale_lunga(p), onerror=_fa_scriibil)


def marime(n):
    return '{:.1f} MB'.format(n / 1024 / 1024)


# ----------------------------------------------------------------------------- lucrul propriu-zis
def copiaza_fara_git(sursa, destinatie, log):
    """Copiaza tot din sursa in destinatie, fara .git. Intoarce (nr_fisiere, sarite_mari, git_excluse)."""
    nr, sarite, git_excluse = 0, [], []
    sursa_l = cale_lunga(sursa)
    for radacina, foldere, fisiere in os.walk(sursa_l):
        rel = os.path.relpath(radacina, sursa_l)
        for d in list(foldere):
            if d.lower() in EXCLUSE:
                foldere.remove(d)
                git_excluse.append(os.path.normpath(os.path.join(rel, d)))
        dest_dir = os.path.join(cale_lunga(destinatie), rel) if rel != '.' else cale_lunga(destinatie)
        os.makedirs(dest_dir, exist_ok=True)
        for f in fisiere:
            if f.lower() in EXCLUSE:
                git_excluse.append(os.path.normpath(os.path.join(rel, f)))
                continue
            src = os.path.join(radacina, f)
            try:
                m = os.path.getsize(src)
            except OSError:
                m = 0
            rel_f = os.path.normpath(os.path.join(rel, f))
            if m > LIMITA_GITHUB:
                sarite.append((rel_f, m))
                continue
            if m > AVERTIZARE:
                log('  atentie: {} are {} (GitHub accepta, dar avertizeaza peste 50 MB)'.format(rel_f, marime(m)))
            shutil.copy2(src, os.path.join(dest_dir, f))
            nr += 1
            if nr % 500 == 0:
                log('  ... {} fisiere copiate'.format(nr))
    return nr, sarite, git_excluse


def creeaza_repo(folder, nume, privat, descriere, log, doar_local=False):
    """Intoarce adresa repository-ului sau ridica RuntimeError cu un mesaj clar."""
    folder = os.path.abspath(folder.strip().strip('"'))
    if not os.path.isdir(folder):
        raise RuntimeError('Folderul nu exista: ' + folder)
    nume_gh = nume_valid(nume)
    if not nume_gh:
        raise RuntimeError('Numele repository-ului e gol sau are doar caractere nepermise.')
    if nume_gh != nume.strip():
        log('Numele pe GitHub va fi: {}  (GitHub nu accepta spatii si caractere speciale)'.format(nume_gh))
    descriere = (descriere or '').strip() or (nume.strip() if nume_gh != nume.strip() else '')

    # 1) unelte si cont
    if ruleaza(['git', '--version'])[0] != 0:
        raise RuntimeError('git nu este instalat (https://git-scm.com/download/win).')
    if not doar_local:
        if ruleaza(['gh', '--version'])[0] != 0:
            raise RuntimeError('GitHub CLI (gh) nu este instalat (https://cli.github.com).')
        if ruleaza(['gh', 'auth', 'status'])[0] != 0:
            raise RuntimeError('Nu esti logat in GitHub. Ruleaza o data in CMD:  gh auth login')
    cod, cont, _ = ruleaza(['gh', 'api', 'user', '-q', '.login'])
    cont = cont if cod == 0 else ''
    if cont and not doar_local:
        if ruleaza(['gh', 'repo', 'view', '{}/{}'.format(cont, nume_gh)])[0] == 0:
            raise RuntimeError('Exista deja repository-ul {}/{} pe GitHub. Alege alt nume.'.format(cont, nume_gh))
        log('Cont GitHub: ' + cont)

    # 2) copie temporara fara .git
    tmp = tempfile.mkdtemp(prefix='repo_')
    try:
        log('Copiez fisierele (fara .git) din:\n  ' + folder)
        nr, sarite, git_excluse = copiaza_fara_git(folder, tmp, log)
        log('Copiate: {} fisiere'.format(nr))
        for g in git_excluse:
            log('  exclus: ' + g)
        for f, m in sarite:
            log('  SARIT (peste 100 MB, GitHub nu il accepta): {} ({})'.format(f, marime(m)))
        if nr == 0:
            raise RuntimeError('Folderul nu are niciun fisier de urcat.')

        # 3) repository local
        log('Fac commit-ul...')
        for cmd in (['git', 'init', '-q', '-b', 'main'],
                    ['git', 'config', 'core.autocrlf', 'false'],
                    ['git', 'config', 'core.quotepath', 'false'],
                    ['git', 'config', 'core.longpaths', 'true'],
                    ['git', 'add', '-A', '--force', '.']):     # --force: urca si ce scrie in .gitignore
            cod, out, err = ruleaza(cmd, cwd=tmp)
            if cod != 0:
                raise RuntimeError('{} a esuat:\n{}'.format(' '.join(cmd), err or out))
        autor = []
        if not ruleaza(['git', 'config', '--global', 'user.name'])[1]:
            autor += ['-c', 'user.name=' + (cont or 'autor')]
        if not ruleaza(['git', 'config', '--global', 'user.email'])[1]:
            cod, uid, _ = ruleaza(['gh', 'api', 'user', '-q', '.id'])
            autor += ['-c', 'user.email={}+{}@users.noreply.github.com'.format(uid, cont) if cont and cod == 0
                      else 'user.email=autor@localhost']
        cod, out, err = ruleaza(['git'] + autor + ['commit', '-q', '-m', 'Prima versiune: ' + os.path.basename(folder)], cwd=tmp)
        if cod != 0:
            raise RuntimeError('git commit a esuat:\n' + (err or out))
        _, n_git, _ = ruleaza(['git', 'ls-files'], cwd=tmp)
        log('In commit: {} fisiere'.format(len(n_git.splitlines())))
        if doar_local:
            return tmp                     # pentru test: nu urca nimic, lasa folderul temporar

        # 4) GitHub
        log('Creez repository-ul {} ({}) si urc fisierele... (poate dura)'.format(nume_gh, 'privat' if privat else 'public'))
        cmd = ['gh', 'repo', 'create', nume_gh, '--private' if privat else '--public',
               '--source', tmp, '--remote', 'origin', '--push']
        if descriere:
            cmd += ['--description', descriere]
        cod, out, err = ruleaza(cmd, cwd=tmp)
        if cod != 0:
            raise RuntimeError('Crearea / urcarea pe GitHub a esuat:\n' + (err or out))
        url = 'https://github.com/{}/{}'.format(cont, nume_gh) if cont else (out.splitlines()[0] if out else '')
        return url
    finally:
        if not doar_local:
            sterge_folder(tmp)


# ----------------------------------------------------------------------------- fereastra
def fereastra():
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext

    root = tk.Tk()
    root.title('Creeaza repository nou pe GitHub')
    root.geometry('760x540')
    mesaje = queue.Queue()

    tk.Label(root, text='Calea folderului:').grid(row=0, column=0, sticky='w', padx=8, pady=(10, 2))
    v_folder = tk.StringVar()
    tk.Entry(root, textvariable=v_folder, width=80).grid(row=1, column=0, sticky='we', padx=8)

    def alege():
        d = filedialog.askdirectory(title='Alege folderul de urcat pe GitHub')
        if d:
            v_folder.set(os.path.normpath(d))
            if not v_nume.get().strip():
                v_nume.set(os.path.basename(os.path.normpath(d)))
    tk.Button(root, text='Alege...', command=alege).grid(row=1, column=1, padx=8)

    tk.Label(root, text='Numele repository-ului:').grid(row=2, column=0, sticky='w', padx=8, pady=(10, 2))
    v_nume = tk.StringVar()
    tk.Entry(root, textvariable=v_nume, width=80).grid(row=3, column=0, sticky='we', padx=8)
    v_info = tk.StringVar()
    tk.Label(root, textvariable=v_info, fg='gray30').grid(row=4, column=0, sticky='w', padx=8)
    v_nume.trace_add('write', lambda *_: v_info.set(
        'pe GitHub: ' + nume_valid(v_nume.get()) if v_nume.get().strip() and nume_valid(v_nume.get()) != v_nume.get().strip() else ''))

    tk.Label(root, text='Descriere (optional):').grid(row=5, column=0, sticky='w', padx=8, pady=(6, 2))
    v_desc = tk.StringVar()
    tk.Entry(root, textvariable=v_desc, width=80).grid(row=6, column=0, sticky='we', padx=8)

    v_privat = tk.BooleanVar(value=True)
    cadru = tk.Frame(root)
    cadru.grid(row=7, column=0, sticky='w', padx=8, pady=6)
    tk.Radiobutton(cadru, text='Privat', variable=v_privat, value=True).pack(side='left')
    tk.Radiobutton(cadru, text='Public', variable=v_privat, value=False).pack(side='left')

    buton = tk.Button(root, text='Creeaza repository si urca fisierele', bg='#2d6cdf', fg='white')
    buton.grid(row=8, column=0, sticky='w', padx=8, pady=4)

    jurnal = scrolledtext.ScrolledText(root, height=16, wrap='word')
    jurnal.grid(row=9, column=0, columnspan=2, sticky='nsew', padx=8, pady=8)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(9, weight=1)

    def log(t):
        mesaje.put(('log', t))

    def lucreaza(folder, nume, privat, desc):
        try:
            url = creeaza_repo(folder, nume, privat, desc, log)
            mesaje.put(('gata', url))
        except Exception as e:
            mesaje.put(('eroare', str(e)))

    def porneste():
        folder, nume = v_folder.get().strip().strip('"'), v_nume.get().strip()
        if not folder or not nume:
            messagebox.showwarning('Lipsesc date', 'Scrie calea folderului si numele repository-ului.')
            return
        if not os.path.isdir(folder):
            messagebox.showerror('Folder inexistent', 'Nu exista folderul:\n' + folder)
            return
        buton.config(state='disabled')
        jurnal.delete('1.0', 'end')
        threading.Thread(target=lucreaza, args=(folder, nume, v_privat.get(), v_desc.get()), daemon=True).start()
    buton.config(command=porneste)

    def verifica_mesaje():
        try:
            while True:
                tip, t = mesaje.get_nowait()
                if tip == 'log':
                    jurnal.insert('end', t + '\n')
                    jurnal.see('end')
                elif tip == 'gata':
                    jurnal.insert('end', '\n[SUCCES] Gata: {}\n'.format(t))
                    jurnal.see('end')
                    buton.config(state='normal')
                    messagebox.showinfo('Gata', 'Repository creat:\n' + t)
                else:
                    jurnal.insert('end', '\nEROARE - {}\n'.format(t))
                    jurnal.see('end')
                    buton.config(state='normal')
                    messagebox.showerror('Eroare', t)
        except queue.Empty:
            pass
        root.after(150, verifica_mesaje)
    verifica_mesaje()
    root.mainloop()


if __name__ == '__main__':
    fereastra()
