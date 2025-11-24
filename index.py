import streamlit as st
import requests
import datetime
import pandas as pd
import numpy as np

BASE_URL_INDIA = "https://api.india.delta.exchange"
BASE_URL_GLOBAL = "https://api.delta.exchange"

@st.cache_data(show_spinner=False)
def get_option_expiries(base_url, asset):
    params = {
        "contract_types": "call_options,put_options",
        "underlying_asset_symbols": asset
    }
    resp = requests.get(f"{base_url}/v2/products", params=params)
    resp.raise_for_status()
    results = resp.json()["result"]
    expiries = sorted({x["settlement_time"][:10] for x in results if x["state"] == "live"})
    return expiries

@st.cache_data(show_spinner=False)
def get_option_chain(base_url, asset, expiry):
    params = {
        "contract_types": "call_options,put_options",
        "underlying_asset_symbols": asset,
        "expiry_date": datetime.datetime.strptime(expiry, "%Y-%m-%d").strftime("%d-%m-%Y")
    }
    resp = requests.get(f"{base_url}/v2/tickers", params=params)
    resp.raise_for_status()
    df = pd.DataFrame(resp.json()["result"])
    if df.empty:
        return pd.DataFrame()
    df = df[["symbol", "contract_type", "strike_price", "mark_price", "spot_price"]]
    df["strike_price"] = df["strike_price"].astype(float)
    return df

def get_option_rows(df, strike):
    tol = 0.01
    calls = df[(np.abs(df["strike_price"] - strike) < tol) &
               (df["contract_type"] == "call_options")]
    puts = df[(np.abs(df["strike_price"] - strike) < tol) &
              (df["contract_type"] == "put_options")]
    if calls.empty or puts.empty:
        return None, None
    return calls.iloc[0], puts.iloc[0]

def main():
    st.title("Delta Exchange Option Arbitrage Checker")
    st.write("Compare option prices between Delta India and Global for arbitrage opportunities.")

    asset = st.selectbox("Select Asset", ["BTC", "ETH"])

    try:
        expiries_india = set(get_option_expiries(BASE_URL_INDIA, asset))
        expiries_global = set(get_option_expiries(BASE_URL_GLOBAL, asset))
        common_expiries = sorted(expiries_india.intersection(expiries_global))
    except Exception as e:
        st.error(f"Error fetching expiries: {e}")
        return

    if not common_expiries:
        st.warning("No common expiries between India and Global for this asset.")
        return

    expiry = st.selectbox("Select Expiry", common_expiries)

    try:
        df_india = get_option_chain(BASE_URL_INDIA, asset, expiry)
        df_global = get_option_chain(BASE_URL_GLOBAL, asset, expiry)
    except Exception as e:
        st.error(f"Error fetching option chains: {e}")
        return

    if df_india.empty or df_global.empty:
        st.warning("No options data found for this expiry on one or both exchanges.")
        return

    strikes_india = set(df_india["strike_price"].unique())
    strikes_global = set(df_global["strike_price"].unique())
    common_strikes = sorted(strikes_india.intersection(strikes_global))

    if not common_strikes:
        st.warning("No common strike prices for this expiry.")
        return

    # Option to check all strikes
    check_all = st.checkbox("Check all strikes for this expiry")

    if check_all:
        results = []
        for strike in common_strikes:
            ind_call, ind_put = get_option_rows(df_india, strike)
            glob_call, glob_put = get_option_rows(df_global, strike)
            if ind_call is None or ind_put is None or glob_call is None or glob_put is None:
                continue

            # Extract prices
            ind_call_price = float(ind_call["mark_price"])
            ind_put_price = float(ind_put["mark_price"])
            glob_call_price = float(glob_call["mark_price"])
            glob_put_price = float(glob_put["mark_price"])

            # Differences
            call_diff = abs(ind_call_price - glob_call_price)
            put_diff = abs(ind_put_price - glob_put_price)

            # Charges
            ind_call_charge = 0.118 * ind_call_price
            ind_put_charge = 0.118 * ind_put_price
            glob_call_charge = 0.118 * glob_call_price
            glob_put_charge = 0.118 * glob_put_price

            total_call_charge = ind_call_charge + glob_call_charge
            total_put_charge = ind_put_charge + glob_put_charge

            call_arb = call_diff > total_call_charge
            put_arb = put_diff > total_put_charge

            results.append({
                "Strike": strike,
                "India Call": ind_call_price,
                "Global Call": glob_call_price,
                "India Put": ind_put_price,
                "Global Put": glob_put_price,
                "Call Arbitrage": "✅" if call_arb else "❌",
                "Put Arbitrage": "✅" if put_arb else "❌"
            })

        if results:
            st.subheader(f"Arbitrage Opportunities for all strikes - {expiry}")
            st.dataframe(pd.DataFrame(results))
        else:
            st.error("No valid strike data found.")
        return  # Stop here if checking all strikes

    # Normal single-strike mode
    strike = st.selectbox("Select Strike Price", common_strikes)
    ind_call, ind_put = get_option_rows(df_india, strike)
    glob_call, glob_put = get_option_rows(df_global, strike)

    if ind_call is None or ind_put is None or glob_call is None or glob_put is None:
        st.error("Could not get both call & put for that strike on both exchanges.")
        return

    # Extract prices
    ind_call_price = float(ind_call["mark_price"])
    ind_put_price = float(ind_put["mark_price"])
    glob_call_price = float(glob_call["mark_price"])
    glob_put_price = float(glob_put["mark_price"])

    st.subheader(f"Prices for {asset} options at strike {strike:.2f} expiring on {expiry}:")
    st.write(f"*Delta India Call Price:*   ${ind_call_price:.4f}")
    st.write(f"*Delta India Put Price:*    ${ind_put_price:.4f}")
    st.write(f"*Delta Global Call Price:*  ${glob_call_price:.4f}")
    st.write(f"*Delta Global Put Price:*   ${glob_put_price:.4f}")

    # Calculate price differences
    call_diff = abs(ind_call_price - glob_call_price)
    put_diff = abs(ind_put_price - glob_put_price)

    # Calculate charges
    ind_call_charge = 0.118 * ind_call_price
    ind_put_charge = 0.118 * ind_put_price
    glob_call_charge = 0.118 * glob_call_price
    glob_put_charge = 0.118 * glob_put_price

    total_call_charge = ind_call_charge + glob_call_charge
    total_put_charge = ind_put_charge + glob_put_charge

    st.write(f"*Call Option Charges (sum of both exchanges):* ${total_call_charge:.4f}")
    st.write(f"*Put Option Charges (sum of both exchanges):*  ${total_put_charge:.4f}")

    st.subheader("--- Arbitrage Check ---")
    call_arbitrage = False
    put_arbitrage = False

    if call_diff > total_call_charge:
        st.success(f"Call option arbitrage is profitable. Price difference (${call_diff:.4f}) > charges (${total_call_charge:.4f})")
        st.write("✅ There is an arbitrage opportunity in CALL options.")
        call_arbitrage = True
    else:
        st.info(f"Call option trade is loss making. Price difference (${call_diff:.4f}) <= charges (${total_call_charge:.4f})")
        st.write("❌ No arbitrage opportunity in CALL options.")

    if put_diff > total_put_charge:
        st.success(f"Put option arbitrage is profitable. Price difference (${put_diff:.4f}) > charges (${total_put_charge:.4f})")
        st.write("✅ There is an arbitrage opportunity in PUT options.")
        put_arbitrage = True
    else:
        st.info(f"Put option trade is loss making. Price difference (${put_diff:.4f}) <= charges (${total_put_charge:.4f})")
        st.write("❌ No arbitrage opportunity in PUT options.")

    st.subheader("Overall Verdict")
    if call_arbitrage or put_arbitrage:
        st.success("🎯 There is at least one arbitrage opportunity available!")
    else:
        st.error("🚫 No arbitrage opportunities found for the selected strike and expiry.")

if __name__ == "__main__":
    main()