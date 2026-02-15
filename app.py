"""
BTC Krypto-Analyse-Dashboard (PROJ-1)
======================================
Streamlit-Dashboard für Bitcoin-Analyse mit technischen Indikatoren,
Support/Resistance-Erkennung, Volumen-Profil und Google Gemini KI-Analyse.

Ausführung: streamlit run app.py
"""

import os
import numpy as np
import pandas as pd
import pandas_ta as ta
import ccxt
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
import google.generativeai as genai

# --- Umgebungsvariablen laden ---
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# --- Streamlit Seiteneinstellungen ---
st.set_page_config(
    page_title="BTC Krypto-Analyse-Dashboard",
    page_icon="📊",
    layout="wide",
)

# =====================================================================
# 1. DATENABRUF - OHLCV-Daten von Binance via ccxt
# =====================================================================

@st.cache_data(ttl=300)  # Cache für 5 Minuten
def lade_ohlcv(timeframe: str, symbol: str = "BTC/USDT", limit: int = 200) -> pd.DataFrame:
    """
    Lädt OHLCV-Kerzen von Binance und gibt einen pandas DataFrame zurück.
    Nutzt ccxt und ist mit @st.cache_data gecacht (TTL 5 Min).
    """
    try:
        exchange = ccxt.binance({"enableRateLimit": True})
        ohlcv = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)

        if not ohlcv:
            return pd.DataFrame()

        df = pd.DataFrame(ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        return df

    except ccxt.NetworkError:
        st.error("Binance API nicht erreichbar. Bitte Internetverbindung prüfen.")
        return pd.DataFrame()
    except ccxt.ExchangeError as e:
        st.error(f"Binance Exchange-Fehler: {e}")
        return pd.DataFrame()
    except Exception as e:
        st.error(f"Unerwarteter Fehler beim Datenabruf: {e}")
        return pd.DataFrame()


# =====================================================================
# 2. TECHNISCHE INDIKATOREN - Berechnung mit pandas_ta
# =====================================================================

def berechne_indikatoren(df: pd.DataFrame) -> pd.DataFrame:
    """
    Berechnet technische Indikatoren: EMA 20/50, RSI 14, MACD, Bollinger Bänder.
    Fügt die Ergebnisse als neue Spalten zum DataFrame hinzu.
    """
    # EMA 20 und EMA 50
    df["EMA_20"] = ta.ema(df["close"], length=20)
    df["EMA_50"] = ta.ema(df["close"], length=50)

    # RSI (14 Perioden)
    df["RSI_14"] = ta.rsi(df["close"], length=14)

    # MACD (12, 26, 9)
    macd = ta.macd(df["close"], fast=12, slow=26, signal=9)
    if macd is not None:
        df = pd.concat([df, macd], axis=1)

    # Bollinger Bänder (20 Perioden, 2 Standardabweichungen)
    bbands = ta.bbands(df["close"], length=20, std=2)
    if bbands is not None:
        df = pd.concat([df, bbands], axis=1)

    return df


# =====================================================================
# 3. SUPPORT / RESISTANCE - Swing-Highs und Swing-Lows Erkennung
# =====================================================================

def finde_swing_punkte(df: pd.DataFrame, fenster: int = 5) -> tuple[list[float], list[float]]:
    """
    Findet lokale Swing-Highs und Swing-Lows in den letzten 100 Kerzen.
    Ein Swing-High ist ein lokales Maximum, ein Swing-Low ein lokales Minimum
    innerhalb eines Fensters von ±fenster Kerzen.
    Gibt die Top 2-3 Support- und Resistance-Level zurück.
    """
    # Nur die letzten 100 Kerzen analysieren
    daten = df.tail(100).copy()
    highs = daten["high"].values
    lows = daten["low"].values

    swing_highs = []
    swing_lows = []

    for i in range(fenster, len(daten) - fenster):
        # Swing-High: Höchster Punkt im Fenster
        if highs[i] == max(highs[i - fenster : i + fenster + 1]):
            swing_highs.append(highs[i])
        # Swing-Low: Tiefster Punkt im Fenster
        if lows[i] == min(lows[i - fenster : i + fenster + 1]):
            swing_lows.append(lows[i])

    aktueller_preis = float(df["close"].iloc[-1])

    # Resistance: Swing-Highs über dem aktuellen Preis
    resistance = sorted(set(h for h in swing_highs if h > aktueller_preis))
    # Support: Swing-Lows unter dem aktuellen Preis
    support = sorted(set(l for l in swing_lows if l < aktueller_preis), reverse=True)

    # Cluster zusammenfassen: Level die zu nah beieinander liegen, zusammenführen
    resistance = _cluster_level(resistance, schwelle=0.005)
    support = _cluster_level(support, schwelle=0.005)

    # Top 3 nächste Level zurückgeben
    return support[:3], resistance[:3]


def _cluster_level(levels: list[float], schwelle: float = 0.005) -> list[float]:
    """
    Fasst Level zusammen, die innerhalb einer prozentualen Schwelle liegen.
    Gibt den Durchschnitt jedes Clusters zurück.
    """
    if not levels:
        return []

    cluster = []
    aktueller_cluster = [levels[0]]

    for i in range(1, len(levels)):
        if abs(levels[i] - aktueller_cluster[-1]) / aktueller_cluster[-1] < schwelle:
            aktueller_cluster.append(levels[i])
        else:
            cluster.append(np.mean(aktueller_cluster))
            aktueller_cluster = [levels[i]]
    cluster.append(np.mean(aktueller_cluster))

    return cluster


# =====================================================================
# 4. VOLUMEN-PROFIL - Point of Control (POC) Berechnung
# =====================================================================

def berechne_volumen_profil(df: pd.DataFrame, bins: int = 50) -> float:
    """
    Berechnet das Volumen-Profil und gibt den Point of Control (POC) zurück.
    Der POC ist das Preislevel mit dem höchsten akkumulierten Volumen.
    """
    daten = df.tail(100).copy()

    # Preisbereich in Bins aufteilen
    preis_min = daten["low"].min()
    preis_max = daten["high"].max()
    preis_bins = np.linspace(preis_min, preis_max, bins + 1)

    # Volumen pro Bin akkumulieren
    volumen_profil = np.zeros(bins)
    for _, kerze in daten.iterrows():
        for j in range(bins):
            # Prüfen ob die Kerze diesen Preisbereich berührt
            if kerze["low"] <= preis_bins[j + 1] and kerze["high"] >= preis_bins[j]:
                volumen_profil[j] += kerze["volume"]

    # Point of Control = Bin mit dem höchsten Volumen
    poc_index = np.argmax(volumen_profil)
    poc_preis = (preis_bins[poc_index] + preis_bins[poc_index + 1]) / 2

    return float(poc_preis)


# =====================================================================
# 5. MAKRO-TREND - 1D-Trendbestimmung
# =====================================================================

def bestimme_makro_trend(df_daily: pd.DataFrame) -> str:
    """
    Bestimmt den übergeordneten Makro-Trend anhand der 1D EMA 20/50.
    Bullish = EMA20 > EMA50, Bearish = EMA20 < EMA50.
    """
    if df_daily.empty or "EMA_20" not in df_daily.columns:
        return "Unbekannt"

    ema20 = df_daily["EMA_20"].iloc[-1]
    ema50 = df_daily["EMA_50"].iloc[-1]

    if pd.isna(ema20) or pd.isna(ema50):
        return "Unbekannt (nicht genug Daten)"

    differenz_pct = abs(ema20 - ema50) / ema50 * 100

    if differenz_pct < 0.5:
        return f"Neutral (EMA20: {ema20:,.0f}, EMA50: {ema50:,.0f})"
    elif ema20 > ema50:
        return f"Bullish (EMA20: {ema20:,.0f} > EMA50: {ema50:,.0f})"
    else:
        return f"Bearish (EMA20: {ema20:,.0f} < EMA50: {ema50:,.0f})"


# =====================================================================
# 6. PLOTLY CHART - Candlestick mit Indikatoren und S/R-Linien
# =====================================================================

def erstelle_chart(
    df: pd.DataFrame,
    support_level: list[float],
    resistance_level: list[float],
    poc: float,
    timeframe: str,
) -> go.Figure:
    """
    Erstellt einen interaktiven Plotly Candlestick-Chart mit
    EMA-Linien, Support/Resistance-Linien und Point of Control.
    """
    fig = go.Figure()

    # Candlestick-Chart
    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["open"],
            high=df["high"],
            low=df["low"],
            close=df["close"],
            name="BTC/USDT",
            increasing_line_color="#26a69a",
            decreasing_line_color="#ef5350",
        )
    )

    # EMA 20 Linie
    if "EMA_20" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df["EMA_20"],
                mode="lines",
                name="EMA 20",
                line=dict(color="#FFD700", width=1.5),
            )
        )

    # EMA 50 Linie
    if "EMA_50" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df["EMA_50"],
                mode="lines",
                name="EMA 50",
                line=dict(color="#FF6B35", width=1.5),
            )
        )

    # Bollinger Bänder (oberes und unteres Band)
    bbu_col = [c for c in df.columns if c.startswith("BBU_")]
    bbl_col = [c for c in df.columns if c.startswith("BBL_")]
    if bbu_col and bbl_col:
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df[bbu_col[0]],
                mode="lines",
                name="BB Oben",
                line=dict(color="rgba(173,216,230,0.5)", width=1, dash="dot"),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df[bbl_col[0]],
                mode="lines",
                name="BB Unten",
                line=dict(color="rgba(173,216,230,0.5)", width=1, dash="dot"),
                fill="tonexty",
                fillcolor="rgba(173,216,230,0.08)",
            )
        )

    # Support-Level (grüne horizontale Linien)
    for i, level in enumerate(support_level):
        fig.add_hline(
            y=level,
            line_dash="dash",
            line_color="#00C853",
            line_width=1.5,
            annotation_text=f"Support {i+1}: ${level:,.0f}",
            annotation_position="bottom right",
            annotation_font_color="#00C853",
        )

    # Resistance-Level (rote horizontale Linien)
    for i, level in enumerate(resistance_level):
        fig.add_hline(
            y=level,
            line_dash="dash",
            line_color="#FF1744",
            line_width=1.5,
            annotation_text=f"Resistance {i+1}: ${level:,.0f}",
            annotation_position="top right",
            annotation_font_color="#FF1744",
        )

    # Point of Control (violette Linie)
    if poc > 0:
        fig.add_hline(
            y=poc,
            line_dash="dashdot",
            line_color="#AA00FF",
            line_width=2,
            annotation_text=f"POC (Vol.): ${poc:,.0f}",
            annotation_position="top left",
            annotation_font_color="#AA00FF",
        )

    # Chart-Layout
    fig.update_layout(
        title=f"BTC/USDT — {timeframe}",
        yaxis_title="Preis (USDT)",
        xaxis_title="Zeit",
        template="plotly_dark",
        xaxis_rangeslider_visible=False,
        height=650,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
        margin=dict(l=60, r=30, t=80, b=50),
    )

    return fig


# =====================================================================
# 7. GEMINI KI-ANALYSE - Trading-Analyse per Google Gemini API
# =====================================================================

def analyze_with_gemini(
    timeframe: str,
    current_price: float,
    indicators_dict: dict,
    macro_trend: str,
    sr_levels: dict,
    volume_nodes: float,
) -> str:
    """
    Sendet Marktdaten an die Google Gemini API und gibt eine
    professionelle Trading-Analyse als Markdown-String zurück.
    """
    if not GEMINI_API_KEY:
        return "Fehler: Kein Gemini API-Key gefunden. Bitte GEMINI_API_KEY in der .env Datei setzen."

    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-2.0-flash")

        # System-Prompt gemäß Spezifikation
        prompt = f"""Du bist ein Profi-Trader. BTC-Daten für {timeframe}.
Preis: {current_price:,.2f} USDT.
Indikatoren: {indicators_dict}.
Makro-Trend (1D): {macro_trend}.
Wichtige Zonen: Support/Resistance bei {sr_levels}, höchstes Volumen bei ${volume_nodes:,.0f}.

Analysiere das Gesamtbild frei. Erkläre:
1. Marktlage (Makro vs. aktueller Timeframe).
2. Bedeutung der Volumen- und S/R-Zonen.
3. Empfohlene Strategie + Begründung.
4. Konkrete Entry-, Stop-Loss- und Take-Profit-Level basierend auf den Zonen im Chart.

Füge am Ende einen Non-Financial-Advice Disclaimer hinzu."""

        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        return f"Fehler bei der Gemini-Analyse: {e}"


# =====================================================================
# 8. HAUPTANWENDUNG - Streamlit UI-Layout
# =====================================================================

def main():
    """Hauptfunktion: Baut das Streamlit-Dashboard auf."""

    st.title("BTC Krypto-Analyse-Dashboard")
    st.caption("Bitcoin Technische Analyse mit KI-Unterstützung (Google Gemini)")

    # --- Timeframe-Auswahl ---
    timeframe_mapping = {"1D": "1d", "4H": "4h", "1H": "1h", "15m": "15m"}
    timeframe_label = st.selectbox(
        "Timeframe auswählen",
        options=list(timeframe_mapping.keys()),
        index=0,
    )
    timeframe = timeframe_mapping[timeframe_label]

    # --- Daten laden ---
    with st.spinner(f"Lade BTC/USDT-Daten ({timeframe_label})..."):
        df = lade_ohlcv(timeframe)

    if df.empty:
        st.warning("Keine Daten für den gewählten Timeframe verfügbar.")
        st.stop()

    # --- Makro-Trend (1D immer im Hintergrund laden) ---
    df_daily = lade_ohlcv("1d")
    if not df_daily.empty:
        df_daily = berechne_indikatoren(df_daily)
    makro_trend = bestimme_makro_trend(df_daily)

    # --- Indikatoren berechnen ---
    df = berechne_indikatoren(df)

    # --- Support/Resistance und Volumen-Profil ---
    support_level, resistance_level = finde_swing_punkte(df)
    poc = berechne_volumen_profil(df)

    # --- Aktueller Preis ---
    aktueller_preis = float(df["close"].iloc[-1])

    # ==================== CHART ====================
    fig = erstelle_chart(df, support_level, resistance_level, poc, timeframe_label)
    st.plotly_chart(fig, use_container_width=True)

    # ==================== METRIKEN ====================
    st.subheader("Indikatoren")

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric("Preis (USDT)", f"${aktueller_preis:,.2f}")
    with col2:
        rsi_wert = df["RSI_14"].iloc[-1] if "RSI_14" in df.columns else None
        rsi_text = f"{rsi_wert:.1f}" if rsi_wert and not pd.isna(rsi_wert) else "N/A"
        st.metric("RSI (14)", rsi_text)
    with col3:
        macd_col = [c for c in df.columns if c.startswith("MACD_") and not c.startswith("MACDs") and not c.startswith("MACDh")]
        macd_wert = df[macd_col[0]].iloc[-1] if macd_col else None
        macd_text = f"{macd_wert:,.2f}" if macd_wert and not pd.isna(macd_wert) else "N/A"
        st.metric("MACD", macd_text)
    with col4:
        ema20_wert = df["EMA_20"].iloc[-1] if "EMA_20" in df.columns else None
        ema20_text = f"${ema20_wert:,.0f}" if ema20_wert and not pd.isna(ema20_wert) else "N/A"
        st.metric("EMA 20", ema20_text)
    with col5:
        ema50_wert = df["EMA_50"].iloc[-1] if "EMA_50" in df.columns else None
        ema50_text = f"${ema50_wert:,.0f}" if ema50_wert and not pd.isna(ema50_wert) else "N/A"
        st.metric("EMA 50", ema50_text)

    # Zweite Zeile: Bollinger Bänder, Makro-Trend, S/R-Zusammenfassung
    col6, col7, col8 = st.columns(3)

    with col6:
        bbu_col = [c for c in df.columns if c.startswith("BBU_")]
        bbl_col = [c for c in df.columns if c.startswith("BBL_")]
        if bbu_col and bbl_col:
            bb_oben = df[bbu_col[0]].iloc[-1]
            bb_unten = df[bbl_col[0]].iloc[-1]
            st.metric("Bollinger Oben", f"${bb_oben:,.0f}")
            st.metric("Bollinger Unten", f"${bb_unten:,.0f}")
        else:
            st.metric("Bollinger Bänder", "N/A")

    with col7:
        st.metric("Makro-Trend (1D)", makro_trend.split("(")[0].strip())
        st.caption(makro_trend)

    with col8:
        st.metric("Point of Control", f"${poc:,.0f}")
        if support_level:
            st.caption(f"Support: {', '.join(f'${s:,.0f}' for s in support_level)}")
        if resistance_level:
            st.caption(f"Resistance: {', '.join(f'${r:,.0f}' for r in resistance_level)}")

    # ==================== KI-ANALYSE ====================
    st.divider()
    st.subheader("KI-Analyse (Google Gemini)")

    # Prüfen ob API-Key vorhanden
    if not GEMINI_API_KEY:
        st.warning(
            "Kein Gemini API-Key gefunden. Bitte erstelle eine `.env`-Datei mit "
            "`GEMINI_API_KEY=dein_api_key` um die KI-Analyse zu nutzen."
        )
        ki_button_deaktiviert = True
    else:
        ki_button_deaktiviert = False

    if st.button("KI-Analyse starten", disabled=ki_button_deaktiviert, type="primary"):
        with st.spinner("Gemini analysiert die Marktdaten..."):
            # Indikatoren-Dictionary für Gemini zusammenstellen
            indikatoren_dict = {
                "RSI_14": round(float(df["RSI_14"].iloc[-1]), 2) if "RSI_14" in df.columns and not pd.isna(df["RSI_14"].iloc[-1]) else "N/A",
                "EMA_20": round(float(df["EMA_20"].iloc[-1]), 2) if "EMA_20" in df.columns and not pd.isna(df["EMA_20"].iloc[-1]) else "N/A",
                "EMA_50": round(float(df["EMA_50"].iloc[-1]), 2) if "EMA_50" in df.columns and not pd.isna(df["EMA_50"].iloc[-1]) else "N/A",
            }

            # MACD-Werte hinzufügen
            for col_name in df.columns:
                if col_name.startswith("MACD"):
                    wert = df[col_name].iloc[-1]
                    indikatoren_dict[col_name] = round(float(wert), 2) if not pd.isna(wert) else "N/A"

            # Bollinger-Werte hinzufügen
            for col_name in df.columns:
                if col_name.startswith("BB"):
                    wert = df[col_name].iloc[-1]
                    indikatoren_dict[col_name] = round(float(wert), 2) if not pd.isna(wert) else "N/A"

            sr_dict = {
                "Support": [f"${s:,.0f}" for s in support_level],
                "Resistance": [f"${r:,.0f}" for r in resistance_level],
            }

            # Gemini-Analyse aufrufen
            analyse = analyze_with_gemini(
                timeframe=timeframe_label,
                current_price=aktueller_preis,
                indicators_dict=indikatoren_dict,
                macro_trend=makro_trend,
                sr_levels=sr_dict,
                volume_nodes=poc,
            )

            st.markdown(analyse)


# --- Einstiegspunkt ---
if __name__ == "__main__":
    main()
