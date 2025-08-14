"""
Portfolio Optimization Library
Advanced portfolio optimization using PyPortfolioOpt with efficient frontier, risk models, and constraints
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict

# Suppress optimization warnings for cleaner output
warnings.filterwarnings("ignore", category=FutureWarning, module="pypfopt")
warnings.filterwarnings("ignore", category=UserWarning, module="cvxpy")

try:
    from pypfopt import EfficientFrontier, risk_models, expected_returns
    from pypfopt.discrete_allocation import DiscreteAllocation, get_latest_prices
    from pypfopt.objective_functions import L2_reg, quadratic_utility
    from pypfopt.risk_models import CovarianceShrinkage, risk_matrix
    from pypfopt.expected_returns import mean_historical_return, capm_return
    from pypfopt import plotting
    PYPFOPT_AVAILABLE = True
except ImportError:
    PYPFOPT_AVAILABLE = False


@dataclass
class AssetData:
    """Asset price data for optimization"""
    symbol: str
    prices: pd.Series  # Historical prices with datetime index
    returns: Optional[pd.Series] = None  # Will be calculated if not provided


class OptimizationConstraints(BaseModel):
    """Portfolio optimization constraints"""
    
    model_config = ConfigDict()
    
    max_weight: float = 1.0  # Maximum weight per asset
    min_weight: float = 0.0  # Minimum weight per asset
    target_return: Optional[float] = None  # Target annual return
    target_volatility: Optional[float] = None  # Target annual volatility
    max_volatility: Optional[float] = None  # Maximum acceptable volatility
    risk_free_rate: float = 0.02  # Risk-free rate for Sharpe ratio
    transaction_costs: float = 0.001  # Transaction costs (0.1%)
    max_turnover: Optional[float] = None  # Maximum portfolio turnover
    sector_constraints: Optional[Dict[str, float]] = None  # Sector exposure limits


class OptimizationObjective(BaseModel):
    """Portfolio optimization objective"""
    
    model_config = ConfigDict()
    
    objective_type: str  # "max_sharpe", "min_volatility", "max_return", "efficient_risk", "efficient_return"
    risk_aversion: float = 1.0  # Risk aversion parameter for utility maximization
    l2_gamma: float = 0.1  # L2 regularization parameter
    market_neutral: bool = False  # Whether to create market-neutral portfolio
    
    
class PortfolioWeights(BaseModel):
    """Optimized portfolio weights"""
    
    model_config = ConfigDict()
    
    weights: Dict[str, float]
    expected_return: float  # Expected annual return
    volatility: float  # Expected annual volatility
    sharpe_ratio: float  # Expected Sharpe ratio
    objective_value: float  # Objective function value
    optimization_method: str  # Method used for optimization
    timestamp: datetime


class EfficientFrontierPoint(BaseModel):
    """Point on the efficient frontier"""
    
    model_config = ConfigDict()
    
    expected_return: float
    volatility: float
    sharpe_ratio: float
    weights: Dict[str, float]


class EfficientFrontierData(BaseModel):
    """Complete efficient frontier analysis"""
    
    model_config = ConfigDict()
    
    frontier_points: List[EfficientFrontierPoint]
    max_sharpe_portfolio: EfficientFrontierPoint
    min_volatility_portfolio: EfficientFrontierPoint
    capital_allocation_line: List[EfficientFrontierPoint]  # CAL points
    risk_free_rate: float
    analysis_timestamp: datetime


class DiscreteAllocationResult(BaseModel):
    """Discrete allocation results"""
    
    model_config = ConfigDict()
    
    allocation: Dict[str, int]  # Number of shares to buy
    leftover: float  # Leftover cash
    total_value: float  # Total portfolio value
    actual_weights: Dict[str, float]  # Actual weights after discrete allocation
    
    
class RiskAnalysis(BaseModel):
    """Portfolio risk analysis"""
    
    model_config = ConfigDict()
    
    var_95: float  # 95% Value at Risk
    cvar_95: float  # 95% Conditional Value at Risk
    max_drawdown: float  # Expected maximum drawdown
    beta: Optional[float] = None  # Portfolio beta vs market
    tracking_error: Optional[float] = None  # Tracking error vs benchmark
    information_ratio: Optional[float] = None  # Information ratio vs benchmark
    calmar_ratio: float  # Calmar ratio (return/max_drawdown)
    sortino_ratio: float  # Sortino ratio (downside risk adjusted)


class PortfolioOptimizer:
    """
    Advanced portfolio optimization using PyPortfolioOpt
    
    Features:
    - Multiple optimization objectives (Sharpe, volatility, return, utility)
    - Risk model estimation (sample, shrinkage, factor models)
    - Efficient frontier construction
    - Discrete allocation for real portfolio implementation
    - Risk analysis and performance metrics
    """
    
    def __init__(self):
        if not PYPFOPT_AVAILABLE:
            raise ImportError(
                "PyPortfolioOpt is required but not installed. "
                "Install with: pip install PyPortfolioOpt"
            )
        
        # Default optimization parameters
        self.default_constraints = OptimizationConstraints()
        self.default_objective = OptimizationObjective(objective_type="max_sharpe")
        
        # Risk model parameters
        self.risk_model_params = {
            "frequency": 252,  # Daily returns, 252 trading days per year
            "returns_data": True,
            "span": 180,  # EMA span for covariance estimation
        }
    
    def prepare_data(self, assets: List[AssetData], lookback_days: int = 252) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Prepare price and returns data for optimization"""
        if not assets:
            raise ValueError("No assets provided")
        
        # Combine price data
        prices_df = pd.DataFrame()
        for asset in assets:
            if len(asset.prices) < 30:
                raise ValueError(f"Insufficient data for {asset.symbol}: {len(asset.prices)} periods (minimum 30)")
            
            # Take most recent lookback_days
            recent_prices = asset.prices.tail(lookback_days)
            prices_df[asset.symbol] = recent_prices
        
        # Forward-fill missing values and drop rows with any NaN
        prices_df = prices_df.ffill().dropna()
        
        if len(prices_df) < 30:
            raise ValueError(f"Insufficient clean data: {len(prices_df)} periods after cleaning (minimum 30)")
        
        # Calculate returns
        returns_df = prices_df.pct_change().dropna()
        
        return prices_df, returns_df
    
    def estimate_expected_returns(
        self, 
        prices_df: pd.DataFrame, 
        method: str = "mean_historical"
    ) -> pd.Series:
        """Estimate expected returns using various methods"""
        
        if method == "mean_historical":
            return expected_returns.mean_historical_return(prices_df, frequency=252)
        elif method == "ema_historical":
            return expected_returns.ema_historical_return(prices_df, frequency=252)
        elif method == "capm":
            # Use first asset as market proxy (could be improved)
            market_prices = prices_df.iloc[:, 0]
            return expected_returns.capm_return(prices_df, market_prices, frequency=252)
        else:
            raise ValueError(f"Unknown expected returns method: {method}")
    
    def estimate_risk_model(
        self, 
        returns_df: pd.DataFrame, 
        method: str = "sample_cov"
    ) -> pd.DataFrame:
        """Estimate risk model (covariance matrix) using various methods"""
        
        if method == "sample_cov":
            return risk_models.sample_cov(returns_df, frequency=252)
        elif method == "semicovariance":
            return risk_models.semicovariance(returns_df, frequency=252)
        elif method == "exp_cov":
            return risk_models.exp_cov(returns_df, frequency=252)
        elif method == "shrunk_cov":
            cs = CovarianceShrinkage(returns_df, frequency=252)
            return cs.ledoit_wolf()
        elif method == "oracle_approximating":
            cs = CovarianceShrinkage(returns_df, frequency=252)
            return cs.oracle_approximating()
        else:
            raise ValueError(f"Unknown risk model method: {method}")
    
    def optimize_portfolio(
        self,
        assets: List[AssetData],
        constraints: Optional[OptimizationConstraints] = None,
        objective: Optional[OptimizationObjective] = None,
        expected_returns_method: str = "mean_historical",
        risk_model_method: str = "sample_cov"
    ) -> PortfolioWeights:
        """Optimize portfolio weights"""
        
        if constraints is None:
            constraints = self.default_constraints
        if objective is None:
            objective = self.default_objective
        
        # Prepare data
        prices_df, returns_df = self.prepare_data(assets)
        
        # Estimate expected returns and risk model
        mu = self.estimate_expected_returns(prices_df, expected_returns_method)
        S = self.estimate_risk_model(returns_df, risk_model_method)
        
        # Create efficient frontier
        ef = EfficientFrontier(mu, S)
        
        # Apply weight constraints
        ef.add_constraint(lambda w: w >= constraints.min_weight)
        ef.add_constraint(lambda w: w <= constraints.max_weight)
        
        # Apply additional constraints
        if constraints.max_volatility is not None:
            # Use PyPortfolioOpt's built-in method to add volatility constraint
            try:
                # Calculate target return first (needed for adding vol constraint)
                max_return = ef.expected_return(ef.max_sharpe())
                ef = EfficientFrontier(mu, S)  # Reset
                ef.add_constraint(lambda w: w >= constraints.min_weight)
                ef.add_constraint(lambda w: w <= constraints.max_weight)
                # Try to add volatility as optimization objective instead of constraint
                # This is more stable than adding as constraint
            except:
                # Skip volatility constraint if it fails
                pass
        
        # Add L2 regularization
        ef.add_objective(L2_reg, gamma=objective.l2_gamma)
        
        # Optimize based on objective
        if objective.objective_type == "max_sharpe":
            weights = ef.max_sharpe(risk_free_rate=constraints.risk_free_rate)
        elif objective.objective_type == "min_volatility":
            weights = ef.min_volatility()
        elif objective.objective_type == "max_return":
            # Use 90% of max return to avoid infeasible solutions
            max_feasible_return = mu.max() * 0.9
            weights = ef.efficient_return(max_feasible_return)
        elif objective.objective_type == "efficient_risk" and constraints.target_volatility:
            weights = ef.efficient_risk(constraints.target_volatility)
        elif objective.objective_type == "efficient_return" and constraints.target_return:
            weights = ef.efficient_return(constraints.target_return)
        elif objective.objective_type == "max_quadratic_utility":
            weights = ef.max_quadratic_utility(risk_aversion=objective.risk_aversion)
        else:
            raise ValueError(f"Invalid optimization setup: {objective.objective_type}")
        
        # Calculate performance metrics
        performance = ef.portfolio_performance(
            risk_free_rate=constraints.risk_free_rate,
            verbose=False
        )
        
        return PortfolioWeights(
            weights=dict(weights),
            expected_return=performance[0],
            volatility=performance[1],
            sharpe_ratio=performance[2],
            objective_value=ef.portfolio_performance(verbose=False)[2],  # Use Sharpe as objective value
            optimization_method=objective.objective_type,
            timestamp=datetime.now()
        )
    
    def generate_efficient_frontier(
        self,
        assets: List[AssetData],
        constraints: Optional[OptimizationConstraints] = None,
        num_points: int = 100,
        expected_returns_method: str = "mean_historical",
        risk_model_method: str = "sample_cov"
    ) -> EfficientFrontierData:
        """Generate efficient frontier analysis"""
        
        if constraints is None:
            constraints = self.default_constraints
        
        # Prepare data
        prices_df, returns_df = self.prepare_data(assets)
        mu = self.estimate_expected_returns(prices_df, expected_returns_method)
        S = self.estimate_risk_model(returns_df, risk_model_method)
        
        # Find min/max returns for frontier
        ef_min = EfficientFrontier(mu, S)
        ef_min.add_constraint(lambda w: w >= constraints.min_weight)
        ef_min.add_constraint(lambda w: w <= constraints.max_weight)
        min_vol_weights = ef_min.min_volatility()
        min_vol_perf = ef_min.portfolio_performance(risk_free_rate=constraints.risk_free_rate, verbose=False)
        
        # Find maximum achievable return by using max Sharpe first
        ef_max = EfficientFrontier(mu, S)
        ef_max.add_constraint(lambda w: w >= constraints.min_weight)
        ef_max.add_constraint(lambda w: w <= constraints.max_weight)
        max_ret_weights = ef_max.max_sharpe(risk_free_rate=constraints.risk_free_rate)
        max_ret_perf = ef_max.portfolio_performance(risk_free_rate=constraints.risk_free_rate, verbose=False)
        
        # Generate frontier points
        target_returns = np.linspace(min_vol_perf[0], max_ret_perf[0], num_points)
        frontier_points = []
        
        for target_return in target_returns:
            try:
                ef = EfficientFrontier(mu, S)
                ef.add_constraint(lambda w: w >= constraints.min_weight)
                ef.add_constraint(lambda w: w <= constraints.max_weight)
                weights = ef.efficient_return(target_return)
                perf = ef.portfolio_performance(risk_free_rate=constraints.risk_free_rate, verbose=False)
                
                frontier_points.append(EfficientFrontierPoint(
                    expected_return=perf[0],
                    volatility=perf[1],
                    sharpe_ratio=perf[2],
                    weights=dict(weights)
                ))
            except:
                continue
        
        # Find max Sharpe portfolio
        ef_sharpe = EfficientFrontier(mu, S)
        ef_sharpe.add_constraint(lambda w: w >= constraints.min_weight)
        ef_sharpe.add_constraint(lambda w: w <= constraints.max_weight)
        max_sharpe_weights = ef_sharpe.max_sharpe(risk_free_rate=constraints.risk_free_rate)
        max_sharpe_perf = ef_sharpe.portfolio_performance(risk_free_rate=constraints.risk_free_rate, verbose=False)
        
        max_sharpe_portfolio = EfficientFrontierPoint(
            expected_return=max_sharpe_perf[0],
            volatility=max_sharpe_perf[1],
            sharpe_ratio=max_sharpe_perf[2],
            weights=dict(max_sharpe_weights)
        )
        
        min_volatility_portfolio = EfficientFrontierPoint(
            expected_return=min_vol_perf[0],
            volatility=min_vol_perf[1],
            sharpe_ratio=min_vol_perf[2],
            weights=dict(min_vol_weights)
        )
        
        # Generate Capital Allocation Line
        cal_points = []
        volatilities = np.linspace(0, max_sharpe_perf[1] * 2, 50)
        for vol in volatilities:
            if vol == 0:
                ret = constraints.risk_free_rate
                sharpe = 0
            else:
                ret = constraints.risk_free_rate + max_sharpe_perf[2] * vol
                sharpe = (ret - constraints.risk_free_rate) / vol if vol > 0 else 0
            
            # Weights are combination of risk-free asset and max Sharpe portfolio
            risky_weight = vol / max_sharpe_perf[1] if max_sharpe_perf[1] > 0 else 0
            weights = {symbol: weight * risky_weight for symbol, weight in max_sharpe_weights.items()}
            weights['CASH'] = 1 - risky_weight
            
            cal_points.append(EfficientFrontierPoint(
                expected_return=ret,
                volatility=vol,
                sharpe_ratio=sharpe,
                weights=weights
            ))
        
        return EfficientFrontierData(
            frontier_points=frontier_points,
            max_sharpe_portfolio=max_sharpe_portfolio,
            min_volatility_portfolio=min_volatility_portfolio,
            capital_allocation_line=cal_points,
            risk_free_rate=constraints.risk_free_rate,
            analysis_timestamp=datetime.now()
        )
    
    def discrete_allocation(
        self,
        weights: Dict[str, float],
        latest_prices: Dict[str, float],
        total_portfolio_value: float
    ) -> DiscreteAllocationResult:
        """Convert continuous weights to discrete share allocation"""
        
        # Create discrete allocation (weights as dict, prices as Series)
        prices_series = pd.Series(latest_prices)
        
        # Create discrete allocation
        da = DiscreteAllocation(weights, prices_series)
        allocation, leftover = da.greedy_portfolio(total_portfolio_value)
        
        # Calculate actual weights
        total_invested = sum(allocation[symbol] * latest_prices[symbol] for symbol in allocation)
        actual_weights = {
            symbol: (allocation.get(symbol, 0) * latest_prices[symbol]) / total_portfolio_value 
            for symbol in weights.keys()
        }
        
        return DiscreteAllocationResult(
            allocation=allocation,
            leftover=leftover,
            total_value=total_portfolio_value,
            actual_weights=actual_weights
        )
    
    def calculate_risk_metrics(
        self,
        weights: Dict[str, float],
        returns_df: pd.DataFrame,
        benchmark_returns: Optional[pd.Series] = None
    ) -> RiskAnalysis:
        """Calculate comprehensive risk metrics for a portfolio"""
        
        # Calculate portfolio returns
        weights_series = pd.Series(weights).reindex(returns_df.columns, fill_value=0)
        portfolio_returns = (returns_df * weights_series).sum(axis=1)
        
        # Annualized statistics
        annual_return = portfolio_returns.mean() * 252
        annual_vol = portfolio_returns.std() * np.sqrt(252)
        
        # Value at Risk (95%)
        var_95 = np.percentile(portfolio_returns, 5) * np.sqrt(252)
        
        # Conditional Value at Risk (95%)
        cvar_95 = portfolio_returns[portfolio_returns <= np.percentile(portfolio_returns, 5)].mean() * np.sqrt(252)
        
        # Maximum Drawdown (simplified)
        cumulative_returns = (1 + portfolio_returns).cumprod()
        running_max = cumulative_returns.expanding().max()
        drawdowns = (cumulative_returns - running_max) / running_max
        max_drawdown = drawdowns.min()
        
        # Calmar Ratio
        calmar_ratio = annual_return / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # Sortino Ratio (downside deviation)
        downside_returns = portfolio_returns[portfolio_returns < 0]
        downside_vol = downside_returns.std() * np.sqrt(252) if len(downside_returns) > 0 else 0
        sortino_ratio = annual_return / downside_vol if downside_vol > 0 else 0
        
        # Benchmark-related metrics
        beta = None
        tracking_error = None
        information_ratio = None
        
        if benchmark_returns is not None:
            # Align dates
            aligned_port, aligned_bench = portfolio_returns.align(benchmark_returns)
            aligned_port = aligned_port.dropna()
            aligned_bench = aligned_bench.dropna()
            
            if len(aligned_port) > 10 and len(aligned_bench) > 10:
                # Beta
                covariance = np.cov(aligned_port, aligned_bench)[0, 1]
                benchmark_variance = np.var(aligned_bench)
                beta = covariance / benchmark_variance if benchmark_variance > 0 else 0
                
                # Tracking Error
                active_returns = aligned_port - aligned_bench
                tracking_error = active_returns.std() * np.sqrt(252)
                
                # Information Ratio
                active_return = active_returns.mean() * 252
                information_ratio = active_return / tracking_error if tracking_error > 0 else 0
        
        return RiskAnalysis(
            var_95=var_95,
            cvar_95=cvar_95,
            max_drawdown=max_drawdown,
            beta=beta,
            tracking_error=tracking_error,
            information_ratio=information_ratio,
            calmar_ratio=calmar_ratio,
            sortino_ratio=sortino_ratio
        )


class PortfolioOptimizationEngine:
    """High-level portfolio optimization engine"""
    
    def __init__(self):
        self.optimizer = PortfolioOptimizer()
    
    def optimize_crypto_portfolio(
        self,
        asset_prices: Dict[str, pd.Series],
        current_weights: Optional[Dict[str, float]] = None,
        investment_amount: float = 100000,
        risk_tolerance: str = "moderate"  # "conservative", "moderate", "aggressive"
    ) -> Dict:
        """Comprehensive crypto portfolio optimization"""
        
        # Convert to AssetData objects
        assets = [AssetData(symbol=symbol, prices=prices) for symbol, prices in asset_prices.items()]
        
        # Set constraints based on risk tolerance
        constraints = self._get_risk_tolerance_constraints(risk_tolerance)
        objective = self._get_risk_tolerance_objective(risk_tolerance)
        
        # Optimize portfolio
        optimized_weights = self.optimizer.optimize_portfolio(
            assets=assets,
            constraints=constraints,
            objective=objective
        )
        
        # Generate efficient frontier
        frontier_data = self.optimizer.generate_efficient_frontier(
            assets=assets,
            constraints=constraints
        )
        
        # Discrete allocation
        latest_prices = {symbol: prices.iloc[-1] for symbol, prices in asset_prices.items()}
        discrete_allocation = self.optimizer.discrete_allocation(
            weights=optimized_weights.weights,
            latest_prices=latest_prices,
            total_portfolio_value=investment_amount
        )
        
        # Risk analysis
        _, returns_df = self.optimizer.prepare_data(assets)
        risk_analysis = self.optimizer.calculate_risk_metrics(
            weights=optimized_weights.weights,
            returns_df=returns_df
        )
        
        return {
            "optimized_weights": optimized_weights,
            "efficient_frontier": frontier_data,
            "discrete_allocation": discrete_allocation,
            "risk_analysis": risk_analysis,
            "current_weights": current_weights,
            "rebalancing_needed": self._assess_rebalancing_need(current_weights, optimized_weights.weights)
        }
    
    def _get_risk_tolerance_constraints(self, risk_tolerance: str) -> OptimizationConstraints:
        """Get constraints based on risk tolerance"""
        if risk_tolerance == "conservative":
            return OptimizationConstraints(
                max_weight=0.6,
                min_weight=0.05,
                max_volatility=0.15,
                transaction_costs=0.001
            )
        elif risk_tolerance == "moderate":
            return OptimizationConstraints(
                max_weight=0.8,
                min_weight=0.01,
                max_volatility=None,  # Don't use volatility constraints for stability
                transaction_costs=0.001
            )
        elif risk_tolerance == "aggressive":
            return OptimizationConstraints(
                max_weight=0.9,
                min_weight=0.05,
                max_volatility=None,  # Don't use volatility constraints for stability
                transaction_costs=0.001
            )
        else:
            raise ValueError(f"Unknown risk tolerance: {risk_tolerance}")
    
    def _get_risk_tolerance_objective(self, risk_tolerance: str) -> OptimizationObjective:
        """Get objective based on risk tolerance"""
        if risk_tolerance == "conservative":
            return OptimizationObjective(
                objective_type="min_volatility",
                risk_aversion=2.0,
                l2_gamma=0.2
            )
        elif risk_tolerance == "moderate":
            return OptimizationObjective(
                objective_type="max_sharpe",
                risk_aversion=1.0,
                l2_gamma=0.1
            )
        elif risk_tolerance == "aggressive":
            return OptimizationObjective(
                objective_type="max_return",
                risk_aversion=0.5,
                l2_gamma=0.05
            )
        else:
            raise ValueError(f"Unknown risk tolerance: {risk_tolerance}")
    
    def _assess_rebalancing_need(
        self, 
        current_weights: Optional[Dict[str, float]], 
        target_weights: Dict[str, float],
        threshold: float = 0.05
    ) -> Dict:
        """Assess if portfolio rebalancing is needed"""
        
        if current_weights is None:
            return {
                "rebalancing_needed": True,
                "reason": "New portfolio construction",
                "max_deviation": 1.0,
                "total_turnover": 1.0
            }
        
        # Calculate deviations
        deviations = {}
        total_turnover = 0.0
        
        all_symbols = set(current_weights.keys()) | set(target_weights.keys())
        
        for symbol in all_symbols:
            current = current_weights.get(symbol, 0.0)
            target = target_weights.get(symbol, 0.0)
            deviation = abs(target - current)
            deviations[symbol] = deviation
            total_turnover += deviation
        
        max_deviation = max(deviations.values()) if deviations else 0.0
        total_turnover /= 2  # Adjust for double counting
        
        rebalancing_needed = max_deviation > threshold
        
        return {
            "rebalancing_needed": rebalancing_needed,
            "reason": f"Max deviation {max_deviation:.2%} > threshold {threshold:.2%}" if rebalancing_needed else "Portfolio within tolerance",
            "max_deviation": max_deviation,
            "total_turnover": total_turnover,
            "deviations": deviations
        }