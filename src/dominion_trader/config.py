"""Validated, fail-closed application configuration."""
from dataclasses import dataclass
import os

def _bool_env(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value not in {'true', 'false', '1', '0', 'yes', 'no'}:
        raise ValueError(f'{name} must be an explicit boolean')
    return value in {'true', '1', 'yes'}

@dataclass(frozen=True, slots=True)
class Settings:
    trading_mode: str = 'paper'
    live_trading_enabled: bool = False
    risk_per_trade_pct: float = 0.25
    daily_loss_limit_pct: float = 1.0
    target_reward_risk: float = 2.0
    max_concurrent_positions: int = 2
    max_trades_per_day: int = 5
    max_consecutive_losses: int = 3

    @classmethod
    def from_env(cls) -> 'Settings':
        result = cls(
            trading_mode=os.getenv('TRADING_MODE', 'paper').strip().lower(),
            live_trading_enabled=_bool_env('LIVE_TRADING_ENABLED', False),
            risk_per_trade_pct=float(os.getenv('RISK_PER_TRADE_PCT', '0.25')),
            daily_loss_limit_pct=float(os.getenv('DAILY_LOSS_LIMIT_PCT', '1.0')),
            target_reward_risk=float(os.getenv('TARGET_REWARD_RISK', '2.0')),
            max_concurrent_positions=int(os.getenv('MAX_CONCURRENT_POSITIONS', '2')),
            max_trades_per_day=int(os.getenv('MAX_TRADES_PER_DAY', '5')),
            max_consecutive_losses=int(os.getenv('MAX_CONSECUTIVE_LOSSES', '3')),
        )
        result.validate()
        return result

    def validate(self) -> None:
        if self.trading_mode not in {'paper', 'demo', 'live'}:
            raise ValueError('TRADING_MODE must be paper, demo, or live')
        if self.trading_mode == 'live' and not self.live_trading_enabled:
            raise ValueError('Live mode is blocked unless explicitly enabled')
        if not 0 < self.risk_per_trade_pct <= 1:
            raise ValueError('Risk per trade must be >0 and <=1 percent')
        if not 0 < self.daily_loss_limit_pct <= 5:
            raise ValueError('Daily loss limit must be >0 and <=5 percent')
        if self.target_reward_risk < 2:
            raise ValueError('Target reward:risk must be at least 2.0')
        if min(self.max_concurrent_positions, self.max_trades_per_day,
               self.max_consecutive_losses) < 1:
            raise ValueError('Trade limits must be positive')