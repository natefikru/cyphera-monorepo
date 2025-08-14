"""
Tests for Technical Analysis Agent
Validates MACD calculations and signal generation
"""
import pytest
from datetime import datetime
from trading_agents.technical_agent import (
    calculate_ema,
    calculate_macd,
    PriceData,
    MACDSignal,
    TechnicalAnalysis,
)


class TestMACDCalculations:
    """Test MACD calculation functions"""

    def test_calculate_ema_basic(self):
        """Test basic EMA calculation"""
        prices = [1.0, 2.0, 3.0, 4.0, 5.0]
        period = 3
        
        ema = calculate_ema(prices, period)
        
        # Should start with SMA for first value
        assert len(ema) == 3  # 5 - 3 + 1 = 3 values
        assert ema[0] == 2.0  # SMA of first 3 values: (1+2+3)/3 = 2
        
        # Subsequent values should follow EMA formula
        multiplier = 2.0 / (period + 1)  # 0.5
        expected_second = (4.0 * multiplier) + (2.0 * (1 - multiplier))
        assert abs(ema[1] - expected_second) < 1e-10

    def test_calculate_ema_insufficient_data(self):
        """Test EMA with insufficient data"""
        prices = [1.0, 2.0]
        period = 3
        
        ema = calculate_ema(prices, period)
        
        assert ema == []

    def test_calculate_macd_basic(self):
        """Test basic MACD calculation"""
        # Generate enough price data for MACD(12,26,9)
        prices = [float(i + 1) for i in range(50)]  # 1.0 to 50.0
        
        macd_line, signal_line, histogram = calculate_macd(prices, 12, 26, 9)
        
        # Should have data
        assert len(macd_line) > 0
        assert len(signal_line) > 0
        assert len(histogram) > 0
        
        # Histogram should be MACD - Signal
        for i in range(len(histogram)):
            expected_histogram = macd_line[-(len(histogram) - i)] - signal_line[i]
            assert abs(histogram[i] - expected_histogram) < 1e-10

    def test_calculate_macd_insufficient_data(self):
        """Test MACD with insufficient data"""
        prices = [1.0, 2.0, 3.0]  # Too few for MACD(12,26,9)
        
        macd_line, signal_line, histogram = calculate_macd(prices)
        
        assert macd_line == []
        assert signal_line == []
        assert histogram == []

    def test_macd_trending_up_pattern(self):
        """Test MACD with uptrending price pattern"""
        # Create uptrending prices
        prices = [100.0 + i * 0.5 for i in range(50)]  # Gradual uptrend
        
        macd_line, signal_line, histogram = calculate_macd(prices)
        
        # In an uptrend, MACD should eventually be positive
        assert len(macd_line) > 0
        # The last MACD value should be positive in a consistent uptrend
        assert macd_line[-1] > 0

    def test_macd_trending_down_pattern(self):
        """Test MACD with downtrending price pattern"""
        # Create downtrending prices
        prices = [100.0 - i * 0.5 for i in range(50)]  # Gradual downtrend
        
        macd_line, signal_line, histogram = calculate_macd(prices)
        
        # In a downtrend, MACD should eventually be negative
        assert len(macd_line) > 0
        # The last MACD value should be negative in a consistent downtrend
        assert macd_line[-1] < 0


class TestPriceData:
    """Test PriceData dataclass"""

    def test_price_data_creation(self):
        """Test PriceData creation"""
        timestamp = datetime.now()
        price_data = PriceData(
            timestamp=timestamp,
            price=100.0,
            symbol="ETH",
            volume=1000000.0
        )
        
        assert price_data.timestamp == timestamp
        assert price_data.price == 100.0
        assert price_data.symbol == "ETH"
        assert price_data.volume == 1000000.0


class TestMACDSignal:
    """Test MACDSignal model"""

    def test_macd_signal_creation(self):
        """Test MACDSignal creation"""
        timestamp = datetime.now()
        signal = MACDSignal(
            direction="UP",
            confidence=0.75,
            reasoning="Test signal",
            macd_value=0.5,
            signal_value=0.3,
            histogram_value=0.2,
            symbol="ETH",
            timestamp=timestamp
        )
        
        assert signal.direction == "UP"
        assert signal.confidence == 0.75
        assert signal.macd_value == 0.5
        assert signal.histogram_value == 0.2

    def test_macd_signal_validation(self):
        """Test MACDSignal validation"""
        timestamp = datetime.now()
        
        # Valid directions
        for direction in ["UP", "DOWN", "NEUTRAL"]:
            signal = MACDSignal(
                direction=direction,
                confidence=0.5,
                reasoning="Test",
                macd_value=0.0,
                signal_value=0.0,
                histogram_value=0.0,
                symbol="ETH",
                timestamp=timestamp
            )
            assert signal.direction == direction


class TestTechnicalAnalysis:
    """Test TechnicalAnalysis model"""

    def test_technical_analysis_creation(self):
        """Test TechnicalAnalysis creation"""
        timestamp = datetime.now()
        macd_signal = MACDSignal(
            direction="UP",
            confidence=0.75,
            reasoning="Test signal",
            macd_value=0.5,
            signal_value=0.3,
            histogram_value=0.2,
            symbol="ETH",
            timestamp=timestamp
        )
        
        analysis = TechnicalAnalysis(
            signal=macd_signal,
            market_conditions="trending",
            analysis_confidence=0.8,
            reasoning="Strong uptrend detected"
        )
        
        assert analysis.signal == macd_signal
        assert analysis.market_conditions == "trending"
        assert analysis.analysis_confidence == 0.8

    def test_technical_analysis_no_signal(self):
        """Test TechnicalAnalysis with no signal"""
        analysis = TechnicalAnalysis(
            signal=None,
            market_conditions="sideways",
            analysis_confidence=0.3,
            reasoning="No clear trend"
        )
        
        assert analysis.signal is None
        assert analysis.market_conditions == "sideways"


class TestMACDSignalGeneration:
    """Test MACD signal generation logic"""

    def generate_test_price_data(self, pattern: str, length: int = 50) -> list[PriceData]:
        """Generate test price data with different patterns"""
        prices = []
        base_price = 100.0
        
        for i in range(length):
            timestamp = datetime.now()
            
            if pattern == "uptrend":
                price = base_price + i * 0.5  # Steady uptrend
            elif pattern == "downtrend":
                price = base_price - i * 0.5  # Steady downtrend
            elif pattern == "sideways":
                price = base_price + (i % 4 - 2) * 0.1  # Oscillating
            elif pattern == "volatile":
                price = base_price + ((-1) ** i) * (i % 10)  # High volatility
            else:
                price = base_price
            
            prices.append(PriceData(
                timestamp=timestamp,
                price=max(0.1, price),  # Ensure positive prices
                symbol="TEST",
                volume=100000.0
            ))
        
        return prices

    def test_uptrend_pattern_detection(self):
        """Test detection of uptrend patterns"""
        price_data = self.generate_test_price_data("uptrend", 50)
        
        # Extract prices for MACD calculation
        prices = [p.price for p in price_data]
        macd_line, signal_line, histogram = calculate_macd(prices)
        
        # In a strong uptrend, MACD should eventually cross above signal
        assert len(histogram) > 0
        # The MACD line should be generally positive for uptrend
        has_positive_macd = any(m > 0 for m in macd_line[-10:])  # Check last 10 values
        assert has_positive_macd  # More reliable than histogram for gradual trends

    def test_downtrend_pattern_detection(self):
        """Test detection of downtrend patterns"""
        price_data = self.generate_test_price_data("downtrend", 50)
        
        # Extract prices for MACD calculation
        prices = [p.price for p in price_data]
        macd_line, signal_line, histogram = calculate_macd(prices)
        
        # In a strong downtrend, MACD should eventually cross below signal
        assert len(histogram) > 0
        # The MACD line should be generally negative for downtrend
        has_negative_macd = any(m < 0 for m in macd_line[-10:])  # Check last 10 values
        assert has_negative_macd  # More reliable than histogram for gradual trends

    def test_sideways_pattern_detection(self):
        """Test detection of sideways patterns"""
        price_data = self.generate_test_price_data("sideways", 50)
        
        # Extract prices for MACD calculation
        prices = [p.price for p in price_data]
        macd_line, signal_line, histogram = calculate_macd(prices)
        
        # In sideways markets, MACD values should be relatively small
        assert len(macd_line) > 0
        avg_macd = sum(abs(m) for m in macd_line[-10:]) / 10  # Average of last 10
        assert avg_macd < 2.0  # Should be relatively small for sideways movement


if __name__ == "__main__":
    pytest.main([__file__])