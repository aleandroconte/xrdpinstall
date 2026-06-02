#!/usr/bin/env python3
"""
install_xrdp.py
Installa e configura xrdp su Kali Linux:
  1. apt update
  2. apt install xrdp  (con fix --fix-missing per xorgxrdp)
  3. systemctl enable xrdp
  4. systemctl start xrdp
  5. adduser xrdp ssl-cert
"""

import os
import sys
import subprocess
import getpass

# ───────────────────────────────────────────────────────────────────────────────

BOLD   = "\033[1m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
RESET  = "\033[0m"

def banner():
    print(f"""
{CYAN}{BOLD}╔══════════════════════════════════════════╗
║         xrdp Installer for Kali          ║
║   apt · systemd · ssl-cert               ║
╚══════════════════════════════════════════╝{RESET}
""")

def log(msg: str):
    print(f"{GREEN}[+]{RESET} {msg}")

def warn(msg: str):
    print(f"{YELLOW}[!]{RESET} {msg}")

def err(msg: str):
    print(f"{RED}[-]{RESET} {msg}")

def section(title: str):
    print(f"\n{BOLD}{CYAN}── {title} {'─' * (40 - len(title))}{RESET}")

# ─── ESECUZIONE COMANDI ────────────────────────────────────────────────────────

def run(cmd: str, check=True) -> subprocess.CompletedProcess:
    """Esegue un comando, stampa output in tempo reale riga per riga."""
    print(f"  {YELLOW}${RESET} {cmd}")
    process = subprocess.Popen(
        cmd, shell=True, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env=os.environ.copy()
    )
    for line in process.stdout:
        print(f"    {line}", end="")
    process.wait()
    if check and process.returncode != 0:
        err(f"Comando fallito (exit {process.returncode}): {cmd}")
        sys.exit(process.returncode)
    result = subprocess.CompletedProcess(cmd, process.returncode)
    return result

def run_sudo(cmd: str, password: str, check=True) -> subprocess.CompletedProcess:
    """Esegue un comando con sudo -S (password via stdin), output in tempo reale."""
    full_cmd = f"sudo -S {cmd}"
    print(f"  {YELLOW}${RESET} sudo {cmd}")
    process = subprocess.Popen(
        full_cmd, shell=True, text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env=os.environ.copy()
    )
    # Invia la password e chiudi stdin
    process.stdin.write(password + "\n")
    process.stdin.flush()
    process.stdin.close()

    for line in process.stdout:
        print(f"    {line}", end="")
    process.wait()

    if check and process.returncode != 0:
        err(f"Comando fallito (exit {process.returncode}): {cmd}")
        sys.exit(process.returncode)
    result = subprocess.CompletedProcess(cmd, process.returncode)
    return result

# ─── INPUT UTENTE ──────────────────────────────────────────────────────────────

def ask_sudo_password() -> str:
    """Chiede la password sudo (nascosta) e la verifica prima di procedere."""
    print(f"\n{BOLD}Password sudo{RESET} (verrà usata per tutti i comandi privilegiati)")
    while True:
        password = getpass.getpass("  Inserisci la password sudo: ")
        result = subprocess.run(
            "sudo -S true",
            input=password + "\n",
            shell=True, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        if result.returncode == 0:
            log("Password sudo verificata.")
            return password
        warn("Password errata, riprova.")

# ─── STEP 1: apt update ────────────────────────────────────────────────────────

def step_apt_update(password: str):
    section("STEP 1 — Aggiornamento lista pacchetti (apt update)")
    log("Aggiorno i repository, potrebbe richiedere qualche secondo...")
    run_sudo("apt update", password)
    log("Lista pacchetti aggiornata.")

# ─── STEP 2: apt install xrdp ─────────────────────────────────────────────────

def step_apt_install_xrdp(password: str):
    section("STEP 2 — Installazione xrdp")
    log("Avvio installazione xrdp...")
    warn("L'installazione potrebbe bloccarsi su xorgxrdp: verrà applicato il fix automaticamente.")

    # Prima passata: installa xrdp (può bloccarsi su xorgxrdp)
    result = run_sudo("apt install xrdp -y", password, check=False)

    if result.returncode != 0:
        warn(f"apt install xrdp uscito con codice {result.returncode}. "
             "Applico il fix per xorgxrdp (--fix-missing)...")
    else:
        log("xrdp installato. Applico comunque il fix per xorgxrdp per sicurezza.")

    # Fix: installa xorgxrdp con --fix-missing
    log("Eseguo: apt install xorgxrdp --fix-missing ...")
    run_sudo("apt install xorgxrdp --fix-missing -y", password)
    log("Installazione xrdp completata.")

# ─── STEP 3: systemctl enable ─────────────────────────────────────────────────

def step_enable_xrdp(password: str):
    section("STEP 3 — Abilitazione servizio xrdp all'avvio")
    log("Abilito xrdp con systemctl enable...")
    run_sudo("systemctl enable xrdp", password)
    log("Servizio xrdp abilitato (si avvierà automaticamente al boot).")

# ─── STEP 4: systemctl start ──────────────────────────────────────────────────

def step_start_xrdp(password: str):
    section("STEP 4 — Avvio del servizio xrdp")
    log("Avvio xrdp con systemctl start...")
    run_sudo("systemctl start xrdp", password)

    # Verifica stato
    result = run_sudo("systemctl is-active xrdp", password, check=False)
    if "active" in (result.stdout or ""):
        log("Servizio xrdp attivo e in ascolto.")
    else:
        warn("Il servizio xrdp non risulta ancora attivo. "
             "Verifica manualmente con: sudo systemctl status xrdp")

# ─── STEP 5: adduser xrdp ssl-cert ───────────────────────────────────────────

def step_add_ssl_cert(password: str):
    section("STEP 5 — Aggiunta utente xrdp al gruppo ssl-cert")
    log("Aggiungo xrdp al gruppo ssl-cert (necessario per accesso ai certificati TLS)...")
    run_sudo("adduser xrdp ssl-cert", password)
    log("Utente xrdp aggiunto al gruppo ssl-cert.")
    warn("Potrebbe essere necessario riavviare xrdp per applicare il cambio di gruppo:")
    warn("  sudo systemctl restart xrdp")

# ─── RIEPILOGO ────────────────────────────────────────────────────────────────

def summary():
    section("RIEPILOGO")
    print(f"""
  {GREEN}✔{RESET} apt update eseguito
  {GREEN}✔{RESET} xrdp installato (con fix xorgxrdp --fix-missing)
  {GREEN}✔{RESET} Servizio xrdp abilitato all'avvio
  {GREEN}✔{RESET} Servizio xrdp avviato
  {GREEN}✔{RESET} xrdp aggiunto al gruppo ssl-cert

  {YELLOW}Se la sessione RDP non funziona, prova:{RESET}
    sudo systemctl restart xrdp
    sudo systemctl status xrdp
""")

# ─── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    banner()

    password = ask_sudo_password()

    step_apt_update(password)
    step_apt_install_xrdp(password)
    step_enable_xrdp(password)
    step_start_xrdp(password)
    step_add_ssl_cert(password)
    summary()

if __name__ == "__main__":
    main()
