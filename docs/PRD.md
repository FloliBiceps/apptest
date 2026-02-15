# Product Requirements Document

## Vision
Ein professionelles Krypto-Analyse-Dashboard, das Bitcoin-Marktdaten in Echtzeit visualisiert, technische Indikatoren berechnet, Support/Resistance- sowie Volumen-Cluster identifiziert und mittels Google Gemini KI eine fundierte Trading-Analyse liefert. Das Ziel ist ein einzelnes, sofort lauffähiges Streamlit-Tool für Trader und Analysten.

## Target Users
- **Krypto-Trader:** Aktive Trader, die technische Analyse für Bitcoin-Handelsentscheidungen benötigen.
- **Quantitative Analysten:** Nutzer, die Indikatoren, Volumen-Profile und S/R-Zonen in einem Dashboard vereint sehen möchten.
- **KI-interessierte Investoren:** Anwender, die KI-gestützte Marktanalysen als Entscheidungshilfe nutzen wollen.

## Core Features (Roadmap)

| Priority | Feature | Status |
|----------|---------|--------|
| P0 (MVP) | Krypto-Analyse-Dashboard (Streamlit + Plotly + Gemini AI) | Planned |

## Success Metrics
- Dashboard startet fehlerfrei mit `streamlit run app.py`
- Daten werden korrekt von Binance geladen und gecacht (5 Min TTL)
- Alle Indikatoren (EMA, RSI, MACD, Bollinger) werden korrekt berechnet
- S/R-Level und Volumen-Cluster werden im Chart visualisiert
- Gemini-Analyse liefert strukturierte, professionelle Ausgabe

## Constraints
- Benötigt einen gültigen Google Gemini API-Key in `.env`
- Binance API muss erreichbar sein (kein VPN-Block)
- Streamlit als einziges Frontend-Framework (kein Next.js für dieses Feature)
- Python-basiertes Standalone-Tool (nicht in das Next.js-Projekt integriert)

## Non-Goals
- Kein automatisiertes Trading / Order-Execution
- Keine Echtzeit-WebSocket-Streams (nur periodisches Polling mit Cache)
- Keine Multi-Exchange-Unterstützung (nur Binance)
- Keine Benutzer-Authentifizierung oder Datenpersistenz
