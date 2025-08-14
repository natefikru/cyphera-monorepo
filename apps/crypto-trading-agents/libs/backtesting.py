"""
Backtesting Library
High-performance backtesting using vectorbt with advanced strategy validation and performance evaluation
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Union, Callable

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict

# Suppress vectorbt warnings for cleaner output
warnings.filterwarnings("ignore", category=FutureWarning, module="vectorbt")
warnings.filterwarnings("ignore", category=UserWarning, module="numba")

try:
    import vectorbt as vbt
    from vectorbt.portfolio import Portfolio
    from vectorbt.signals import STCX
    VECTORBT_AVAILABLE = True
except ImportError:
    VECTORBT_AVAILABLE = False
    vbt = None


@dataclass 
class PriceData:
    """OHLCV price data for backtesting"""
    symbol: str
    data: pd.DataFrame  # Must have columns: open, high, low, close, volume
    timeframe: str = "1D"  # e.g., "1H", "1D", "1W"


class TradingSignal(BaseModel):
    """Trading signal for backtesting"""
    
    model_config = ConfigDict(extra="forbid")
    
    timestamp: datetime
    symbol: str
    action: str  # "BUY", "SELL", "HOLD"
    strength: float  # 0.0 to 1.0
    price: float
    confidence: float
    reasoning: str


class BacktestConfig(BaseModel):
    """Backtesting configuration"""
    
    model_config = ConfigDict(extra="forbid")
    
    initial_cash: float = 100000.0
    commission: float = 0.001  # 0.1%
    slippage: float = 0.0005  # 0.05%
    max_position_size: float = 0.3  # 30% max per position
    stop_loss: Optional[float] = None  # Stop loss percentage
    take_profit: Optional[float] = None  # Take profit percentage
    rebalance_frequency: str = "1D"  # Rebalancing frequency
    benchmark_symbol: Optional[str] = None  # Benchmark for comparison
    risk_free_rate: float = 0.02  # Annual risk-free rate
    

class StrategySignals(BaseModel):
    """Strategy signal series"""
    
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    
    entries: pd.Series  # Boolean series for entry signals
    exits: pd.Series   # Boolean series for exit signals
    size: Optional[pd.Series] = None  # Position sizes (optional)
    direction: str = "longonly"  # "longonly", "shortonly", "both"
    

class BacktestResult(BaseModel):
    """Comprehensive backtesting results"""
    
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    
    # Portfolio metrics
    total_return: float
    annual_return: float
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    max_drawdown: float
    
    # Trading metrics
    total_trades: int
    win_rate: float
    avg_win: float
    avg_loss: float
    profit_factor: float
    
    # Risk metrics
    var_95: float  # Value at Risk
    cvar_95: float  # Conditional Value at Risk
    beta: Optional[float] = None
    alpha: Optional[float] = None
    
    # Timeline data
    portfolio_value: pd.Series
    returns: pd.Series
    drawdowns: pd.Series
    positions: pd.DataFrame
    trades: pd.DataFrame
    
    # Benchmark comparison
    benchmark_return: Optional[float] = None
    excess_return: Optional[float] = None
    tracking_error: Optional[float] = None
    information_ratio: Optional[float] = None
    
    # Configuration
    config: BacktestConfig
    start_date: datetime
    end_date: datetime
    duration_days: int


class StrategyPerformance(BaseModel):
    """Strategy performance analysis"""
    
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    
    strategy_name: str
    backtest_results: List[BacktestResult]  # Multiple periods/assets
    rolling_performance: pd.DataFrame  # Rolling metrics
    monthly_returns: pd.DataFrame  # Monthly return matrix
    correlation_matrix: pd.DataFrame  # Asset correlation
    average_metrics: Dict[str, float]  # Average across all backtests
    consistency_score: float  # Performance consistency (0-1)
    

class WalkForwardResult(BaseModel):
    """Walk-forward analysis results"""
    
    model_config = ConfigDict(extra="forbid")
    
    in_sample_results: List[BacktestResult]
    out_of_sample_results: List[BacktestResult]
    optimization_periods: List[Tuple[datetime, datetime]]
    test_periods: List[Tuple[datetime, datetime]]
    stability_score: float  # Strategy stability across periods
    degradation_factor: float  # Performance degradation out-of-sample


class BacktestEngine:
    """
    High-performance backtesting engine using vectorbt
    
    Features:
    - Vectorized backtesting for speed
    - Multiple strategy evaluation
    - Risk management integration
    - Walk-forward analysis
    - Portfolio-level backtesting
    - Benchmark comparison
    """
    
    def __init__(self):
        if not VECTORBT_AVAILABLE:
            raise ImportError(
                "vectorbt is required but not installed. "
                "Install with: pip install vectorbt"
            )
        
        # Default configuration
        self.default_config = BacktestConfig()
        
        # Performance cache
        self._cache = {}
    
    def prepare_data(self, price_data: List[PriceData]) -> Tuple[pd.DataFrame, Dict[str, str]]:
        """Prepare price data for backtesting"""
        if not price_data:
            raise ValueError("No price data provided")
        
        # Combine all price data
        combined_data = {}
        metadata = {}
        
        for data in price_data:
            if not isinstance(data.data, pd.DataFrame):
                raise ValueError(f"Invalid data format for {data.symbol}")
            
            required_cols = ["open", "high", "low", "close", "volume"]
            if not all(col in data.data.columns for col in required_cols):
                raise ValueError(f"Missing required columns for {data.symbol}: {required_cols}")
            
            # Use close prices for main analysis
            combined_data[data.symbol] = data.data["close"]
            metadata[data.symbol] = data.timeframe
        
        # Create aligned DataFrame
        price_df = pd.DataFrame(combined_data)
        price_df = price_df.ffill().dropna()
        
        if len(price_df) < 10:
            raise ValueError(f"Insufficient data after cleaning: {len(price_df)} periods")
        
        return price_df, metadata
    
    def generate_buy_hold_signals(self, price_df: pd.DataFrame, symbol: str) -> StrategySignals:
        """Generate buy-and-hold strategy signals"""
        entries = pd.Series(False, index=price_df.index)
        exits = pd.Series(False, index=price_df.index)
        
        # Buy at first timestamp, hold forever
        entries.iloc[0] = True
        
        return StrategySignals(
            entries=entries,
            exits=exits,
            direction="longonly"
        )
    
    def generate_macd_signals(
        self, 
        price_df: pd.DataFrame, 
        symbol: str,
        fast_period: int = 12,
        slow_period: int = 26,
        signal_period: int = 9
    ) -> StrategySignals:
        """Generate MACD strategy signals"""
        prices = price_df[symbol]
        
        # Calculate MACD using vectorbt
        macd = vbt.MACD.run(prices, fast_window=fast_period, slow_window=slow_period, signal_window=signal_period)
        
        # Generate signals
        entries = macd.macd_above(macd.signal)
        exits = macd.macd_below(macd.signal)
        
        return StrategySignals(
            entries=entries,
            exits=exits,
            direction="longonly"
        )
    
    def generate_rsi_signals(
        self,
        price_df: pd.DataFrame,
        symbol: str,
        period: int = 14,
        oversold: float = 30,
        overbought: float = 70
    ) -> StrategySignals:
        """Generate RSI mean reversion signals"""
        prices = price_df[symbol]
        
        # Calculate RSI using vectorbt
        rsi = vbt.RSI.run(prices, window=period)
        
        # Generate signals
        entries = rsi.rsi_below(oversold)
        exits = rsi.rsi_above(overbought)
        
        return StrategySignals(
            entries=entries,
            exits=exits,
            direction="longonly"
        )
    
    def generate_bollinger_band_signals(
        self,
        price_df: pd.DataFrame,
        symbol: str,
        period: int = 20,
        std_dev: float = 2.0
    ) -> StrategySignals:
        """Generate Bollinger Bands mean reversion signals"""
        prices = price_df[symbol]
        
        # Calculate Bollinger Bands using vectorbt
        bb = vbt.BBANDS.run(prices, window=period, alpha=std_dev)
        
        # Generate signals
        entries = prices < bb.lower  # Buy when price touches lower band
        exits = prices > bb.upper    # Sell when price touches upper band
        
        return StrategySignals(
            entries=entries,
            exits=exits,
            direction="longonly"
        )
    
    def backtest_strategy(
        self,
        price_data: List[PriceData],
        signals: StrategySignals,
        config: Optional[BacktestConfig] = None,
        benchmark_data: Optional[pd.Series] = None
    ) -> BacktestResult:
        """Run comprehensive strategy backtest"""
        
        if config is None:
            config = self.default_config
        
        # Prepare data
        price_df, metadata = self.prepare_data(price_data)
        
        if len(price_df.columns) != 1:
            raise ValueError("Single asset backtesting requires exactly one asset")
        
        symbol = price_df.columns[0]
        prices = price_df[symbol]
        
        # Align signals with price data
        aligned_entries = signals.entries.reindex(prices.index, fill_value=False)
        aligned_exits = signals.exits.reindex(prices.index, fill_value=False)
        
        # Create portfolio
        portfolio = vbt.Portfolio.from_signals(
            close=prices,
            entries=aligned_entries,
            exits=aligned_exits,
            init_cash=config.initial_cash,
            fees=config.commission,
            slippage=config.slippage,
            freq='1D'
        )
        
        # Calculate basic metrics
        total_return = portfolio.total_return()
        annual_return = portfolio.annualized_return()
        volatility = portfolio.annualized_volatility()
        sharpe_ratio = portfolio.sharpe_ratio(risk_free=config.risk_free_rate)
        max_drawdown = portfolio.max_drawdown()
        
        # Calculate additional metrics
        returns = portfolio.returns()
        
        # Sortino ratio (downside deviation)
        downside_returns = returns[returns < 0]
        downside_vol = downside_returns.std() * np.sqrt(252) if len(downside_returns) > 0 else 0
        sortino_ratio = annual_return / downside_vol if downside_vol > 0 else 0
        
        # Calmar ratio
        calmar_ratio = annual_return / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # Risk metrics
        var_95 = np.percentile(returns, 5) * np.sqrt(252)
        cvar_95 = returns[returns <= np.percentile(returns, 5)].mean() * np.sqrt(252)
        
        # Trading metrics
        trades_df = portfolio.trades.records_readable
        total_trades = len(trades_df) if len(trades_df) > 0 else 0
        
        if total_trades > 0:
            winning_trades = trades_df[trades_df['PnL'] > 0]
            losing_trades = trades_df[trades_df['PnL'] < 0]
            
            win_rate = len(winning_trades) / total_trades
            avg_win = winning_trades['PnL'].mean() if len(winning_trades) > 0 else 0
            avg_loss = abs(losing_trades['PnL'].mean()) if len(losing_trades) > 0 else 0
            profit_factor = abs(winning_trades['PnL'].sum() / losing_trades['PnL'].sum()) if len(losing_trades) > 0 and losing_trades['PnL'].sum() != 0 else float('inf')
        else:
            win_rate = 0.0
            avg_win = 0.0
            avg_loss = 0.0
            profit_factor = 0.0
        
        # Portfolio value and drawdowns
        portfolio_value = portfolio.value()
        drawdowns = portfolio.drawdowns
        
        # Benchmark comparison
        benchmark_return = None
        excess_return = None
        tracking_error = None
        information_ratio = None
        beta = None
        alpha = None
        
        if benchmark_data is not None:
            aligned_benchmark = benchmark_data.reindex(returns.index).ffill()
            if len(aligned_benchmark.dropna()) > 10:
                benchmark_returns = aligned_benchmark.pct_change().dropna()
                benchmark_return = (1 + benchmark_returns).prod() - 1
                
                # Align returns for comparison
                aligned_returns = returns.reindex(benchmark_returns.index).dropna()
                aligned_benchmark_returns = benchmark_returns.reindex(aligned_returns.index).dropna()
                
                if len(aligned_returns) > 10:
                    excess_return = annual_return - (benchmark_return * 252 / len(benchmark_returns))
                    
                    # Tracking error
                    active_returns = aligned_returns - aligned_benchmark_returns
                    tracking_error = active_returns.std() * np.sqrt(252)
                    
                    # Information ratio
                    information_ratio = (active_returns.mean() * 252) / tracking_error if tracking_error > 0 else 0
                    
                    # Beta and Alpha
                    if len(aligned_returns) > 20:
                        covariance = np.cov(aligned_returns.values, aligned_benchmark_returns.values)[0, 1]
                        benchmark_variance = np.var(aligned_benchmark_returns.values)
                        beta = covariance / benchmark_variance if benchmark_variance > 0 else 0
                        alpha = (aligned_returns.mean() - config.risk_free_rate/252) - beta * (aligned_benchmark_returns.mean() - config.risk_free_rate/252)
                        alpha *= 252  # Annualize
        
        return BacktestResult(
            total_return=total_return,
            annual_return=annual_return,
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            calmar_ratio=calmar_ratio,
            max_drawdown=max_drawdown,
            total_trades=total_trades,
            win_rate=win_rate,
            avg_win=avg_win,
            avg_loss=avg_loss,
            profit_factor=profit_factor,
            var_95=var_95,
            cvar_95=cvar_95,
            beta=beta,
            alpha=alpha,
            portfolio_value=portfolio_value,
            returns=returns,
            drawdowns=drawdowns,
            positions=portfolio.positions.records_readable,
            trades=trades_df,
            benchmark_return=benchmark_return,
            excess_return=excess_return,
            tracking_error=tracking_error,
            information_ratio=information_ratio,
            config=config,
            start_date=prices.index[0].to_pydatetime(),
            end_date=prices.index[-1].to_pydatetime(),
            duration_days=(prices.index[-1] - prices.index[0]).days
        )
    
    def compare_strategies(
        self,
        price_data: List[PriceData],
        strategies: Dict[str, StrategySignals],
        config: Optional[BacktestConfig] = None
    ) -> Dict[str, BacktestResult]:
        """Compare multiple strategies on the same data"""
        
        results = {}
        
        for strategy_name, signals in strategies.items():
            try:
                result = self.backtest_strategy(price_data, signals, config)
                results[strategy_name] = result
            except Exception as e:
                print(f"Warning: Strategy {strategy_name} failed: {e}")
                continue
        
        return results
    
    def walk_forward_analysis(
        self,
        price_data: List[PriceData],
        strategy_func: Callable[[pd.DataFrame, str], StrategySignals],
        optimization_window: int = 252,  # Days for optimization
        test_window: int = 63,  # Days for testing
        step_size: int = 21,  # Days to step forward
        config: Optional[BacktestConfig] = None
    ) -> WalkForwardResult:
        """Perform walk-forward analysis"""
        
        if config is None:
            config = self.default_config
        
        # Prepare data
        price_df, metadata = self.prepare_data(price_data)
        
        if len(price_df.columns) != 1:
            raise ValueError("Walk-forward analysis requires exactly one asset")
        
        symbol = price_df.columns[0]
        
        in_sample_results = []
        out_of_sample_results = []
        optimization_periods = []
        test_periods = []
        
        start_idx = 0
        while start_idx + optimization_window + test_window < len(price_df):
            # Define periods
            opt_start = price_df.index[start_idx]
            opt_end = price_df.index[start_idx + optimization_window - 1]
            test_start = price_df.index[start_idx + optimization_window]
            test_end = price_df.index[min(start_idx + optimization_window + test_window - 1, len(price_df) - 1)]
            
            # Optimization period data
            opt_data = price_df.loc[opt_start:opt_end]
            test_data = price_df.loc[test_start:test_end]
            
            try:
                # Generate signals for optimization period
                opt_signals = strategy_func(opt_data, symbol)
                opt_price_data = [PriceData(symbol=symbol, data=pd.DataFrame({'open': opt_data[symbol], 'high': opt_data[symbol], 'low': opt_data[symbol], 'close': opt_data[symbol], 'volume': 1000}))]
                opt_result = self.backtest_strategy(opt_price_data, opt_signals, config)
                
                # Generate signals for test period (using same strategy)
                test_signals = strategy_func(test_data, symbol)
                test_price_data = [PriceData(symbol=symbol, data=pd.DataFrame({'open': test_data[symbol], 'high': test_data[symbol], 'low': test_data[symbol], 'close': test_data[symbol], 'volume': 1000}))]
                test_result = self.backtest_strategy(test_price_data, test_signals, config)
                
                in_sample_results.append(opt_result)
                out_of_sample_results.append(test_result)
                optimization_periods.append((opt_start.to_pydatetime(), opt_end.to_pydatetime()))
                test_periods.append((test_start.to_pydatetime(), test_end.to_pydatetime()))
                
            except Exception as e:
                print(f"Warning: Walk-forward period failed: {e}")
                continue
            
            start_idx += step_size
        
        # Calculate stability metrics
        if len(in_sample_results) > 1 and len(out_of_sample_results) > 1:
            # Stability score based on consistency of performance
            in_sample_sharpes = [r.sharpe_ratio for r in in_sample_results if not np.isnan(r.sharpe_ratio)]
            out_sample_sharpes = [r.sharpe_ratio for r in out_of_sample_results if not np.isnan(r.sharpe_ratio)]
            
            stability_score = 1.0 - (np.std(out_sample_sharpes) / np.mean(np.abs(out_sample_sharpes))) if len(out_sample_sharpes) > 1 and np.mean(np.abs(out_sample_sharpes)) > 0 else 0.0
            stability_score = max(0.0, min(1.0, stability_score))
            
            # Degradation factor
            avg_in_sample = np.mean(in_sample_sharpes) if in_sample_sharpes else 0
            avg_out_sample = np.mean(out_sample_sharpes) if out_sample_sharpes else 0
            degradation_factor = (avg_in_sample - avg_out_sample) / avg_in_sample if avg_in_sample > 0 else 1.0
        else:
            stability_score = 0.0
            degradation_factor = 1.0
        
        return WalkForwardResult(
            in_sample_results=in_sample_results,
            out_of_sample_results=out_of_sample_results,
            optimization_periods=optimization_periods,
            test_periods=test_periods,
            stability_score=stability_score,
            degradation_factor=degradation_factor
        )
    
    def monte_carlo_analysis(
        self,
        backtest_result: BacktestResult,
        num_simulations: int = 1000,
        confidence_level: float = 0.95
    ) -> Dict[str, float]:
        """Perform Monte Carlo analysis on backtest results"""
        
        returns = backtest_result.returns.dropna()
        
        if len(returns) < 30:
            raise ValueError("Insufficient return data for Monte Carlo analysis")
        
        # Bootstrap returns
        simulated_results = []
        
        for _ in range(num_simulations):
            # Randomly sample returns with replacement
            simulated_returns = np.random.choice(returns, size=len(returns), replace=True)
            
            # Calculate metrics for this simulation
            total_return = (1 + pd.Series(simulated_returns)).prod() - 1
            annual_return = (1 + pd.Series(simulated_returns)).mean() * 252
            volatility = pd.Series(simulated_returns).std() * np.sqrt(252)
            max_dd = (pd.Series(simulated_returns).cumsum().expanding().max() - pd.Series(simulated_returns).cumsum()).max()
            
            simulated_results.append({
                'total_return': total_return,
                'annual_return': annual_return,
                'volatility': volatility,
                'max_drawdown': max_dd
            })
        
        # Calculate confidence intervals
        confidence_intervals = {}
        alpha = 1 - confidence_level
        
        for metric in ['total_return', 'annual_return', 'volatility', 'max_drawdown']:
            values = [sim[metric] for sim in simulated_results]
            lower = np.percentile(values, alpha/2 * 100)
            upper = np.percentile(values, (1 - alpha/2) * 100)
            mean = np.mean(values)
            
            confidence_intervals[f"{metric}_mean"] = mean
            confidence_intervals[f"{metric}_lower_{int(confidence_level*100)}"] = lower
            confidence_intervals[f"{metric}_upper_{int(confidence_level*100)}"] = upper
        
        return confidence_intervals


class StrategyValidator:
    """Strategy validation and performance analysis"""
    
    def __init__(self):
        self.backtest_engine = BacktestEngine()
    
    def validate_strategy(
        self,
        strategy_func: Callable[[pd.DataFrame, str], StrategySignals],
        price_data: List[PriceData],
        validation_config: Optional[BacktestConfig] = None
    ) -> StrategyPerformance:
        """Comprehensive strategy validation"""
        
        if validation_config is None:
            validation_config = BacktestConfig()
        
        # Prepare data
        price_df, metadata = self.backtest_engine.prepare_data(price_data)
        
        # Run backtests for each asset
        backtest_results = []
        
        for symbol in price_df.columns:
            symbol_data = [PriceData(
                symbol=symbol,
                data=pd.DataFrame({
                    'open': price_df[symbol],
                    'high': price_df[symbol],
                    'low': price_df[symbol],
                    'close': price_df[symbol],
                    'volume': 1000  # Placeholder volume
                })
            )]
            
            try:
                signals = strategy_func(price_df, symbol)
                result = self.backtest_engine.backtest_strategy(symbol_data, signals, validation_config)
                backtest_results.append(result)
            except Exception as e:
                print(f"Warning: Validation failed for {symbol}: {e}")
                continue
        
        if not backtest_results:
            raise ValueError("No successful backtests completed")
        
        # Calculate rolling performance
        rolling_metrics = []
        for result in backtest_results:
            rolling_returns = result.returns.rolling(window=21).apply(lambda x: (1 + x).prod() - 1)
            rolling_vol = result.returns.rolling(window=21).std() * np.sqrt(252)
            rolling_sharpe = (rolling_returns.mean() * 252) / rolling_vol
            
            rolling_metrics.append(pd.DataFrame({
                'return': rolling_returns,
                'volatility': rolling_vol,
                'sharpe': rolling_sharpe
            }))
        
        # Combine rolling metrics
        if rolling_metrics:
            rolling_performance = pd.concat(rolling_metrics, axis=1)
        else:
            rolling_performance = pd.DataFrame()
        
        # Calculate monthly returns matrix
        monthly_returns = pd.DataFrame()
        for i, result in enumerate(backtest_results):
            monthly_ret = result.returns.resample('M').apply(lambda x: (1 + x).prod() - 1)
            monthly_returns[f'Asset_{i}'] = monthly_ret
        
        # Asset correlation matrix
        correlation_matrix = price_df.corr()
        
        # Average metrics across all backtests
        average_metrics = {
            'total_return': np.mean([r.total_return for r in backtest_results]),
            'annual_return': np.mean([r.annual_return for r in backtest_results]),
            'volatility': np.mean([r.volatility for r in backtest_results]),
            'sharpe_ratio': np.mean([r.sharpe_ratio for r in backtest_results if not np.isnan(r.sharpe_ratio)]),
            'max_drawdown': np.mean([r.max_drawdown for r in backtest_results]),
            'win_rate': np.mean([r.win_rate for r in backtest_results])
        }
        
        # Consistency score (lower std dev of returns indicates higher consistency)
        returns_std = np.std([r.annual_return for r in backtest_results])
        mean_return = np.mean([r.annual_return for r in backtest_results])
        consistency_score = 1.0 - (returns_std / abs(mean_return)) if mean_return != 0 else 0.0
        consistency_score = max(0.0, min(1.0, consistency_score))
        
        return StrategyPerformance(
            strategy_name="Custom Strategy",
            backtest_results=backtest_results,
            rolling_performance=rolling_performance,
            monthly_returns=monthly_returns,
            correlation_matrix=correlation_matrix,
            average_metrics=average_metrics,
            consistency_score=consistency_score
        )


class PerformanceEvaluator:
    """Advanced performance evaluation and comparison"""
    
    def __init__(self):
        self.backtest_engine = BacktestEngine()
    
    def compare_to_benchmarks(
        self,
        strategy_result: BacktestResult,
        benchmark_data: Dict[str, pd.Series]
    ) -> Dict[str, Dict[str, float]]:
        """Compare strategy performance to multiple benchmarks"""
        
        comparisons = {}
        strategy_returns = strategy_result.returns
        
        for benchmark_name, benchmark_prices in benchmark_data.items():
            # Calculate benchmark returns
            benchmark_returns = benchmark_prices.pct_change().dropna()
            
            # Align returns and ensure same length
            aligned_strategy, aligned_benchmark = strategy_returns.align(benchmark_returns)
            
            # Find common dates and filter out NaN values
            common_mask = ~(aligned_strategy.isna() | aligned_benchmark.isna())
            aligned_strategy = aligned_strategy[common_mask]
            aligned_benchmark = aligned_benchmark[common_mask]
            
            if len(aligned_strategy) < 10:
                continue
            
            # Calculate comparison metrics
            strategy_total = (1 + aligned_strategy).prod() - 1
            benchmark_total = (1 + aligned_benchmark).prod() - 1
            
            strategy_annual = aligned_strategy.mean() * 252
            benchmark_annual = aligned_benchmark.mean() * 252
            
            strategy_vol = aligned_strategy.std() * np.sqrt(252)
            benchmark_vol = aligned_benchmark.std() * np.sqrt(252)
            
            # Correlation
            correlation = aligned_strategy.corr(aligned_benchmark)
            
            # Beta (using series values)
            covariance = np.cov(aligned_strategy.values, aligned_benchmark.values)[0, 1]
            benchmark_variance = np.var(aligned_benchmark.values)
            beta = covariance / benchmark_variance if benchmark_variance > 0 else 0
            
            # Tracking error and information ratio
            active_returns = aligned_strategy - aligned_benchmark
            tracking_error = active_returns.std() * np.sqrt(252)
            information_ratio = (active_returns.mean() * 252) / tracking_error if tracking_error > 0 else 0
            
            comparisons[benchmark_name] = {
                'strategy_return': strategy_total,
                'benchmark_return': benchmark_total,
                'excess_return': strategy_total - benchmark_total,
                'strategy_volatility': strategy_vol,
                'benchmark_volatility': benchmark_vol,
                'correlation': correlation,
                'beta': beta,
                'tracking_error': tracking_error,
                'information_ratio': information_ratio
            }
        
        return comparisons
    
    def performance_attribution(
        self,
        strategy_result: BacktestResult,
        factor_data: Dict[str, pd.Series]
    ) -> Dict[str, float]:
        """Perform factor-based performance attribution"""
        
        strategy_returns = strategy_result.returns
        attribution = {}
        
        # Prepare factor matrix
        factor_df = pd.DataFrame(factor_data)
        
        # Align data
        aligned_returns, aligned_factors = strategy_returns.align(factor_df, axis=0)
        aligned_returns = aligned_returns.dropna()
        aligned_factors = aligned_factors.dropna()
        
        if len(aligned_returns) < 30:
            return {'error': 'Insufficient data for attribution analysis'}
        
        try:
            # Multiple regression: returns = alpha + beta1*factor1 + beta2*factor2 + ...
            from sklearn.linear_model import LinearRegression
            
            X = aligned_factors.values
            y = aligned_returns.values
            
            model = LinearRegression().fit(X, y)
            
            attribution['alpha'] = model.intercept_ * 252  # Annualized
            attribution['r_squared'] = model.score(X, y)
            
            # Factor loadings (betas)
            for i, factor_name in enumerate(aligned_factors.columns):
                attribution[f'beta_{factor_name}'] = model.coef_[i]
                
                # Factor contribution to return
                factor_contribution = model.coef_[i] * aligned_factors[factor_name].mean() * 252
                attribution[f'contribution_{factor_name}'] = factor_contribution
            
        except ImportError:
            attribution['error'] = 'sklearn required for performance attribution'
        except Exception as e:
            attribution['error'] = f'Attribution analysis failed: {str(e)}'
        
        return attribution