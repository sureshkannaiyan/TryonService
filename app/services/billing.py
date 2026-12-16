"""Pure billing calculations. All currency values are integer paise."""
from dataclasses import dataclass


@dataclass(frozen=True)
class PriceBreakdown:
    subtotal_paise: int
    discount_paise: int
    taxable_paise: int
    gst_paise: int
    total_paise: int


def calculate_subscription_total(
    *,
    base_price_paise: int,
    gst_bps: int = 1800,
    discount_bps: int = 0,
) -> PriceBreakdown:
    if base_price_paise < 0:
        raise ValueError("base_price_paise cannot be negative")
    if not 0 <= gst_bps <= 10000:
        raise ValueError("gst_bps must be between 0 and 10000")
    if not 0 <= discount_bps <= 10000:
        raise ValueError("discount_bps must be between 0 and 10000")

    discount = (base_price_paise * discount_bps) // 10000
    taxable = base_price_paise - discount
    gst = (taxable * gst_bps + 5000) // 10000
    return PriceBreakdown(
        subtotal_paise=base_price_paise,
        discount_paise=discount,
        taxable_paise=taxable,
        gst_paise=gst,
        total_paise=taxable + gst,
    )


def hit_units_for_generation(*, base_hit_units: int, multiplier_bps: int) -> int:
    """Calculate internal hit usage, rounded up to avoid under-accounting."""
    if base_hit_units <= 0 or multiplier_bps <= 0:
        raise ValueError("hit units and multiplier must be positive")
    return (base_hit_units * multiplier_bps + 9999) // 10000
