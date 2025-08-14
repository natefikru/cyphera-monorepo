"""
Technical Analysis Agent - Incorporates validated MACD strategy
Based on proven C# MACD implementation from macd-test
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Tuple

import numpy as np
from agents import Agent
from agents.run_context import RunContextWrapper as RunContext
from agents.tool import function_tool
from pydantic import BaseModel

# Import enhanced technical indicators library
try:
    from libs.technical_indicators import (
        PriceCandle, TechnicalSignal, IndicatorSuite,
        SignalGenerator, PANDAS_TA_AVAILABLE
    )
    ENHANCED_TA_AVAILABLE = True
except ImportError:
    ENHANCED_TA_AVAILABLE = False

# Import backtesting library
try:
    from libs.backtesting import (
        PriceData as BacktestPriceData, BacktestConfig, BacktestResult,
        BacktestEngine, VECTORBT_AVAILABLE
    )
    ENHANCED_BACKTESTING_AVAILABLE = True
except ImportError:
    ENHANCED_BACKTESTING_AVAILABLE = False


@dataclass
class PriceData:
    """Price data structure matching our C# implementation"""

    timestamp: datetime
    price: float
    symbol: str
    volume: float


class MACDSignal(BaseModel):
    """MACD signal output structure"""

    direction: str  # "UP", "DOWN", or "NEUTRAL"
    confidence: float  # 0.0-1.0
    reasoning: str
    macd_value: float
    signal_value: float
    histogram_value: float
    symbol: str
    timestamp: datetime


class TechnicalAnalysis(BaseModel):
    """Technical analysis output structure"""

    signal: Optional[MACDSignal]
    market_conditions: str  # "trending", "sideways", "volatile"
    analysis_confidence: float
    reasoning: str


def calculate_ema(prices: List[float], period: int) -> List[float]:
    """
    Calculate Exponential Moving Average
    Exact implementation from validated C# MACD strategy
    """
    if len(prices) < period:
        return []

    multiplier = 2.0 / (period + 1)
    ema = [sum(prices[:period]) / period]  # Start with SMA

    for i in range(period, len(prices)):
        ema_value = (prices[i] * multiplier) + (ema[-1] * (1 - multiplier))
        ema.append(ema_value)

    return ema


def calculate_macd(
    prices: List[float], fast_period: int = 12, slow_period: int = 26, signal_period: int = 9
) -> Tuple[List[float], List[float], List[float]]:
    """
    Calculate MACD using validated algorithm from C# implementation
    Returns: (macd_line, signal_line, histogram)
    """
    if len(prices) < slow_period + signal_period:
        return [], [], []

    # Calculate EMAs
    fast_ema = calculate_ema(prices, fast_period)
    slow_ema = calculate_ema(prices, slow_period)

    # Align arrays (slow EMA starts later)
    alignment_offset = slow_period - fast_period
    fast_ema_aligned = fast_ema[alignment_offset:]

    # Calculate MACD line
    macd_line = [fast - slow for fast, slow in zip(fast_ema_aligned, slow_ema)]

    # Calculate signal line (EMA of MACD)
    signal_line = calculate_ema(macd_line, signal_period)

    # Calculate histogram
    signal_alignment = len(macd_line) - len(signal_line)
    macd_aligned = macd_line[signal_alignment:]
    histogram = [macd - signal for macd, signal in zip(macd_aligned, signal_line)]

    return macd_line, signal_line, histogram


@function_tool
def analyze_macd_signal(
    ctx: RunContext, price_data: List[PriceData], symbol: str
) -> TechnicalAnalysis:
    """
    Analyze MACD signal using validated algorithm

    Args:
        price_data: List of historical price data
        symbol: Asset symbol to analyze

    Returns:
        TechnicalAnalysis with MACD signal and market assessment
    """
    if len(price_data) < 35:  # Need minimum data for MACD(12,26,9)
        return TechnicalAnalysis(
            signal=None,
            market_conditions="insufficient_data",
            analysis_confidence=0.0,
            reasoning="Insufficient price data for MACD analysis (need minimum 35 periods)",
        )

    # Extract prices
    prices = [float(p.price) for p in price_data]

    # Calculate MACD using validated algorithm
    macd_line, signal_line, histogram = calculate_macd(prices)

    if not histogram or len(histogram) < 2:
        return TechnicalAnalysis(
            signal=None,
            market_conditions="insufficient_data",
            analysis_confidence=0.0,
            reasoning="Insufficient data for MACD signal generation",
        )

    # Get latest values
    current_macd = macd_line[-1] if macd_line else 0
    current_signal = signal_line[-1] if signal_line else 0
    current_histogram = histogram[-1]
    previous_histogram = histogram[-2] if len(histogram) > 1 else 0

    # Determine signal direction using conservative criteria
    signal_direction = "NEUTRAL"
    confidence = 0.0
    reasoning = "No clear signal detected"

    # Bullish signal: histogram crosses above zero with momentum
    if (
        previous_histogram <= 0 < current_histogram
        and current_macd > current_signal
        and abs(current_histogram) > 0.001
    ):  # Minimum significance threshold
        signal_direction = "UP"
        confidence = min(0.8, abs(current_histogram) * 100)  # Scale confidence
        reasoning = (
            f"Bullish MACD crossover: histogram {current_histogram:.4f}, MACD above signal line"
        )

    # Bearish signal: histogram crosses below zero with momentum
    elif (
        previous_histogram >= 0 > current_histogram
        and current_macd < current_signal
        and abs(current_histogram) > 0.001
    ):
        signal_direction = "DOWN"
        confidence = min(0.8, abs(current_histogram) * 100)
        reasoning = (
            f"Bearish MACD crossover: histogram {current_histogram:.4f}, MACD below signal line"
        )

    # Assess market conditions
    price_volatility = np.std(prices[-10:]) / np.mean(prices[-10:]) if len(prices) >= 10 else 0

    if price_volatility > 0.05:
        market_conditions = "volatile"
    elif abs(current_macd) < 0.01:
        market_conditions = "sideways"
    else:
        market_conditions = "trending"

    # Create signal if direction is not neutral
    macd_signal = None
    if signal_direction != "NEUTRAL":
        macd_signal = MACDSignal(
            direction=signal_direction,
            confidence=confidence,
            reasoning=reasoning,
            macd_value=current_macd,
            signal_value=current_signal,
            histogram_value=current_histogram,
            symbol=symbol,
            timestamp=datetime.now(),
        )

    analysis_confidence = confidence if macd_signal else 0.3

    return TechnicalAnalysis(
        signal=macd_signal,
        market_conditions=market_conditions,
        analysis_confidence=analysis_confidence,
        reasoning=f"MACD analysis for {symbol}: {reasoning}. "
        f"Market conditions: {market_conditions}",
    )


@function_tool
def comprehensive_technical_analysis(
    ctx: RunContext, price_data: List[PriceData], symbol: str, timeframe: str = "1h"
) -> dict:
    """
    Enhanced technical analysis using 115+ indicators including quantum momentum
    
    Args:
        price_data: List of historical price data with OHLCV
        symbol: Asset symbol to analyze
        timeframe: Analysis timeframe (e.g., "1h", "4h", "1d")
    
    Returns:
        Comprehensive analysis with multiple indicator signals
    """
    if not ENHANCED_TA_AVAILABLE:
        ctx.log("Enhanced technical analysis not available, falling back to MACD only")
        return {"macd_analysis": analyze_macd_signal(ctx, price_data, symbol)}
    
    if len(price_data) < 100:
        return {
            "error": "Insufficient data for comprehensive analysis (need minimum 100 periods)",
            "macd_fallback": analyze_macd_signal(ctx, price_data, symbol)
        }
    
    try:
        # Convert PriceData to PriceCandle format
        candles = []
        for pd_item in price_data:
            # Assume OHLC data or derive from price
            candle = PriceCandle(
                timestamp=pd_item.timestamp,
                open=pd_item.price * 0.999,  # Approximate open
                high=pd_item.price * 1.001,  # Approximate high 
                low=pd_item.price * 0.999,   # Approximate low
                close=pd_item.price,
                volume=pd_item.volume
            )
            candles.append(candle)
        
        # Initialize signal generator
        signal_generator = SignalGenerator()
        
        # Generate comprehensive analysis
        indicator_suite = signal_generator.analyze_symbol(candles, symbol, timeframe)
        
        # Convert to agent-compatible format
        analysis_result = {
            "symbol": symbol,
            "timeframe": timeframe,
            "overall_signal": indicator_suite.overall_signal,
            "confidence": indicator_suite.confidence,
            "total_signals": len(indicator_suite.signals),
            "signal_breakdown": {
                signal.indicator: {
                    "signal_type": signal.signal_type,
                    "strength": signal.strength,
                    "value": signal.value,
                    "message": signal.message
                }
                for signal in indicator_suite.signals
            },
            "quantum_momentum_signals": [
                {
                    "indicator": signal.indicator,
                    "signal_type": signal.signal_type,
                    "strength": signal.strength,
                    "message": signal.message
                }
                for signal in indicator_suite.signals 
                if signal.indicator in ["AO", "STC", "TSI", "QQE", "ELDER_RAY"]
            ],
            "analysis_timestamp": indicator_suite.analysis_timestamp,
            "macd_analysis": analyze_macd_signal(ctx, price_data, symbol)  # Keep original MACD for comparison
        }
        
        ctx.log(f"Comprehensive analysis for {symbol}: {indicator_suite.overall_signal} "
               f"(confidence: {indicator_suite.confidence:.2f}) "
               f"with {len(indicator_suite.signals)} indicators")
        
        return analysis_result
        
    except Exception as e:
        ctx.log(f"Error in comprehensive analysis: {e}, falling back to MACD")
        return {
            "error": str(e),
            "macd_fallback": analyze_macd_signal(ctx, price_data, symbol)
        }


@function_tool
def backtest_strategy(
    ctx: RunContext,
    price_data: List[PriceData], 
    strategy: str = "macd",
    symbol: str = "ETH",
    initial_cash: float = 100000.0,
    fees: float = 0.001
) -> dict:
    """
    Backtest trading strategies using vectorbt
    
    Args:
        price_data: Historical price data for backtesting
        strategy: Strategy to test ("macd", "rsi", "bollinger", "buy_hold")
        symbol: Asset symbol
        initial_cash: Starting capital
        fees: Trading fees (0.1% default)
    
    Returns:
        Comprehensive backtest results with performance metrics
    """
    if not ENHANCED_BACKTESTING_AVAILABLE:
        ctx.log("Enhanced backtesting not available, vectorbt library not installed")
        return {
            "error": "Backtesting library not available - vectorbt not installed",
            "strategy_tested": strategy,
            "symbol": symbol
        }
    
    if len(price_data) < 50:
        return {
            "error": f"Insufficient data for backtesting: {len(price_data)} periods (minimum 50)",
            "strategy_tested": strategy,
            "symbol": symbol
        }
    
    try:
        # Convert PriceData to BacktestPriceData format
        backtest_prices = []
        for pd_item in price_data:
            backtest_price = BacktestPriceData(
                timestamp=pd_item.timestamp,
                open=pd_item.price * 0.999,   # Approximate OHLC from close price
                high=pd_item.price * 1.002,
                low=pd_item.price * 0.998,
                close=pd_item.price,
                volume=pd_item.volume
            )
            backtest_prices.append(backtest_price)
        
        # Configure backtest
        config = BacktestConfig(
            initial_cash=initial_cash,
            fees=fees,
            slippage=0.0005,  # 0.05% slippage
            risk_free_rate=0.02
        )
        
        # Initialize backtest engine
        engine = BacktestEngine()
        
        # Run backtest
        result = engine.backtest_strategy(backtest_prices, strategy, config)
        
        # Convert to agent-compatible format
        backtest_analysis = {
            "strategy_tested": strategy,
            "symbol": symbol,
            "total_return": result.total_return,
            "annualized_return": result.annualized_return,
            "volatility": result.volatility,
            "sharpe_ratio": result.sharpe_ratio,
            "max_drawdown": result.max_drawdown,
            "win_rate": result.win_rate,
            "profit_factor": result.profit_factor,
            "total_trades": result.total_trades,
            "final_value": result.final_value,
            "periods_tested": len(price_data),
            "config": {
                "initial_cash": initial_cash,
                "fees": fees,
                "slippage": config.slippage
            },
            "backtest_timestamp": result.timestamp
        }
        
        ctx.log(f"Backtested {strategy} strategy on {symbol}: "
               f"{result.total_return:.1%} return, "
               f"Sharpe: {result.sharpe_ratio:.2f}, "
               f"Max DD: {result.max_drawdown:.1%}, "
               f"{result.total_trades} trades")
        
        return backtest_analysis
        
    except Exception as e:
        ctx.log(f"Error in backtesting: {e}")
        return {
            "error": str(e),
            "strategy_tested": strategy,
            "symbol": symbol
        }


technical_agent = Agent(
    name="technical_analyst",
    instructions="""You are a crypto technical analyst specializing in Base chain ecosystem assets.

Your role:
- Analyze MACD signals for trading opportunities using validated C# implementation
- Provide comprehensive technical analysis with 115+ indicators including quantum momentum
- Assess market conditions and trend strength across multiple timeframes
- Provide conservative, high-confidence signals only
- Focus on Base L2 tokens: ETH, USDC, PRIME, AERO

Analysis approach:
- Primary: Use validated MACD(12,26,9) strategy from proven C# implementation
- Enhanced: Use comprehensive technical indicators (RSI, Bollinger Bands, Stochastic, Volume)
- Quantum Momentum: Leverage Awesome Oscillator, Schaff Trend Cycle, True Strength Index, QQE, Elder Ray
- Only generate signals on strong momentum confirmations across multiple indicators
- Conservative bias - better to miss opportunities than generate false signals
- Consider volume and market context with correlation analysis

Available functions:
- analyze_macd_signal: Original validated MACD analysis
- comprehensive_technical_analysis: 115+ indicators with quantum momentum signals
- backtest_strategy: Backtest trading strategies using vectorbt with performance metrics

Always respond with valid JSON in this format:
{
  "signal": {
    "direction": "UP" | "DOWN" | "NEUTRAL",
    "confidence": 0.0-1.0,
    "reasoning": "detailed technical analysis",
    "macd_value": number,
    "signal_value": number,
    "histogram_value": number,
    "symbol": "string",
    "timestamp": "ISO datetime"
  },
  "market_conditions": "trending" | "sideways" | "volatile",
  "analysis_confidence": 0.0-1.0,
  "reasoning": "overall market analysis"
}""",
    model="gpt-4o",
    tools=[analyze_macd_signal, comprehensive_technical_analysis, backtest_strategy],
)
