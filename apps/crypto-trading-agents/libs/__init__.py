"""
Quantitative Finance Library Components
Modular, testable components for trading system enhancement
"""

__version__ = "1.0.0"

# Import order: base utilities first, then specialized components
from .technical_indicators import *
from .portfolio_optimization import *
# from .crypto_data import *  # TODO: Create crypto_data.py
from .performance_analytics import *
from .backtesting import *

__all__ = [
    # Technical Analysis
    "TechnicalIndicators",
    "IndicatorSuite", 
    "SignalGenerator",
    
    # Portfolio Optimization
    "PortfolioOptimizer",
    "EfficientFrontier",
    "RiskModels",
    
    # Crypto Data
    "CryptoDataProvider",
    "ExchangeConnector",
    "PriceAggregator",
    
    # Performance Analytics
    "PerformanceAnalyzer",
    "RiskMetrics",
    "ReportGenerator",
    
    # Backtesting
    "BacktestEngine",
    "StrategyValidator",
    "PerformanceEvaluator",
]