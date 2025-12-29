# fichier : option_chain_advanced.py
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from py_vollib.black_scholes.greeks.analytical import delta, gamma, theta, vega
from py_vollib.black_scholes import black_scholes
from py_vollib.black_scholes import implied_volatility
from datetime import datetime

st.set_page_config(page_title="Chaîne d'options avancée", layout="wide")

st.title("📊 Chaîne d'options avancée")
st.write("Version améliorée inspirée d'Interactive Brokers")

# --- Entrée utilisateur ---
ticker_symbol = st.text_input("Entrez un symbole boursier :", "AAPL").upper()

if ticker_symbol:
    try:
        ticker = yf.Ticker(ticker_symbol)
        spot_price = ticker.history(period="1d")["Close"].iloc[-1]
        expirations = ticker.options

        if not expirations:
            st.error("Aucune option trouvée pour ce symbole.")
        else:
            chosen_exp = st.selectbox("Choisissez une date d'expiration :", expirations)

            # Récupération des options
            opt_chain = ticker.option_chain(chosen_exp)
            calls = opt_chain.calls.copy()
            puts = opt_chain.puts.copy()

            # Calcul du temps à maturité en années
            exp_date = datetime.strptime(chosen_exp, "%Y-%m-%d")
            T = (exp_date - datetime.today()).days / 365.0
            r = 0.05  # taux sans risque approximatif

            def compute_greeks(df, option_type):
                greeks_data = []
                for _, row in df.iterrows():
                    try:
                        iv = implied_volatility.implied_volatility(
                            row['lastPrice'], spot_price, row['strike'], T, r, option_type
                        )
                        greeks_data.append({
                            "Delta": delta(option_type, spot_price, row['strike'], T, r, iv),
                            "Gamma": gamma(option_type, spot_price, row['strike'], T, r, iv),
                            "Theta": theta(option_type, spot_price, row['strike'], T, r, iv),
                            "Vega": vega(option_type, spot_price, row['strike'], T, r, iv),
                            "IV": iv
                        })
                    except Exception:
                        greeks_data.append({"Delta": np.nan, "Gamma": np.nan, "Theta": np.nan, "Vega": np.nan, "IV": np.nan})
                greeks_df = pd.DataFrame(greeks_data)
                return pd.concat([df.reset_index(drop=True), greeks_df], axis=1)

            calls = compute_greeks(calls, 'c')
            puts = compute_greeks(puts, 'p')

            # Mise en couleur ITM / OTM
            def highlight_itm(row, option_type):
                if option_type == 'c' and row['strike'] < spot_price:
                    return ['background-color: #d4f7d4'] * len(row)  # vert clair
                elif option_type == 'p' and row['strike'] > spot_price:
                    return ['background-color: #f7d4d4'] * len(row)  # rouge clair
                else:
                    return [''] * len(row)

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("📈 CALLS")
                st.dataframe(
                    calls[['strike', 'lastPrice', 'bid', 'ask', 'volume', 'openInterest', 'Delta', 'Gamma', 'Theta', 'Vega', 'IV']]
                    .style.apply(lambda row: highlight_itm(row, 'c'), axis=1)
                    .format(precision=4)
                )

            with col2:
                st.subheader("📉 PUTS")
                st.dataframe(
                    puts[['strike', 'lastPrice', 'bid', 'ask', 'volume', 'openInterest', 'Delta', 'Gamma', 'Theta', 'Vega', 'IV']]
                    .style.apply(lambda row: highlight_itm(row, 'p'), axis=
