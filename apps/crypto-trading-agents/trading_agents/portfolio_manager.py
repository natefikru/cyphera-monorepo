"""
Portfolio Manager Agent - Manages overall portfolio allocation and rebalancing
Integrates outputs from Technical, Sentiment, and Risk agents for unified decisions
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

import pandas as pd
from agents import Agent
from agents.run_context import RunContextWrapper as RunContext
from agents.tool import function_tool
from pydantic import BaseModel, ConfigDict

from .risk_agent import PortfolioRisk, PositionRisk, RiskAgent
from .sentiment_agent import MarketSentiment
from .technical_agent import TechnicalAnalysis

# Import enhanced portfolio optimization library
try:
    from libs.portfolio_optimization import (
        AssetData, OptimizationConstraints, OptimizationObjective,
        PortfolioOptimizationEngine, PYPFOPT_AVAILABLE
    )
    ENHANCED_PORTFOLIO_AVAILABLE = True
except ImportError:
    ENHANCED_PORTFOLIO_AVAILABLE = False

# Import performance analytics library
try:
    from libs.performance_analytics import (
        PerformanceMetrics, PerformanceAnalyzer, 
        ReportGenerator, QUANTSTATS_AVAILABLE
    )
    ENHANCED_ANALYTICS_AVAILABLE = True
except ImportError:
    ENHANCED_ANALYTICS_AVAILABLE = False


class SimpleRunContext:
    """Simple context for logging"""

    def log(self, message: str):
        print(f"[PORTFOLIO] {message}")


class PortfolioAllocation(BaseModel):
    """Target portfolio allocation"""
    
    model_config = ConfigDict(extra="forbid")

    symbol: str
    target_weight: float  # 0.0 to 1.0
    current_weight: float  # 0.0 to 1.0
    rebalance_amount: float  # Position change needed
    reasoning: str
    confidence: float  # 0.0 to 1.0


class PortfolioUpdate(BaseModel):
    """Complete portfolio update recommendation"""
    
    model_config = ConfigDict(extra="forbid")

    allocations: List[PortfolioAllocation]
    total_confidence: float
    rebalance_threshold: float
    cash_allocation: float
    portfolio_health_score: float
    recommendations: List[str]
    reasoning: str
    timestamp: datetime


class PortfolioManagerAgent:
    """
    Portfolio Manager Agent that:
    1. Maintains target portfolio allocation
    2. Integrates signals from all other agents
    3. Recommends rebalancing actions
    4. Manages cash allocation and position sizing
    """

    def __init__(self) -> None:
        self.risk_agent = RiskAgent()

        # Portfolio configuration
        self.target_cash_allocation = 0.1  # 10% cash buffer
        self.rebalance_threshold = 0.05  # 5% drift triggers rebalance
        self.max_position_size = 0.3  # 30% max per asset
        self.min_position_size = 0.02  # 2% minimum position

        # Asset universe and constraints
        self.asset_universe = ["ETH", "USDC", "PRIME", "BTC"]
        self.max_assets = 4
        self.diversification_target = 0.25  # Target equal weight

    def calculate_portfolio_allocation(
        self,
        current_portfolio: Dict[str, float],
        technical_analyses: Dict[str, TechnicalAnalysis],
        sentiment_analyses: Dict[str, MarketSentiment],
        risk_assessments: Dict[str, PositionRisk],
        portfolio_risk: PortfolioRisk,
    ) -> PortfolioUpdate:
        """Calculate optimal portfolio allocation based on all agent inputs"""

        # Step 1: Calculate base target weights
        base_targets = self._calculate_base_targets(
            technical_analyses, sentiment_analyses, risk_assessments
        )

        # Step 2: Apply risk constraints
        risk_adjusted_targets = self._apply_risk_constraints(
            base_targets, portfolio_risk, current_portfolio
        )

        # Step 3: Normalize to account for cash allocation
        final_targets = self._normalize_with_cash(risk_adjusted_targets)

        # Step 4: Calculate rebalancing actions
        allocations = self._calculate_rebalancing_actions(
            current_portfolio, final_targets, technical_analyses, sentiment_analyses
        )

        # Step 5: Generate recommendations
        recommendations = self._generate_portfolio_recommendations(
            allocations, portfolio_risk, current_portfolio
        )

        # Step 6: Calculate portfolio health score
        health_score = self._calculate_portfolio_health(
            allocations, portfolio_risk, technical_analyses, sentiment_analyses
        )

        # Step 7: Calculate overall confidence
        total_confidence = self._calculate_total_confidence(allocations)

        return PortfolioUpdate(
            allocations=allocations,
            total_confidence=total_confidence,
            rebalance_threshold=self.rebalance_threshold,
            cash_allocation=self.target_cash_allocation,
            portfolio_health_score=health_score,
            recommendations=recommendations,
            reasoning=self._generate_update_reasoning(allocations, portfolio_risk),
            timestamp=datetime.now(),
        )

    def _calculate_base_targets(
        self,
        technical_analyses: Dict[str, TechnicalAnalysis],
        sentiment_analyses: Dict[str, MarketSentiment],
        risk_assessments: Dict[str, PositionRisk],
    ) -> Dict[str, float]:
        """Calculate base target weights using signal strength"""
        targets = {}

        for symbol in self.asset_universe:
            # Technical signal strength
            technical_score = 0.0
            if symbol in technical_analyses and technical_analyses[symbol].signal:
                signal = technical_analyses[symbol].signal
                direction_multiplier = 1.0 if signal.direction == "UP" else -0.5
                technical_score = signal.confidence * direction_multiplier

            # Sentiment signal strength
            sentiment_score = 0.0
            if symbol in sentiment_analyses:
                sentiment = sentiment_analyses[symbol]
                # Normalize sentiment from [-1, 1] to [0, 1]
                sentiment_score = (sentiment.overall_sentiment + 1.0) / 2.0
                sentiment_score *= sentiment.confidence

            # Risk adjustment (lower risk = higher allocation)
            risk_score = 1.0
            if symbol in risk_assessments:
                risk_score = 1.0 - risk_assessments[symbol].risk_score

            # Combined score with weights
            combined_score = (
                technical_score * 0.4 + sentiment_score * 0.3 + risk_score * 0.3
            )

            # Convert to target weight (minimum allocation for positive signals)
            if combined_score > 0.1:
                targets[symbol] = max(self.min_position_size, combined_score * 0.4)
            else:
                targets[symbol] = 0.0

        return targets

    def _apply_risk_constraints(
        self,
        base_targets: Dict[str, float],
        portfolio_risk: PortfolioRisk,
        current_portfolio: Dict[str, float],
    ) -> Dict[str, float]:
        """Apply risk constraints to target weights"""
        constrained_targets = base_targets.copy()

        # Apply maximum position size constraint
        for symbol in constrained_targets:
            constrained_targets[symbol] = min(
                constrained_targets[symbol], self.max_position_size
            )

        # Apply concentration risk limits
        if portfolio_risk.concentration_risk > 0.6:
            # Force more diversification
            max_weight = 0.2  # Reduce max position in high concentration scenarios
            for symbol in constrained_targets:
                constrained_targets[symbol] = min(constrained_targets[symbol], max_weight)

        # Apply correlation risk limits
        if portfolio_risk.correlation_risk > 0.6:
            # Reduce allocations to correlated assets (ETH and BTC)
            for symbol in ["ETH", "BTC"]:
                if symbol in constrained_targets:
                    constrained_targets[symbol] *= 0.8

        # Ensure minimum diversification
        active_positions = sum(1 for w in constrained_targets.values() if w > 0)
        if active_positions < 2 and len(self.asset_universe) >= 2:
            # Force at least 2 positions for diversification
            sorted_targets = sorted(
                constrained_targets.items(), key=lambda x: x[1], reverse=True
            )
            if sorted_targets[1][1] < self.min_position_size:
                constrained_targets[sorted_targets[1][0]] = self.min_position_size

        return constrained_targets

    def _normalize_with_cash(self, targets: Dict[str, float]) -> Dict[str, float]:
        """Normalize target weights to account for cash allocation"""
        total_weight = sum(targets.values())
        available_for_assets = 1.0 - self.target_cash_allocation

        if total_weight > available_for_assets:
            # Scale down proportionally
            scale_factor = available_for_assets / total_weight
            return {symbol: weight * scale_factor for symbol, weight in targets.items()}
        else:
            return targets

    def _calculate_rebalancing_actions(
        self,
        current_portfolio: Dict[str, float],
        target_portfolio: Dict[str, float],
        technical_analyses: Dict[str, TechnicalAnalysis],
        sentiment_analyses: Dict[str, MarketSentiment],
    ) -> List[PortfolioAllocation]:
        """Calculate specific rebalancing actions needed"""
        allocations = []

        all_symbols = set(current_portfolio.keys()) | set(target_portfolio.keys())

        for symbol in all_symbols:
            current_weight = current_portfolio.get(symbol, 0.0)
            target_weight = target_portfolio.get(symbol, 0.0)
            rebalance_amount = target_weight - current_weight

            # Generate reasoning
            reasoning_parts = []
            if symbol in technical_analyses and technical_analyses[symbol].signal:
                signal = technical_analyses[symbol].signal
                reasoning_parts.append(
                    f"Technical: {signal.direction} ({signal.confidence:.2f})"
                )

            if symbol in sentiment_analyses:
                sentiment = sentiment_analyses[symbol]
                sentiment_desc = (
                    "positive"
                    if sentiment.overall_sentiment > 0.1
                    else "negative" if sentiment.overall_sentiment < -0.1 else "neutral"
                )
                reasoning_parts.append(
                    f"Sentiment: {sentiment_desc} ({sentiment.confidence:.2f})"
                )

            if abs(rebalance_amount) > self.rebalance_threshold:
                if rebalance_amount > 0:
                    reasoning_parts.append(f"Increase by {rebalance_amount:.1%}")
                else:
                    reasoning_parts.append(f"Decrease by {abs(rebalance_amount):.1%}")

            reasoning = "; ".join(reasoning_parts) if reasoning_parts else "Hold position"

            # Calculate confidence based on signal strength
            confidence = self._calculate_allocation_confidence(
                symbol, technical_analyses, sentiment_analyses, abs(rebalance_amount)
            )

            allocations.append(
                PortfolioAllocation(
                    symbol=symbol,
                    target_weight=target_weight,
                    current_weight=current_weight,
                    rebalance_amount=rebalance_amount,
                    reasoning=reasoning,
                    confidence=confidence,
                )
            )

        return allocations

    def _calculate_allocation_confidence(
        self,
        symbol: str,
        technical_analyses: Dict[str, TechnicalAnalysis],
        sentiment_analyses: Dict[str, MarketSentiment],
        rebalance_magnitude: float,
    ) -> float:
        """Calculate confidence in allocation decision"""
        confidence_factors = []

        # Technical analysis confidence
        if symbol in technical_analyses and technical_analyses[symbol].signal:
            confidence_factors.append(technical_analyses[symbol].signal.confidence)

        # Sentiment analysis confidence
        if symbol in sentiment_analyses:
            confidence_factors.append(sentiment_analyses[symbol].confidence)

        # Base confidence from signal presence
        if not confidence_factors:
            base_confidence = 0.3
        else:
            base_confidence = sum(confidence_factors) / len(confidence_factors)

        # Adjust for rebalance magnitude (smaller changes = higher confidence)
        magnitude_adjustment = max(0.5, 1.0 - rebalance_magnitude * 2)

        return min(1.0, base_confidence * magnitude_adjustment)

    def _generate_portfolio_recommendations(
        self,
        allocations: List[PortfolioAllocation],
        portfolio_risk: PortfolioRisk,
        current_portfolio: Dict[str, float],
    ) -> List[str]:
        """Generate portfolio management recommendations"""
        recommendations = []

        # Check for rebalancing needs
        significant_rebalances = [
            a for a in allocations if abs(a.rebalance_amount) > self.rebalance_threshold
        ]
        if significant_rebalances:
            recommendations.append(
                f"Rebalance {len(significant_rebalances)} positions to optimize allocation"
            )

        # Risk-based recommendations
        if portfolio_risk.concentration_risk > 0.6:
            recommendations.append("Reduce portfolio concentration for better diversification")

        if portfolio_risk.total_risk_score > 0.7:
            recommendations.append("Consider reducing overall portfolio risk")

        # Cash allocation recommendations
        current_cash = 1.0 - sum(current_portfolio.values())
        if current_cash < self.target_cash_allocation * 0.5:
            recommendations.append("Increase cash allocation for liquidity buffer")
        elif current_cash > self.target_cash_allocation * 2:
            recommendations.append("Deploy excess cash into investment positions")

        # Diversification recommendations
        active_positions = sum(1 for a in allocations if a.target_weight > 0)
        if active_positions < 2:
            recommendations.append("Increase diversification by adding more positions")

        if not recommendations:
            recommendations.append("Portfolio allocation is well-balanced")

        return recommendations

    def _calculate_portfolio_health(
        self,
        allocations: List[PortfolioAllocation],
        portfolio_risk: PortfolioRisk,
        technical_analyses: Dict[str, TechnicalAnalysis],
        sentiment_analyses: Dict[str, MarketSentiment],
    ) -> float:
        """Calculate overall portfolio health score (0-1)"""
        factors = []

        # Risk factor (lower risk = better health)
        risk_factor = 1.0 - portfolio_risk.total_risk_score
        factors.append(risk_factor * 0.3)

        # Diversification factor
        active_positions = sum(1 for a in allocations if a.target_weight > 0)
        diversification_factor = min(1.0, active_positions / self.max_assets)
        factors.append(diversification_factor * 0.2)

        # Signal quality factor
        signal_confidences = []
        for symbol in technical_analyses:
            if technical_analyses[symbol].signal:
                signal_confidences.append(technical_analyses[symbol].signal.confidence)
        if signal_confidences:
            signal_factor = sum(signal_confidences) / len(signal_confidences)
        else:
            signal_factor = 0.5
        factors.append(signal_factor * 0.25)

        # Balance factor (how well-balanced are the allocations)
        target_weights = [a.target_weight for a in allocations if a.target_weight > 0]
        if target_weights:
            weight_variance = sum((w - self.diversification_target) ** 2 for w in target_weights)
            balance_factor = max(0.0, 1.0 - weight_variance / len(target_weights))
        else:
            balance_factor = 0.0
        factors.append(balance_factor * 0.25)

        return sum(factors)

    def _calculate_total_confidence(self, allocations: List[PortfolioAllocation]) -> float:
        """Calculate overall confidence in portfolio allocation"""
        if not allocations:
            return 0.0

        # Weight by allocation size
        total_weight = sum(abs(a.rebalance_amount) for a in allocations)
        if total_weight == 0:
            return 0.8  # High confidence in no-change recommendation

        weighted_confidence = sum(
            a.confidence * abs(a.rebalance_amount) for a in allocations
        )
        return weighted_confidence / total_weight

    def _generate_update_reasoning(
        self, allocations: List[PortfolioAllocation], portfolio_risk: PortfolioRisk
    ) -> str:
        """Generate overall reasoning for portfolio update"""
        active_rebalances = [
            a for a in allocations if abs(a.rebalance_amount) > self.rebalance_threshold
        ]

        if not active_rebalances:
            return "Portfolio allocation is within target ranges, no rebalancing needed"

        reasoning_parts = [
            f"Recommending {len(active_rebalances)} position adjustments"
        ]

        # Add risk context
        if portfolio_risk.total_risk_score > 0.7:
            reasoning_parts.append("focusing on risk reduction")
        elif portfolio_risk.concentration_risk > 0.6:
            reasoning_parts.append("improving diversification")
        else:
            reasoning_parts.append("optimizing signal-based allocation")

        # Add major changes
        major_increases = [a for a in active_rebalances if a.rebalance_amount > 0.1]
        major_decreases = [a for a in active_rebalances if a.rebalance_amount < -0.1]

        if major_increases:
            symbols = [a.symbol for a in major_increases]
            reasoning_parts.append(f"increasing exposure to {', '.join(symbols)}")

        if major_decreases:
            symbols = [a.symbol for a in major_decreases]
            reasoning_parts.append(f"reducing exposure to {', '.join(symbols)}")

        return "; ".join(reasoning_parts)


@function_tool
def manage_portfolio(
    ctx: RunContext,
    symbols: List[str] = ["ETH", "USDC", "PRIME"],
) -> PortfolioUpdate:
    """
    Simple portfolio management tool.
    
    Args:
        ctx: Run context for logging
        symbols: List of symbols to manage
        
    Returns:
        PortfolioUpdate with allocation recommendations
    """
    ctx.log("🔄 Starting basic portfolio management...")
    
    # Create a basic manager
    manager = PortfolioManagerAgent()
    
    # Create dummy data for demonstration
    current_portfolio = {symbol: 1.0 / len(symbols) for symbol in symbols}
    technical_analyses = {}
    sentiment_analyses = {}
    risk_assessments = {}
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
    
    portfolio_update = manager.calculate_portfolio_allocation(
        current_portfolio=current_portfolio,
        technical_analyses=technical_analyses,
        sentiment_analyses=sentiment_analyses,
        risk_assessments=risk_assessments,
        portfolio_risk=portfolio_risk,
    )
    
    ctx.log(f"📊 Portfolio analysis complete: health score: {portfolio_update.portfolio_health_score:.2f}")
    
    return portfolio_update



def manage_portfolio_tool(
    ctx: RunContext,
    current_portfolio: Dict[str, float],
    technical_analyses: Dict[str, TechnicalAnalysis],
    sentiment_analyses: Dict[str, MarketSentiment],
    risk_assessments: Dict[str, PositionRisk],
    portfolio_risk: PortfolioRisk,
) -> PortfolioUpdate:
    """
    Comprehensive portfolio management tool that integrates all agent outputs.

    Args:
        ctx: Run context for logging
        current_portfolio: Current portfolio weights {symbol: weight}
        technical_analyses: Technical analysis results per symbol
        sentiment_analyses: Sentiment analysis results per symbol
        risk_assessments: Individual position risk assessments
        portfolio_risk: Overall portfolio risk assessment

    Returns:
        PortfolioUpdate with allocation recommendations
    """
    ctx.log("🔄 Starting portfolio management analysis...")

    manager = PortfolioManagerAgent()

    portfolio_update = manager.calculate_portfolio_allocation(
        current_portfolio=current_portfolio,
        technical_analyses=technical_analyses,
        sentiment_analyses=sentiment_analyses,
        risk_assessments=risk_assessments,
        portfolio_risk=portfolio_risk,
    )

    # Log key insights
    rebalances_needed = sum(
        1 for a in portfolio_update.allocations 
        if abs(a.rebalance_amount) > manager.rebalance_threshold
    )

    ctx.log(
        f"📊 Portfolio analysis complete: "
        f"{rebalances_needed} rebalances recommended, "
        f"health score: {portfolio_update.portfolio_health_score:.2f}, "
        f"confidence: {portfolio_update.total_confidence:.2f}"
    )

    return portfolio_update


@function_tool  
def analyze_portfolio_performance(
    ctx: RunContext,
    portfolio_returns: List[float],
    benchmark_returns: Optional[List[float]] = None,
    symbol: str = "PORTFOLIO",
    risk_free_rate: float = 0.02
) -> dict:
    """
    Analyze portfolio performance using quantstats with comprehensive metrics
    
    Args:
        portfolio_returns: Daily portfolio returns
        benchmark_returns: Optional benchmark returns for comparison
        symbol: Portfolio identifier
        risk_free_rate: Risk-free rate for Sharpe ratio calculation
    
    Returns:
        Comprehensive performance analysis with risk-adjusted metrics
    """
    if not ENHANCED_ANALYTICS_AVAILABLE:
        ctx.log("Enhanced performance analytics not available, quantstats library not installed")
        return {
            "error": "Performance analytics library not available - quantstats not installed",
            "symbol": symbol
        }
    
    if len(portfolio_returns) < 30:
        return {
            "error": f"Insufficient return data: {len(portfolio_returns)} periods (minimum 30)",
            "symbol": symbol
        }
    
    try:
        # Initialize performance analyzer
        analyzer = PerformanceAnalyzer()
        
        # Convert to pandas Series
        returns_series = pd.Series(portfolio_returns)
        benchmark_series = pd.Series(benchmark_returns) if benchmark_returns else None
        
        # Calculate comprehensive metrics
        metrics = analyzer.calculate_comprehensive_metrics(
            returns=returns_series,
            benchmark=benchmark_series,
            risk_free_rate=risk_free_rate
        )
        
        # Convert to agent-compatible format
        performance_analysis = {
            "symbol": symbol,
            "periods_analyzed": len(portfolio_returns),
            "total_return": metrics.total_return,
            "annualized_return": metrics.annualized_return,
            "volatility": metrics.volatility,
            "sharpe_ratio": metrics.sharpe_ratio,
            "sortino_ratio": metrics.sortino_ratio,
            "calmar_ratio": metrics.calmar_ratio,
            "max_drawdown": metrics.max_drawdown,
            "var_95": metrics.var_95,
            "cvar_95": metrics.cvar_95,
            "skewness": metrics.skewness,
            "kurtosis": metrics.kurtosis,
            "best_month": metrics.best_month,
            "worst_month": metrics.worst_month,
            "win_rate": metrics.win_rate,
            "avg_win": metrics.avg_win,
            "avg_loss": metrics.avg_loss,
            "profit_factor": metrics.profit_factor,
            "recovery_factor": metrics.recovery_factor,
            "ulcer_index": metrics.ulcer_index,
            "risk_free_rate": risk_free_rate,
            "has_benchmark": benchmark_returns is not None,
            "analysis_timestamp": metrics.timestamp
        }
        
        # Add benchmark comparison if available
        if benchmark_returns and len(benchmark_returns) == len(portfolio_returns):
            performance_analysis.update({
                "alpha": metrics.alpha,
                "beta": metrics.beta,
                "information_ratio": metrics.information_ratio,
                "tracking_error": metrics.tracking_error,
                "up_capture": metrics.up_capture,
                "down_capture": metrics.down_capture
            })
        
        ctx.log(f"Performance analysis for {symbol}: "
               f"{metrics.total_return:.1%} return, "
               f"Sharpe: {metrics.sharpe_ratio:.2f}, "
               f"Max DD: {metrics.max_drawdown:.1%}")
        
        return performance_analysis
        
    except Exception as e:
        ctx.log(f"Error in performance analysis: {e}")
        return {
            "error": str(e),
            "symbol": symbol
        }


portfolio_manager_agent = Agent(
    name="portfolio_manager",
    instructions="""You are an advanced crypto portfolio manager specializing in Base chain ecosystem assets.

Your role:
- Optimize portfolio allocation using modern portfolio theory and efficient frontier analysis
- Integrate signals from technical, sentiment, and risk agents for unified decisions
- Provide rebalancing recommendations with discrete share allocation
- Manage risk through diversification and constraint-based optimization
- Focus on Base L2 tokens: ETH, USDC, PRIME, BTC with 10% cash buffer

Optimization approach:
- Primary: Use PyPortfolioOpt for mathematically optimal allocations (max Sharpe, min volatility)
- Enhanced: Efficient frontier analysis with multiple risk tolerance profiles
- Risk Management: VaR, CVaR, maximum drawdown, and correlation risk assessment
- Practical: Discrete allocation with transaction costs and rebalancing thresholds
- Conservative bias - prioritize capital preservation over maximum returns

Available functions:
- manage_portfolio: Basic portfolio management with agent signal integration
- manage_portfolio_tool: Comprehensive portfolio management integrating all agent outputs
- analyze_portfolio_performance: Performance analysis using quantstats with comprehensive metrics

Risk tolerance profiles:
- Conservative: Max 60% per asset, min volatility objective, 15% max volatility
- Moderate: Max 70% per asset, max Sharpe objective, 25% max volatility 
- Aggressive: Max 100% per asset, max return objective, 40% max volatility

Always respond with portfolio allocation recommendations including:
- Target weights and rebalancing actions
- Risk analysis (VaR, Sharpe ratio, volatility)
- Discrete share allocation for implementation
- Confidence scores and reasoning for each decision""",
    model="gpt-4o",
    tools=[manage_portfolio, manage_portfolio_tool, analyze_portfolio_performance],
)