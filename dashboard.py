from flask import Flask, render_template_string
import json
import os
from tag41_netstat_pruefer import ALARM_DATEI, lade_oder_erstelle_baseline

app = Flask(__name__)
baseline = lade_oder_erstelle_baseline()   # nur, um die Anzahl bekannter Türen zu zeigen


SEITE = """
<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="10">
  <title>Live-Port-Monitor</title>
  <style>
    body { background:#0b0f17; color:#e5e7eb; font-family:system-ui,sans-serif; margin:0; padding:24px; }
    h1 { margin:0 0 4px; }
    .sub { color:#94a3b8; margin-bottom:24px; }
    .karte { border-radius:10px; padding:14px 16px; margin-bottom:12px;
             border-left:6px solid #334155; background:#111827; }
    .rot { border-color:#ef4444; } .gelb { border-color:#f59e0b; } .gruen { border-color:#22c55e; }
    .kennung { font-weight:600; font-size:1.05rem; }
    .zeit { color:#64748b; font-size:0.8rem; margin-top:2px; }
    .detail { color:#9ca3af; font-size:0.9rem; margin-top:4px; }
    .ok { color:#22c55e; font-size:1.1rem; }
  </style>
</head>
<body>
  <h1>🛡️ Live-Port-Monitor</h1>
  <div class="sub">
    Baseline: {{ baseline_anzahl }} bekannte Türen · {{ eintraege|length }} Einträge im Logbuch · aktualisiert sich alle 10 s
  </div>

  {% if eintraege %}
    {% for e in eintraege %}
      <div class="karte {{ e.farbe }}">
        <div class="kennung">{{ e.stufe }} &nbsp; {{ e.kennung }} · Score {{ e.score }}</div>
        <div class="zeit">🕒 {{ e.zeit }}</div>
        <div class="detail">Pfad: {{ e.pfad }} · Signatur: {{ e.signatur }}</div>
        {% if e.gruende %}<div class="detail">Gründe: {{ e.gruende | join(', ') }}</div>{% endif %}
      </div>
    {% endfor %}
  {% else %}
    <div class="ok">🟢 Noch keine Funde im Logbuch.</div>
  {% endif %}
</body>
</html>
"""


@app.route("/")
def dashboard():
    if os.path.exists(ALARM_DATEI):
        with open(ALARM_DATEI, encoding="utf-8") as f:
            eintraege = json.load(f)
    else:
        eintraege = []

    eintraege = list(reversed(eintraege))   # neueste zuerst

    for e in eintraege:                      # Farbe aus dem Score
        if e["score"] >= 6:
            e["farbe"] = "rot"
        elif e["score"] >= 3:
            e["farbe"] = "gelb"
        else:
            e["farbe"] = "gruen"

    return render_template_string(SEITE, eintraege=eintraege, baseline_anzahl=len(baseline))


if __name__ == "__main__":
    app.run(debug=True)