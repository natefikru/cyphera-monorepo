"""
Trading Manager - Orchestrates multi-agent trading decisions
Based on OpenAI Agents SDK financial research example pattern
"""

from __future__ import annotations

import asyncio
import random
from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel
from rich.console import Console

from .market_data_agent import MarketDataSummary, collect_market_data
from .technical_agent import PriceData, TechnicalAnalysis, analyze_macd_signal


class SimpleRunContext:
    """Simple context for logging"""

    def log(self, message: str):
        print(f"[AGENT] {message}")


class TradingDecision(BaseModel):
    """Final trading decision output"""

    symbol: str
    action: str  # "BUY", "SELL", "HOLD"
    quantity: float  # Position size as percentage of portfolio
    confidence: float
    reasoning: str
    technical_signal: Optional[Dict]
    market_context: Dict
    risk_assessment: Optional[Dict]
    timestamp: datetime


class TradingSession(BaseModel):
    """Complete trading session result"""

    decisions: List[TradingDecision]
    market_summary: MarketDataSummary
    session_confidence: float
    total_positions_recommended: int
    session_reasoning: str


class TradingManager:
    """
    Orchestrates the complete multi-agent trading workflow:
    1. Market Data Collection
    2. Technical Analysis (MACD)
    3. Sentiment Analysis (TODO)
    4. Risk Assessment (TODO)
    5. Final Trading Decisions
    """

    def __init__(self, bridge_url: str = "http://localhost:3003") -> None:
        self.console = Console()
        self.bridge_url = bridge_url

    async def execute_trading_cycle(
        self, symbols: List[str] = ["ETH", "USDC", "PRIME"]
    ) -> TradingSession:
        """Execute complete multi-agent trading cycle"""
        trace_id = f"trading_cycle_{random.randint(1000, 9999)}"

        self._log(f"🚀 Starting trading cycle for {symbols}")
        self._log(f"Trace ID: {trace_id}")

        # Phase 1: Collect market data
        market_data = await self._collect_market_data(symbols)

        # Phase 2: Perform technical analysis
        technical_analyses = await self._perform_technical_analysis(symbols, market_data)

        # Phase 3: Generate trading decisions
        decisions = await self._generate_trading_decisions(
            symbols, technical_analyses, market_data
        )

        # Phase 4: Assess session quality
        session_confidence = self._calculate_session_confidence(decisions)

        session = TradingSession(
            decisions=decisions,
            market_summary=market_data,
            session_confidence=session_confidence,
            total_positions_recommended=len([d for d in decisions if d.action != "HOLD"]),
            session_reasoning=f"Analyzed {len(symbols)} assets, "
            f"generated {len(decisions)} decisions",
        )

        self._log(
            f"✅ Trading cycle complete: "
            f"{session.total_positions_recommended} positions recommended"
        )
        return session

    async def _collect_market_data(self, symbols: List[str]) -> MarketDataSummary:
        """Collect market data using Market Data Agent"""
        self._log("📊 Collecting market data...")

        ctx = SimpleRunContext()
        market_data = collect_market_data(ctx, self.bridge_url)

        self._log(
            f"📊 Market data collected: {len(market_data.assets)} assets, "
            f"quality score: {market_data.data_quality_score:.2f}"
        )

        return market_data

    async def _perform_technical_analysis(
        self, symbols: List[str], market_data: MarketDataSummary
    ) -> Dict[str, TechnicalAnalysis]:
        """Perform technical analysis for each symbol"""
        self._log("📈 Performing technical analysis...")

        analyses = {}
        ctx = SimpleRunContext()

        for symbol in symbols:
            try:
                # Generate price history (in production, would come from real data)
                price_history = self._generate_price_history(symbol, market_data)

                # Run technical analysis
                analysis = analyze_macd_signal(ctx, price_history, symbol)
                analyses[symbol] = analysis

                if analysis.signal:
                    self._log(
                        f"📈 {symbol}: {analysis.signal.direction} signal "
                        f"(confidence: {analysis.signal.confidence:.2f})"
                    )
                else:
                    self._log(f"📈 {symbol}: No signal detected")

            except Exception as e:
                self._log(f"⚠️ Technical analysis failed for {symbol}: {e}")
                # Create fallback neutral analysis
                analyses[symbol] = TechnicalAnalysis(
                    signal=None,
                    market_conditions="unknown",
                    analysis_confidence=0.0,
                    reasoning=f"Analysis failed: {e}",
                )

        return analyses

    async def _generate_trading_decisions(
        self,
        symbols: List[str],
        technical_analyses: Dict[str, TechnicalAnalysis],
        market_data: MarketDataSummary,
    ) -> List[TradingDecision]:
        """Generate final trading decisions based on all analyses"""
        self._log("🎯 Generating trading decisions...")

        decisions = []

        for symbol in symbols:
            try:
                technical_analysis = technical_analyses.get(symbol)
                if not technical_analysis:
                    continue

                decision = self._make_trading_decision(symbol, technical_analysis, market_data)
                decisions.append(decision)

                action_emoji = (
                    "🟢"
                    if decision.action == "BUY"
                    else "🔴" if decision.action == "SELL" else "⚪"
                )
                self._log(
                    f"{action_emoji} {symbol}: {decision.action} - "
                    f"{decision.quantity:.1%} position (confidence: {decision.confidence:.2f})"
                )

            except Exception as e:
                self._log(f"⚠️ Decision generation failed for {symbol}: {e}")

        return decisions

    def _make_trading_decision(
        self, symbol: str, technical_analysis: TechnicalAnalysis, market_data: MarketDataSummary
    ) -> TradingDecision:
        """Make individual trading decision based on available analyses"""

        # Start with technical signal
        if technical_analysis.signal:
            signal = technical_analysis.signal
            action = (
                "BUY"
                if signal.direction == "UP"
                else "SELL" if signal.direction == "DOWN" else "HOLD"
            )
            base_confidence = signal.confidence
            reasoning = f"Technical: {signal.reasoning}"

            # Simple position sizing based on confidence
            if action != "HOLD":
                # Conservative position sizing: 1-10% based on confidence
                quantity = 0.01 + (base_confidence * 0.09)  # 1% to 10%
            else:
                quantity = 0.0

        else:
            # No technical signal
            action = "HOLD"
            quantity = 0.0
            base_confidence = 0.0
            reasoning = "No technical signal detected"

        # Adjust for market conditions
        market_quality_adjustment = market_data.data_quality_score
        final_confidence = base_confidence * market_quality_adjustment

        # Reduce position size if market data quality is poor
        if market_quality_adjustment < 0.7:
            quantity *= market_quality_adjustment
            reasoning += f". Reduced size due to data quality ({market_quality_adjustment:.2f})"

        # Create market context
        current_price = market_data.price_data.get(symbol, 0)
        market_context = {
            "current_price": current_price,
            "data_quality": market_data.data_quality_score,
            "bridge_status": market_data.bridge_service_status,
            "market_conditions": technical_analysis.market_conditions,
        }

        return TradingDecision(
            symbol=symbol,
            action=action,
            quantity=quantity,
            confidence=final_confidence,
            reasoning=reasoning,
            technical_signal=(
                technical_analysis.signal.model_dump() if technical_analysis.signal else None
            ),
            market_context=market_context,
            risk_assessment=None,  # TODO: Add when risk agent is implemented
            timestamp=datetime.now(),
        )

    def _generate_price_history(
        self, symbol: str, market_data: MarketDataSummary
    ) -> List[PriceData]:
        """Generate price history for technical analysis (placeholder)"""
        current_price = market_data.price_data.get(symbol, 1.0)
        price_history = []

        # Generate 50 periods of realistic price data
        for i in range(50):
            # Simple random walk with mean reversion
            if i == 0:
                price = current_price
            else:
                # Add some volatility based on asset type
                volatility = 0.01 if symbol == "USDC" else 0.03
                change = (abs(hash(f"{symbol}{i}")) % 100 - 50) / 1000 * volatility
                price = price_history[-1].price * (1 + change)

            timestamp = datetime.now().replace(hour=i % 24)  # Simulate hourly data

            price_history.append(
                PriceData(
                    timestamp=timestamp,
                    price=price,
                    symbol=symbol,
                    volume=100000 + (hash(f"{symbol}{i}") % 50000),
                )
            )

        return price_history

    def _calculate_session_confidence(self, decisions: List[TradingDecision]) -> float:
        """Calculate overall session confidence"""
        if not decisions:
            return 0.0

        # Average confidence of non-HOLD decisions
        active_decisions = [d for d in decisions if d.action != "HOLD"]
        if not active_decisions:
            return 0.3  # Low confidence if no trades recommended

        avg_confidence = sum(d.confidence for d in active_decisions) / len(active_decisions)
        return avg_confidence

    def _log(self, message: str) -> None:
        """Log message with timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.console.print(f"[bold blue][{timestamp}][/bold blue] {message}")

    async def continuous_trading(
        self, interval_minutes: int = 15, symbols: List[str] = ["ETH", "USDC", "PRIME"]
    ) -> None:
        """Run continuous trading cycles"""
        self._log(f"🔄 Starting continuous trading every {interval_minutes} minutes")

        cycle_count = 0
        while True:
            try:
                cycle_count += 1
                self._log(f"🔄 Starting cycle #{cycle_count}")

                session = await self.execute_trading_cycle(symbols)

                # Print summary
                active_positions = [d for d in session.decisions if d.action != "HOLD"]
                if active_positions:
                    self._log(
                        f"✅ Cycle #{cycle_count} complete: "
                        f"{len(active_positions)} positions recommended"
                    )
                    for decision in active_positions:
                        self._log(
                            f"   {decision.symbol}: {decision.action} {decision.quantity:.1%}"
                        )
                else:
                    self._log(f"✅ Cycle #{cycle_count} complete: No positions recommended")

                # Wait for next cycle
                self._log(f"⏳ Waiting {interval_minutes} minutes until next cycle...")
                await asyncio.sleep(interval_minutes * 60)

            except KeyboardInterrupt:
                self._log("🛑 Stopping continuous trading")
                break
            except Exception as e:
                self._log(f"⚠️ Cycle #{cycle_count} failed: {e}")
                self._log(f"⏳ Waiting {interval_minutes} minutes before retry...")
                await asyncio.sleep(interval_minutes * 60)
