import pandas as pd
from backend.services.market import _rsi

def test_monotonic_rsi():
    assert _rsi(pd.Series(range(30))).iloc[-1] == 100
    assert _rsi(pd.Series(range(30,0,-1))).iloc[-1] == 0
    assert _rsi(pd.Series([10]*30)).iloc[-1] == 50

def test_rsi_requires_warmup():
    assert pd.isna(_rsi(pd.Series([1,2,3])).iloc[-1])
