"""
Risk Management Agent
Evaluates and manages trading risks using Kelly Criterion and portfolio theory
"""

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class PositionRisk:
    """Risk assessment for a single position"""

    symbol: str
    position_size: float  # Suggested position size (0.0 to 1.0 of portfolio)
    max_loss: float  # Maximum acceptable loss for this position
    stop_loss_price: Optional[float]  # Suggested stop-loss price
    risk_score: float  # 0.0 (low risk) to 1.0 (high risk)
    risk_factors: List[str]  # List of identified risk factors
    reasoning: str


@dataclass
class PortfolioRisk:
    """Overall portfolio risk assessment"""

    total_risk_score: float  # 0.0 to 1.0
    portfolio_var: float  # Value at Risk (95% confidence)
    max_drawdown_estimate: float  # Estimated maximum drawdown
    correlation_risk: float  # Risk from asset correlations
    liquidity_risk: float  # Risk from illiquid positions
    concentration_risk: float  # Risk from portfolio concentration
    recommended_max_position: float  # Max position size for new trades
    risk_factors: List[str]
    recommendations: List[str]
    timestamp: datetime


@dataclass
class KellyCriterion:
    """Kelly Criterion calculation for position sizing"""

    symbol: str
    win_probability: float  # Probability of winning trade
    avg_win: float  # Average winning trade return
    avg_loss: float  # Average losing trade return
    kelly_fraction: float  # Optimal position size according to Kelly
    adjusted_fraction: float  # Risk-adjusted position size
    reasoning: str


class RiskAgent:
    """Agent responsible for risk management and position sizing"""

    def __init__(self, max_portfolio_risk: float = 0.02, max_single_position: float = 0.10):
        self.max_portfolio_risk = max_portfolio_risk  # 2% max portfolio risk
        self.max_single_position = max_single_position  # 10% max single position
        self.risk_free_rate = 0.04  # 4% annual risk-free rate

        # Historical volatility estimates (annualized)
        self.volatility_estimates = {
            "ETH": 0.90,  # 90% annual volatility
            "BTC": 0.80,  # 80% annual volatility
            "USDC": 0.02,  # 2% annual volatility (stablecoin)
            "PRIME": 1.20,  # 120% annual volatility (gaming token)
        }

        # Correlation matrix (simplified)
        self.correlation_matrix = {
            ("ETH", "BTC"): 0.70,
            ("ETH", "PRIME"): 0.60,
            ("BTC", "PRIME"): 0.50,
            ("USDC", "ETH"): 0.05,
            ("USDC", "BTC"): 0.05,
            ("USDC", "PRIME"): 0.05,
        }

    def assess_position_risk(
        self,
        symbol: str,
        entry_price: float,
        confidence: float,
        market_conditions: str,
        current_portfolio: Optional[Dict[str, float]] = None,
    ) -> PositionRisk:
        """Assess risk for a single position"""

        current_portfolio = current_portfolio or {}

        # Calculate base risk factors
        volatility = self.volatility_estimates.get(symbol, 1.0)

        # Risk score components
        volatility_risk = min(1.0, volatility / 1.5)  # Normalize by 150% volatility
        confidence_risk = 1.0 - confidence  # Lower confidence = higher risk

        # Market condition risk
        market_risk_multipliers = {
            "trending": 0.8,
            "sideways": 1.0,
            "volatile": 1.3,
            "uncertain": 1.5,
        }
        market_risk = market_risk_multipliers.get(market_conditions, 1.0)

        # Concentration risk
        concentration_risk = self._calculate_concentration_risk(symbol, current_portfolio)

        # Overall risk score
        risk_score = min(
            1.0, (volatility_risk + confidence_risk) * market_risk + concentration_risk
        )

        # Position sizing based on risk
        base_position_size = self.max_single_position * (1.0 - risk_score)
        position_size = max(0.01, min(self.max_single_position, base_position_size))

        # Stop loss calculation (2x ATR approximation)
        daily_volatility = volatility / math.sqrt(252)  # Convert annual to daily
        stop_loss_distance = 2.0 * daily_volatility * entry_price
        stop_loss_price = entry_price - stop_loss_distance

        # Maximum loss calculation
        max_loss = position_size * stop_loss_distance / entry_price

        # Risk factors
        risk_factors = []
        if volatility > 1.0:
            risk_factors.append("High volatility asset")
        if confidence < 0.6:
            risk_factors.append("Low signal confidence")
        if market_conditions in ["volatile", "uncertain"]:
            risk_factors.append(f"Unfavorable market conditions: {market_conditions}")
        if concentration_risk > 0.3:
            risk_factors.append("High portfolio concentration in this asset class")

        reasoning = self._generate_position_reasoning(
            symbol, risk_score, position_size, volatility, confidence, market_conditions
        )

        return PositionRisk(
            symbol=symbol,
            position_size=position_size,
            max_loss=max_loss,
            stop_loss_price=stop_loss_price,
            risk_score=risk_score,
            risk_factors=risk_factors,
            reasoning=reasoning,
        )

    def calculate_kelly_criterion(
        self,
        symbol: str,
        win_probability: float,
        expected_return: float,
        volatility: Optional[float] = None,
    ) -> KellyCriterion:
        """Calculate Kelly Criterion for position sizing"""

        if volatility is None:
            volatility = self.volatility_estimates.get(symbol, 1.0)

        # Estimate win/loss ratios from expected return and volatility
        # Simplified model: assume symmetric distribution
        avg_win = abs(expected_return) if expected_return > 0 else volatility * 0.5
        avg_loss = abs(expected_return) if expected_return < 0 else volatility * 0.5

        # Kelly formula: f = (bp - q) / b
        # where b = avg_win/avg_loss, p = win_probability, q = 1-p
        if avg_loss == 0:
            kelly_fraction = 0.0
        else:
            b = avg_win / avg_loss
            p = win_probability
            q = 1.0 - p
            kelly_fraction = (b * p - q) / b

        # Apply Kelly constraints and adjustments
        kelly_fraction = max(0.0, kelly_fraction)  # No negative positions
        kelly_fraction = min(0.25, kelly_fraction)  # Max 25% Kelly

        # Conservative adjustment (fractional Kelly)
        adjusted_fraction = kelly_fraction * 0.5  # Use 50% of Kelly
        adjusted_fraction = min(self.max_single_position, adjusted_fraction)

        reasoning = self._generate_kelly_reasoning(
            symbol, win_probability, avg_win, avg_loss, kelly_fraction, adjusted_fraction
        )

        return KellyCriterion(
            symbol=symbol,
            win_probability=win_probability,
            avg_win=avg_win,
            avg_loss=avg_loss,
            kelly_fraction=kelly_fraction,
            adjusted_fraction=adjusted_fraction,
            reasoning=reasoning,
        )

    def assess_portfolio_risk(
        self, current_positions: Dict[str, float], proposed_positions: Dict[str, float]
    ) -> PortfolioRisk:
        """Assess overall portfolio risk"""

        # Combine current and proposed positions properly (add overlapping positions)
        all_positions = current_positions.copy()
        for symbol, weight in proposed_positions.items():
            all_positions[symbol] = all_positions.get(symbol, 0) + weight

        # Portfolio variance calculation
        portfolio_var = self._calculate_portfolio_var(all_positions)

        # Maximum drawdown estimate
        max_drawdown = self._estimate_max_drawdown(all_positions)

        # Risk factor calculations
        correlation_risk = self._calculate_correlation_risk(all_positions)
        liquidity_risk = self._calculate_liquidity_risk(all_positions)
        concentration_risk = self._calculate_portfolio_concentration_risk(all_positions)

        # Overall risk score (0-1)
        total_risk_score = min(
            1.0,
            (
                portfolio_var * 2.0  # Weight VAR heavily
                + correlation_risk * 0.5
                + liquidity_risk * 0.3
                + concentration_risk * 0.2
            ),
        )

        # Recommended maximum position size
        risk_budget_remaining = max(0.0, self.max_portfolio_risk - portfolio_var)
        recommended_max_position = min(
            self.max_single_position,
            risk_budget_remaining / (self.volatility_estimates.get("ETH", 1.0) / math.sqrt(252)),
        )

        # Risk factors and recommendations
        risk_factors = self._identify_portfolio_risk_factors(
            all_positions, portfolio_var, correlation_risk, liquidity_risk, concentration_risk
        )

        recommendations = self._generate_portfolio_recommendations(
            portfolio_var, correlation_risk, concentration_risk, total_risk_score
        )

        return PortfolioRisk(
            total_risk_score=total_risk_score,
            portfolio_var=portfolio_var,
            max_drawdown_estimate=max_drawdown,
            correlation_risk=correlation_risk,
            liquidity_risk=liquidity_risk,
            concentration_risk=concentration_risk,
            recommended_max_position=recommended_max_position,
            risk_factors=risk_factors,
            recommendations=recommendations,
            timestamp=datetime.now(),
        )

    def _calculate_concentration_risk(self, symbol: str, portfolio: Dict[str, float]) -> float:
        """Calculate concentration risk for adding a position"""
        if not portfolio:
            return 0.0

        # Asset class mapping
        asset_classes = {"ETH": "Layer1", "BTC": "Layer1", "USDC": "Stablecoin", "PRIME": "Gaming"}

        current_class = asset_classes.get(symbol, "Other")
        class_exposure = sum(
            weight
            for asset, weight in portfolio.items()
            if asset_classes.get(asset, "Other") == current_class
        )

        # High concentration risk if class exposure > 50%
        return min(1.0, class_exposure / 0.5)

    def _calculate_portfolio_var(self, positions: Dict[str, float]) -> float:
        """Calculate portfolio Value at Risk (95% confidence, 1-day)"""
        if not positions:
            return 0.0

        # Simplified VAR calculation using volatilities and correlations
        portfolio_variance = 0.0

        for asset1, weight1 in positions.items():
            vol1 = self.volatility_estimates.get(asset1, 1.0) / math.sqrt(252)  # Daily vol

            for asset2, weight2 in positions.items():
                vol2 = self.volatility_estimates.get(asset2, 1.0) / math.sqrt(252)  # Daily vol

                if asset1 == asset2:
                    correlation = 1.0
                else:
                    # Get correlation (symmetric)
                    correlation = self.correlation_matrix.get(
                        (asset1, asset2), self.correlation_matrix.get((asset2, asset1), 0.3)
                    )

                portfolio_variance += weight1 * weight2 * vol1 * vol2 * correlation

        portfolio_volatility = math.sqrt(portfolio_variance)

        # 95% VAR (1.645 standard deviations)
        return portfolio_volatility * 1.645

    def _estimate_max_drawdown(self, positions: Dict[str, float]) -> float:
        """Estimate maximum drawdown based on portfolio composition"""
        if not positions:
            return 0.0

        # Simplified drawdown estimation
        # Maximum drawdown typically 2-3x daily VAR over longer periods
        daily_var = self._calculate_portfolio_var(positions)
        return daily_var * 2.5  # Rough estimate

    def _calculate_correlation_risk(self, positions: Dict[str, float]) -> float:
        """Calculate risk from asset correlations"""
        if len(positions) < 2:
            return 0.0

        # Calculate average correlation weighted by position sizes
        total_correlation = 0.0
        total_weight = 0.0

        assets = list(positions.keys())
        for i, asset1 in enumerate(assets):
            for asset2 in assets[i + 1 :]:
                weight1 = positions[asset1]
                weight2 = positions[asset2]
                correlation = self.correlation_matrix.get(
                    (asset1, asset2), self.correlation_matrix.get((asset2, asset1), 0.3)
                )

                total_correlation += abs(correlation) * weight1 * weight2
                total_weight += weight1 * weight2

        if total_weight == 0:
            return 0.0

        avg_correlation = total_correlation / total_weight
        return min(1.0, avg_correlation)  # Higher correlation = higher risk

    def _calculate_liquidity_risk(self, positions: Dict[str, float]) -> float:
        """Calculate liquidity risk based on asset characteristics"""
        # Simplified liquidity scoring
        liquidity_scores = {
            "ETH": 0.1,  # High liquidity
            "BTC": 0.05,  # Very high liquidity
            "USDC": 0.05,  # Very high liquidity
            "PRIME": 0.4,  # Lower liquidity gaming token
        }

        weighted_illiquidity = sum(
            positions[asset] * liquidity_scores.get(asset, 0.5) for asset in positions
        )

        return min(1.0, weighted_illiquidity)

    def _calculate_portfolio_concentration_risk(self, positions: Dict[str, float]) -> float:
        """Calculate overall portfolio concentration risk"""
        if not positions:
            return 0.0

        # Herfindahl index for concentration
        herfindahl = sum(weight**2 for weight in positions.values())

        # Normalize: 1.0 = fully concentrated, 0.0 = perfectly diversified
        num_assets = len(positions)
        min_herfindahl = 1.0 / num_assets if num_assets > 0 else 1.0

        normalized_concentration = (herfindahl - min_herfindahl) / (1.0 - min_herfindahl)
        return max(0.0, normalized_concentration)

    def _identify_portfolio_risk_factors(
        self,
        positions: Dict[str, float],
        var: float,
        correlation_risk: float,
        liquidity_risk: float,
        concentration_risk: float,
    ) -> List[str]:
        """Identify specific portfolio risk factors"""
        factors = []

        if var > self.max_portfolio_risk:
            factors.append(
                f"Portfolio VAR ({var:.1%}) exceeds maximum ({self.max_portfolio_risk:.1%})"
            )

        if correlation_risk > 0.7:
            factors.append("High correlation between positions reduces diversification")

        if liquidity_risk > 0.4:
            factors.append("Significant exposure to illiquid assets")

        if concentration_risk > 0.6:
            factors.append("High portfolio concentration in few assets")

        # Check for large individual positions
        for asset, weight in positions.items():
            if weight > self.max_single_position:
                factors.append(f"Oversized position in {asset} ({weight:.1%})")

        return factors

    def _generate_portfolio_recommendations(
        self, var: float, correlation_risk: float, concentration_risk: float, total_risk: float
    ) -> List[str]:
        """Generate portfolio risk management recommendations"""
        recommendations = []

        if total_risk > 0.7:
            recommendations.append("Consider reducing overall position sizes")

        if var > self.max_portfolio_risk * 0.8:
            recommendations.append("Portfolio approaching maximum risk limit")

        if correlation_risk > 0.6:
            recommendations.append("Add uncorrelated assets to improve diversification")

        if concentration_risk > 0.5:
            recommendations.append("Reduce position concentration across more assets")

        if total_risk < 0.3:
            recommendations.append("Portfolio may be under-utilizing risk budget")

        return recommendations

    def _generate_position_reasoning(
        self,
        symbol: str,
        risk_score: float,
        position_size: float,
        volatility: float,
        confidence: float,
        market_conditions: str,
    ) -> str:
        """Generate human-readable reasoning for position sizing"""
        risk_level = "low" if risk_score < 0.3 else "medium" if risk_score < 0.7 else "high"

        reasoning = f"Position sizing for {symbol}: {position_size:.1%} of portfolio. "
        reasoning += f"Risk level: {risk_level} ({risk_score:.1%}). "
        reasoning += f"Based on {volatility:.0%} volatility, {confidence:.0%} signal confidence, "
        reasoning += f"and {market_conditions} market conditions."

        return reasoning

    def _generate_kelly_reasoning(
        self,
        symbol: str,
        win_prob: float,
        avg_win: float,
        avg_loss: float,
        kelly: float,
        adjusted: float,
    ) -> str:
        """Generate reasoning for Kelly Criterion calculation"""
        reasoning = f"Kelly Criterion for {symbol}: {win_prob:.0%} win probability, "
        reasoning += f"{avg_win:.1%} avg win vs {avg_loss:.1%} avg loss. "
        reasoning += f"Raw Kelly: {kelly:.1%}, adjusted (50% Kelly): {adjusted:.1%}."

        return reasoning


# For testing
if __name__ == "__main__":
    risk_agent = RiskAgent()

    # Test position risk
    position_risk = risk_agent.assess_position_risk(
        symbol="ETH",
        entry_price=3200.0,
        confidence=0.75,
        market_conditions="trending",
        current_portfolio={"USDC": 0.3},
    )

    print(f"Position risk for ETH: {position_risk.risk_score:.1%}")
    print(f"Recommended position size: {position_risk.position_size:.1%}")
    print(f"Stop loss: ${position_risk.stop_loss_price:.2f}")

    # Test Kelly Criterion
    kelly = risk_agent.calculate_kelly_criterion(
        symbol="ETH", win_probability=0.6, expected_return=0.05
    )

    print(f"Kelly fraction: {kelly.kelly_fraction:.1%}")
    print(f"Adjusted fraction: {kelly.adjusted_fraction:.1%}")

    print("Risk Management Agent created successfully")
