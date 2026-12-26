
from decimal import Decimal, ROUND_HALF_UP


# Project FX rates: 1 unit of currency expressed in INR
FX_RATES = {
    "INR": Decimal("1.0"),
    "USD": Decimal("83.0"),
    "EUR": Decimal("90.0"),
    "GBP": Decimal("105.0"),
}


def convert_to_inr(amount: float, currency: str) -> dict:
    """
    Convert an expense amount into INR using
    the project's configured exchange rates.
    """

    currency = currency.strip().upper()

    if currency not in FX_RATES:
        return {
            "success": False,
            "error": f"Unsupported currency: {currency}"
        }

    original_amount = Decimal(str(amount))

    if original_amount <= 0:
        return {
            "success": False,
            "error": "Amount must be greater than zero."
        }

    exchange_rate = FX_RATES[currency]

    amount_inr = (
        original_amount * exchange_rate
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return {
        "success": True,
        "original_amount": float(original_amount),
        "original_currency": currency,
        "exchange_rate": float(exchange_rate),
        "amount_inr": float(amount_inr),
        "target_currency": "INR"
    }
