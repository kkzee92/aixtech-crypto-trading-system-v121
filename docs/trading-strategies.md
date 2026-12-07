# Trading Strategies (v121)

## Multi-Factor Adaptive Framework
Each asset class receives a weighted combination of:
- RSI (relative strength)
- Bollinger %B (mean-reversion / breakout)
- MACD histogram (momentum)
- Stochastic Oscillator
- Williams %R (supplementary)
- Multi-horizon EMA (9/21/50) trend filter
- OBV-style volume proxy slope
- Adaptive threshold scaled by recent realized volatility and regime

### Asset-Class Weights (illustrative)
| Asset Class | RSI | BB | MACD | Stoch | Threshold Multiplier |
|-------------|-----|----|------|-------|----------------------|
| major       | 0.30|0.25| 0.25 | 0.20  | 1.0                  |
| mid_alt     | 0.30|0.25| 0.25 | 0.20  | 1.0                  |
| small_alt / high_vol | 0.30 | 0.25 | 0.15 | 0.30 | 1.25         |
| stable      | 0.25|0.45| 0.15 | 0.15  | 0.65                 |
| perp        | 0.30|0.25| 0.30 | 0.15  | 1.0                  |
| defi        | 0.30|0.25| 0.25 | 0.20  | 1.0                  |

Strong multi-horizon trend reduces threshold. Signals are generated only when the composite score exceeds an adaptive threshold. All outputs are paper signals only.

## Risk Gates
- Volatility-scaled position sizing stubs
- Anomaly veto (residual, autocorrelation, entropy)
- Rate limiter + circuit breaker on generation
- Audit of every demo run
