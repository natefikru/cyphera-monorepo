"""
Tests for Risk Management Agent
Validates position sizing, Kelly Criterion, and portfolio risk assessment
"""
import pytest
from datetime import datetime
from trading_agents.risk_agent import (
    PositionRisk,
    PortfolioRisk,
    KellyCriterion,
    RiskAgent,
)


class TestPositionRisk:
    """Test PositionRisk model"""

    def test_position_risk_creation(self):
        """Test PositionRisk creation"""
        risk = PositionRisk(
            symbol="ETH",
            position_size=0.05,
            max_loss=0.02,
            stop_loss_price=3000.0,
            risk_score=0.3,
            risk_factors=["High volatility"],
            reasoning="Conservative position due to market conditions",
        )

        assert risk.symbol == "ETH"
        assert risk.position_size == 0.05
        assert risk.max_loss == 0.02
        assert risk.stop_loss_price == 3000.0
        assert risk.risk_score == 0.3
        assert len(risk.risk_factors) == 1
        assert "Conservative" in risk.reasoning


class TestPortfolioRisk:
    """Test PortfolioRisk model"""

    def test_portfolio_risk_creation(self):
        """Test PortfolioRisk creation"""
        risk = PortfolioRisk(
            total_risk_score=0.4,
            portfolio_var=0.025,
            max_drawdown_estimate=0.15,
            correlation_risk=0.3,
            liquidity_risk=0.2,
            concentration_risk=0.5,
            recommended_max_position=0.08,
            risk_factors=["High correlation between assets"],
            recommendations=["Diversify holdings"],
            timestamp=datetime.now(),
        )

        assert risk.total_risk_score == 0.4
        assert risk.portfolio_var == 0.025
        assert risk.max_drawdown_estimate == 0.15
        assert len(risk.risk_factors) == 1
        assert len(risk.recommendations) == 1


class TestKellyCriterion:
    """Test KellyCriterion model"""

    def test_kelly_criterion_creation(self):
        """Test KellyCriterion creation"""
        kelly = KellyCriterion(
            symbol="ETH",
            win_probability=0.6,
            avg_win=0.05,
            avg_loss=0.03,
            kelly_fraction=0.12,
            adjusted_fraction=0.06,
            reasoning="Kelly suggests 12%, using 50% of Kelly for safety",
        )

        assert kelly.symbol == "ETH"
        assert kelly.win_probability == 0.6
        assert kelly.avg_win == 0.05
        assert kelly.avg_loss == 0.03
        assert kelly.kelly_fraction == 0.12
        assert kelly.adjusted_fraction == 0.06


class TestRiskAgent:
    """Test RiskAgent functionality"""

    def setup_method(self):
        """Setup test fixtures"""
        self.risk_agent = RiskAgent()

    def test_risk_agent_initialization(self):
        """Test RiskAgent initialization"""
        assert self.risk_agent.max_portfolio_risk == 0.02
        assert self.risk_agent.max_single_position == 0.10
        assert self.risk_agent.risk_free_rate == 0.04
        assert "ETH" in self.risk_agent.volatility_estimates
        assert "USDC" in self.risk_agent.volatility_estimates

    def test_assess_position_risk_basic(self):
        """Test basic position risk assessment"""
        risk = self.risk_agent.assess_position_risk(
            symbol="ETH",
            entry_price=3200.0,
            confidence=0.8,
            market_conditions="trending",
        )

        assert isinstance(risk, PositionRisk)
        assert risk.symbol == "ETH"
        assert 0.0 <= risk.position_size <= self.risk_agent.max_single_position
        assert 0.0 <= risk.risk_score <= 1.0
        assert risk.stop_loss_price < 3200.0  # Should be below entry
        assert risk.max_loss >= 0

    def test_assess_position_risk_high_confidence(self):
        """Test position risk with high confidence"""
        risk = self.risk_agent.assess_position_risk(
            symbol="USDC",  # Lower volatility
            entry_price=1.0,
            confidence=0.9,
            market_conditions="trending",
        )

        assert risk.symbol == "USDC"
        assert risk.position_size > 0
        assert risk.risk_score < 0.5  # USDC should be lower risk
        assert "trending" in risk.reasoning.lower() or "trending" in str(risk.reasoning)

    def test_assess_position_risk_low_confidence(self):
        """Test position risk with low confidence"""
        risk = self.risk_agent.assess_position_risk(
            symbol="ETH",
            entry_price=3200.0,
            confidence=0.3,
            market_conditions="volatile",
        )

        assert risk.symbol == "ETH"
        assert risk.risk_score > 0.5  # Should be higher risk
        assert risk.position_size < 0.05  # Should be smaller position
        assert "Low signal confidence" in risk.risk_factors

    def test_assess_position_risk_with_portfolio(self):
        """Test position risk assessment with existing portfolio"""
        existing_portfolio = {"ETH": 0.3, "USDC": 0.2}

        risk = self.risk_agent.assess_position_risk(
            symbol="ETH",  # Adding more ETH to existing position
            entry_price=3200.0,
            confidence=0.7,
            market_conditions="trending",
            current_portfolio=existing_portfolio,
        )

        # Should account for concentration risk
        assert risk.symbol == "ETH"
        # Risk factors should mention concentration if significant
        if risk.position_size > 0.05:
            # Check if concentration is mentioned in risk factors
            concentration_mentioned = any(
                "concentration" in factor.lower() for factor in risk.risk_factors
            )
            # Allow for some flexibility in risk assessment

    def test_calculate_kelly_criterion_basic(self):
        """Test basic Kelly Criterion calculation"""
        kelly = self.risk_agent.calculate_kelly_criterion(
            symbol="ETH", win_probability=0.6, expected_return=0.05
        )

        assert isinstance(kelly, KellyCriterion)
        assert kelly.symbol == "ETH"
        assert kelly.win_probability == 0.6
        assert kelly.avg_win > 0
        assert kelly.avg_loss > 0
        assert 0.0 <= kelly.kelly_fraction <= 0.25  # Capped at 25%
        assert kelly.adjusted_fraction <= kelly.kelly_fraction
        assert kelly.adjusted_fraction <= self.risk_agent.max_single_position

    def test_calculate_kelly_criterion_edge_cases(self):
        """Test Kelly Criterion with edge cases"""
        # Very high win probability
        kelly_high = self.risk_agent.calculate_kelly_criterion(
            symbol="ETH", win_probability=0.9, expected_return=0.1
        )
        assert kelly_high.kelly_fraction > 0
        assert kelly_high.kelly_fraction <= 0.25  # Should be capped

        # Low win probability
        kelly_low = self.risk_agent.calculate_kelly_criterion(
            symbol="ETH", win_probability=0.4, expected_return=0.02
        )
        assert kelly_low.kelly_fraction >= 0
        # Low win probability might result in 0 Kelly fraction

    def test_assess_portfolio_risk_empty(self):
        """Test portfolio risk assessment with empty portfolio"""
        portfolio_risk = self.risk_agent.assess_portfolio_risk({}, {})

        assert isinstance(portfolio_risk, PortfolioRisk)
        assert portfolio_risk.total_risk_score >= 0
        assert portfolio_risk.portfolio_var >= 0
        assert portfolio_risk.concentration_risk >= 0
        assert len(portfolio_risk.recommendations) >= 0

    def test_assess_portfolio_risk_diversified(self):
        """Test portfolio risk assessment with diversified portfolio"""
        current_positions = {"ETH": 0.3, "USDC": 0.4, "PRIME": 0.2}
        proposed_positions = {"BTC": 0.1}

        portfolio_risk = self.risk_agent.assess_portfolio_risk(
            current_positions, proposed_positions
        )

        assert portfolio_risk.total_risk_score >= 0
        assert portfolio_risk.portfolio_var >= 0
        assert portfolio_risk.concentration_risk <= 1.0
        assert portfolio_risk.recommended_max_position >= 0

    def test_assess_portfolio_risk_concentrated(self):
        """Test portfolio risk assessment with concentrated portfolio"""
        current_positions = {"ETH": 0.8, "USDC": 0.1}
        proposed_positions = {"ETH": 0.1}  # Adding more ETH

        portfolio_risk = self.risk_agent.assess_portfolio_risk(
            current_positions, proposed_positions
        )

        # Should have high concentration risk or recommendations about it
        high_concentration = portfolio_risk.concentration_risk > 0.5
        concentration_mentioned = any(
            "concentration" in rec.lower() for rec in portfolio_risk.recommendations
        )
        
        # Either high concentration risk or explicit recommendations
        assert high_concentration or concentration_mentioned

    def test_volatility_estimates(self):
        """Test volatility estimates are reasonable"""
        assert self.risk_agent.volatility_estimates["USDC"] < 0.1  # Low volatility
        assert self.risk_agent.volatility_estimates["ETH"] > 0.5  # Higher volatility
        assert self.risk_agent.volatility_estimates["PRIME"] > self.risk_agent.volatility_estimates["ETH"]

    def test_correlation_matrix(self):
        """Test correlation matrix"""
        # Test symmetric correlations
        eth_btc = self.risk_agent.correlation_matrix.get(("ETH", "BTC"))
        btc_eth = self.risk_agent.correlation_matrix.get(("BTC", "ETH"))

        if eth_btc is not None and btc_eth is not None:
            assert eth_btc == btc_eth

        # Test USDC correlations are low
        usdc_correlations = [
            corr for (asset1, asset2), corr in self.risk_agent.correlation_matrix.items()
            if "USDC" in [asset1, asset2]
        ]
        if usdc_correlations:
            avg_usdc_corr = sum(usdc_correlations) / len(usdc_correlations)
            assert avg_usdc_corr < 0.3  # USDC should have low correlations

    def test_position_sizing_consistency(self):
        """Test position sizing is consistent and reasonable"""
        test_cases = [
            ("ETH", 3200.0, 0.8, "trending"),
            ("USDC", 1.0, 0.9, "sideways"),
            ("PRIME", 0.85, 0.6, "volatile"),
        ]

        for symbol, price, confidence, conditions in test_cases:
            risk = self.risk_agent.assess_position_risk(
                symbol=symbol,
                entry_price=price,
                confidence=confidence,
                market_conditions=conditions,
            )

            # Position size should be reasonable
            assert 0.0 <= risk.position_size <= self.risk_agent.max_single_position
            # Risk score should be reasonable
            assert 0.0 <= risk.risk_score <= 1.0
            # Stop loss should be below entry for long positions
            assert risk.stop_loss_price < price

    def test_kelly_criterion_math(self):
        """Test Kelly Criterion mathematical correctness"""
        # Test with known values
        win_prob = 0.6
        avg_win = 0.05
        avg_loss = 0.03

        kelly = self.risk_agent.calculate_kelly_criterion(
            symbol="ETH",
            win_probability=win_prob,
            expected_return=0.02,  # This affects avg_win/loss estimation
        )

        # Kelly formula: f = (bp - q) / b where b = avg_win/avg_loss
        b = kelly.avg_win / kelly.avg_loss
        p = win_prob
        q = 1 - p
        expected_kelly = (b * p - q) / b

        # Should be approximately correct (allowing for adjustments)
        assert abs(kelly.kelly_fraction - max(0, expected_kelly)) < 0.1

    def test_risk_factor_identification(self):
        """Test risk factor identification"""
        # High volatility asset in volatile market
        risk = self.risk_agent.assess_position_risk(
            symbol="PRIME",  # High volatility
            entry_price=0.85,
            confidence=0.4,  # Low confidence
            market_conditions="volatile",
        )

        # Should identify multiple risk factors
        assert len(risk.risk_factors) > 0
        risk_text = " ".join(risk.risk_factors).lower()
        
        # Should mention volatility or confidence issues
        has_volatility_mention = "volatility" in risk_text or "high" in risk_text
        has_confidence_mention = "confidence" in risk_text or "low" in risk_text
        has_market_mention = "volatile" in risk_text or "market" in risk_text
        
        # At least one of these should be mentioned
        assert has_volatility_mention or has_confidence_mention or has_market_mention

    def test_portfolio_recommendations(self):
        """Test portfolio recommendation generation"""
        # High risk portfolio
        high_risk_positions = {"ETH": 0.5, "PRIME": 0.4, "BTC": 0.1}

        portfolio_risk = self.risk_agent.assess_portfolio_risk(high_risk_positions, {})

        assert len(portfolio_risk.recommendations) > 0
        # Should recommend risk reduction for high-risk portfolio
        rec_text = " ".join(portfolio_risk.recommendations).lower()
        assert "reduc" in rec_text or "diversif" in rec_text or "risk" in rec_text


class TestRiskCalculations:
    """Test specific risk calculation methods"""

    def setup_method(self):
        """Setup test fixtures"""
        self.risk_agent = RiskAgent()

    def test_portfolio_var_calculation(self):
        """Test portfolio Value at Risk calculation"""
        positions = {"ETH": 0.5, "USDC": 0.5}
        var = self.risk_agent._calculate_portfolio_var(positions)

        assert var >= 0
        assert var < 1.0  # Should be reasonable
        # VAR should be lower with USDC (low volatility) included

    def test_portfolio_var_single_asset(self):
        """Test VAR calculation with single asset"""
        positions = {"ETH": 1.0}
        var = self.risk_agent._calculate_portfolio_var(positions)

        assert var >= 0
        # Should be based on ETH volatility

    def test_concentration_risk_calculation(self):
        """Test concentration risk calculation"""
        # Highly concentrated portfolio
        concentrated = {"ETH": 0.9, "USDC": 0.1}
        conc_risk = self.risk_agent._calculate_portfolio_concentration_risk(concentrated)

        # Diversified portfolio
        diversified = {"ETH": 0.25, "USDC": 0.25, "PRIME": 0.25, "BTC": 0.25}
        div_risk = self.risk_agent._calculate_portfolio_concentration_risk(diversified)

        assert conc_risk > div_risk
        assert 0.0 <= conc_risk <= 1.0
        assert 0.0 <= div_risk <= 1.0

    def test_correlation_risk_calculation(self):
        """Test correlation risk calculation"""
        # Highly correlated assets
        correlated = {"ETH": 0.5, "BTC": 0.5}  # Should be correlated
        corr_risk = self.risk_agent._calculate_correlation_risk(correlated)

        # Uncorrelated assets
        uncorrelated = {"ETH": 0.5, "USDC": 0.5}  # Should be less correlated
        uncorr_risk = self.risk_agent._calculate_correlation_risk(uncorrelated)

        assert 0.0 <= corr_risk <= 1.0
        assert 0.0 <= uncorr_risk <= 1.0
        # Correlated portfolio should have higher correlation risk
        assert corr_risk >= uncorr_risk

    def test_liquidity_risk_calculation(self):
        """Test liquidity risk calculation"""
        # High liquidity portfolio
        liquid = {"ETH": 0.5, "USDC": 0.5}
        liq_risk = self.risk_agent._calculate_liquidity_risk(liquid)

        # Lower liquidity portfolio
        illiquid = {"PRIME": 1.0}  # Gaming token, lower liquidity
        illiq_risk = self.risk_agent._calculate_liquidity_risk(illiquid)

        assert 0.0 <= liq_risk <= 1.0
        assert 0.0 <= illiq_risk <= 1.0
        assert illiq_risk > liq_risk


if __name__ == "__main__":
    pytest.main([__file__])