"""
Tests for Backtesting Library
Validates vectorbt integration and backtesting functionality
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from libs.backtesting import (
    PriceData,
    TradingSignal,
    BacktestConfig,
    StrategySignals,
    BacktestResult,
    StrategyPerformance,
    WalkForwardResult,
    BacktestEngine,
    StrategyValidator,
    PerformanceEvaluator,
    VECTORBT_AVAILABLE,
)


class TestPriceData:
    """Test PriceData dataclass"""
    
    def test_price_data_creation(self):
        """Test PriceData creation"""
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        ohlcv_data = pd.DataFrame({
            'open': np.random.uniform(100, 200, 100),
            'high': np.random.uniform(100, 200, 100),
            'low': np.random.uniform(100, 200, 100),
            'close': np.random.uniform(100, 200, 100),
            'volume': np.random.uniform(1000, 10000, 100)
        }, index=dates)
        
        price_data = PriceData(symbol="ETH", data=ohlcv_data, timeframe="1D")
        
        assert price_data.symbol == "ETH"
        assert price_data.timeframe == "1D"
        assert len(price_data.data) == 100
        assert all(col in price_data.data.columns for col in ['open', 'high', 'low', 'close', 'volume'])


class TestTradingSignal:
    """Test TradingSignal model"""
    
    def test_trading_signal_creation(self):
        """Test TradingSignal creation"""
        signal = TradingSignal(
            timestamp=datetime.now(),
            symbol="ETH",
            action="BUY",
            strength=0.8,
            price=3000.0,
            confidence=0.7,
            reasoning="Strong technical signal"
        )
        
        assert signal.symbol == "ETH"
        assert signal.action == "BUY"
        assert signal.strength == 0.8
        assert signal.confidence == 0.7


class TestBacktestConfig:
    """Test BacktestConfig model"""
    
    def test_config_creation(self):
        """Test BacktestConfig creation"""
        config = BacktestConfig(
            initial_cash=50000.0,
            commission=0.002,
            max_position_size=0.4
        )
        
        assert config.initial_cash == 50000.0
        assert config.commission == 0.002
        assert config.max_position_size == 0.4
    
    def test_config_defaults(self):
        """Test default config values"""
        config = BacktestConfig()
        
        assert config.initial_cash == 100000.0
        assert config.commission == 0.001
        assert config.risk_free_rate == 0.02


class TestStrategySignals:
    """Test StrategySignals model"""
    
    def test_strategy_signals_creation(self):
        """Test StrategySignals creation"""
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        entries = pd.Series([True if i % 10 == 0 else False for i in range(100)], index=dates)
        exits = pd.Series([True if i % 10 == 5 else False for i in range(100)], index=dates)
        
        signals = StrategySignals(
            entries=entries,
            exits=exits,
            direction="longonly"
        )
        
        assert len(signals.entries) == 100
        assert len(signals.exits) == 100
        assert signals.direction == "longonly"
        assert signals.entries.sum() == 10  # Every 10th entry is True
        assert signals.exits.sum() == 10   # Every 10th exit is True


@pytest.mark.skipif(not VECTORBT_AVAILABLE, reason="vectorbt not available")
class TestBacktestEngine:
    """Test BacktestEngine functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.engine = BacktestEngine()
    
    def generate_sample_price_data(self, symbol: str = "ETH", periods: int = 252) -> PriceData:
        """Generate sample OHLCV data"""
        dates = pd.date_range(start='2023-01-01', periods=periods, freq='D')
        
        # Generate realistic price series
        returns = np.random.normal(0.001, 0.02, periods)
        prices = [100.0]  # Starting price
        
        for ret in returns[1:]:
            prices.append(prices[-1] * (1 + ret))
        
        # Create OHLCV data
        close_prices = np.array(prices)
        open_prices = close_prices * (1 + np.random.normal(0, 0.005, periods))
        high_prices = np.maximum(open_prices, close_prices) * (1 + np.random.uniform(0, 0.01, periods))
        low_prices = np.minimum(open_prices, close_prices) * (1 - np.random.uniform(0, 0.01, periods))
        volumes = np.random.uniform(1000, 10000, periods)
        
        ohlcv_data = pd.DataFrame({
            'open': open_prices,
            'high': high_prices,
            'low': low_prices,
            'close': close_prices,
            'volume': volumes
        }, index=dates)
        
        return PriceData(symbol=symbol, data=ohlcv_data)
    
    def test_backtest_engine_initialization(self):
        """Test BacktestEngine initialization"""
        assert hasattr(self.engine, 'default_config')
        assert isinstance(self.engine.default_config, BacktestConfig)
        assert hasattr(self.engine, '_cache')
    
    def test_prepare_data(self):
        """Test data preparation"""
        price_data_list = [
            self.generate_sample_price_data("ETH", 100),
            self.generate_sample_price_data("BTC", 100)
        ]
        
        price_df, metadata = self.engine.prepare_data(price_data_list)
        
        assert isinstance(price_df, pd.DataFrame)
        assert len(price_df.columns) == 2
        assert "ETH" in price_df.columns
        assert "BTC" in price_df.columns
        assert len(price_df) <= 100  # May be less due to alignment
        assert isinstance(metadata, dict)
        assert "ETH" in metadata
        assert "BTC" in metadata
    
    def test_prepare_data_missing_columns(self):
        """Test prepare_data with missing required columns"""
        dates = pd.date_range(start='2023-01-01', periods=50, freq='D')
        incomplete_data = pd.DataFrame({
            'open': np.random.uniform(100, 200, 50),
            'high': np.random.uniform(100, 200, 50),
            # Missing 'low', 'close', 'volume'
        }, index=dates)
        
        price_data = PriceData(symbol="ETH", data=incomplete_data)
        
        with pytest.raises(ValueError, match="Missing required columns"):
            self.engine.prepare_data([price_data])
    
    def test_prepare_data_empty_list(self):
        """Test prepare_data with empty list"""
        with pytest.raises(ValueError, match="No price data provided"):
            self.engine.prepare_data([])
    
    def test_generate_buy_hold_signals(self):
        """Test buy-and-hold signal generation"""
        price_data = self.generate_sample_price_data("ETH", 100)
        price_df, _ = self.engine.prepare_data([price_data])
        
        signals = self.engine.generate_buy_hold_signals(price_df, "ETH")
        
        assert isinstance(signals, StrategySignals)
        assert signals.entries.iloc[0] == True  # Buy at first timestamp
        assert signals.entries.sum() == 1  # Only one buy signal
        assert signals.exits.sum() == 0  # No exit signals
        assert signals.direction == "longonly"
    
    def test_generate_macd_signals(self):
        """Test MACD signal generation"""
        price_data = self.generate_sample_price_data("ETH", 100)
        price_df, _ = self.engine.prepare_data([price_data])
        
        signals = self.engine.generate_macd_signals(price_df, "ETH")
        
        assert isinstance(signals, StrategySignals)
        assert len(signals.entries) == len(price_df)
        assert len(signals.exits) == len(price_df)
        assert signals.direction == "longonly"
        # Should have some signals (though not guaranteed due to randomness)
        assert isinstance(signals.entries.sum(), (int, np.integer))
        assert isinstance(signals.exits.sum(), (int, np.integer))
    
    def test_generate_rsi_signals(self):
        """Test RSI signal generation"""
        price_data = self.generate_sample_price_data("ETH", 100)
        price_df, _ = self.engine.prepare_data([price_data])
        
        signals = self.engine.generate_rsi_signals(price_df, "ETH", period=14, oversold=30, overbought=70)
        
        assert isinstance(signals, StrategySignals)
        assert len(signals.entries) == len(price_df)
        assert len(signals.exits) == len(price_df)
        assert signals.direction == "longonly"
    
    def test_generate_bollinger_band_signals(self):
        """Test Bollinger Bands signal generation"""
        price_data = self.generate_sample_price_data("ETH", 100)
        price_df, _ = self.engine.prepare_data([price_data])
        
        signals = self.engine.generate_bollinger_band_signals(price_df, "ETH")
        
        assert isinstance(signals, StrategySignals)
        assert len(signals.entries) == len(price_df)
        assert len(signals.exits) == len(price_df)
        assert signals.direction == "longonly"
    
    def test_backtest_strategy(self):
        """Test strategy backtesting"""
        price_data = self.generate_sample_price_data("ETH", 100)
        price_df, _ = self.engine.prepare_data([price_data])
        
        # Generate simple buy-and-hold signals
        signals = self.engine.generate_buy_hold_signals(price_df, "ETH")
        
        result = self.engine.backtest_strategy([price_data], signals)
        
        assert isinstance(result, BacktestResult)
        assert result.total_return is not None
        assert result.annual_return is not None
        assert result.volatility >= 0
        assert result.total_trades >= 0
        assert result.win_rate >= 0 and result.win_rate <= 1
        assert isinstance(result.portfolio_value, pd.Series)
        assert isinstance(result.returns, pd.Series)
        assert isinstance(result.config, BacktestConfig)
        assert isinstance(result.start_date, datetime)
        assert isinstance(result.end_date, datetime)
        assert result.duration_days > 0
    
    def test_backtest_strategy_with_config(self):
        """Test backtesting with custom configuration"""
        price_data = self.generate_sample_price_data("ETH", 100)
        price_df, _ = self.engine.prepare_data([price_data])
        
        signals = self.engine.generate_buy_hold_signals(price_df, "ETH")
        config = BacktestConfig(
            initial_cash=50000.0,
            commission=0.002,
            risk_free_rate=0.03
        )
        
        result = self.engine.backtest_strategy([price_data], signals, config)
        
        assert isinstance(result, BacktestResult)
        assert result.config.initial_cash == 50000.0
        assert result.config.commission == 0.002
        assert result.config.risk_free_rate == 0.03
    
    def test_backtest_strategy_multiple_assets_error(self):
        """Test backtesting with multiple assets (should raise error)"""
        price_data_list = [
            self.generate_sample_price_data("ETH", 100),
            self.generate_sample_price_data("BTC", 100)
        ]
        
        # Dummy signals
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        signals = StrategySignals(
            entries=pd.Series([True, False] * 50, index=dates),
            exits=pd.Series([False, True] * 50, index=dates)
        )
        
        with pytest.raises(ValueError, match="Single asset backtesting requires exactly one asset"):
            self.engine.backtest_strategy(price_data_list, signals)
    
    def test_compare_strategies(self):
        """Test strategy comparison"""
        price_data = self.generate_sample_price_data("ETH", 100)
        price_df, _ = self.engine.prepare_data([price_data])
        
        strategies = {
            "buy_hold": self.engine.generate_buy_hold_signals(price_df, "ETH"),
            "macd": self.engine.generate_macd_signals(price_df, "ETH"),
            "rsi": self.engine.generate_rsi_signals(price_df, "ETH")
        }
        
        results = self.engine.compare_strategies([price_data], strategies)
        
        assert isinstance(results, dict)
        assert len(results) <= 3  # May be less if some strategies fail
        
        for strategy_name, result in results.items():
            assert strategy_name in ["buy_hold", "macd", "rsi"]
            assert isinstance(result, BacktestResult)
    
    def test_walk_forward_analysis(self):
        """Test walk-forward analysis"""
        price_data = self.generate_sample_price_data("ETH", 300)  # Need more data for walk-forward
        
        def simple_strategy(price_df: pd.DataFrame, symbol: str) -> StrategySignals:
            """Simple moving average strategy"""
            prices = price_df[symbol]
            ma_short = prices.rolling(5).mean()
            ma_long = prices.rolling(20).mean()
            
            entries = ma_short > ma_long
            exits = ma_short < ma_long
            
            return StrategySignals(entries=entries, exits=exits)
        
        result = self.engine.walk_forward_analysis(
            [price_data],
            simple_strategy,
            optimization_window=100,
            test_window=30,
            step_size=20
        )
        
        assert isinstance(result, WalkForwardResult)
        assert len(result.in_sample_results) > 0
        assert len(result.out_of_sample_results) > 0
        assert len(result.optimization_periods) == len(result.in_sample_results)
        assert len(result.test_periods) == len(result.out_of_sample_results)
        assert 0 <= result.stability_score <= 1
        assert result.degradation_factor >= 0
    
    def test_monte_carlo_analysis(self):
        """Test Monte Carlo analysis"""
        price_data = self.generate_sample_price_data("ETH", 100)
        price_df, _ = self.engine.prepare_data([price_data])
        signals = self.engine.generate_buy_hold_signals(price_df, "ETH")
        
        backtest_result = self.engine.backtest_strategy([price_data], signals)
        
        mc_results = self.engine.monte_carlo_analysis(
            backtest_result,
            num_simulations=100,  # Reduced for testing speed
            confidence_level=0.95
        )
        
        assert isinstance(mc_results, dict)
        assert "total_return_mean" in mc_results
        assert "total_return_lower_95" in mc_results
        assert "total_return_upper_95" in mc_results
        assert "annual_return_mean" in mc_results
        assert "volatility_mean" in mc_results
        assert "max_drawdown_mean" in mc_results
    
    def test_monte_carlo_insufficient_data(self):
        """Test Monte Carlo with insufficient data"""
        # Create a backtest result with very few returns
        dates = pd.date_range(start='2023-01-01', periods=10, freq='D')
        returns = pd.Series(np.random.normal(0.001, 0.02, 10), index=dates)
        
        # Mock backtest result
        mock_result = BacktestResult(
            total_return=0.1,
            annual_return=0.1,
            volatility=0.2,
            sharpe_ratio=0.5,
            sortino_ratio=0.5,
            calmar_ratio=0.5,
            max_drawdown=-0.05,
            total_trades=1,
            win_rate=1.0,
            avg_win=0.1,
            avg_loss=0.0,
            profit_factor=1.0,
            var_95=-0.1,
            cvar_95=-0.1,
            portfolio_value=pd.Series([100000, 110000], index=dates[:2]),
            returns=returns,
            drawdowns=pd.Series([0, -0.01], index=dates[:2]),
            positions=pd.DataFrame(),
            trades=pd.DataFrame(),
            config=BacktestConfig(),
            start_date=dates[0].to_pydatetime(),
            end_date=dates[-1].to_pydatetime(),
            duration_days=10
        )
        
        with pytest.raises(ValueError, match="Insufficient return data"):
            self.engine.monte_carlo_analysis(mock_result)


@pytest.mark.skipif(not VECTORBT_AVAILABLE, reason="vectorbt not available")
class TestStrategyValidator:
    """Test StrategyValidator functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.validator = StrategyValidator()
    
    def generate_sample_price_data_multi(self, symbols: list = ["ETH", "BTC"], periods: int = 100) -> list[PriceData]:
        """Generate sample data for multiple assets"""
        price_data_list = []
        
        for symbol in symbols:
            dates = pd.date_range(start='2023-01-01', periods=periods, freq='D')
            
            # Generate correlated price series
            returns = np.random.normal(0.001, 0.02, periods)
            prices = [1000 if symbol == "ETH" else 40000]  # Different starting prices
            
            for ret in returns[1:]:
                prices.append(prices[-1] * (1 + ret))
            
            ohlcv_data = pd.DataFrame({
                'open': prices,
                'high': np.array(prices) * 1.01,
                'low': np.array(prices) * 0.99,
                'close': prices,
                'volume': np.random.uniform(1000, 10000, periods)
            }, index=dates)
            
            price_data_list.append(PriceData(symbol=symbol, data=ohlcv_data))
        
        return price_data_list
    
    def simple_strategy_func(self, price_df: pd.DataFrame, symbol: str) -> StrategySignals:
        """Simple test strategy function"""
        prices = price_df[symbol]
        
        # Simple moving average crossover
        ma_short = prices.rolling(5).mean()
        ma_long = prices.rolling(20).mean()
        
        entries = ma_short > ma_long
        exits = ma_short < ma_long
        
        return StrategySignals(entries=entries, exits=exits)
    
    def test_strategy_validator_initialization(self):
        """Test StrategyValidator initialization"""
        assert hasattr(self.validator, 'backtest_engine')
        assert isinstance(self.validator.backtest_engine, BacktestEngine)
    
    def test_validate_strategy(self):
        """Test strategy validation"""
        price_data = self.generate_sample_price_data_multi(["ETH"], 100)
        
        performance = self.validator.validate_strategy(
            self.simple_strategy_func,
            price_data
        )
        
        assert isinstance(performance, StrategyPerformance)
        assert performance.strategy_name == "Custom Strategy"
        assert len(performance.backtest_results) == 1
        assert isinstance(performance.rolling_performance, pd.DataFrame)
        assert isinstance(performance.monthly_returns, pd.DataFrame)
        assert isinstance(performance.correlation_matrix, pd.DataFrame)
        assert isinstance(performance.average_metrics, dict)
        assert 0 <= performance.consistency_score <= 1
        
        # Check average metrics
        assert "total_return" in performance.average_metrics
        assert "annual_return" in performance.average_metrics
        assert "sharpe_ratio" in performance.average_metrics
    
    def test_validate_strategy_multiple_assets(self):
        """Test strategy validation with multiple assets"""
        price_data = self.generate_sample_price_data_multi(["ETH", "BTC"], 100)
        
        performance = self.validator.validate_strategy(
            self.simple_strategy_func,
            price_data
        )
        
        assert isinstance(performance, StrategyPerformance)
        assert len(performance.backtest_results) <= 2  # May be less if some fail
        assert len(performance.correlation_matrix) == 2
    
    def test_validate_strategy_no_results(self):
        """Test strategy validation with no successful backtests"""
        # Create a strategy function that always fails
        def failing_strategy(price_df: pd.DataFrame, symbol: str) -> StrategySignals:
            raise ValueError("Strategy intentionally fails")
        
        price_data = self.generate_sample_price_data_multi(["ETH"], 100)
        
        with pytest.raises(ValueError, match="No successful backtests completed"):
            self.validator.validate_strategy(failing_strategy, price_data)


@pytest.mark.skipif(not VECTORBT_AVAILABLE, reason="vectorbt not available")
class TestPerformanceEvaluator:
    """Test PerformanceEvaluator functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.evaluator = PerformanceEvaluator()
    
    def create_mock_backtest_result(self) -> BacktestResult:
        """Create mock backtest result for testing"""
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        returns = pd.Series(np.random.normal(0.001, 0.02, 100), index=dates)
        portfolio_value = pd.Series(np.random.uniform(100000, 120000, 100), index=dates)
        
        return BacktestResult(
            total_return=0.15,
            annual_return=0.12,
            volatility=0.20,
            sharpe_ratio=0.6,
            sortino_ratio=0.7,
            calmar_ratio=0.8,
            max_drawdown=-0.08,
            total_trades=10,
            win_rate=0.6,
            avg_win=0.05,
            avg_loss=0.03,
            profit_factor=1.5,
            var_95=-0.05,
            cvar_95=-0.08,
            portfolio_value=portfolio_value,
            returns=returns,
            drawdowns=pd.Series(np.random.uniform(-0.05, 0, 100), index=dates),
            positions=pd.DataFrame(),
            trades=pd.DataFrame(),
            config=BacktestConfig(),
            start_date=dates[0].to_pydatetime(),
            end_date=dates[-1].to_pydatetime(),
            duration_days=100
        )
    
    def test_performance_evaluator_initialization(self):
        """Test PerformanceEvaluator initialization"""
        assert hasattr(self.evaluator, 'backtest_engine')
        assert isinstance(self.evaluator.backtest_engine, BacktestEngine)
    
    def test_compare_to_benchmarks(self):
        """Test benchmark comparison"""
        strategy_result = self.create_mock_backtest_result()
        
        # Create benchmark data
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        spy_prices = pd.Series(np.random.uniform(400, 450, 100), index=dates)
        bitcoin_prices = pd.Series(np.random.uniform(40000, 50000, 100), index=dates)
        
        benchmark_data = {
            "SPY": spy_prices,
            "BTC": bitcoin_prices
        }
        
        comparisons = self.evaluator.compare_to_benchmarks(strategy_result, benchmark_data)
        
        assert isinstance(comparisons, dict)
        assert "SPY" in comparisons
        assert "BTC" in comparisons
        
        for benchmark_name, metrics in comparisons.items():
            assert "strategy_return" in metrics
            assert "benchmark_return" in metrics
            assert "excess_return" in metrics
            assert "correlation" in metrics
            assert "beta" in metrics
            assert "tracking_error" in metrics
            assert "information_ratio" in metrics
    
    def test_performance_attribution(self):
        """Test performance attribution analysis"""
        strategy_result = self.create_mock_backtest_result()
        
        # Create factor data
        dates = strategy_result.returns.index
        factor_data = {
            "market": pd.Series(np.random.normal(0.0005, 0.015, len(dates)), index=dates),
            "size": pd.Series(np.random.normal(0.0001, 0.005, len(dates)), index=dates),
            "value": pd.Series(np.random.normal(0.0002, 0.008, len(dates)), index=dates)
        }
        
        attribution = self.evaluator.performance_attribution(strategy_result, factor_data)
        
        assert isinstance(attribution, dict)
        
        # Check if sklearn is available for full attribution
        if 'error' not in attribution:
            assert "alpha" in attribution
            assert "r_squared" in attribution
            assert "beta_market" in attribution
            assert "beta_size" in attribution
            assert "beta_value" in attribution
            assert "contribution_market" in attribution
            assert "contribution_size" in attribution
            assert "contribution_value" in attribution
    
    def test_performance_attribution_insufficient_data(self):
        """Test performance attribution with insufficient data"""
        # Create result with very few returns
        dates = pd.date_range(start='2023-01-01', periods=10, freq='D')
        returns = pd.Series(np.random.normal(0.001, 0.02, 10), index=dates)
        
        mock_result = BacktestResult(
            total_return=0.1,
            annual_return=0.1,
            volatility=0.2,
            sharpe_ratio=0.5,
            sortino_ratio=0.5,
            calmar_ratio=0.5,
            max_drawdown=-0.05,
            total_trades=1,
            win_rate=1.0,
            avg_win=0.1,
            avg_loss=0.0,
            profit_factor=1.0,
            var_95=-0.1,
            cvar_95=-0.1,
            portfolio_value=pd.Series([100000, 110000], index=dates[:2]),
            returns=returns,
            drawdowns=pd.Series([0, -0.01], index=dates[:2]),
            positions=pd.DataFrame(),
            trades=pd.DataFrame(),
            config=BacktestConfig(),
            start_date=dates[0].to_pydatetime(),
            end_date=dates[-1].to_pydatetime(),
            duration_days=10
        )
        
        factor_data = {
            "market": pd.Series(np.random.normal(0.0005, 0.015, 10), index=dates)
        }
        
        attribution = self.evaluator.performance_attribution(mock_result, factor_data)
        
        assert isinstance(attribution, dict)
        assert "error" in attribution


class TestWithoutVectorbt:
    """Test behavior when vectorbt is not available"""
    
    @patch('libs.backtesting.VECTORBT_AVAILABLE', False)
    def test_backtest_engine_import_error(self):
        """Test BacktestEngine raises ImportError without vectorbt"""
        with pytest.raises(ImportError, match="vectorbt is required"):
            BacktestEngine()


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    @pytest.mark.skipif(not VECTORBT_AVAILABLE, reason="vectorbt not available")
    def test_backtest_with_all_false_signals(self):
        """Test backtesting with no trading signals"""
        engine = BacktestEngine()
        
        # Generate price data
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        ohlcv_data = pd.DataFrame({
            'open': np.random.uniform(100, 200, 100),
            'high': np.random.uniform(100, 200, 100),
            'low': np.random.uniform(100, 200, 100),
            'close': np.random.uniform(100, 200, 100),
            'volume': np.random.uniform(1000, 10000, 100)
        }, index=dates)
        
        price_data = PriceData(symbol="ETH", data=ohlcv_data)
        
        # Create signals with no entries or exits
        signals = StrategySignals(
            entries=pd.Series([False] * 100, index=dates),
            exits=pd.Series([False] * 100, index=dates)
        )
        
        result = engine.backtest_strategy([price_data], signals)
        
        # Should complete without errors, but with no trades
        assert isinstance(result, BacktestResult)
        assert result.total_trades == 0
        assert result.win_rate == 0.0
        assert result.profit_factor == 0.0
    
    @pytest.mark.skipif(not VECTORBT_AVAILABLE, reason="vectorbt not available")
    def test_backtest_with_high_frequency_signals(self):
        """Test backtesting with very frequent trading signals"""
        engine = BacktestEngine()
        
        # Generate price data
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        ohlcv_data = pd.DataFrame({
            'open': np.random.uniform(100, 200, 100),
            'high': np.random.uniform(100, 200, 100),
            'low': np.random.uniform(100, 200, 100),
            'close': np.random.uniform(100, 200, 100),
            'volume': np.random.uniform(1000, 10000, 100)
        }, index=dates)
        
        price_data = PriceData(symbol="ETH", data=ohlcv_data)
        
        # Create signals with alternating entries and exits (very frequent trading)
        signals = StrategySignals(
            entries=pd.Series([True if i % 2 == 0 else False for i in range(100)], index=dates),
            exits=pd.Series([True if i % 2 == 1 else False for i in range(100)], index=dates)
        )
        
        result = engine.backtest_strategy([price_data], signals)
        
        # Should handle high-frequency trading
        assert isinstance(result, BacktestResult)
        assert result.total_trades > 0


if __name__ == "__main__":
    pytest.main([__file__])