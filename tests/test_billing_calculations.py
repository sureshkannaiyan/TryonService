import pytest

from app.services.billing import calculate_subscription_total, hit_units_for_generation


def test_monthly_silver_gst_total() -> None:
    result = calculate_subscription_total(base_price_paise=49_900, gst_bps=1800)
    assert result.taxable_paise == 49_900
    assert result.gst_paise == 8_982
    assert result.total_paise == 58_882


def test_yearly_discount_and_gst_are_applied_in_order() -> None:
    result = calculate_subscription_total(base_price_paise=568_900, gst_bps=1800, discount_bps=500)
    assert result.discount_paise == 28_445
    assert result.taxable_paise == 540_455
    assert result.gst_paise == 97_282
    assert result.total_paise == 637_737


def test_hit_multiplier_rounds_up() -> None:
    assert hit_units_for_generation(base_hit_units=1, multiplier_bps=12500) == 2


@pytest.mark.parametrize("price,gst,discount", [(-1, 1800, 0), (100, -1, 0), (100, 1800, 10001)])
def test_invalid_billing_inputs_rejected(price: int, gst: int, discount: int) -> None:
    with pytest.raises(ValueError):
        calculate_subscription_total(base_price_paise=price, gst_bps=gst, discount_bps=discount)
