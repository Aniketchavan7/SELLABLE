"""
Strict Money Type abstraction for SELLABLE.

Rules:
- Integer minor units internally (field name `paise` is retained; e.g. 1 INR = 100 paise, 1 JPY = 1 yen)
- Explicit uppercase ISO 4217 currency (defaults to INR)
- No float arithmetic in financial calculations
- Immutable dataclass
- Strict boundary and validation checks
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

MINOR_DIGITS: dict[str, int] = {
    # ISO 4217 currencies with zero minor units.
    **dict.fromkeys(
        (
            "BIF", "CLP", "DJF", "GNF", "ISK", "JPY", "KMF", "KRW",
            "PYG", "RWF", "UGX", "UYI", "VND", "VUV", "XAF", "XOF", "XPF",
        ),
        0,
    ),
    # ISO 4217 currencies with three minor units.
    **dict.fromkeys(("BHD", "IQD", "JOD", "KWD", "LYD", "OMR", "TND"), 3),
}

# Active ISO 4217 currency codes accepted on the money path (strict uppercase).
ISO_4217_CURRENCIES: frozenset[str] = frozenset(MINOR_DIGITS.keys()) | frozenset(
    (
        "AED", "AFN", "ALL", "AMD", "ANG", "AOA", "ARS", "AUD", "AWG", "AZN",
        "BAM", "BBD", "BDT", "BGN", "BMD", "BND", "BOB", "BRL", "BSD", "BTN",
        "BWP", "BYN", "BZD", "CAD", "CDF", "CHF", "CNY", "COP", "CRC", "CUP",
        "CVE", "CZK", "DKK", "DOP", "DZD", "EGP", "ERN", "ETB", "EUR", "FJD",
        "FKP", "GBP", "GEL", "GHS", "GIP", "GMD", "GTQ", "GYD", "HKD", "HNL",
        "HTG", "HUF", "IDR", "ILS", "INR", "IRR", "JMD", "KES", "KGS", "KHR",
        "KPW", "KYD", "KZT", "LAK", "LBP", "LKR", "LRD", "LSL", "MAD", "MDL",
        "MGA", "MKD", "MMK", "MNT", "MOP", "MRU", "MUR", "MVR", "MWK", "MXN",
        "MYR", "MZN", "NAD", "NGN", "NIO", "NOK", "NPR", "NZD", "PAB", "PEN",
        "PGK", "PHP", "PKR", "PLN", "QAR", "RON", "RSD", "RUB", "SAR", "SBD",
        "SCR", "SDG", "SEK", "SGD", "SHP", "SLE", "SOS", "SRD", "SSP", "STN",
        "SVC", "SYP", "SZL", "THB", "TJS", "TMT", "TOP", "TRY", "TTD", "TWD",
        "TZS", "UAH", "USD", "UYU", "UZS", "VED", "VES", "WST", "XCD", "YER",
        "ZAR", "ZMW", "ZWG",
    )
)


class MoneyError(ValueError):
    pass


def is_valid_currency(code: object) -> bool:
    """True iff `code` is a known uppercase ISO 4217 currency code."""
    return isinstance(code, str) and code == code.upper() and code in ISO_4217_CURRENCIES


def currency_minor_digits(code: str) -> int:
    """Return minor-unit exponent (0, 2, or 3) for a valid uppercase ISO 4217 code.

    Refuses unknown or non-uppercase codes on the money path.
    """
    if not is_valid_currency(code):
        raise MoneyError(f"Unsupported or unknown currency: {code!r}")
    return MINOR_DIGITS.get(code, 2)


@dataclass(frozen=True)
class Money:
    paise: int
    currency: str = "INR"

    def __post_init__(self) -> None:
        if not isinstance(self.paise, int) or isinstance(self.paise, bool):
            raise MoneyError(f"Amount must be an integer paise amount, got {type(self.paise).__name__}")
        if self.paise < 0:
            raise MoneyError(f"Negative money amount is not allowed: {self.paise}")
        if not is_valid_currency(self.currency):
            raise MoneyError(f"Unsupported currency: {self.currency!r}.")

    @classmethod
    def from_inr(cls, inr_amount: int | str) -> Money:
        """Construct from whole INR amount (must be int or string integer)."""
        if isinstance(inr_amount, float):
            raise MoneyError("Floating point INR input is forbidden. Use integer paise or integer INR.")
        return cls(paise=int(inr_amount) * 100, currency="INR")

    @classmethod
    def from_paise(cls, paise_amount: int) -> Money:
        return cls(paise=paise_amount, currency="INR")

    def to_inr(self) -> float:
        return self.paise / 100.0

    def format_inr(self) -> str:
        return f"Rs {self.paise / 100:,.2f}"

    def __add__(self, other: Any) -> Money:
        if not isinstance(other, Money):
            raise MoneyError("Cannot add non-Money to Money")
        if self.currency != other.currency:
            raise MoneyError(f"Currency mismatch: {self.currency} vs {other.currency}")
        return Money(paise=self.paise + other.paise, currency=self.currency)

    def __sub__(self, other: Any) -> Money:
        if not isinstance(other, Money):
            raise MoneyError("Cannot subtract non-Money from Money")
        if self.currency != other.currency:
            raise MoneyError(f"Currency mismatch: {self.currency} vs {other.currency}")
        if self.paise < other.paise:
            raise MoneyError(f"Subtraction would result in negative money: {self.paise} - {other.paise}")
        return Money(paise=self.paise - other.paise, currency=self.currency)

    def __mul__(self, factor: int) -> Money:
        if not isinstance(factor, int):
            raise MoneyError(f"Multiplication factor must be an integer, got {type(factor).__name__}")
        if factor < 0:
            raise MoneyError("Multiplication factor cannot be negative")
        return Money(paise=self.paise * factor, currency=self.currency)

    def __lt__(self, other: Money) -> bool:
        if not isinstance(other, Money) or self.currency != other.currency:
            raise MoneyError("Invalid comparison")
        return self.paise < other.paise

    def __le__(self, other: Money) -> bool:
        if not isinstance(other, Money) or self.currency != other.currency:
            raise MoneyError("Invalid comparison")
        return self.paise <= other.paise

    def __gt__(self, other: Money) -> bool:
        if not isinstance(other, Money) or self.currency != other.currency:
            raise MoneyError("Invalid comparison")
        return self.paise > other.paise

    def __ge__(self, other: Money) -> bool:
        if not isinstance(other, Money) or self.currency != other.currency:
            raise MoneyError("Invalid comparison")
        return self.paise >= other.paise


def to_paise(rupees: str | int | float) -> int:
    """Exact rupees -> paise. Never goes through float arithmetic.

    `int(64.35 * 100)` is 6434 because 64.35 has no exact binary form.
    A string is read digit for digit; a float is read from its shortest
    repr ("64.35"), so either gives 6435. Sub-paisa values round half up.
    """
    try:
        value = Decimal(str(rupees).replace(",", "").strip())
    except InvalidOperation:
        raise MoneyError(f"Not an amount: {rupees!r}") from None
    if not value.is_finite():
        raise MoneyError(f"Not a finite amount: {rupees!r}")
    return int((value * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
