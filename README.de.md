# 🛡️ Live-Port-Monitor

Ein leichtgewichtiges Sicherheits-Überwachungstool für Windows, das neue,
auffällige Netzwerk-Aktivität erkennt, automatisch bewertet und protokolliert.

> Lernprojekt, entstanden beim Selbststudium von SOC-Grundlagen und Python.

## Was es macht
Der Live-Port-Monitor überwacht, welche Programme auf einem Windows-PC auf
eingehende Verbindungen „lauschen“ (offene Ports). Er merkt sich einmalig den
Normalzustand (Baseline) und meldet danach nur noch **Änderungen** — kein
Dauerrauschen. Jede neue, auffällige „Tür“ wird automatisch untersucht und nach
Risiko eingestuft.

## Features
- **Baseline-basierte Erkennung** – lernt den Normalzustand, meldet nur Abweichungen
- **Automatische Ermittlung** pro Fund: Programm, Dateipfad, digitale Signatur
- **Gewichteter Risk-Score** mit Stufen 🟢 / 🟡 / 🔴 (Defense in Depth)
- **Logbuch** (JSON, mit Zeitstempel) – nichts geht verloren, auch während man weg ist
- **Web-Dashboard** (Flask) zeigt die Historie farbcodiert
- **Autostart** – läuft unsichtbar im Hintergrund ab der Anmeldung

## Wie es funktioniert
1. **Baseline:** Beim ersten Start wird der aktuelle Zustand als „normal“ gespeichert.
2. **Überwachung:** Alle 10 Sekunden wird mit der Baseline verglichen.
3. **Ermittlung & Bewertung:** Jede neue Tür wird geprüft (Programm, Pfad, Signatur,
   Port) und erhält einen Risk-Score.
4. **Logbuch:** Funde werden mit Zeitstempel protokolliert.
5. **Dashboard:** Eine Flask-Weboberfläche zeigt die Historie.

## Risk-Scoring
| Signal | Punkte |
|---|---|
| Datei nach Signierung verändert (HashMismatch) | +6 |
| Verdächtiger Pfad (Temp / Downloads) | +4 |
| Keine / ungültige Signatur | +4 |
| Bekannter Hacker-Port (4444, 1337) | +3 |
| Signatur nicht prüfbar | +2 |
| Lauscht auf allen Schnittstellen | +1 |

**Stufen:** 0–2 🟢 harmlos · 3–5 🟡 anschauen · 6+ 🔴 hoher Alarm

## Installation & Nutzung
```
pip install flask
python tag41_netstat_pruefer.py   # Monitor (Sensor, läuft dauerhaft)
python dashboard.py               # Dashboard → http://127.0.0.1:5000
```

## Design-Entscheidungen & Grenzen
- **Baseline statt fester Blacklist:** Ein Tool, das jeden normalen Dienst meldet,
  erzeugt Alert Fatigue – der echte Angriff geht im Lärm unter. Deshalb: nur Änderungen.
- **Baseline idealerweise auf einem frisch aufgesetzten PC anlernen:** Die Baseline ist
  nur so vertrauenswürdig wie der Moment, in dem sie entsteht. Läuft beim Anlernen schon
  Schadsoftware, wird sie als „normal“ eingefroren (Baseline-Poisoning). Deshalb sollte
  man sie idealerweise auf einem sauberen, frisch installierten System festlegen
  (Golden Image).
- **„Unbekannt“ ≠ „böse“:** Eine nicht prüfbare Signatur zählt als *schwaches* Signal
  (nicht 0, nicht Vollalarm) – die Abwägung zwischen Fehlalarm und Übersehen.
- **Gewichtetes Scoring (Defense in Depth):** Kein einzelnes Signal entscheidet;
  erst die Kombination ergibt ein Urteil.
- **Bewusst keine Verschlüsselung der Konfig-Dateien:** Das Problem wäre Manipulation
  (Integrität), nicht Mitlesen (Vertraulichkeit). Echter Schutz: Dateirechte +
  Alarme an eine zentrale Stelle schicken.

**Grenzen:** Windows-only · ersetzt kein echtes AV/EDR · die Baseline setzt ein
sauberes System voraus · prüft Ports/Prozesse, noch keine IP-Reputation.

## Ausblick
- Korrelation mehrerer Signale (neuer Port + verschwundener Schutzdienst = stärker)
- IP-/Domain-Reputation (VirusTotal, AbuseIPDB)
- System-Scanner für Persistenz-Stellen (Autostart, Scheduled Tasks, Dienste)