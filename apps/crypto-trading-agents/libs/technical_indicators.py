"""
Technical Indicators Library
Comprehensive technical analysis using pandas-ta with 115+ indicators
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Union

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict

# Suppress pandas-ta warnings for cleaner output
warnings.filterwarnings("ignore", category=FutureWarning, module="pandas_ta")

try:
    import pandas_ta as ta
    PANDAS_TA_AVAILABLE = True
except ImportError:
    PANDAS_TA_AVAILABLE = False
    ta = None


@dataclass
class PriceCandle:
    """Single price candle data"""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class TechnicalSignal(BaseModel):
    """Technical analysis signal output"""
    
    model_config = ConfigDict(extra="forbid")
    
    indicator: str  # RSI, MACD, BB, etc.
    signal_type: str  # BUY, SELL, NEUTRAL
    strength: float  # 0.0 to 1.0
    value: float  # Current indicator value
    threshold: Optional[float] = None  # Signal threshold if applicable
    message: str  # Human readable explanation
    timestamp: datetime


class IndicatorSuite(BaseModel):
    """Complete technical analysis suite results"""
    
    model_config = ConfigDict(extra="forbid")
    
    symbol: str
    timeframe: str
    signals: List[TechnicalSignal]
    overall_signal: str  # STRONG_BUY, BUY, NEUTRAL, SELL, STRONG_SELL
    confidence: float  # 0.0 to 1.0
    analysis_timestamp: datetime


class TechnicalIndicators:
    """
    Comprehensive technical indicators calculator using pandas-ta
    
    Features:
    - 115+ technical indicators
    - Multiple timeframe analysis  
    - Signal generation and interpretation
    - Customizable indicator parameters
    """
    
    def __init__(self):
        if not PANDAS_TA_AVAILABLE:
            raise ImportError(
                "pandas-ta is required but not installed. "
                "Install with: pip install pandas-ta"
            )
        
        # Default indicator parameters
        self.default_params = {
            "rsi_period": 14,
            "macd_fast": 12,
            "macd_slow": 26, 
            "macd_signal": 9,
            "bb_period": 20,
            "bb_std": 2,
            "ema_periods": [9, 21, 50],
            "sma_periods": [20, 50, 200],
            "stoch_k": 14,
            "stoch_d": 3,
            "atr_period": 14,
            "adx_period": 14,
        }
        
        # Signal thresholds
        self.thresholds = {
            "rsi_oversold": 30,
            "rsi_overbought": 70,
            "stoch_oversold": 20,
            "stoch_overbought": 80,
            "adx_trending": 25,
            "volume_surge": 1.5,  # 1.5x average volume
        }
    
    def create_dataframe(self, candles: List[PriceCandle]) -> pd.DataFrame:
        """Convert price candles to pandas DataFrame"""
        if not candles:
            raise ValueError("No candles provided")
        
        data = []
        for candle in candles:
            data.append({
                "timestamp": candle.timestamp,
                "open": candle.open,
                "high": candle.high,
                "low": candle.low,
                "close": candle.close,
                "volume": candle.volume,
            })
        
        df = pd.DataFrame(data)
        df.set_index("timestamp", inplace=True)
        df.sort_index(inplace=True)
        
        # Ensure proper data types
        numeric_columns = ["open", "high", "low", "close", "volume"]
        df[numeric_columns] = df[numeric_columns].astype(float)
        
        return df
    
    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate comprehensive set of technical indicators"""
        if len(df) < 50:
            raise ValueError("Insufficient data: need at least 50 periods for reliable indicators")
        
        # Create a copy to avoid modifying original
        result_df = df.copy()
        
        # 1. Trend Indicators
        result_df = self._add_trend_indicators(result_df)
        
        # 2. Momentum Indicators  
        result_df = self._add_momentum_indicators(result_df)
        
        # 3. Volatility Indicators
        result_df = self._add_volatility_indicators(result_df)
        
        # 4. Volume Indicators
        result_df = self._add_volume_indicators(result_df)
        
        # 5. Support/Resistance Levels
        result_df = self._add_support_resistance(result_df)
        
        return result_df
    
    def _add_trend_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add trend-following indicators"""
        
        # Moving Averages
        for period in self.default_params["sma_periods"]:
            df[f"SMA_{period}"] = ta.sma(df["close"], length=period)
            
        for period in self.default_params["ema_periods"]:
            df[f"EMA_{period}"] = ta.ema(df["close"], length=period)
        
        # MACD
        macd_data = ta.macd(
            df["close"], 
            fast=self.default_params["macd_fast"],
            slow=self.default_params["macd_slow"],
            signal=self.default_params["macd_signal"]
        )
        if macd_data is not None:
            df = pd.concat([df, macd_data], axis=1)
        
        # ADX (Average Directional Index)
        adx_data = ta.adx(
            df["high"], df["low"], df["close"], 
            length=self.default_params["adx_period"]
        )
        if adx_data is not None:
            df = pd.concat([df, adx_data], axis=1)
        
        # Parabolic SAR
        sar = ta.psar(df["high"], df["low"], df["close"])
        if sar is not None:
            df = pd.concat([df, sar], axis=1)
        
        # Ichimoku Cloud
        ichimoku = ta.ichimoku(df["high"], df["low"], df["close"])
        if ichimoku is not None:
            df = pd.concat([df, ichimoku[0]], axis=1)  # Base conversion line
            df = pd.concat([df, ichimoku[1]], axis=1)  # Base baseline
        
        return df
    
    def _add_momentum_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add momentum oscillators"""
        
        # RSI
        df["RSI"] = ta.rsi(df["close"], length=self.default_params["rsi_period"])
        
        # Stochastic Oscillator
        stoch = ta.stoch(
            df["high"], df["low"], df["close"],
            k=self.default_params["stoch_k"],
            d=self.default_params["stoch_d"]
        )
        if stoch is not None:
            df = pd.concat([df, stoch], axis=1)
        
        # Williams %R
        df["WILLR"] = ta.willr(df["high"], df["low"], df["close"], length=14)
        
        # Commodity Channel Index
        df["CCI"] = ta.cci(df["high"], df["low"], df["close"], length=20)
        
        # Rate of Change
        df["ROC"] = ta.roc(df["close"], length=10)
        
        # Money Flow Index
        df["MFI"] = ta.mfi(df["high"], df["low"], df["close"], df["volume"].astype(float), length=14)
        
        # Quantum Momentum Indicators
        df = self._add_quantum_momentum_indicators(df)
        
        return df
    
    def _add_volatility_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add volatility indicators"""
        
        # Bollinger Bands
        bb = ta.bbands(
            df["close"], 
            length=self.default_params["bb_period"],
            std=self.default_params["bb_std"]
        )
        if bb is not None:
            df = pd.concat([df, bb], axis=1)
        
        # Average True Range
        df["ATR"] = ta.atr(df["high"], df["low"], df["close"], length=self.default_params["atr_period"])
        
        # Donchian Channels
        donchian = ta.donchian(df["high"], df["low"], length=20)
        if donchian is not None:
            df = pd.concat([df, donchian], axis=1)
        
        # Keltner Channels
        kc = ta.kc(df["high"], df["low"], df["close"], length=20)
        if kc is not None:
            df = pd.concat([df, kc], axis=1)
        
        return df
    
    def _add_volume_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add volume-based indicators"""
        
        # Volume SMA
        df["Volume_SMA"] = ta.sma(df["volume"].astype(float), length=20)
        
        # On-Balance Volume
        df["OBV"] = ta.obv(df["close"], df["volume"].astype(float))
        
        # Volume Rate of Change
        df["VROC"] = ta.roc(df["volume"].astype(float), length=10)
        
        # Accumulation/Distribution Line
        df["AD"] = ta.ad(df["high"], df["low"], df["close"], df["volume"].astype(float))
        
        # Chaikin Money Flow
        df["CMF"] = ta.cmf(df["high"], df["low"], df["close"], df["volume"].astype(float), length=20)
        
        return df
    
    def _add_support_resistance(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add support and resistance levels"""
        
        # Pivot Points
        pivot = ta.pvt(df["close"], df["volume"].astype(float))
        if pivot is not None:
            df["PVT"] = pivot
        
        # Fibonacci Retracements (simplified)
        high_20 = df["high"].rolling(20).max()
        low_20 = df["low"].rolling(20).min()
        diff = high_20 - low_20
        
        df["FIB_23.6"] = high_20 - (diff * 0.236)
        df["FIB_38.2"] = high_20 - (diff * 0.382)
        df["FIB_50.0"] = high_20 - (diff * 0.500)
        df["FIB_61.8"] = high_20 - (diff * 0.618)
        
        return df
    
    def generate_signals(
        self, 
        df: pd.DataFrame, 
        symbol: str = "CRYPTO",
        timeframe: str = "1h"
    ) -> IndicatorSuite:
        """Generate trading signals from calculated indicators"""
        
        if len(df) == 0:
            raise ValueError("No data available for signal generation")
        
        # Get latest values (most recent row)
        latest = df.iloc[-1]
        signals = []
        
        # 1. RSI Signals
        if "RSI" in df.columns and not pd.isna(latest["RSI"]):
            signals.append(self._generate_rsi_signal(latest["RSI"]))
        
        # 2. MACD Signals
        if all(col in df.columns for col in ["MACD_12_26_9", "MACDs_12_26_9", "MACDh_12_26_9"]):
            signals.append(self._generate_macd_signal(latest, df))
        
        # 3. Bollinger Bands Signals
        if all(col in df.columns for col in ["BBL_20_2.0", "BBU_20_2.0"]):
            signals.append(self._generate_bb_signal(latest))
        
        # 4. Stochastic Signals
        if all(col in df.columns for col in ["STOCHk_14_3_3", "STOCHd_14_3_3"]):
            signals.append(self._generate_stoch_signal(latest))
        
        # 5. Volume Signals
        if "Volume_SMA" in df.columns:
            signals.append(self._generate_volume_signal(latest))
        
        # 6. Trend Signals (EMA crossover)
        if all(col in df.columns for col in ["EMA_9", "EMA_21"]):
            signals.append(self._generate_ema_signal(latest, df))
        
        # 7. Quantum Momentum Signals
        if "AO" in df.columns:
            signals.append(self._generate_awesome_oscillator_signal(latest, df))
        
        if "STC" in df.columns:
            signals.append(self._generate_stc_signal(latest))
        
        if "TSI" in df.columns:
            signals.append(self._generate_tsi_signal(latest))
        
        if "QQE" in df.columns:
            signals.append(self._generate_qqe_signal(latest, df))
        
        if all(col in df.columns for col in ["ELDER_BULL", "ELDER_BEAR"]):
            signals.append(self._generate_elder_ray_signal(latest))
        
        # Calculate overall signal
        overall_signal, confidence = self._calculate_overall_signal(signals)
        
        return IndicatorSuite(
            symbol=symbol,
            timeframe=timeframe,
            signals=signals,
            overall_signal=overall_signal,
            confidence=confidence,
            analysis_timestamp=datetime.now()
        )
    
    def _generate_rsi_signal(self, rsi_value: float) -> TechnicalSignal:
        """Generate RSI-based signal"""
        if rsi_value <= self.thresholds["rsi_oversold"]:
            signal_type = "BUY"
            strength = min(1.0, (self.thresholds["rsi_oversold"] - rsi_value) / 10)
            message = f"RSI oversold at {rsi_value:.1f}"
        elif rsi_value >= self.thresholds["rsi_overbought"]:
            signal_type = "SELL"
            strength = min(1.0, (rsi_value - self.thresholds["rsi_overbought"]) / 10)
            message = f"RSI overbought at {rsi_value:.1f}"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = f"RSI neutral at {rsi_value:.1f}"
        
        return TechnicalSignal(
            indicator="RSI",
            signal_type=signal_type,
            strength=strength,
            value=rsi_value,
            threshold=self.thresholds["rsi_oversold"] if signal_type == "BUY" else self.thresholds["rsi_overbought"],
            message=message,
            timestamp=datetime.now()
        )
    
    def _generate_macd_signal(self, latest: pd.Series, df: pd.DataFrame) -> TechnicalSignal:
        """Generate MACD-based signal"""
        macd = latest["MACD_12_26_9"]
        signal_line = latest["MACDs_12_26_9"]
        histogram = latest["MACDh_12_26_9"]
        
        # Check for crossover by looking at previous values
        if len(df) > 1:
            prev_macd = df.iloc[-2]["MACD_12_26_9"]
            prev_signal = df.iloc[-2]["MACDs_12_26_9"]
            
            # Bullish crossover
            if macd > signal_line and prev_macd <= prev_signal:
                signal_type = "BUY"
                strength = min(1.0, abs(histogram) / abs(macd) if macd != 0 else 0.5)
                message = "MACD bullish crossover"
            # Bearish crossover
            elif macd < signal_line and prev_macd >= prev_signal:
                signal_type = "SELL"
                strength = min(1.0, abs(histogram) / abs(macd) if macd != 0 else 0.5)
                message = "MACD bearish crossover"
            else:
                signal_type = "NEUTRAL"
                strength = 0.0
                message = f"MACD no crossover (MACD: {macd:.4f}, Signal: {signal_line:.4f})"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = "Insufficient data for MACD crossover"
        
        return TechnicalSignal(
            indicator="MACD",
            signal_type=signal_type,
            strength=strength,
            value=histogram,
            message=message,
            timestamp=datetime.now()
        )
    
    def _generate_bb_signal(self, latest: pd.Series) -> TechnicalSignal:
        """Generate Bollinger Bands signal"""
        close = latest["close"]
        bb_upper = latest["BBU_20_2.0"]
        bb_lower = latest["BBL_20_2.0"]
        bb_middle = (bb_upper + bb_lower) / 2
        
        # Calculate position within bands
        bb_width = bb_upper - bb_lower
        if bb_width > 0:
            position = (close - bb_lower) / bb_width
        else:
            position = 0.5
        
        if close <= bb_lower:
            signal_type = "BUY"
            strength = min(1.0, (bb_lower - close) / bb_lower if bb_lower > 0 else 0.5)
            message = "Price at lower Bollinger Band"
        elif close >= bb_upper:
            signal_type = "SELL"  
            strength = min(1.0, (close - bb_upper) / bb_upper if bb_upper > 0 else 0.5)
            message = "Price at upper Bollinger Band"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = f"Price within Bollinger Bands ({position:.1%})"
        
        return TechnicalSignal(
            indicator="BB",
            signal_type=signal_type,
            strength=strength,
            value=position,
            message=message,
            timestamp=datetime.now()
        )
    
    def _generate_stoch_signal(self, latest: pd.Series) -> TechnicalSignal:
        """Generate Stochastic signal"""
        stoch_k = latest["STOCHk_14_3_3"]
        stoch_d = latest["STOCHd_14_3_3"]
        
        if stoch_k <= self.thresholds["stoch_oversold"] and stoch_d <= self.thresholds["stoch_oversold"]:
            signal_type = "BUY"
            strength = min(1.0, (self.thresholds["stoch_oversold"] - min(stoch_k, stoch_d)) / 10)
            message = f"Stochastic oversold (K:{stoch_k:.1f}, D:{stoch_d:.1f})"
        elif stoch_k >= self.thresholds["stoch_overbought"] and stoch_d >= self.thresholds["stoch_overbought"]:
            signal_type = "SELL"
            strength = min(1.0, (max(stoch_k, stoch_d) - self.thresholds["stoch_overbought"]) / 10)
            message = f"Stochastic overbought (K:{stoch_k:.1f}, D:{stoch_d:.1f})"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = f"Stochastic neutral (K:{stoch_k:.1f}, D:{stoch_d:.1f})"
        
        return TechnicalSignal(
            indicator="STOCH",
            signal_type=signal_type,
            strength=strength,
            value=(stoch_k + stoch_d) / 2,
            message=message,
            timestamp=datetime.now()
        )
    
    def _generate_volume_signal(self, latest: pd.Series) -> TechnicalSignal:
        """Generate volume-based signal"""
        current_volume = latest["volume"]
        avg_volume = latest["Volume_SMA"]
        
        if avg_volume > 0:
            volume_ratio = current_volume / avg_volume
        else:
            volume_ratio = 1.0
        
        if volume_ratio >= self.thresholds["volume_surge"]:
            signal_type = "BUY"  # High volume could indicate breakout
            strength = min(1.0, (volume_ratio - 1.0) / 2.0)
            message = f"Volume surge: {volume_ratio:.1f}x average"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = f"Volume normal: {volume_ratio:.1f}x average"
        
        return TechnicalSignal(
            indicator="VOLUME",
            signal_type=signal_type,
            strength=strength,
            value=volume_ratio,
            threshold=self.thresholds["volume_surge"],
            message=message,
            timestamp=datetime.now()
        )
    
    def _generate_ema_signal(self, latest: pd.Series, df: pd.DataFrame) -> TechnicalSignal:
        """Generate EMA crossover signal"""
        ema_short = latest["EMA_9"]
        ema_long = latest["EMA_21"]
        
        if len(df) > 1:
            prev_short = df.iloc[-2]["EMA_9"]
            prev_long = df.iloc[-2]["EMA_21"]
            
            # Golden cross
            if ema_short > ema_long and prev_short <= prev_long:
                signal_type = "BUY"
                strength = min(1.0, (ema_short - ema_long) / ema_long if ema_long > 0 else 0.5)
                message = "EMA 9/21 golden cross"
            # Death cross
            elif ema_short < ema_long and prev_short >= prev_long:
                signal_type = "SELL"
                strength = min(1.0, (ema_long - ema_short) / ema_long if ema_long > 0 else 0.5)
                message = "EMA 9/21 death cross"
            else:
                signal_type = "NEUTRAL"
                strength = 0.0
                message = f"EMA 9/21 no crossover (9:{ema_short:.2f}, 21:{ema_long:.2f})"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = "Insufficient data for EMA crossover"
        
        return TechnicalSignal(
            indicator="EMA_CROSS",
            signal_type=signal_type,
            strength=strength,
            value=ema_short - ema_long,
            message=message,
            timestamp=datetime.now()
        )
    
    def _calculate_overall_signal(self, signals: List[TechnicalSignal]) -> tuple[str, float]:
        """Calculate overall signal from individual indicators"""
        if not signals:
            return "NEUTRAL", 0.0
        
        buy_strength = sum(s.strength for s in signals if s.signal_type == "BUY")
        sell_strength = sum(s.strength for s in signals if s.signal_type == "SELL")
        total_signals = len(signals)
        
        # Normalize strengths
        net_strength = (buy_strength - sell_strength) / total_signals if total_signals > 0 else 0.0
        confidence = (buy_strength + sell_strength) / total_signals if total_signals > 0 else 0.0
        
        # Determine overall signal
        if net_strength > 0.5:
            overall = "STRONG_BUY"
        elif net_strength > 0.1:
            overall = "BUY"
        elif net_strength < -0.5:
            overall = "STRONG_SELL"
        elif net_strength < -0.1:
            overall = "SELL"
        else:
            overall = "NEUTRAL"
        
        return overall, min(1.0, confidence)
    
    def _generate_awesome_oscillator_signal(self, latest: pd.Series, df: pd.DataFrame) -> TechnicalSignal:
        """Generate Awesome Oscillator quantum momentum signal"""
        ao_current = latest["AO"]
        
        if len(df) > 1:
            ao_prev = df.iloc[-2]["AO"]
            
            # Quantum momentum: AO crossing zero line
            if ao_current > 0 and ao_prev <= 0:
                signal_type = "BUY"
                strength = min(1.0, abs(ao_current) / (abs(ao_current) + 0.001))
                message = "AO crossed above zero - quantum momentum bullish"
            elif ao_current < 0 and ao_prev >= 0:
                signal_type = "SELL"
                strength = min(1.0, abs(ao_current) / (abs(ao_current) + 0.001))
                message = "AO crossed below zero - quantum momentum bearish"
            # Twin peaks pattern (advanced quantum momentum)
            elif ao_current > ao_prev and ao_current > 0:
                signal_type = "BUY"
                strength = min(0.7, abs(ao_current - ao_prev) / abs(ao_current))
                message = "AO increasing above zero - quantum momentum strengthening"
            elif ao_current < ao_prev and ao_current < 0:
                signal_type = "SELL" 
                strength = min(0.7, abs(ao_current - ao_prev) / abs(ao_current))
                message = "AO decreasing below zero - quantum momentum weakening"
            else:
                signal_type = "NEUTRAL"
                strength = 0.0
                message = f"AO neutral at {ao_current:.4f}"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = "Insufficient data for AO analysis"
        
        return TechnicalSignal(
            indicator="AO",
            signal_type=signal_type,
            strength=strength,
            value=ao_current,
            message=message,
            timestamp=datetime.now()
        )
    
    def _generate_stc_signal(self, latest: pd.Series) -> TechnicalSignal:
        """Generate Schaff Trend Cycle quantum momentum signal"""
        stc_value = latest["STC"]
        
        # STC quantum momentum thresholds
        if stc_value <= 25:
            signal_type = "BUY"
            strength = min(1.0, (25 - stc_value) / 25)
            message = f"STC oversold at {stc_value:.1f} - quantum momentum reversal"
        elif stc_value >= 75:
            signal_type = "SELL"
            strength = min(1.0, (stc_value - 75) / 25)
            message = f"STC overbought at {stc_value:.1f} - quantum momentum reversal"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = f"STC neutral at {stc_value:.1f}"
        
        return TechnicalSignal(
            indicator="STC",
            signal_type=signal_type,
            strength=strength,
            value=stc_value,
            threshold=25 if signal_type == "BUY" else 75,
            message=message,
            timestamp=datetime.now()
        )
    
    def _generate_tsi_signal(self, latest: pd.Series) -> TechnicalSignal:
        """Generate True Strength Index quantum momentum signal"""
        tsi_value = latest["TSI"]
        
        # TSI quantum momentum analysis
        if tsi_value > 25:
            signal_type = "BUY"
            strength = min(1.0, (tsi_value - 25) / 75)
            message = f"TSI strong bullish momentum at {tsi_value:.1f}"
        elif tsi_value < -25:
            signal_type = "SELL"
            strength = min(1.0, abs(tsi_value + 25) / 75)
            message = f"TSI strong bearish momentum at {tsi_value:.1f}"
        elif tsi_value > 0:
            signal_type = "BUY"
            strength = min(0.5, tsi_value / 25)
            message = f"TSI weak bullish momentum at {tsi_value:.1f}"
        elif tsi_value < 0:
            signal_type = "SELL"
            strength = min(0.5, abs(tsi_value) / 25)
            message = f"TSI weak bearish momentum at {tsi_value:.1f}"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = "TSI at zero - no momentum"
        
        return TechnicalSignal(
            indicator="TSI",
            signal_type=signal_type,
            strength=strength,
            value=tsi_value,
            message=message,
            timestamp=datetime.now()
        )
    
    def _generate_qqe_signal(self, latest: pd.Series, df: pd.DataFrame) -> TechnicalSignal:
        """Generate QQE quantum momentum signal"""
        qqe_value = latest["QQE"]
        
        if len(df) > 1:
            qqe_prev = df.iloc[-2]["QQE"]
            
            # QQE quantum momentum crossover analysis
            if qqe_value > 50 and qqe_prev <= 50:
                signal_type = "BUY"
                strength = min(1.0, (qqe_value - 50) / 50)
                message = "QQE crossed above 50 - quantum momentum breakout"
            elif qqe_value < 50 and qqe_prev >= 50:
                signal_type = "SELL"
                strength = min(1.0, (50 - qqe_value) / 50)
                message = "QQE crossed below 50 - quantum momentum breakdown"
            else:
                # Trend continuation
                if qqe_value > 70:
                    signal_type = "BUY"
                    strength = min(0.6, (qqe_value - 70) / 30)
                    message = f"QQE strong bullish quantum momentum at {qqe_value:.1f}"
                elif qqe_value < 30:
                    signal_type = "SELL"
                    strength = min(0.6, (30 - qqe_value) / 30)
                    message = f"QQE strong bearish quantum momentum at {qqe_value:.1f}"
                else:
                    signal_type = "NEUTRAL"
                    strength = 0.0
                    message = f"QQE neutral quantum momentum at {qqe_value:.1f}"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = "Insufficient data for QQE analysis"
        
        return TechnicalSignal(
            indicator="QQE",
            signal_type=signal_type,
            strength=strength,
            value=qqe_value,
            message=message,
            timestamp=datetime.now()
        )
    
    def _generate_elder_ray_signal(self, latest: pd.Series) -> TechnicalSignal:
        """Generate Elder Ray quantum momentum signal"""
        bull_power = latest["ELDER_BULL"]
        bear_power = latest["ELDER_BEAR"]
        
        # Elder Ray quantum momentum analysis
        if bull_power > 0 and bear_power > 0:
            signal_type = "BUY"
            strength = min(1.0, bull_power / (bull_power + abs(bear_power)))
            message = f"Bulls dominant - quantum momentum bullish (Bull:{bull_power:.3f}, Bear:{bear_power:.3f})"
        elif bull_power < 0 and bear_power < 0:
            signal_type = "SELL"
            strength = min(1.0, abs(bear_power) / (abs(bear_power) + bull_power))
            message = f"Bears dominant - quantum momentum bearish (Bull:{bull_power:.3f}, Bear:{bear_power:.3f})"
        elif bull_power > 0 and bear_power < 0:
            # Mixed signals - use relative strength
            total_power = abs(bull_power) + abs(bear_power)
            bull_ratio = abs(bull_power) / total_power if total_power > 0 else 0.5
            
            if bull_ratio > 0.6:
                signal_type = "BUY"
                strength = bull_ratio - 0.5
                message = "Bulls stronger - quantum momentum moderately bullish"
            else:
                signal_type = "NEUTRAL"
                strength = 0.0
                message = "Bulls vs Bears balanced - quantum momentum neutral"
        else:
            signal_type = "NEUTRAL"
            strength = 0.0
            message = "Elder Ray signals unclear"
        
        return TechnicalSignal(
            indicator="ELDER_RAY",
            signal_type=signal_type,
            strength=strength,
            value=bull_power - bear_power,  # Net power
            message=message,
            timestamp=datetime.now()
        )
    
    def _add_quantum_momentum_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add quantum momentum indicators for advanced momentum strategies"""
        
        # Awesome Oscillator (AO) - Quantum momentum based on midpoint momentum
        df["AO"] = ta.ao(df["high"], df["low"])
        
        # Acceleration/Deceleration Oscillator  
        if "AO" in df.columns:
            df["AC"] = ta.sma(df["AO"], length=5) - df["AO"]
        
        # Schaff Trend Cycle (STC) - Advanced momentum with cycle analysis
        stc_result = ta.stc(df["close"])
        if stc_result is not None and not stc_result.empty:
            if isinstance(stc_result, pd.DataFrame):
                # Take the first column if it's a DataFrame
                df["STC"] = stc_result.iloc[:, 0]
            else:
                df["STC"] = stc_result
        
        # StochRSI - Quantum momentum combining stochastic and RSI
        stochrsi = ta.stochrsi(df["close"], length=14, rsi_length=14, k=3, d=3)
        if stochrsi is not None:
            df = pd.concat([df, stochrsi], axis=1)
        
        # True Strength Index (TSI) - Double smoothed momentum
        tsi_result = ta.tsi(df["close"], fast=25, slow=13)
        if tsi_result is not None and not tsi_result.empty:
            if isinstance(tsi_result, pd.DataFrame):
                # Take the first column if it's a DataFrame
                df["TSI"] = tsi_result.iloc[:, 0]
            else:
                df["TSI"] = tsi_result
        
        # Squeeze Momentum - Quantum momentum based on volatility compression
        squeeze = ta.squeeze(df["high"], df["low"], df["close"], length=20, scalar=2.0)
        if squeeze is not None:
            df = pd.concat([df, squeeze], axis=1)
        
        # QQE (Quantitative Qualitative Estimation) - Advanced momentum
        qqe_result = ta.qqe(df["close"], length=14, smooth=5)
        if qqe_result is not None and not qqe_result.empty:
            if isinstance(qqe_result, pd.DataFrame):
                # Take the first column if it's a DataFrame
                df["QQE"] = qqe_result.iloc[:, 0]
            else:
                df["QQE"] = qqe_result
        
        # Psychological Line (PSL) - Quantum psychological momentum
        psl_result = ta.psl(df["close"], length=12)
        if psl_result is not None and not psl_result.empty:
            if isinstance(psl_result, pd.DataFrame):
                # Take the first column if it's a DataFrame
                df["PSL"] = psl_result.iloc[:, 0]
            else:
                df["PSL"] = psl_result
        
        # Relative Vigor Index (RVI) - Momentum based on closing price vigor
        try:
            rvi = ta.rvi(df["open"], df["high"], df["low"], df["close"], length=14)
            if rvi is not None:
                df = pd.concat([df, rvi], axis=1)
        except (TypeError, AttributeError):
            # RVI might not be available or have different parameters
            pass
        
        # Elder Ray Index - Quantum momentum based on bulls and bears power
        df["ELDER_BULL"] = df["high"] - ta.ema(df["close"], length=13)
        df["ELDER_BEAR"] = df["low"] - ta.ema(df["close"], length=13)
        
        # Momentum Multiple Time Frame Analysis
        for period in [5, 10, 20, 50]:
            df[f"MOM_{period}"] = ta.mom(df["close"], length=period)
        
        # Ultimate Oscillator - Multi-timeframe quantum momentum
        uo_result = ta.uo(df["high"], df["low"], df["close"])
        if uo_result is not None and not uo_result.empty:
            if isinstance(uo_result, pd.DataFrame):
                df["UO"] = uo_result.iloc[:, 0]
            else:
                df["UO"] = uo_result
        
        # Know Sure Thing (KST) - Complex quantum momentum oscillator
        kst_result = ta.kst(df["close"])
        if kst_result is not None and not kst_result.empty:
            if isinstance(kst_result, pd.DataFrame):
                df["KST"] = kst_result.iloc[:, 0]
            else:
                df["KST"] = kst_result
        
        return df


class SignalGenerator:
    """High-level signal generator using technical indicators"""
    
    def __init__(self):
        self.indicators = TechnicalIndicators()
    
    def analyze_symbol(
        self, 
        candles: List[PriceCandle], 
        symbol: str = "CRYPTO",
        timeframe: str = "1h"
    ) -> IndicatorSuite:
        """Complete technical analysis for a symbol"""
        
        if len(candles) < 50:
            raise ValueError(f"Insufficient data: {len(candles)} candles (minimum 50 required)")
        
        # Convert to DataFrame
        df = self.indicators.create_dataframe(candles)
        
        # Calculate all indicators
        df_with_indicators = self.indicators.calculate_all_indicators(df)
        
        # Generate signals
        return self.indicators.generate_signals(df_with_indicators, symbol, timeframe)
    
    def get_available_indicators(self) -> List[str]:
        """Get list of available indicators"""
        return [
            "RSI", "MACD", "Bollinger Bands", "Stochastic", "Volume", 
            "EMA Crossover", "SMA", "ADX", "Parabolic SAR", "Ichimoku",
            "Williams %R", "CCI", "ROC", "MFI", "ATR", "Donchian Channels",
            "Keltner Channels", "OBV", "CMF", "Fibonacci Retracements",
            # Quantum Momentum Indicators
            "Awesome Oscillator", "Schaff Trend Cycle", "True Strength Index",
            "QQE", "Elder Ray", "StochRSI", "Squeeze Momentum", "Ultimate Oscillator",
            "Know Sure Thing", "Psychological Line", "Relative Vigor Index"
        ]