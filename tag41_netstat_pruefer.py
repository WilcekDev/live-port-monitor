import subprocess
import time
import json
import os
from datetime import datetime

ORDNER = os.path.dirname(os.path.abspath(__file__))
BASELINE_DATEI = os.path.join(ORDNER, "baseline.json")
ALARM_DATEI = os.path.join(ORDNER, "alarme.json")

KEIN_FENSTER = subprocess.CREATE_NO_WINDOW   # verhindert kurz aufblitzende Konsolenfenster


# --- netstat-Zeile → Dictionary ---
def zeile_zerlegen(zeile):
    teile = zeile.split()
    return {"proto": teile[0], "lokaleadresse": teile[1], "remoteadresse": teile[2],
            "status": teile[3], "pid": int(teile[4])}


# --- Hört eine Verbindung an ALLEN Türen? (0.0.0.0 / [::], Zustand ABHÖREN) ---
def hoert_ueberall(verbindung):
    adresse = verbindung["lokaleadresse"]
    alle_tueren = adresse.startswith("0.0.0.0:") or adresse.startswith("[::]:")
    hoert_zu = verbindung["status"] == "ABHÖREN"
    return alle_tueren and hoert_zu


# --- netstat selbst aufrufen; cp850, damit ABHÖREN mit Umlaut ankommt ---
def hole_zeilen():
    ergebnis = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                              encoding="cp850", creationflags=KEIN_FENSTER)
    return ergebnis.stdout.splitlines()


# --- Alle aktuell auffälligen Türen als dict {kennung: pid} ---
def hole_verdaechtige(zeilen):
    gefunden = {}
    for zeile in zeilen:
        teile = zeile.split()
        if len(teile) != 5:
            continue
        zerlegt = zeile_zerlegen(zeile)
        if hoert_ueberall(zerlegt):
            kennung = f"{zerlegt['lokaleadresse']} (PID {zerlegt['pid']})"
            gefunden[kennung] = zerlegt["pid"]
    return gefunden


# --- Zu einer PID den Programm-Pfad holen (via PowerShell) ---
def prozess_pfad(pid):
    befehl = ["powershell", "-NoProfile", "-Command",
              f"Get-Process -Id {pid} | Select-Object -ExpandProperty Path"]
    ergebnis = subprocess.run(befehl, capture_output=True, text=True,
                              creationflags=KEIN_FENSTER)
    return ergebnis.stdout.strip()


# --- Signatur eines Programms prüfen (Valid / NotSigned / HashMismatch ...) ---
def signatur_status(pfad):
    if not pfad:
        return ""
    befehl = ["powershell", "-NoProfile", "-Command",
              f"(Get-AuthenticodeSignature '{pfad}').Status"]
    ergebnis = subprocess.run(befehl, capture_output=True, text=True,
                              creationflags=KEIN_FENSTER)
    return ergebnis.stdout.strip()


# --- Risiko-Score aus mehreren Signalen (Defense in Depth) ---
def bewerte(kennung, pfad, signatur, pid):
    score = 0
    gruende = []

    if signatur == "HashMismatch":
        score += 6
        gruende.append("Datei verändert (+6)")
    elif signatur == "Valid":
        pass
    elif pid == 4 or pid == 0:
        gruende.append("Windows-Systemprozess (bekannt)")
    elif signatur == "":
        score += 2
        gruende.append("Signatur nicht prüfbar (+2)")
    else:
        score += 4
        gruende.append("keine/ungültige Signatur (+4)")

    if "\\Temp\\" in pfad or "\\Downloads\\" in pfad:
        score += 4
        gruende.append("verdächtiger Pfad (+4)")

    if ":4444" in kennung or ":1337" in kennung:
        score += 3
        gruende.append("bekannter Hacker-Port (+3)")

    score += 1
    return score, gruende


# --- Aus einem Score eine Stufe machen ---
def stufe_aus_score(score):
    if score >= 6:
        return "🔴 HOHER ALARM"
    elif score >= 3:
        return "🟡 ANSCHAUEN"
    else:
        return "🟢 vermutlich harmlos"


# --- Einen Fund ins Logbuch schreiben ---
def protokolliere(kennung, score, stufe, pfad, signatur, gruende):
    if os.path.exists(ALARM_DATEI):
        with open(ALARM_DATEI, encoding="utf-8") as f:
            eintraege = json.load(f)
    else:
        eintraege = []

    eintraege.append({
        "zeit": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
        "kennung": kennung,
        "score": score,
        "stufe": stufe,
        "pfad": pfad or "(kein Pfad)",
        "signatur": signatur or "(keine)",
        "gruende": gruende,
    })

    with open(ALARM_DATEI, "w", encoding="utf-8") as f:
        json.dump(eintraege, f, ensure_ascii=False, indent=2)


# --- Baseline laden, oder EINMAL erstellen und speichern ---
def lade_oder_erstelle_baseline():
    if os.path.exists(BASELINE_DATEI):
        with open(BASELINE_DATEI, encoding="utf-8") as f:
            baseline = set(json.load(f))
        print(f"✅ Baseline GELADEN aus {BASELINE_DATEI} ({len(baseline)} Türen).")
        return baseline
    else:
        baseline = set(hole_verdaechtige(hole_zeilen()))
        with open(BASELINE_DATEI, "w", encoding="utf-8") as f:
            json.dump(list(baseline), f)
        print(f"🆕 Baseline NEU erstellt und gespeichert ({len(baseline)} Türen).")
        return baseline


# ===== Nur beim DIREKTEN Start (F5), nicht beim Importieren =====
if __name__ == "__main__":
    baseline = lade_oder_erstelle_baseline()
    gemeldet = set()
    print("Überwache... (Strg + C zum Stoppen)")

    try:
        while True:
            time.sleep(10)
            aktuell = hole_verdaechtige(hole_zeilen())

            neu = set(aktuell) - baseline
            noch_melden = neu - gemeldet

            for k in noch_melden:
                pid = aktuell[k]
                pfad = prozess_pfad(pid)
                signatur = signatur_status(pfad)
                score, gruende = bewerte(k, pfad, signatur, pid)
                stufe = stufe_aus_score(score)

                print(f"🚨 NEU: {k}  [{stufe}, Score {score}]")
                print(f"   Pfad:     {pfad or '(kein Pfad)'}")
                print(f"   Signatur: {signatur or '(keine)'}")
                if gruende:
                    print(f"   Gründe: {', '.join(gruende)}")

                protokolliere(k, score, stufe, pfad, signatur, gruende)

            gemeldet = neu

    except KeyboardInterrupt:
        print("\nMonitor gestoppt. 👋")