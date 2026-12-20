from decimal import Decimal

import pytest

from dominion_trader.journal import JournalTrade, TradeJournal


def test_journal_persists_trade_and_event(tmp_path):
    journal = TradeJournal(tmp_path / "trader.sqlite")
    trade = JournalTrade("deal-1", "EURUSD", "buy", "1.0.0", 100,
                         Decimal("1.1"), Decimal("1.095"), Decimal("1.11"),
                         Decimal("0.01"), "closed", 200, Decimal("1.11"), Decimal("2.5"))
    journal.record_trade(trade)
    journal.append_event("event-1", 100, "signal_accepted",
                         {"reason": "trend pullback"}, "EURUSD", "1.0.0")
    assert journal.list_trades()[0]["trade_key"] == "deal-1"
    assert journal.list_events()[0]["event_type"] == "signal_accepted"


def test_duplicate_trade_key_is_not_overwritten(tmp_path):
    journal = TradeJournal(tmp_path / "trader.sqlite")
    trade = JournalTrade("deal-1", "EURUSD", "buy", "1.0.0", 100,
                         Decimal("1.1"), Decimal("1.095"), Decimal("1.11"),
                         Decimal("0.01"), "open")
    journal.record_trade(trade)
    with pytest.raises(Exception):
        journal.record_trade(trade)
    assert len(journal.list_trades()) == 1


def test_duplicate_event_key_is_rejected(tmp_path):
    journal = TradeJournal(tmp_path / "trader.sqlite")
    journal.append_event("event-1", 100, "signal", {"x": 1})
    with pytest.raises(Exception):
        journal.append_event("event-1", 101, "signal", {"x": 2})
    assert len(journal.list_events()) == 1
