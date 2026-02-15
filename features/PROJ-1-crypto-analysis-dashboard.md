# PROJ-1: Krypto-Analyse-Dashboard

> **Status:** In Progress
> **Priority:** P0 (MVP)
> **Created:** 2026-02-15
> **Tech Stack:** Python, Streamlit, ccxt, pandas, pandas_ta, plotly, google-generativeai, python-dotenv, numpy

## Overview
Ein vollständiges, sofort lauffähiges Streamlit-Dashboard (`app.py`), das Bitcoin-OHLCV-Daten von Binance lädt, technische Indikatoren berechnet, Support/Resistance- und Volumen-Cluster identifiziert, alles in einem interaktiven Plotly-Chart visualisiert und per Google Gemini API eine professionelle Trading-Analyse generiert.

---

## User Stories

### US-1: Timeframe-Auswahl
**Als** Trader
**möchte ich** einen Timeframe per Dropdown auswählen (1D, 4H, 1H, 15m)
**damit** ich die BTC/USDT-Analyse für meinen bevorzugten Zeitrahmen sehen kann.

#### Acceptance Criteria
- [ ] Dropdown mit Optionen: 1D, 4H, 1H, 15m
- [ ] Bei Änderung werden Daten und Indikatoren neu geladen
- [ ] Standard-Timeframe ist 1D

---

### US-2: Datenabruf & Caching
**Als** Nutzer
**möchte ich** dass BTC/USDT-Daten automatisch von Binance geladen und gecacht werden
**damit** das Dashboard schnell lädt und API-Limits nicht überschritten werden.

#### Acceptance Criteria
- [ ] Letzte 200 OHLCV-Kerzen für BTC/USDT von Binance via `ccxt`
- [ ] `@st.cache_data` mit TTL von 5 Minuten
- [ ] `try-except` Blöcke für alle API-Aufrufe mit benutzerfreundlichen Fehlermeldungen
- [ ] DataFrame mit Spalten: timestamp, open, high, low, close, volume

---

### US-3: Technische Indikatoren
**Als** Trader
**möchte ich** technische Indikatoren sehen (EMA 20, EMA 50, RSI, MACD, Bollinger Bänder)
**damit** ich fundierte Handelsentscheidungen treffen kann.

#### Acceptance Criteria
- [ ] EMA 20 und EMA 50 berechnet mit `pandas_ta`
- [ ] RSI (14 Perioden) berechnet
- [ ] MACD (12, 26, 9) berechnet
- [ ] Bollinger Bänder (20, 2) berechnet
- [ ] Alle Indikatoren als neue Spalten im DataFrame
- [ ] Metriken werden unterhalb des Charts in `st.metric`-Spalten angezeigt

---

### US-4: Support/Resistance & Volumen-Cluster
**Als** Analyst
**möchte ich** automatisch erkannte Support/Resistance-Level und den Point of Control sehen
**damit** ich wichtige Preiszonen für Entries und Exits identifizieren kann.

#### Acceptance Criteria
- [ ] Lokale Swing-Highs und Swing-Lows der letzten 50-100 Kerzen werden erkannt
- [ ] 2-3 wichtige Support-Level und 2-3 wichtige Resistance-Level werden identifiziert
- [ ] Volume-Profile-Logik: Preis-Bins mit zugehörigem Volumen berechnet
- [ ] Point of Control (POC) / High Volume Node als Preislevel mit höchstem Volumen
- [ ] S/R-Level und POC werden als horizontale Linien im Chart angezeigt

---

### US-5: Makro-Kontext (1D-Trend)
**Als** Trader
**möchte ich** den übergeordneten Makro-Trend (1D) immer sehen
**damit** ich meine Analyse im Kontext des großen Bildes bewerten kann.

#### Acceptance Criteria
- [ ] 1D-Chart-Daten werden immer im Hintergrund geladen (unabhängig vom gewählten Timeframe)
- [ ] EMA 20 und EMA 50 auf dem 1D-Chart berechnet
- [ ] Makro-Trend bestimmt: Bullish (EMA20 > EMA50), Bearish (EMA20 < EMA50), Neutral
- [ ] Makro-Trend wird an die Gemini-Analyse übergeben

---

### US-6: Plotly-Visualisierung
**Als** Nutzer
**möchte ich** einen interaktiven Candlestick-Chart mit Indikatoren und S/R-Linien sehen
**damit** ich die Marktdaten visuell analysieren kann.

#### Acceptance Criteria
- [ ] Interaktiver `plotly.graph_objects` Candlestick-Chart
- [ ] EMA 20 als Linie (farblich unterscheidbar)
- [ ] EMA 50 als Linie (farblich unterscheidbar)
- [ ] Support-Level als grüne horizontale Linien (`add_hline`)
- [ ] Resistance-Level als rote horizontale Linien (`add_hline`)
- [ ] Point of Control als blaue/violette horizontale Linie (`add_hline`)
- [ ] Legende mit Beschriftungen für alle Linien
- [ ] Chart nimmt die volle Breite ein und ist zoombar/scrollbar

---

### US-7: Gemini KI-Analyse
**Als** Trader
**möchte ich** per Knopfdruck eine KI-gestützte Trading-Analyse erhalten
**damit** ich eine professionelle Einschätzung der aktuellen Marktlage bekomme.

#### Acceptance Criteria
- [ ] API-Key wird zwingend aus `.env`-Datei geladen (`python-dotenv`)
- [ ] Fehlermeldung wenn kein API-Key vorhanden
- [ ] Funktion `analyze_with_gemini` sendet: Timeframe, aktueller Preis, Indikatoren, 1D-Makro-Trend, S/R-Level, Volumen-Level
- [ ] System-Prompt auf Deutsch mit Profi-Trader-Rolle (siehe Spec unten)
- [ ] Modell: `gemini-2.0-flash` (oder aktuellstes verfügbares)
- [ ] Button "KI-Analyse starten" (spart API-Kosten)
- [ ] Spinner während der Analyse
- [ ] Formatierte Markdown-Ausgabe der Analyse
- [ ] Non-Financial-Advice Disclaimer am Ende
- [ ] `try-except` für API-Fehler mit benutzerfreundlicher Meldung

---

### US-8: UI-Layout
**Als** Nutzer
**möchte ich** ein klar strukturiertes Dashboard mit logischem Aufbau
**damit** ich alle Informationen schnell erfassen kann.

#### Acceptance Criteria
- [ ] **Oben:** Titel + Timeframe-Dropdown
- [ ] **Mitte:** Großer Plotly-Chart (volle Breite)
- [ ] **Darunter:** Indikator-Metriken in `st.metric`-Spalten (Preis, RSI, MACD, etc.)
- [ ] **Unten:** Button "KI-Analyse starten" + Gemini-Ausgabe
- [ ] Deutsche UI-Beschriftungen und Kommentare im Code
- [ ] Responsive Layout

---

## Edge Cases & Error Handling

| Szenario | Erwartetes Verhalten |
|----------|---------------------|
| Binance API nicht erreichbar | Fehlermeldung: "Binance API nicht erreichbar. Bitte Internetverbindung prüfen." |
| Gemini API-Key fehlt in `.env` | Warnung anzeigen, KI-Button deaktivieren |
| Gemini API-Fehler (Rate Limit, etc.) | Fehlermeldung mit Details anzeigen |
| Zu wenige Daten für Indikatoren | Graceful handling, NaN-Werte werden gefiltert |
| Keine S/R-Level gefunden | Info-Meldung, Chart wird ohne S/R-Linien gezeigt |
| API liefert leere Daten | Fehlermeldung: "Keine Daten für den gewählten Timeframe verfügbar." |

---

## Gemini System-Prompt (Spec)

```
Du bist ein Profi-Trader. BTC-Daten für {timeframe}.
Preis: {current_price}.
Indikatoren: {indicators_dict}.
Makro-Trend (1D): {macro_trend}.
Wichtige Zonen: Support/Resistance bei {sr_levels}, höchstes Volumen bei {volume_nodes}.

Analysiere das Gesamtbild frei. Erkläre:
1. Marktlage (Makro vs. aktueller Timeframe).
2. Bedeutung der Volumen- und S/R-Zonen.
3. Empfohlene Strategie + Begründung.
4. Konkrete Entry-, Stop-Loss- und Take-Profit-Level basierend auf den Zonen im Chart.

Füge am Ende einen Non-Financial-Advice Disclaimer hinzu.
```

---

## Security Considerations

- **API-Key-Schutz:** Gemini API-Key wird NIEMALS im Code hardcoded. Nur über `.env` + `python-dotenv`.
- **`.env` in `.gitignore`:** Sicherstellen, dass `.env` nicht committed wird.
- **`.env.local.example`:** Dokumentation der benötigten Umgebungsvariablen mit Dummy-Werten.
- **Keine sensiblen Daten im Frontend:** API-Key wird nur serverseitig (Streamlit-Backend) verwendet.

---

## File Deliverables

| Datei | Beschreibung |
|-------|-------------|
| `app.py` | Vollständiger Streamlit-Anwendungscode (auf Deutsch kommentiert) |
| `requirements.txt` | Alle Python-Abhängigkeiten |
| `.env.local.example` | Vorlage für Umgebungsvariablen |
| `.gitignore` | Aktualisiert mit `.env` |

---

## Technical Notes

- **Standalone Python-Tool:** Dieses Feature ist ein eigenständiges Python/Streamlit-Projekt, NICHT Teil der Next.js-App.
- **Ausführung:** `streamlit run app.py`
- **Alle Kommentare im Code auf Deutsch**
- **pandas_ta** für Indikatoren (nicht manuelle Berechnung)
- **ccxt** für Exchange-API (nicht requests)
- **plotly.graph_objects** für Charts (nicht plotly.express)
