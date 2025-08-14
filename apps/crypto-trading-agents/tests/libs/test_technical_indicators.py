"""
Tests for Technical Indicators Library
Validates pandas-ta integration and signal generation
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import patch
from libs.technical_indicators import (
    PriceCandle,
    TechnicalSignal,
    IndicatorSuite,
    TechnicalIndicators,
    SignalGenerator,
    PANDAS_TA_AVAILABLE,
)


class TestPriceCandle:
    """Test PriceCandle dataclass"""

    def test_price_candle_creation(self):
        """Test PriceCandle creation"""
        timestamp = datetime.now()
        candle = PriceCandle(
            timestamp=timestamp,
            open=100.0,
            high=105.0,
            low=98.0,
            close=103.0,
            volume=1000.0
        )
        
        assert candle.timestamp == timestamp
        assert candle.open == 100.0
        assert candle.high == 105.0
        assert candle.low == 98.0
        assert candle.close == 103.0
        assert candle.volume == 1000.0


class TestTechnicalSignal:
    """Test TechnicalSignal model"""

    def test_technical_signal_creation(self):
        """Test TechnicalSignal creation"""
        signal = TechnicalSignal(
            indicator="RSI",
            signal_type="BUY",
            strength=0.8,
            value=25.0,
            threshold=30.0,
            message="RSI oversold",
            timestamp=datetime.now()
        )
        
        assert signal.indicator == "RSI"
        assert signal.signal_type == "BUY"
        assert signal.strength == 0.8
        assert signal.value == 25.0
        assert signal.threshold == 30.0


class TestIndicatorSuite:
    """Test IndicatorSuite model"""

    def test_indicator_suite_creation(self):
        """Test IndicatorSuite creation"""
        signals = [
            TechnicalSignal(
                indicator="RSI",
                signal_type="BUY", 
                strength=0.8,
                value=25.0,
                message="RSI oversold",
                timestamp=datetime.now()
            )
        ]
        
        suite = IndicatorSuite(
            symbol="ETH",
            timeframe="1h",
            signals=signals,
            overall_signal="BUY",
            confidence=0.8,
            analysis_timestamp=datetime.now()
        )
        
        assert suite.symbol == "ETH"
        assert suite.timeframe == "1h"
        assert len(suite.signals) == 1
        assert suite.overall_signal == "BUY"
        assert suite.confidence == 0.8


@pytest.mark.skipif(not PANDAS_TA_AVAILABLE, reason="pandas-ta not available")
class TestTechnicalIndicators:
    """Test TechnicalIndicators functionality"""

    def setup_method(self):
        """Setup test fixtures"""
        self.indicators = TechnicalIndicators()

    def generate_sample_candles(self, count: int = 100, trend: str = "sideways") -> list[PriceCandle]:
        """Generate sample price candles for testing"""
        candles = []
        base_price = 100.0
        base_volume = 1000.0
        
        for i in range(count):
            timestamp = datetime.now() - timedelta(hours=count - i)
            
            if trend == "uptrend":
                price_drift = i * 0.1
            elif trend == "downtrend":
                price_drift = -i * 0.1
            else:  # sideways
                price_drift = 0.0
            
            # Add some random volatility
            import random
            volatility = random.uniform(-2.0, 2.0)
            close = base_price + price_drift + volatility
            
            # Generate OHLC from close
            open_price = close + random.uniform(-1.0, 1.0)
            high = max(open_price, close) + random.uniform(0, 1.0)
            low = min(open_price, close) - random.uniform(0, 1.0)
            volume = base_volume + random.uniform(-200, 200)
            
            candles.append(PriceCandle(
                timestamp=timestamp,
                open=max(0.1, open_price),
                high=max(0.1, high),
                low=max(0.1, low),
                close=max(0.1, close),
                volume=max(1, volume)
            ))
        
        return candles

    def test_technical_indicators_initialization(self):
        """Test TechnicalIndicators initialization"""
        assert self.indicators.default_params["rsi_period"] == 14
        assert self.indicators.default_params["macd_fast"] == 12
        assert self.indicators.thresholds["rsi_oversold"] == 30
        assert len(self.indicators.default_params["ema_periods"]) == 3

    def test_create_dataframe(self):
        """Test DataFrame creation from candles"""
        candles = self.generate_sample_candles(50)
        df = self.indicators.create_dataframe(candles)
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 50
        assert list(df.columns) == ["open", "high", "low", "close", "volume"]
        assert df.index.name == "timestamp"
        
        # Check data types
        assert df["close"].dtype == float
        assert df["volume"].dtype == float

    def test_create_dataframe_empty(self):
        """Test DataFrame creation with empty candles"""
        with pytest.raises(ValueError, match="No candles provided"):
            self.indicators.create_dataframe([])

    def test_calculate_all_indicators(self):
        """Test comprehensive indicator calculation"""
        candles = self.generate_sample_candles(100)
        df = self.indicators.create_dataframe(candles)
        
        df_with_indicators = self.indicators.calculate_all_indicators(df)
        
        # Check that indicators were added
        assert "RSI" in df_with_indicators.columns
        assert "SMA_20" in df_with_indicators.columns
        assert "EMA_9" in df_with_indicators.columns
        assert "Volume_SMA" in df_with_indicators.columns
        
        # Check for MACD columns (naming may vary based on pandas-ta version)
        macd_columns = [col for col in df_with_indicators.columns if "MACD" in col]
        assert len(macd_columns) >= 1
        
        # Check for Bollinger Bands
        bb_columns = [col for col in df_with_indicators.columns if "BB" in col]
        assert len(bb_columns) >= 2  # Upper and Lower bands

    def test_calculate_all_indicators_insufficient_data(self):
        """Test indicator calculation with insufficient data"""
        candles = self.generate_sample_candles(20)  # Less than 50
        df = self.indicators.create_dataframe(candles)
        
        with pytest.raises(ValueError, match="Insufficient data"):
            self.indicators.calculate_all_indicators(df)

    def test_generate_rsi_signal_oversold(self):
        """Test RSI oversold signal generation"""
        signal = self.indicators._generate_rsi_signal(25.0)  # Oversold
        
        assert signal.indicator == "RSI"
        assert signal.signal_type == "BUY"
        assert signal.strength > 0
        assert signal.value == 25.0
        assert "oversold" in signal.message.lower()

    def test_generate_rsi_signal_overbought(self):
        """Test RSI overbought signal generation"""
        signal = self.indicators._generate_rsi_signal(75.0)  # Overbought
        
        assert signal.indicator == "RSI"
        assert signal.signal_type == "SELL"
        assert signal.strength > 0
        assert signal.value == 75.0
        assert "overbought" in signal.message.lower()

    def test_generate_rsi_signal_neutral(self):
        """Test RSI neutral signal generation"""
        signal = self.indicators._generate_rsi_signal(50.0)  # Neutral
        
        assert signal.indicator == "RSI"
        assert signal.signal_type == "NEUTRAL"
        assert signal.strength == 0.0
        assert signal.value == 50.0

    def test_generate_volume_signal_surge(self):
        """Test volume surge signal generation"""
        # Create mock latest data
        latest_data = pd.Series({
            "volume": 2000.0,  # 2x average
            "Volume_SMA": 1000.0
        })
        
        signal = self.indicators._generate_volume_signal(latest_data)
        
        assert signal.indicator == "VOLUME"
        assert signal.signal_type == "BUY"
        assert signal.strength > 0
        assert signal.value == 2.0
        assert "surge" in signal.message.lower()

    def test_generate_volume_signal_normal(self):
        """Test normal volume signal generation"""
        latest_data = pd.Series({
            "volume": 1000.0,  # 1x average
            "Volume_SMA": 1000.0
        })
        
        signal = self.indicators._generate_volume_signal(latest_data)
        
        assert signal.indicator == "VOLUME"
        assert signal.signal_type == "NEUTRAL"
        assert signal.strength == 0.0
        assert signal.value == 1.0

    def test_generate_signals_integration(self):
        """Test complete signal generation"""
        candles = self.generate_sample_candles(100, trend="uptrend")
        df = self.indicators.create_dataframe(candles)
        df_with_indicators = self.indicators.calculate_all_indicators(df)
        
        suite = self.indicators.generate_signals(df_with_indicators, "TEST", "1h")
        
        assert isinstance(suite, IndicatorSuite)
        assert suite.symbol == "TEST"
        assert suite.timeframe == "1h"
        assert len(suite.signals) > 0
        assert suite.overall_signal in ["STRONG_BUY", "BUY", "NEUTRAL", "SELL", "STRONG_SELL"]
        assert 0.0 <= suite.confidence <= 1.0

    def test_calculate_overall_signal_bullish(self):
        """Test overall signal calculation for bullish scenario"""
        signals = [
            TechnicalSignal(
                indicator="RSI",
                signal_type="BUY", 
                strength=0.8,
                value=25.0,
                threshold=30.0,
                message="Oversold",
                timestamp=datetime.now()
            ),
            TechnicalSignal(
                indicator="MACD",
                signal_type="BUY",
                strength=0.6,
                value=0.1,
                threshold=0.0,
                message="Crossover",
                timestamp=datetime.now()
            ),
            TechnicalSignal(
                indicator="BB",
                signal_type="NEUTRAL",
                strength=0.0,
                value=0.5,
                threshold=None,
                message="Neutral",
                timestamp=datetime.now()
            ),
        ]
        
        overall, confidence = self.indicators._calculate_overall_signal(signals)
        
        assert overall in ["BUY", "STRONG_BUY"]
        assert confidence > 0.0

    def test_calculate_overall_signal_bearish(self):
        """Test overall signal calculation for bearish scenario"""
        signals = [
            TechnicalSignal(
                indicator="RSI",
                signal_type="SELL",
                strength=0.8,
                value=75.0,
                threshold=70.0,
                message="Overbought",
                timestamp=datetime.now()
            ),
            TechnicalSignal(
                indicator="MACD",
                signal_type="SELL",
                strength=0.6,
                value=-0.1,
                threshold=0.0,
                message="Crossover",
                timestamp=datetime.now()
            ),
            TechnicalSignal(
                indicator="STOCH",
                signal_type="SELL",
                strength=0.7,
                value=85.0,
                threshold=80.0,
                message="Overbought",
                timestamp=datetime.now()
            ),
        ]
        
        overall, confidence = self.indicators._calculate_overall_signal(signals)
        
        assert overall in ["SELL", "STRONG_SELL"]
        assert confidence > 0.0

    def test_calculate_overall_signal_neutral(self):
        """Test overall signal calculation for neutral scenario"""
        signals = [
            TechnicalSignal(
                indicator="RSI",
                signal_type="NEUTRAL",
                strength=0.0,
                value=50.0,
                threshold=None,
                message="Neutral",
                timestamp=datetime.now()
            ),
            TechnicalSignal(
                indicator="MACD",
                signal_type="NEUTRAL",
                strength=0.0,
                value=0.0,
                threshold=None,
                message="No crossover",
                timestamp=datetime.now()
            ),
        ]
        
        overall, confidence = self.indicators._calculate_overall_signal(signals)
        
        assert overall == "NEUTRAL"
        assert confidence >= 0.0

    def test_calculate_overall_signal_empty(self):
        """Test overall signal calculation with no signals"""
        overall, confidence = self.indicators._calculate_overall_signal([])
        
        assert overall == "NEUTRAL"
        assert confidence == 0.0


@pytest.mark.skipif(not PANDAS_TA_AVAILABLE, reason="pandas-ta not available")
class TestSignalGenerator:
    """Test SignalGenerator high-level interface"""

    def setup_method(self):
        """Setup test fixtures"""
        self.generator = SignalGenerator()

    def generate_sample_candles(self, count: int = 100) -> list[PriceCandle]:
        """Generate sample candles for testing"""
        candles = []
        base_price = 100.0
        
        for i in range(count):
            timestamp = datetime.now() - timedelta(hours=count - i)
            
            # Simple price variation
            import random
            price = base_price + random.uniform(-5.0, 5.0)
            
            candles.append(PriceCandle(
                timestamp=timestamp,
                open=price + random.uniform(-1.0, 1.0),
                high=price + random.uniform(0, 2.0),
                low=price - random.uniform(0, 2.0),
                close=price,
                volume=1000 + random.uniform(-200, 200)
            ))
        
        return candles

    def test_signal_generator_initialization(self):
        """Test SignalGenerator initialization"""
        assert hasattr(self.generator, "indicators")
        assert isinstance(self.generator.indicators, TechnicalIndicators)

    def test_analyze_symbol(self):
        """Test complete symbol analysis"""
        candles = self.generate_sample_candles(100)
        
        suite = self.generator.analyze_symbol(candles, "ETH", "1h")
        
        assert isinstance(suite, IndicatorSuite)
        assert suite.symbol == "ETH"
        assert suite.timeframe == "1h"
        assert len(suite.signals) > 0
        assert hasattr(suite, "overall_signal")
        assert hasattr(suite, "confidence")

    def test_analyze_symbol_insufficient_data(self):
        """Test analysis with insufficient data"""
        candles = self.generate_sample_candles(20)  # Less than 50
        
        with pytest.raises(ValueError, match="Insufficient data"):
            self.generator.analyze_symbol(candles, "ETH", "1h")

    def test_get_available_indicators(self):
        """Test getting list of available indicators"""
        indicators = self.generator.get_available_indicators()
        
        assert isinstance(indicators, list)
        assert len(indicators) > 20  # Now includes quantum momentum indicators
        assert "RSI" in indicators
        assert "MACD" in indicators
        assert "Bollinger Bands" in indicators
        
        # Check quantum momentum indicators
        assert "Awesome Oscillator" in indicators
        assert "Schaff Trend Cycle" in indicators
        assert "True Strength Index" in indicators
        assert "QQE" in indicators
        assert "Elder Ray" in indicators


@pytest.mark.skipif(not PANDAS_TA_AVAILABLE, reason="pandas-ta not available")
class TestQuantumMomentumIndicators:
    """Test quantum momentum indicator functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.indicators = TechnicalIndicators()
    
    def generate_sample_candles_with_momentum(self, count: int = 100, momentum_type: str = "bullish") -> list[PriceCandle]:
        """Generate sample candles with specific momentum patterns"""
        candles = []
        base_price = 100.0
        
        for i in range(count):
            timestamp = datetime.now() - timedelta(hours=count - i)
            
            if momentum_type == "bullish":
                # Strong upward momentum
                price_drift = i * 0.2 + np.sin(i * 0.1) * 2  # Trend + oscillation
            elif momentum_type == "bearish":
                # Strong downward momentum  
                price_drift = -i * 0.15 - np.sin(i * 0.1) * 1.5
            else:  # sideways
                # Oscillating momentum
                price_drift = np.sin(i * 0.2) * 3
            
            # Add volatility
            import random
            volatility = random.uniform(-1.0, 1.0)
            close = max(0.1, base_price + price_drift + volatility)
            
            # Generate OHLC
            open_price = close + random.uniform(-0.5, 0.5)
            high = max(open_price, close) + random.uniform(0, 1.0)
            low = min(open_price, close) - random.uniform(0, 1.0)
            volume = 1000 + random.uniform(-200, 200)
            
            candles.append(PriceCandle(
                timestamp=timestamp,
                open=max(0.1, open_price),
                high=max(0.1, high),
                low=max(0.1, low),
                close=close,
                volume=max(1, volume)
            ))
        
        return candles
    
    def test_quantum_momentum_indicators_calculation(self):
        """Test quantum momentum indicators are calculated"""
        candles = self.generate_sample_candles_with_momentum(100, "bullish")
        df = self.indicators.create_dataframe(candles)
        df_with_indicators = self.indicators.calculate_all_indicators(df)
        
        # Check that quantum momentum indicators were added
        quantum_indicators = ["AO", "STC", "TSI", "QQE", "ELDER_BULL", "ELDER_BEAR"]
        
        for indicator in quantum_indicators:
            if indicator in df_with_indicators.columns:
                assert not df_with_indicators[indicator].isna().all(), f"{indicator} should have valid values"
    
    def test_awesome_oscillator_signal_generation(self):
        """Test Awesome Oscillator signal generation"""
        # Create test data with AO values
        dates = pd.date_range(start='2023-01-01', periods=5, freq='D')
        df = pd.DataFrame({
            'close': [100] * 5,
            'AO': [-0.5, -0.2, 0.1, 0.3, 0.2]  # Crossing zero
        }, index=dates)
        
        latest = df.iloc[-1]
        
        signal = self.indicators._generate_awesome_oscillator_signal(latest, df)
        
        assert isinstance(signal, TechnicalSignal)
        assert signal.indicator == "AO"
        assert signal.signal_type in ["BUY", "SELL", "NEUTRAL"]
        assert 0.0 <= signal.strength <= 1.0
        assert "AO" in signal.message
    
    def test_stc_signal_generation(self):
        """Test Schaff Trend Cycle signal generation"""
        latest = pd.Series({'STC': 20.0})  # Oversold
        
        signal = self.indicators._generate_stc_signal(latest)
        
        assert isinstance(signal, TechnicalSignal)
        assert signal.indicator == "STC"
        assert signal.signal_type == "BUY"  # Should be buy signal for oversold
        assert signal.strength > 0
        assert signal.threshold == 25
        assert "quantum momentum reversal" in signal.message
    
    def test_stc_signal_overbought(self):
        """Test STC overbought signal"""
        latest = pd.Series({'STC': 80.0})  # Overbought
        
        signal = self.indicators._generate_stc_signal(latest)
        
        assert signal.signal_type == "SELL"
        assert signal.threshold == 75
        assert "overbought" in signal.message
    
    def test_tsi_signal_generation(self):
        """Test True Strength Index signal generation"""
        # Test strong bullish momentum
        latest_bullish = pd.Series({'TSI': 30.0})
        signal_bullish = self.indicators._generate_tsi_signal(latest_bullish)
        
        assert signal_bullish.indicator == "TSI"
        assert signal_bullish.signal_type == "BUY"
        assert signal_bullish.strength > 0
        assert "strong bullish momentum" in signal_bullish.message
        
        # Test strong bearish momentum
        latest_bearish = pd.Series({'TSI': -30.0})
        signal_bearish = self.indicators._generate_tsi_signal(latest_bearish)
        
        assert signal_bearish.signal_type == "SELL"
        assert "strong bearish momentum" in signal_bearish.message
        
        # Test neutral
        latest_neutral = pd.Series({'TSI': 0.0})
        signal_neutral = self.indicators._generate_tsi_signal(latest_neutral)
        
        assert signal_neutral.signal_type == "NEUTRAL"
        assert signal_neutral.strength == 0.0
    
    def test_qqe_signal_generation(self):
        """Test QQE quantum momentum signal generation"""
        # Create test data with QQE crossover
        dates = pd.date_range(start='2023-01-01', periods=3, freq='D')
        df = pd.DataFrame({
            'close': [100] * 3,
            'QQE': [45.0, 48.0, 52.0]  # Crossing 50
        }, index=dates)
        
        latest = df.iloc[-1]
        
        signal = self.indicators._generate_qqe_signal(latest, df)
        
        assert isinstance(signal, TechnicalSignal)
        assert signal.indicator == "QQE"
        assert signal.signal_type == "BUY"  # Should be buy for crossing above 50
        assert "quantum momentum breakout" in signal.message
        assert signal.strength > 0
    
    def test_elder_ray_signal_generation(self):
        """Test Elder Ray quantum momentum signal generation"""
        # Test bulls dominant scenario
        latest_bulls = pd.Series({
            'ELDER_BULL': 2.5,  # Positive bull power
            'ELDER_BEAR': 1.0   # Positive bear power  
        })
        
        signal_bulls = self.indicators._generate_elder_ray_signal(latest_bulls)
        
        assert signal_bulls.indicator == "ELDER_RAY"
        assert signal_bulls.signal_type == "BUY"
        assert "Bulls dominant" in signal_bulls.message
        assert signal_bulls.value == 1.5  # bull_power - bear_power
        
        # Test bears dominant scenario
        latest_bears = pd.Series({
            'ELDER_BULL': -1.0,  # Negative bull power
            'ELDER_BEAR': -2.5   # Negative bear power
        })
        
        signal_bears = self.indicators._generate_elder_ray_signal(latest_bears)
        
        assert signal_bears.signal_type == "SELL"
        assert "Bears dominant" in signal_bears.message
        
        # Test mixed signals
        latest_mixed = pd.Series({
            'ELDER_BULL': 3.0,   # Strong bull power
            'ELDER_BEAR': -1.0   # Moderate bear power
        })
        
        signal_mixed = self.indicators._generate_elder_ray_signal(latest_mixed)
        
        assert signal_mixed.signal_type in ["BUY", "NEUTRAL"]  # Should favor bulls
    
    def test_quantum_momentum_integration(self):
        """Test quantum momentum indicators integration in full analysis"""
        candles = self.generate_sample_candles_with_momentum(100, "bullish")
        df = self.indicators.create_dataframe(candles)
        df_with_indicators = self.indicators.calculate_all_indicators(df)
        
        suite = self.indicators.generate_signals(df_with_indicators, "TEST", "1h")
        
        assert isinstance(suite, IndicatorSuite)
        
        # Should have more signals now with quantum momentum
        total_signals = len(suite.signals)
        assert total_signals >= 6  # Original + quantum momentum signals
        
        # Check for quantum momentum signals
        quantum_signals = [s for s in suite.signals if s.indicator in ["AO", "STC", "TSI", "QQE", "ELDER_RAY"]]
        assert len(quantum_signals) >= 1  # At least one quantum momentum signal should be generated
        
        # Verify signal quality
        for signal in quantum_signals:
            assert signal.strength >= 0.0
            assert signal.signal_type in ["BUY", "SELL", "NEUTRAL"]
            # Check that signal has a meaningful message related to the indicator
            assert signal.indicator in signal.message or len(signal.message) > 5


class TestWithoutPandasTA:
    """Test behavior when pandas-ta is not available"""

    @patch('libs.technical_indicators.PANDAS_TA_AVAILABLE', False)
    def test_technical_indicators_import_error(self):
        """Test TechnicalIndicators raises ImportError without pandas-ta"""
        with pytest.raises(ImportError, match="pandas-ta is required"):
            TechnicalIndicators()


class TestEdgeCases:
    """Test edge cases and error handling"""

    @pytest.mark.skipif(not PANDAS_TA_AVAILABLE, reason="pandas-ta not available")
    def test_extreme_values(self):
        """Test handling of extreme price values"""
        indicators = TechnicalIndicators()
        
        # Test with extreme RSI values
        signal_low = indicators._generate_rsi_signal(0.0)
        assert signal_low.signal_type == "BUY"
        assert signal_low.strength > 0
        
        signal_high = indicators._generate_rsi_signal(100.0)
        assert signal_high.signal_type == "SELL"
        assert signal_high.strength > 0

    @pytest.mark.skipif(not PANDAS_TA_AVAILABLE, reason="pandas-ta not available")
    def test_zero_volume_handling(self):
        """Test handling of zero volume"""
        indicators = TechnicalIndicators()
        
        latest_data = pd.Series({
            "volume": 0.0,
            "Volume_SMA": 0.0
        })
        
        signal = indicators._generate_volume_signal(latest_data)
        assert signal.indicator == "VOLUME"
        assert signal.value == 1.0  # Default ratio

    @pytest.mark.skipif(not PANDAS_TA_AVAILABLE, reason="pandas-ta not available")
    def test_missing_indicator_columns(self):
        """Test signal generation with missing indicator columns"""
        indicators = TechnicalIndicators()
        
        # Create DataFrame with minimal data
        df = pd.DataFrame({
            "close": [100.0, 101.0, 102.0],
            "volume": [1000.0, 1100.0, 1200.0]
        })
        
        # Should handle missing indicators gracefully
        suite = indicators.generate_signals(df, "TEST", "1h")
        assert isinstance(suite, IndicatorSuite)
        # May have fewer signals but should not crash


if __name__ == "__main__":
    pytest.main([__file__])