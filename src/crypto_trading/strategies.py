"""Multi-factor adaptive strategies per asset class (v121)."""
import pandas as pd
import numpy as np
from typing import List, Dict, Any

def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / (loss + 1e-8)
    return 100 - (100 / (1 + rs))

def _macd_hist(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.Series:
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    return macd - signal_line

def _bb_percent_b(series: pd.Series, period: int = 20, std_dev: float = 2.0) -> pd.Series:
    ma = series.rolling(period).mean()
    std = series.rolling(period).std()
    upper = ma + std_dev * std
    lower = ma - std_dev * std
    return (series - lower) / (upper - lower + 1e-8)

def _stochastic(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    lowest_low = low.rolling(period).min()
    highest_high = high.rolling(period).max()
    return 100 * (close - lowest_low) / (highest_high - lowest_low + 1e-8)

def _williams_r(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    highest_high = high.rolling(period).max()
    lowest_low = low.rolling(period).min()
    return -100 * (highest_high - close) / (highest_high - lowest_low + 1e-8)

def generate_signals(df: pd.DataFrame, asset_class: str = "major") -> List[Dict[str, Any]]:
    if len(df) < 50:
        return []
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]
    vol = close.pct_change().rolling(20).std().iloc[-1] or 0.02
    adaptive_thresh = max(1.5, min(3.0, 2.0 + (vol - 0.02) * 20))

    rsi = _rsi(close).iloc[-1]
    macd_h = _macd_hist(close).iloc[-1]
    bb_b = _bb_percent_b(close).iloc[-1]
    stoch = _stochastic(high, low, close).iloc[-1]
    will_r = _williams_r(high, low, close).iloc[-1]
    ema9 = close.ewm(span=9).mean().iloc[-1]
    ema21 = close.ewm(span=21).mean().iloc[-1]
    ema50 = close.ewm(span=50).mean().iloc[-1]
    trend = 1 if (ema9 > ema21 > ema50) else (-1 if (ema9 < ema21 < ema50) else 0)

    # Simple OBV proxy slope
    obv_proxy = (np.sign(close.diff()) * volume).cumsum()
    vol_slope = (obv_proxy.iloc[-1] - obv_proxy.iloc[-10]) / (obv_proxy.iloc[-10] + 1e-8) if len(obv_proxy) > 10 else 0

    # Asset-class specific weighting + regime adaptation
    if asset_class in ("high_vol", "small_alt"):
        rsi_w, bb_w, macd_w, stoch_w = 0.30, 0.25, 0.15, 0.30
        thresh_mult = 1.25
    elif asset_class == "stable":
        rsi_w, bb_w, macd_w, stoch_w = 0.25, 0.45, 0.15, 0.15
        thresh_mult = 0.65
    elif asset_class == "perp":
        rsi_w, bb_w, macd_w, stoch_w = 0.30, 0.25, 0.30, 0.15
        thresh_mult = 1.0
    else:
        rsi_w, bb_w, macd_w, stoch_w = 0.30, 0.25, 0.25, 0.20
        thresh_mult = 1.0

    # Regime boost for strong multi-horizon trend
    if abs(trend) == 1:
        thresh_mult *= 0.85

    score = (
        (50 - rsi) / 50 * rsi_w +
        (0.5 - bb_b) * 2 * bb_w +
        np.tanh(macd_h / (close.iloc[-1] * 0.001 + 1e-8)) * macd_w +
        (50 - stoch) / 50 * stoch_w +
        np.tanh(vol_slope) * 0.1
    ) * (1 if trend >= 0 else -1)

    signals = []
    last_close = float(close.iloc[-1])
    if score > adaptive_thresh * thresh_mult * 0.28:
        signals.append({
            "side": "buy",
            "asset_class": asset_class,
            "price": last_close,
            "score": float(score),
            "rsi": float(rsi),
            "bb_percent_b": float(bb_b),
            "macd_hist": float(macd_h),
            "stochastic": float(stoch),
            "williams_r": float(will_r),
            "reason": "multi_factor_bullish_v121"
        })
    elif score < -adaptive_thresh * thresh_mult * 0.28:
        signals.append({
            "side": "sell",
            "asset_class": asset_class,
            "price": last_close,
            "score": float(score),
            "rsi": float(rsi),
            "bb_percent_b": float(bb_b),
            "macd_hist": float(macd_h),
            "stochastic": float(stoch),
            "williams_r": float(will_r),
            "reason": "multi_factor_bearish_v121"
        })
    else:
        signals.append({
            "side": "hold",
            "asset_class": asset_class,
            "price": last_close,
            "score": float(score),
            "reason": "neutral"
        })
    return signals
