# Delta Exchange Option Arbitrage Checker

A **Streamlit web app** to compare option prices between Delta India and Delta Global exchanges to identify arbitrage opportunities in BTC and ETH options.

---

## Features

- Compare call and put option prices between Delta India and Delta Global.
- Check arbitrage opportunities for single or multiple strike prices.
- Calculates charges and shows whether an arbitrage trade is profitable.
- Interactive web interface using Streamlit.

---

## Prerequisites

- Python 3.8 or above
- Pip package manager
- Internet connection (for live data from Delta Exchange API)

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/<your_username>/<your_repo>.git
cd <your_repo>


Install required packages
pip install streamlit pandas numpy requests


Or, if you prefer using a requirements.txt, create one with the following content:

streamlit==1.29.0
pandas==2.1.0
numpy==1.26.0
requests==2.32.0

install streamlit pacakage


run this command
streamlit run index.py