"""Tests for 10Y-2Y spread calculation and bp/% formatting."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from providers.market.stooq import MarketData
from jobs.daily_digest import _compute_spread


class TestComputeSpread:
    def test_basic_spread(self):
        us10y = MarketData(label="US10Y", value=4.50, change_abs=0.05, change_pct=1.12, as_of="2026-01-31", unit="%")
        us2y = MarketData(label="US2Y", value=4.20, change_abs=0.02, change_pct=0.48, as_of="2026-01-31", unit="%")
        spread = _compute_spread(us10y, us2y)

        assert spread is not None
        # spread = (4.50 - 4.20) * 100 = 30.0 bp
        assert spread.value == 30.0
        # prev 10y = 4.50-0.05=4.45, prev 2y = 4.20-0.02=4.18
        # prev spread = 4.45-4.18 = 0.27, cur spread = 0.30
        # chg = (0.30-0.27)*100 = 3.0 bp
        assert spread.change_abs == 3.0

    def test_negative_spread(self):
        us10y = MarketData(label="US10Y", value=3.80, change_abs=-0.10, change_pct=None, as_of="2026-01-31", unit="%")
        us2y = MarketData(label="US2Y", value=4.10, change_abs=-0.05, change_pct=None, as_of="2026-01-31", unit="%")
        spread = _compute_spread(us10y, us2y)

        assert spread is not None
        # (3.80 - 4.10) * 100 = -30.0 bp
        assert spread.value == -30.0

    def test_none_inputs(self):
        us10y = MarketData(label="US10Y", value=4.50, change_abs=0.05, change_pct=None, as_of="2026-01-31", unit="%")
        assert _compute_spread(us10y, None) is None
        assert _compute_spread(None, us10y) is None
        assert _compute_spread(None, None) is None

    def test_missing_value(self):
        us10y = MarketData(label="US10Y", value=None, change_abs=None, change_pct=None, as_of="", unit="%")
        us2y = MarketData(label="US2Y", value=4.20, change_abs=None, change_pct=None, as_of="", unit="%")
        assert _compute_spread(us10y, us2y) is None


class TestBpPctCalculation:
    """Test that change_abs for yields represents percentage-point change,
    and bp = change_abs * 100."""

    def test_yield_change_to_bp(self):
        # Yield went from 4.45% to 4.50% => change_abs = 0.05 (pct pts)
        md = MarketData(label="US10Y", value=4.50, change_abs=0.05, change_pct=1.12, as_of="2026-01-31", unit="%")
        bp = md.change_abs * 100
        assert bp == 5.0  # +5bp

    def test_pct_change(self):
        # S&P from 5000 to 5050 => change_pct = 1.0%
        md = MarketData(label="SP500", value=5050, change_abs=50, change_pct=1.0, as_of="2026-01-31")
        assert md.change_pct == 1.0
