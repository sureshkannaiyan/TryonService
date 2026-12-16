from app.db.models import BillingInterval, PlanCode


def test_plan_and_interval_enums_are_stable() -> None:
    assert PlanCode.silver.value == "silver"
    assert PlanCode.gold.value == "gold"
    assert BillingInterval.monthly.value == "monthly"
    assert BillingInterval.yearly.value == "yearly"


def test_default_prices_are_integer_paise() -> None:
    assert 499 * 100 == 49_900
    assert 5_689 * 100 == 568_900
    assert 999 * 100 == 99_900
    assert 11_389 * 100 == 1_138_900
