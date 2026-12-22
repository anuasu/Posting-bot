# ==========================================
# BITTRADO MARKET DATA
# ==========================================

import requests


COINGECKO_API = "https://api.coingecko.com/api/v3"


COINS = {
    "Bitcoin": "bitcoin",
    "Ethereum": "ethereum",
    "Solana": "solana",
}


def get_crypto_prices():

    url = f"{COINGECKO_API}/simple/price"

    params = {
        "ids": ",".join(COINS.values()),
        "vs_currencies": "usd,inr",
        "include_24hr_change": "true",
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        prices = {}

        for name, coin_id in COINS.items():

            coin = data.get(coin_id)

            if not coin:
                continue

            prices[name] = {
                "usd": coin.get("usd"),
                "inr": coin.get("inr"),
                "usd_24h_change": coin.get(
                    "usd_24h_change"
                ),
            }

        return {
            "success": True,
            "timestamp": response.headers.get(
                "Date", "Unavailable"
            ),
            "prices": prices,
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error),
            "prices": {},
        }
