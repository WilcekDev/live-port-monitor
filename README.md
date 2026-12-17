# 🛡️ Live Port Monitor

A lightweight Windows security monitoring tool that detects, scores, and logs
new suspicious network activity.

> A learning project built while teaching myself SOC fundamentals and Python.

## What it does
The Live Port Monitor watches which programs on a Windows PC are "listening" for
incoming connections (open ports). It records the normal state once (baseline)
and from then on only reports **changes** — no constant noise. Every new,
suspicious "door" is automatically investigated and rated by risk.

## Features
- **Baseline-based detection** – learns the normal state, reports only deviations
- **Automatic investigation** per finding: owning program, file path, digital signature
- **Weighted risk score** with 🟢 / 🟡 / 🔴 levels (defense in depth)
- **Log** (JSON, timestamped) – nothing is lost, even while you're away
- **Web dashboard** (Flask) shows the colour-coded history
- **Autostart** – runs invisibly in the background from logon

## How it works
1. **Baseline:** On first run, the current state is saved as "normal".
2. **Monitoring:** Every 10 seconds the current state is compared to the baseline.
3. **Investigation & scoring:** Each new door is checked (program, path, signature,
   port) and assigned a risk score.
4. **Log:** Findings are recorded with a timestamp.
5. **Dashboard:** A Flask web interface shows the history.

## Risk scoring
| Signal | Points |
|---|---|
| File modified after signing (HashMismatch) | +6 |
| Suspicious path (Temp / Downloads) | +4 |
| Missing / invalid signature | +4 |
| Known hacker port (4444, 1337) | +3 |
| Signature not verifiable | +2 |
| Listening on all interfaces | +1 |

**Levels:** 0–2 🟢 likely harmless · 3–5 🟡 review · 6+ 🔴 high alert

## Installation & usage
```
pip install flask
python tag41_netstat_pruefer.py   # Monitor (sensor, runs continuously)
python dashboard.py               # Dashboard → http://127.0.0.1:5000
```

## Design decisions & limitations
- **Baseline instead of a fixed blacklist:** A tool that flags every normal service
  causes alert fatigue — the real attack drowns in the noise. So: report changes only.
- **Baseline ideally learned on a freshly installed PC:** A baseline is only as
  trustworthy as the moment it is created. If malware is already running when it is
  learned, that malware gets frozen in as "normal" (baseline poisoning). It should
  therefore ideally be established on a clean, freshly installed system (golden image).
- **"Unknown" ≠ "malicious":** An unverifiable signature counts as a *weak* signal
  (neither 0 nor a full alarm) — the trade-off between false positives and false negatives.
- **Weighted scoring (defense in depth):** No single signal decides; only the
  combination yields a verdict.
- **Deliberately no encryption of the config files:** The threat here is tampering
  (integrity), not reading (confidentiality). Real protection: file permissions +
  shipping alerts to a central location.

**Limitations:** Windows-only · not a replacement for real AV/EDR · the baseline
assumes a clean system · checks ports/processes, no IP reputation yet.

## Roadmap
- Correlation of multiple signals (new port + disappeared security service = stronger)
- IP/domain reputation (VirusTotal, AbuseIPDB)
- System scanner for persistence locations (autostart, scheduled tasks, services)