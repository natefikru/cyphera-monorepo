"""
Tests for Portfolio Manager Agent
Validates portfolio allocation, rebalancing, and integration with other agents
"""
import pytest
from datetime import datetime
from trading_agents.portfolio_manager import (
    PortfolioAllocation,
    PortfolioUpdate,
    PortfolioManagerAgent,
    manage_portfolio,
)
from trading_agents.risk_agent import PortfolioRisk, PositionRisk
from trading_agents.sentiment_agent import MarketSentiment, SentimentData
from trading_agents.technical_agent import TechnicalAnalysis, MACDSignal


class TestPortfolioAllocation:
    """Test PortfolioAllocation model"""

    def test_portfolio_allocation_creation(self):
        """Test PortfolioAllocation creation"""
        allocation = PortfolioAllocation(
            symbol="ETH",
            target_weight=0.3,
            current_weight=0.25,
            rebalance_amount=0.05,
            reasoning="Technical signals positive",
            confidence=0.8,
        )

        assert allocation.symbol == "ETH"
        assert allocation.target_weight == 0.3
        assert allocation.current_weight == 0.25
        assert allocation.rebalance_amount == 0.05
        assert allocation.confidence == 0.8


class TestPortfolioUpdate:
    """Test PortfolioUpdate model"""

    def test_portfolio_update_creation(self):
        """Test PortfolioUpdate creation"""
        allocations = [
            PortfolioAllocation(
                symbol="ETH",
                target_weight=0.3,
                current_weight=0.25,
                rebalance_amount=0.05,
                reasoning="Increase exposure",
                confidence=0.8,
            )
        ]

        update = PortfolioUpdate(
            allocations=allocations,
            total_confidence=0.8,
            rebalance_threshold=0.05,
            cash_allocation=0.1,
            portfolio_health_score=0.75,
            recommendations=["Rebalance ETH position"],
            reasoning="Optimizing based on technical signals",
            timestamp=datetime.now(),
        )

        assert len(update.allocations) == 1
        assert update.total_confidence == 0.8
        assert update.portfolio_health_score == 0.75


class TestPortfolioManagerAgent:
    """Test PortfolioManagerAgent functionality"""

    def setup_method(self):
        """Setup test fixtures"""
        self.manager = PortfolioManagerAgent()

    def create_sample_technical_analysis(self, symbol: str, direction: str, confidence: float) -> TechnicalAnalysis:
        """Create sample technical analysis"""
        signal = MACDSignal(
            direction=direction,
            confidence=confidence,
            reasoning=f"MACD signal for {symbol}",
            macd_value=0.1,
            signal_value=0.05,
            histogram_value=0.05,
            symbol=symbol,
            timestamp=datetime.now(),
        )

        return TechnicalAnalysis(
            signal=signal,
            market_conditions="trending",
            analysis_confidence=confidence,
            reasoning="Strong technical signals detected",
        )

    def create_sample_sentiment_analysis(self, symbol: str, sentiment: float, confidence: float) -> MarketSentiment:
        """Create sample sentiment analysis"""
        return MarketSentiment(
            symbol=symbol,
            overall_sentiment=sentiment,
            confidence=confidence,
            sentiment_sources=[
                SentimentData("news", sentiment, confidence, "Sample news sentiment", datetime.now())
            ],
            trend="bullish" if sentiment > 0 else "bearish",
            reasoning="Sample sentiment analysis",
            timestamp=datetime.now(),
        )

    def create_sample_position_risk(self, symbol: str, risk_score: float) -> PositionRisk:
        """Create sample position risk"""
        return PositionRisk(
            symbol=symbol,
            position_size=0.1,
            max_loss=0.02,
            stop_loss_price=3000.0,
            risk_score=risk_score,
            risk_factors=["Sample risk factor"],
            reasoning="Sample risk assessment",
        )

    def create_sample_portfolio_risk(self) -> PortfolioRisk:
        """Create sample portfolio risk"""
        return PortfolioRisk(
            total_risk_score=0.4,
            portfolio_var=0.02,
            max_drawdown_estimate=0.15,
            correlation_risk=0.3,
            liquidity_risk=0.2,
            concentration_risk=0.4,
            recommended_max_position=0.1,
            risk_factors=["Moderate portfolio risk"],
            recommendations=["Maintain current risk levels"],
            timestamp=datetime.now(),
        )

    def test_portfolio_manager_initialization(self):
        """Test PortfolioManagerAgent initialization"""
        assert self.manager.target_cash_allocation == 0.1
        assert self.manager.rebalance_threshold == 0.05
        assert self.manager.max_position_size == 0.3
        assert len(self.manager.asset_universe) == 4
        assert "ETH" in self.manager.asset_universe

    def test_calculate_base_targets(self):
        """Test base target calculation"""
        technical_analyses = {
            "ETH": self.create_sample_technical_analysis("ETH", "UP", 0.8),
            "USDC": self.create_sample_technical_analysis("USDC", "NEUTRAL", 0.3),
        }

        sentiment_analyses = {
            "ETH": self.create_sample_sentiment_analysis("ETH", 0.5, 0.7),
            "USDC": self.create_sample_sentiment_analysis("USDC", 0.0, 0.5),
        }

        risk_assessments = {
            "ETH": self.create_sample_position_risk("ETH", 0.3),
            "USDC": self.create_sample_position_risk("USDC", 0.1),
        }

        targets = self.manager._calculate_base_targets(
            technical_analyses, sentiment_analyses, risk_assessments
        )

        assert "ETH" in targets
        assert "USDC" in targets
        assert targets["ETH"] > targets["USDC"]  # ETH should have higher target
        assert all(0 <= weight <= 1 for weight in targets.values())

    def test_apply_risk_constraints(self):
        """Test risk constraint application"""
        base_targets = {"ETH": 0.4, "USDC": 0.3, "PRIME": 0.2, "BTC": 0.1}
        portfolio_risk = self.create_sample_portfolio_risk()
        current_portfolio = {"ETH": 0.3, "USDC": 0.2, "PRIME": 0.1, "BTC": 0.05}

        constrained = self.manager._apply_risk_constraints(
            base_targets, portfolio_risk, current_portfolio
        )

        # Should respect max position size
        assert all(weight <= self.manager.max_position_size for weight in constrained.values())
        assert "ETH" in constrained
        assert "USDC" in constrained

    def test_normalize_with_cash(self):
        """Test cash allocation normalization"""
        targets = {"ETH": 0.5, "USDC": 0.3, "PRIME": 0.2}  # Total = 1.0

        normalized = self.manager._normalize_with_cash(targets)

        total_normalized = sum(normalized.values())
        expected_total = 1.0 - self.manager.target_cash_allocation
        assert abs(total_normalized - expected_total) < 0.01

    def test_calculate_portfolio_allocation_basic(self):
        """Test basic portfolio allocation calculation"""
        current_portfolio = {"ETH": 0.4, "USDC": 0.3, "PRIME": 0.2}

        technical_analyses = {
            "ETH": self.create_sample_technical_analysis("ETH", "UP", 0.8),
            "USDC": self.create_sample_technical_analysis("USDC", "NEUTRAL", 0.3),
            "PRIME": self.create_sample_technical_analysis("PRIME", "DOWN", 0.6),
        }

        sentiment_analyses = {
            "ETH": self.create_sample_sentiment_analysis("ETH", 0.5, 0.7),
            "USDC": self.create_sample_sentiment_analysis("USDC", 0.0, 0.5),
            "PRIME": self.create_sample_sentiment_analysis("PRIME", -0.3, 0.6),
        }

        risk_assessments = {
            "ETH": self.create_sample_position_risk("ETH", 0.3),
            "USDC": self.create_sample_position_risk("USDC", 0.1),
            "PRIME": self.create_sample_position_risk("PRIME", 0.5),
        }

        portfolio_risk = self.create_sample_portfolio_risk()

        update = self.manager.calculate_portfolio_allocation(
            current_portfolio, technical_analyses, sentiment_analyses, risk_assessments, portfolio_risk
        )

        assert isinstance(update, PortfolioUpdate)
        assert len(update.allocations) > 0
        assert 0.0 <= update.total_confidence <= 1.0
        assert 0.0 <= update.portfolio_health_score <= 1.0
        assert len(update.recommendations) > 0

    def test_calculate_portfolio_allocation_empty_portfolio(self):
        """Test portfolio allocation with empty current portfolio"""
        current_portfolio = {}

        technical_analyses = {
            "ETH": self.create_sample_technical_analysis("ETH", "UP", 0.8),
        }

        sentiment_analyses = {
            "ETH": self.create_sample_sentiment_analysis("ETH", 0.5, 0.7),
        }

        risk_assessments = {
            "ETH": self.create_sample_position_risk("ETH", 0.3),
        }

        portfolio_risk = self.create_sample_portfolio_risk()

        update = self.manager.calculate_portfolio_allocation(
            current_portfolio, technical_analyses, sentiment_analyses, risk_assessments, portfolio_risk
        )

        assert isinstance(update, PortfolioUpdate)
        # Should recommend new positions
        eth_allocation = next((a for a in update.allocations if a.symbol == "ETH"), None)
        assert eth_allocation is not None
        assert eth_allocation.target_weight > 0

    def test_high_concentration_risk_scenario(self):
        """Test portfolio allocation with high concentration risk"""
        current_portfolio = {"ETH": 0.8, "USDC": 0.1, "PRIME": 0.1}

        technical_analyses = {
            "ETH": self.create_sample_technical_analysis("ETH", "UP", 0.8),
            "USDC": self.create_sample_technical_analysis("USDC", "UP", 0.6),
        }

        sentiment_analyses = {
            "ETH": self.create_sample_sentiment_analysis("ETH", 0.5, 0.7),
            "USDC": self.create_sample_sentiment_analysis("USDC", 0.3, 0.6),
        }

        risk_assessments = {
            "ETH": self.create_sample_position_risk("ETH", 0.3),
            "USDC": self.create_sample_position_risk("USDC", 0.1),
        }

        # High concentration risk portfolio
        portfolio_risk = PortfolioRisk(
            total_risk_score=0.7,
            portfolio_var=0.04,
            max_drawdown_estimate=0.25,
            correlation_risk=0.3,
            liquidity_risk=0.2,
            concentration_risk=0.8,  # High concentration
            recommended_max_position=0.05,
            risk_factors=["High portfolio concentration"],
            recommendations=["Reduce position concentration"],
            timestamp=datetime.now(),
        )

        update = self.manager.calculate_portfolio_allocation(
            current_portfolio, technical_analyses, sentiment_analyses, risk_assessments, portfolio_risk
        )

        # Should recommend reducing ETH concentration
        eth_allocation = next((a for a in update.allocations if a.symbol == "ETH"), None)
        assert eth_allocation is not None
        assert eth_allocation.target_weight < current_portfolio["ETH"]

        # Should mention concentration in recommendations
        concentration_mentioned = any(
            "concentration" in rec.lower() for rec in update.recommendations
        )
        assert concentration_mentioned

    def test_calculate_allocation_confidence(self):
        """Test allocation confidence calculation"""
        technical_analyses = {
            "ETH": self.create_sample_technical_analysis("ETH", "UP", 0.8),
        }

        sentiment_analyses = {
            "ETH": self.create_sample_sentiment_analysis("ETH", 0.5, 0.7),
        }

        confidence = self.manager._calculate_allocation_confidence(
            "ETH", technical_analyses, sentiment_analyses, 0.1
        )

        assert 0.0 <= confidence <= 1.0
        assert confidence > 0.5  # Should be reasonably confident with good signals

        # Test with no signals
        confidence_no_signals = self.manager._calculate_allocation_confidence(
            "UNKNOWN", {}, {}, 0.1
        )
        assert confidence_no_signals < confidence

    def test_generate_portfolio_recommendations(self):
        """Test portfolio recommendation generation"""
        allocations = [
            PortfolioAllocation(
                symbol="ETH",
                target_weight=0.3,
                current_weight=0.4,
                rebalance_amount=-0.1,  # Large rebalance
                reasoning="Reduce exposure",
                confidence=0.8,
            ),
            PortfolioAllocation(
                symbol="USDC",
                target_weight=0.3,
                current_weight=0.25,
                rebalance_amount=0.05,  # Small rebalance
                reasoning="Slight increase",
                confidence=0.6,
            ),
        ]

        portfolio_risk = self.create_sample_portfolio_risk()
        current_portfolio = {"ETH": 0.4, "USDC": 0.25, "PRIME": 0.15}

        recommendations = self.manager._generate_portfolio_recommendations(
            allocations, portfolio_risk, current_portfolio
        )

        assert len(recommendations) > 0
        assert any("rebalance" in rec.lower() for rec in recommendations)

    def test_calculate_portfolio_health(self):
        """Test portfolio health score calculation"""
        allocations = [
            PortfolioAllocation(
                symbol="ETH", target_weight=0.25, current_weight=0.3, 
                rebalance_amount=-0.05, reasoning="Reduce", confidence=0.8
            ),
            PortfolioAllocation(
                symbol="USDC", target_weight=0.25, current_weight=0.2, 
                rebalance_amount=0.05, reasoning="Increase", confidence=0.7
            ),
            PortfolioAllocation(
                symbol="PRIME", target_weight=0.25, current_weight=0.25, 
                rebalance_amount=0.0, reasoning="Hold", confidence=0.6
            ),
            PortfolioAllocation(
                symbol="BTC", target_weight=0.15, current_weight=0.1, 
                rebalance_amount=0.05, reasoning="Increase", confidence=0.5
            ),
        ]

        portfolio_risk = self.create_sample_portfolio_risk()

        technical_analyses = {
            "ETH": self.create_sample_technical_analysis("ETH", "UP", 0.8),
            "USDC": self.create_sample_technical_analysis("USDC", "NEUTRAL", 0.5),
        }

        sentiment_analyses = {
            "ETH": self.create_sample_sentiment_analysis("ETH", 0.5, 0.7),
            "USDC": self.create_sample_sentiment_analysis("USDC", 0.0, 0.5),
        }

        health_score = self.manager._calculate_portfolio_health(
            allocations, portfolio_risk, technical_analyses, sentiment_analyses
        )

        assert 0.0 <= health_score <= 1.0

    def test_calculate_total_confidence(self):
        """Test total confidence calculation"""
        allocations = [
            PortfolioAllocation(
                symbol="ETH", target_weight=0.3, current_weight=0.25, 
                rebalance_amount=0.05, reasoning="Increase", confidence=0.8
            ),
            PortfolioAllocation(
                symbol="USDC", target_weight=0.3, current_weight=0.35, 
                rebalance_amount=-0.05, reasoning="Decrease", confidence=0.6
            ),
            PortfolioAllocation(
                symbol="PRIME", target_weight=0.2, current_weight=0.2, 
                rebalance_amount=0.0, reasoning="Hold", confidence=0.7
            ),
        ]

        confidence = self.manager._calculate_total_confidence(allocations)
        assert 0.0 <= confidence <= 1.0

        # Test with no rebalances
        no_rebalance_allocations = [
            PortfolioAllocation(
                symbol="ETH", target_weight=0.3, current_weight=0.3, 
                rebalance_amount=0.0, reasoning="Hold", confidence=0.8
            ),
        ]
        no_rebalance_confidence = self.manager._calculate_total_confidence(no_rebalance_allocations)
        assert no_rebalance_confidence == 0.8  # High confidence in no-change

    def test_asset_universe_constraints(self):
        """Test asset universe and constraint handling"""
        # Test with assets not in universe
        current_portfolio = {"ETH": 0.5, "UNKNOWN_ASSET": 0.3, "USDC": 0.2}

        technical_analyses = {
            "ETH": self.create_sample_technical_analysis("ETH", "UP", 0.8),
        }

        sentiment_analyses = {
            "ETH": self.create_sample_sentiment_analysis("ETH", 0.5, 0.7),
        }

        risk_assessments = {
            "ETH": self.create_sample_position_risk("ETH", 0.3),
        }

        portfolio_risk = self.create_sample_portfolio_risk()

        update = self.manager.calculate_portfolio_allocation(
            current_portfolio, technical_analyses, sentiment_analyses, risk_assessments, portfolio_risk
        )

        # Should handle unknown assets gracefully
        assert isinstance(update, PortfolioUpdate)
        unknown_allocation = next(
            (a for a in update.allocations if a.symbol == "UNKNOWN_ASSET"), None
        )
        if unknown_allocation:
            # Unknown asset should get minimal or zero allocation
            assert unknown_allocation.target_weight <= self.manager.min_position_size

    def test_minimum_diversification(self):
        """Test minimum diversification enforcement"""
        current_portfolio = {"ETH": 1.0}  # Fully concentrated

        technical_analyses = {
            "ETH": self.create_sample_technical_analysis("ETH", "UP", 0.8),
            "USDC": self.create_sample_technical_analysis("USDC", "NEUTRAL", 0.3),
        }

        sentiment_analyses = {
            "ETH": self.create_sample_sentiment_analysis("ETH", 0.5, 0.7),
            "USDC": self.create_sample_sentiment_analysis("USDC", 0.0, 0.5),
        }

        risk_assessments = {
            "ETH": self.create_sample_position_risk("ETH", 0.3),
            "USDC": self.create_sample_position_risk("USDC", 0.1),
        }

        portfolio_risk = self.create_sample_portfolio_risk()

        update = self.manager.calculate_portfolio_allocation(
            current_portfolio, technical_analyses, sentiment_analyses, risk_assessments, portfolio_risk
        )

        # Should enforce minimum diversification
        active_positions = sum(1 for a in update.allocations if a.target_weight > 0)
        assert active_positions >= 2


class TestPortfolioManagerTool:
    """Test portfolio manager tool function"""

    def create_sample_data(self):
        """Create sample data for testing"""
        current_portfolio = {"ETH": 0.4, "USDC": 0.3, "PRIME": 0.2}

        technical_analyses = {
            "ETH": TechnicalAnalysis(
                signal=MACDSignal(
                    direction="UP",
                    confidence=0.8,
                    reasoning="Strong MACD signal",
                    macd_value=0.1,
                    signal_value=0.05,
                    histogram_value=0.05,
                    symbol="ETH",
                    timestamp=datetime.now(),
                ),
                market_conditions="trending",
                analysis_confidence=0.8,
                reasoning="Strong technical signals",
            )
        }

        sentiment_analyses = {
            "ETH": MarketSentiment(
                symbol="ETH",
                overall_sentiment=0.5,
                confidence=0.7,
                sentiment_sources=[],
                trend="bullish",
                reasoning="Positive sentiment",
                timestamp=datetime.now(),
            )
        }

        risk_assessments = {
            "ETH": PositionRisk(
                symbol="ETH",
                position_size=0.1,
                max_loss=0.02,
                stop_loss_price=3000.0,
                risk_score=0.3,
                risk_factors=["Moderate risk"],
                reasoning="Acceptable risk level",
            )
        }

        portfolio_risk = PortfolioRisk(
            total_risk_score=0.4,
            portfolio_var=0.02,
            max_drawdown_estimate=0.15,
            correlation_risk=0.3,
            liquidity_risk=0.2,
            concentration_risk=0.4,
            recommended_max_position=0.1,
            risk_factors=["Moderate risk"],
            recommendations=["Maintain current levels"],
            timestamp=datetime.now(),
        )

        return current_portfolio, technical_analyses, sentiment_analyses, risk_assessments, portfolio_risk

    def test_manage_portfolio_tool(self):
        """Test manage_portfolio tool function"""
        from trading_agents.portfolio_manager import SimpleRunContext, manage_portfolio_tool

        current_portfolio, technical_analyses, sentiment_analyses, risk_assessments, portfolio_risk = self.create_sample_data()

        ctx = SimpleRunContext()
        result = manage_portfolio_tool(
            ctx=ctx,
            current_portfolio=current_portfolio,
            technical_analyses=technical_analyses,
            sentiment_analyses=sentiment_analyses,
            risk_assessments=risk_assessments,
            portfolio_risk=portfolio_risk,
        )

        assert isinstance(result, PortfolioUpdate)
        assert len(result.allocations) > 0
        assert 0.0 <= result.total_confidence <= 1.0
        assert 0.0 <= result.portfolio_health_score <= 1.0
        assert len(result.recommendations) > 0


class TestPortfolioEdgeCases:
    """Test edge cases and error handling"""

    def setup_method(self):
        """Setup test fixtures"""
        self.manager = PortfolioManagerAgent()

    def test_empty_inputs(self):
        """Test handling of empty inputs"""
        update = self.manager.calculate_portfolio_allocation(
            current_portfolio={},
            technical_analyses={},
            sentiment_analyses={},
            risk_assessments={},
            portfolio_risk=PortfolioRisk(
                total_risk_score=0.0,
                portfolio_var=0.0,
                max_drawdown_estimate=0.0,
                correlation_risk=0.0,
                liquidity_risk=0.0,
                concentration_risk=0.0,
                recommended_max_position=0.1,
                risk_factors=[],
                recommendations=[],
                timestamp=datetime.now(),
            ),
        )

        assert isinstance(update, PortfolioUpdate)
        assert update.total_confidence >= 0.0

    def test_extreme_risk_scenarios(self):
        """Test extreme risk scenarios"""
        current_portfolio = {"ETH": 0.9, "USDC": 0.1}

        # Extreme risk portfolio
        portfolio_risk = PortfolioRisk(
            total_risk_score=0.95,  # Very high risk
            portfolio_var=0.1,
            max_drawdown_estimate=0.5,
            correlation_risk=0.9,
            liquidity_risk=0.8,
            concentration_risk=0.95,
            recommended_max_position=0.02,
            risk_factors=["Extreme portfolio risk", "High concentration", "High correlation"],
            recommendations=["Immediate risk reduction required"],
            timestamp=datetime.now(),
        )

        update = self.manager.calculate_portfolio_allocation(
            current_portfolio=current_portfolio,
            technical_analyses={},
            sentiment_analyses={},
            risk_assessments={},
            portfolio_risk=portfolio_risk,
        )

        # Should recommend significant risk reduction
        assert isinstance(update, PortfolioUpdate)
        eth_allocation = next((a for a in update.allocations if a.symbol == "ETH"), None)
        if eth_allocation:
            assert eth_allocation.target_weight < current_portfolio["ETH"]


class TestSimpleRunContext:
    """Test SimpleRunContext for portfolio manager"""

    def test_simple_run_context(self):
        """Test SimpleRunContext logging"""
        from trading_agents.portfolio_manager import SimpleRunContext

        ctx = SimpleRunContext()
        # Should not raise any errors
        ctx.log("Test message")


if __name__ == "__main__":
    pytest.main([__file__])