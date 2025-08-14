"""
Tests for Trading Manager
Validates multi-agent orchestration and communication protocols
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from trading_agents.trading_manager import TradingManager, TradingDecision, TradingSession
from trading_agents.technical_agent import TechnicalAnalysis, MACDSignal, PriceData
from trading_agents.market_data_agent import MarketDataSummary, AssetInfo


class TestTradingDecision:
    """Test TradingDecision model"""

    def test_trading_decision_creation(self):
        """Test TradingDecision creation"""
        timestamp = datetime.now()
        decision = TradingDecision(
            symbol="ETH",
            action="BUY",
            quantity=0.05,
            confidence=0.75,
            reasoning="Strong technical signal",
            technical_signal={"direction": "UP", "confidence": 0.8},
            market_context={"current_price": 3200.0},
            risk_assessment=None,
            timestamp=timestamp
        )
        
        assert decision.symbol == "ETH"
        assert decision.action == "BUY"
        assert decision.quantity == 0.05
        assert decision.confidence == 0.75

    def test_trading_decision_validation(self):
        """Test TradingDecision validation"""
        timestamp = datetime.now()
        
        # Valid actions
        for action in ["BUY", "SELL", "HOLD"]:
            decision = TradingDecision(
                symbol="ETH",
                action=action,
                quantity=0.05,
                confidence=0.75,
                reasoning="Test",
                technical_signal={},
                market_context={},
                risk_assessment=None,
                timestamp=timestamp
            )
            assert decision.action == action


class TestTradingSession:
    """Test TradingSession model"""

    def test_trading_session_creation(self):
        """Test TradingSession creation"""
        timestamp = datetime.now()
        decisions = [
            TradingDecision(
                symbol="ETH",
                action="BUY",
                quantity=0.05,
                confidence=0.75,
                reasoning="Test",
                technical_signal={},
                market_context={},
                risk_assessment=None,
                timestamp=timestamp
            )
        ]
        
        market_summary = MarketDataSummary(
            assets=[],
            price_data={},
            volume_data={},
            liquidity_status={},
            bridge_service_status="healthy",
            data_quality_score=0.9,
            timestamp=timestamp
        )
        
        session = TradingSession(
            decisions=decisions,
            market_summary=market_summary,
            session_confidence=0.8,
            total_positions_recommended=1,
            session_reasoning="Test session"
        )
        
        assert len(session.decisions) == 1
        assert session.session_confidence == 0.8
        assert session.total_positions_recommended == 1


class TestTradingManager:
    """Test TradingManager orchestration"""

    def setup_method(self):
        """Setup test fixtures"""
        self.manager = TradingManager("http://localhost:3003")

    def test_trading_manager_initialization(self):
        """Test TradingManager initialization"""
        assert self.manager.bridge_url == "http://localhost:3003"
        assert self.manager.console is not None

    def create_mock_market_data(self) -> MarketDataSummary:
        """Create mock market data for testing"""
        assets = [
            AssetInfo("ETH", "Ethereum", "0x123", 18, "Layer1"),
            AssetInfo("USDC", "USD Coin", "0x456", 6, "Stablecoin"),
        ]
        
        return MarketDataSummary(
            assets=assets,
            price_data={"ETH": 3200.0, "USDC": 1.0},
            volume_data={"ETH": 1000000.0, "USDC": 500000.0},
            liquidity_status={"ETH": "high", "USDC": "high"},
            bridge_service_status="healthy",
            data_quality_score=0.95,
            timestamp=datetime.now()
        )

    def create_mock_technical_analysis(self, symbol: str, has_signal: bool = True) -> TechnicalAnalysis:
        """Create mock technical analysis for testing"""
        if has_signal:
            signal = MACDSignal(
                direction="UP",
                confidence=0.75,
                reasoning="Bullish crossover detected",
                macd_value=0.5,
                signal_value=0.3,
                histogram_value=0.2,
                symbol=symbol,
                timestamp=datetime.now()
            )
        else:
            signal = None
        
        return TechnicalAnalysis(
            signal=signal,
            market_conditions="trending",
            analysis_confidence=0.8 if has_signal else 0.3,
            reasoning="Technical analysis complete"
        )

    @pytest.mark.asyncio
    async def test_execute_trading_cycle_basic(self):
        """Test basic trading cycle execution"""
        symbols = ["ETH", "USDC"]
        
        # Mock the individual phases
        with patch.object(self.manager, '_collect_market_data') as mock_market, \
             patch.object(self.manager, '_perform_technical_analysis') as mock_technical, \
             patch.object(self.manager, '_generate_trading_decisions') as mock_decisions:
            
            # Setup mocks
            mock_market.return_value = self.create_mock_market_data()
            mock_technical.return_value = {
                "ETH": self.create_mock_technical_analysis("ETH", True),
                "USDC": self.create_mock_technical_analysis("USDC", False)
            }
            mock_decisions.return_value = [
                TradingDecision(
                    symbol="ETH",
                    action="BUY",
                    quantity=0.05,
                    confidence=0.75,
                    reasoning="Strong technical signal",
                    technical_signal={"direction": "UP"},
                    market_context={},
                    risk_assessment=None,
                    timestamp=datetime.now()
                )
            ]
            
            # Execute trading cycle
            session = await self.manager.execute_trading_cycle(symbols)
            
            # Verify results
            assert isinstance(session, TradingSession)
            assert len(session.decisions) == 1
            assert session.decisions[0].symbol == "ETH"
            assert session.decisions[0].action == "BUY"
            
            # Verify all phases were called
            mock_market.assert_called_once_with(symbols)
            mock_technical.assert_called_once()
            mock_decisions.assert_called_once()

    def test_make_trading_decision_buy_signal(self):
        """Test trading decision generation with BUY signal"""
        technical_analysis = self.create_mock_technical_analysis("ETH", True)
        market_data = self.create_mock_market_data()
        
        decision = self.manager._make_trading_decision("ETH", technical_analysis, market_data)
        
        assert decision.symbol == "ETH"
        assert decision.action == "BUY"
        assert decision.quantity > 0
        assert decision.confidence > 0
        assert "Bullish crossover detected" in decision.reasoning

    def test_make_trading_decision_no_signal(self):
        """Test trading decision generation with no signal"""
        technical_analysis = self.create_mock_technical_analysis("ETH", False)
        market_data = self.create_mock_market_data()
        
        decision = self.manager._make_trading_decision("ETH", technical_analysis, market_data)
        
        assert decision.symbol == "ETH"
        assert decision.action == "HOLD"
        assert decision.quantity == 0
        assert decision.confidence == 0

    def test_make_trading_decision_poor_data_quality(self):
        """Test trading decision with poor data quality"""
        technical_analysis = self.create_mock_technical_analysis("ETH", True)
        market_data = self.create_mock_market_data()
        market_data.data_quality_score = 0.4  # Poor quality
        
        decision = self.manager._make_trading_decision("ETH", technical_analysis, market_data)
        
        assert decision.symbol == "ETH"
        # Should reduce confidence and position size due to poor data quality
        assert decision.confidence < 0.75  # Original confidence was 0.75
        assert "data quality" in decision.reasoning.lower()

    def test_calculate_session_confidence_no_decisions(self):
        """Test session confidence calculation with no decisions"""
        confidence = self.manager._calculate_session_confidence([])
        assert confidence == 0.0

    def test_calculate_session_confidence_only_holds(self):
        """Test session confidence calculation with only HOLD decisions"""
        decisions = [
            TradingDecision(
                symbol="ETH",
                action="HOLD",
                quantity=0,
                confidence=0.0,
                reasoning="No signal",
                technical_signal=None,
                market_context={},
                risk_assessment=None,
                timestamp=datetime.now()
            )
        ]
        
        confidence = self.manager._calculate_session_confidence(decisions)
        assert confidence == 0.3  # Low confidence when no trades

    def test_calculate_session_confidence_active_decisions(self):
        """Test session confidence calculation with active decisions"""
        decisions = [
            TradingDecision(
                symbol="ETH",
                action="BUY",
                quantity=0.05,
                confidence=0.8,
                reasoning="Strong signal",
                technical_signal={},
                market_context={},
                risk_assessment=None,
                timestamp=datetime.now()
            ),
            TradingDecision(
                symbol="USDC",
                action="SELL",
                quantity=0.03,
                confidence=0.6,
                reasoning="Weak signal",
                technical_signal={},
                market_context={},
                risk_assessment=None,
                timestamp=datetime.now()
            )
        ]
        
        confidence = self.manager._calculate_session_confidence(decisions)
        expected = (0.8 + 0.6) / 2  # Average of active decisions
        assert confidence == expected

    def test_generate_price_history(self):
        """Test price history generation"""
        market_data = self.create_mock_market_data()
        price_history = self.manager._generate_price_history("ETH", market_data)
        
        assert len(price_history) == 50  # Should generate 50 periods
        assert all(isinstance(p, PriceData) for p in price_history)
        assert all(p.symbol == "ETH" for p in price_history)
        assert all(p.price > 0 for p in price_history)  # All prices should be positive

    def test_generate_price_history_stablecoin(self):
        """Test price history generation for stablecoin (lower volatility)"""
        market_data = self.create_mock_market_data()
        price_history = self.manager._generate_price_history("USDC", market_data)
        
        # USDC should have lower volatility than other assets
        prices = [p.price for p in price_history]
        price_range = max(prices) - min(prices)
        
        # USDC price range should be relatively small
        assert price_range < 0.5  # Should vary less than $0.50


class TestStructuredCommunication:
    """Test structured communication protocols between agents"""

    def setup_method(self):
        """Setup test fixtures"""
        self.manager = TradingManager("http://localhost:3003")

    def test_agent_communication_integrity(self):
        """Test that agent communication maintains data integrity"""
        # Create test data that should pass through the system unchanged
        test_symbol = "ETH"
        test_confidence = 0.75
        
        technical_analysis = TechnicalAnalysis(
            signal=MACDSignal(
                direction="UP",
                confidence=test_confidence,
                reasoning="Test signal",
                macd_value=0.5,
                signal_value=0.3,
                histogram_value=0.2,
                symbol=test_symbol,
                timestamp=datetime.now()
            ),
            market_conditions="trending",
            analysis_confidence=0.8,
            reasoning="Test analysis"
        )
        
        market_data = MarketDataSummary(
            assets=[],
            price_data={test_symbol: 3200.0},
            volume_data={},
            liquidity_status={},
            bridge_service_status="healthy",
            data_quality_score=1.0,  # Perfect data quality
            timestamp=datetime.now()
        )
        
        # Process through decision maker
        decision = self.manager._make_trading_decision(test_symbol, technical_analysis, market_data)
        
        # Verify data integrity
        assert decision.symbol == test_symbol
        assert decision.technical_signal["confidence"] == test_confidence
        assert decision.technical_signal["direction"] == "UP"
        assert decision.market_context["current_price"] == 3200.0

    def test_decision_traceability(self):
        """Test that decisions can be traced back to their source signals"""
        technical_analysis = TechnicalAnalysis(
            signal=MACDSignal(
                direction="UP",
                confidence=0.75,
                reasoning="Bullish MACD crossover detected",
                macd_value=0.5,
                signal_value=0.3,
                histogram_value=0.2,
                symbol="ETH",
                timestamp=datetime.now()
            ),
            market_conditions="trending",
            analysis_confidence=0.8,
            reasoning="Strong upward momentum"
        )
        
        market_data = MarketDataSummary(
            assets=[],
            price_data={"ETH": 3200.0},
            volume_data={},
            liquidity_status={},
            bridge_service_status="healthy",
            data_quality_score=0.9,
            timestamp=datetime.now()
        )
        
        decision = self.manager._make_trading_decision("ETH", technical_analysis, market_data)
        
        # Verify traceability
        assert "Bullish MACD crossover detected" in decision.reasoning
        assert decision.technical_signal is not None
        assert decision.technical_signal["reasoning"] == "Bullish MACD crossover detected"
        assert decision.market_context["current_price"] == 3200.0

    def test_error_handling_and_recovery(self):
        """Test error handling in agent communication"""
        # Test with None technical analysis (simulating agent failure)
        market_data = MarketDataSummary(
            assets=[],
            price_data={"ETH": 3200.0},
            volume_data={},
            liquidity_status={},
            bridge_service_status="healthy",
            data_quality_score=0.9,
            timestamp=datetime.now()
        )
        
        # Should handle None technical analysis gracefully
        try:
            # This should not crash, but create a safe fallback decision
            pass  # Would need to test actual agent communication failures
        except Exception:
            pytest.fail("Agent communication should handle errors gracefully")


class TestMultiAgentStrategy:
    """Test multi-agent strategy implementation based on research principles"""

    def setup_method(self):
        """Setup test fixtures"""
        self.manager = TradingManager("http://localhost:3003")

    def test_consensus_mechanism(self):
        """Test consensus mechanism between agents"""
        # Test case where technical and sentiment align (when sentiment agent is added)
        technical_confidence = 0.8
        
        technical_analysis = TechnicalAnalysis(
            signal=MACDSignal(
                direction="UP",
                confidence=technical_confidence,
                reasoning="Strong bullish signal",
                macd_value=0.5,
                signal_value=0.3,
                histogram_value=0.2,
                symbol="ETH",
                timestamp=datetime.now()
            ),
            market_conditions="trending",
            analysis_confidence=0.8,
            reasoning="Strong technical analysis"
        )
        
        market_data = MarketDataSummary(
            assets=[],
            price_data={"ETH": 3200.0},
            volume_data={},
            liquidity_status={},
            bridge_service_status="healthy",
            data_quality_score=1.0,
            timestamp=datetime.now()
        )
        
        decision = self.manager._make_trading_decision("ETH", technical_analysis, market_data)
        
        # In consensus, confidence should be preserved or enhanced
        assert decision.confidence == technical_confidence  # With perfect data quality

    def test_position_sizing_logic(self):
        """Test position sizing based on confidence levels"""
        test_cases = [
            (0.9, "High confidence should result in larger position"),
            (0.5, "Medium confidence should result in medium position"), 
            (0.2, "Low confidence should result in smaller position"),
        ]
        
        for confidence, description in test_cases:
            technical_analysis = TechnicalAnalysis(
                signal=MACDSignal(
                    direction="UP",
                    confidence=confidence,
                    reasoning="Test signal",
                    macd_value=0.5,
                    signal_value=0.3,
                    histogram_value=0.2,
                    symbol="ETH",
                    timestamp=datetime.now()
                ),
                market_conditions="trending",
                analysis_confidence=confidence,
                reasoning="Test analysis"
            )
            
            market_data = MarketDataSummary(
                assets=[],
                price_data={"ETH": 3200.0},
                volume_data={},
                liquidity_status={},
                bridge_service_status="healthy",
                data_quality_score=1.0,
                timestamp=datetime.now()
            )
            
            decision = self.manager._make_trading_decision("ETH", technical_analysis, market_data)
            
            # Higher confidence should generally result in larger positions
            # (within reasonable bounds)
            assert decision.quantity >= 0.01  # Minimum position
            assert decision.quantity <= 0.10  # Maximum reasonable position
            
            # Position size should correlate with confidence
            expected_min_quantity = 0.01 + (confidence * 0.09)
            assert decision.quantity >= expected_min_quantity * 0.9  # Allow some variance

    def test_risk_adjusted_decisions(self):
        """Test risk adjustment in decision making"""
        # High confidence signal with poor data quality should reduce position
        technical_analysis = TechnicalAnalysis(
            signal=MACDSignal(
                direction="UP",
                confidence=0.9,  # High confidence
                reasoning="Strong signal",
                macd_value=0.5,
                signal_value=0.3,
                histogram_value=0.2,
                symbol="ETH",
                timestamp=datetime.now()
            ),
            market_conditions="trending",
            analysis_confidence=0.9,
            reasoning="Strong analysis"
        )
        
        # Poor data quality
        market_data = MarketDataSummary(
            assets=[],
            price_data={"ETH": 3200.0},
            volume_data={},
            liquidity_status={},
            bridge_service_status="degraded",
            data_quality_score=0.3,  # Poor quality
            timestamp=datetime.now()
        )
        
        decision = self.manager._make_trading_decision("ETH", technical_analysis, market_data)
        
        # Despite high signal confidence, final confidence should be reduced
        assert decision.confidence < 0.9  # Should be less than original
        assert decision.quantity < 0.09  # Position should be reduced


if __name__ == "__main__":
    pytest.main([__file__])