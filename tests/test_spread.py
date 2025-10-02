from arbitrage_engine.aggregator import AggregatedPrice
from arbitrage_engine.spread import SpreadCalculator


def test_best_cross_venue_spread_filters_negative_opportunities() -> None:
    calculator = SpreadCalculator(fee_bps=2.5, slippage_bps=1.5)
    prices = [
        AggregatedPrice(venue="oanda", bid=1.2010, ask=1.2015),
        AggregatedPrice(venue="kraken", bid=1.2011, ask=1.2016),
    ]

    result = calculator.best_cross_venue_spread("EUR_USD", prices, notional=10_000)

    assert result is None


def test_best_cross_venue_spread_returns_positive_opportunity() -> None:
    calculator = SpreadCalculator(fee_bps=2.0, slippage_bps=1.0)
    prices = [
        AggregatedPrice(venue="oanda", bid=1.2050, ask=1.2055),
        AggregatedPrice(venue="kraken", bid=1.2060, ask=1.2064),
    ]

    result = calculator.best_cross_venue_spread("EUR_USD", prices, notional=50_000)

    assert result is not None
    assert result.venue_buy == "oanda"
    assert result.venue_sell == "kraken"
    assert result.spread_bps > 0
    assert result.expected_profit > 0
