"""Unit tests for the measures the report and the dashboard depend on.

Run with:  python -m pytest tests -q
"""

import pathlib
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import analysis as an  # noqa: E402


def test_delivery_days_counts_calendar_days():
    assert an.delivery_days("2017-01-01 10:00:00", "2017-01-05 10:00:00") == 4.0
    assert an.delivery_days("2017-01-01 23:00:00", "2017-01-02 01:00:00") == pytest.approx(0.1, abs=0.05)


def test_delivery_days_is_none_when_not_delivered():
    assert an.delivery_days("2017-01-01 10:00:00", None) is None
    assert an.delivery_days(None, "2017-01-05 10:00:00") is None


def test_on_time_rate_ignores_undelivered_orders():
    delivered = pd.DataFrame({"late": [0, 0, 1, None]})
    # Two on time, one late, one with no delivery date: 2 of 3 known = 66.7%.
    assert an.on_time_rate(delivered) == pytest.approx(66.67, abs=0.01)


def test_on_time_rate_of_an_empty_selection_is_nan():
    assert an.on_time_rate(pd.DataFrame({"late": []})) != an.on_time_rate(pd.DataFrame({"late": []}))


def test_repeat_rate_counts_customers_with_more_than_one_order():
    per_customer = pd.Series([1, 1, 1, 2, 4])
    assert an.repeat_rate(per_customer) == pytest.approx(40.0)


def test_aov_divides_and_survives_an_empty_selection():
    assert an.aov(1000, 4) == pytest.approx(250.0)
    assert an.aov(0, 0) != an.aov(0, 0)  # nan


def test_month_growth_annualises_a_monthly_series():
    # Revenue doubles across 12 monthly points, which is 11 month-on-month
    # steps, so the annualised rate is 2 ** (12 / 11) - 1 = 113%.
    assert an.month_growth(100, 200, 12) == pytest.approx(113.0, abs=0.2)
    # A flat series grows by nothing, and one month has no growth to report.
    assert an.month_growth(100, 100, 12) == pytest.approx(0.0)
    assert an.month_growth(100, 200, 1) != an.month_growth(100, 200, 1)
