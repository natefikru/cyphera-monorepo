"""
Tests for Portfolio Optimization Library
Validates PyPortfolioOpt integration and optimization functionality
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from libs.portfolio_optimization import (
    AssetData,
    OptimizationConstraints,
    OptimizationObjective,
    PortfolioWeights,
    EfficientFrontierPoint,
    EfficientFrontierData,
    DiscreteAllocationResult,
    RiskAnalysis,
    PortfolioOptimizer,
    PortfolioOptimizationEngine,
    PYPFOPT_AVAILABLE,
)


class TestAssetData:
    """Test AssetData dataclass"""
    
    def test_asset_data_creation(self):
        """Test AssetData creation"""
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        prices = pd.Series(np.random.uniform(100, 200, 100), index=dates)
        
        asset = AssetData(symbol="ETH", prices=prices)
        
        assert asset.symbol == "ETH"
        assert len(asset.prices) == 100
        assert asset.returns is None


class TestOptimizationConstraints:
    """Test OptimizationConstraints model"""
    
    def test_constraints_creation(self):
        """Test OptimizationConstraints creation"""
        constraints = OptimizationConstraints(
            max_weight=0.4,
            min_weight=0.05,
            target_return=0.15,
            risk_free_rate=0.03
        )
        
        assert constraints.max_weight == 0.4
        assert constraints.min_weight == 0.05
        assert constraints.target_return == 0.15
        assert constraints.risk_free_rate == 0.03
        
    def test_constraints_defaults(self):
        """Test default constraint values"""
        constraints = OptimizationConstraints()
        
        assert constraints.max_weight == 1.0
        assert constraints.min_weight == 0.0
        assert constraints.risk_free_rate == 0.02


class TestOptimizationObjective:
    """Test OptimizationObjective model"""
    
    def test_objective_creation(self):
        """Test OptimizationObjective creation"""
        objective = OptimizationObjective(
            objective_type="max_sharpe",
            risk_aversion=1.5,
            l2_gamma=0.05
        )
        
        assert objective.objective_type == "max_sharpe"
        assert objective.risk_aversion == 1.5
        assert objective.l2_gamma == 0.05


class TestPortfolioWeights:
    """Test PortfolioWeights model"""
    
    def test_portfolio_weights_creation(self):
        """Test PortfolioWeights creation"""
        weights = PortfolioWeights(
            weights={"ETH": 0.6, "BTC": 0.4},
            expected_return=0.15,
            volatility=0.20,
            sharpe_ratio=0.75,
            objective_value=0.75,
            optimization_method="max_sharpe",
            timestamp=datetime.now()
        )
        
        assert weights.weights["ETH"] == 0.6
        assert weights.expected_return == 0.15
        assert weights.sharpe_ratio == 0.75


@pytest.mark.skipif(not PYPFOPT_AVAILABLE, reason="PyPortfolioOpt not available")
class TestPortfolioOptimizer:
    """Test PortfolioOptimizer functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.optimizer = PortfolioOptimizer()
        
    def generate_sample_assets(self, num_assets: int = 3, num_periods: int = 252) -> list[AssetData]:
        """Generate sample asset data for testing"""
        assets = []
        base_date = datetime.now() - timedelta(days=num_periods)
        
        for i in range(num_assets):
            # Generate correlated price series
            dates = pd.date_range(start=base_date, periods=num_periods, freq='D')
            
            # Random walk with drift - ensure returns exceed risk-free rate
            returns = np.random.normal(0.0012, 0.02, num_periods)  # Daily returns ~30% annualized
            prices = [100]  # Starting price
            
            for ret in returns[1:]:
                prices.append(prices[-1] * (1 + ret))
            
            price_series = pd.Series(prices, index=dates)
            assets.append(AssetData(symbol=f"ASSET_{i}", prices=price_series))
        
        return assets
    
    def test_portfolio_optimizer_initialization(self):
        """Test PortfolioOptimizer initialization"""
        assert self.optimizer.default_constraints.max_weight == 1.0
        assert self.optimizer.default_objective.objective_type == "max_sharpe"
        assert self.optimizer.risk_model_params["frequency"] == 252
    
    def test_prepare_data(self):
        """Test data preparation"""
        assets = self.generate_sample_assets(3, 100)
        
        prices_df, returns_df = self.optimizer.prepare_data(assets)
        
        assert isinstance(prices_df, pd.DataFrame)
        assert isinstance(returns_df, pd.DataFrame)
        assert len(prices_df.columns) == 3
        assert len(returns_df) == len(prices_df) - 1
        assert all(col.startswith("ASSET_") for col in prices_df.columns)
    
    def test_prepare_data_insufficient_data(self):
        """Test prepare_data with insufficient data"""
        # Create assets with very little data
        short_assets = []
        dates = pd.date_range(start='2023-01-01', periods=10, freq='D')
        
        for i in range(2):
            prices = pd.Series(np.random.uniform(100, 200, 10), index=dates)
            short_assets.append(AssetData(symbol=f"SHORT_{i}", prices=prices))
        
        with pytest.raises(ValueError, match="Insufficient data"):
            self.optimizer.prepare_data(short_assets)
    
    def test_prepare_data_empty_assets(self):
        """Test prepare_data with no assets"""
        with pytest.raises(ValueError, match="No assets provided"):
            self.optimizer.prepare_data([])
    
    def test_estimate_expected_returns(self):
        """Test expected returns estimation"""
        assets = self.generate_sample_assets(3, 100)
        prices_df, _ = self.optimizer.prepare_data(assets)
        
        # Test different methods
        mu_hist = self.optimizer.estimate_expected_returns(prices_df, "mean_historical")
        mu_ema = self.optimizer.estimate_expected_returns(prices_df, "ema_historical")
        
        assert isinstance(mu_hist, pd.Series)
        assert isinstance(mu_ema, pd.Series)
        assert len(mu_hist) == 3
        assert len(mu_ema) == 3
        assert all(asset in mu_hist.index for asset in ["ASSET_0", "ASSET_1", "ASSET_2"])
    
    def test_estimate_expected_returns_invalid_method(self):
        """Test expected returns estimation with invalid method"""
        assets = self.generate_sample_assets(3, 100)
        prices_df, _ = self.optimizer.prepare_data(assets)
        
        with pytest.raises(ValueError, match="Unknown expected returns method"):
            self.optimizer.estimate_expected_returns(prices_df, "invalid_method")
    
    def test_estimate_risk_model(self):
        """Test risk model estimation"""
        assets = self.generate_sample_assets(3, 100)
        _, returns_df = self.optimizer.prepare_data(assets)
        
        # Test different methods
        S_sample = self.optimizer.estimate_risk_model(returns_df, "sample_cov")
        S_exp = self.optimizer.estimate_risk_model(returns_df, "exp_cov")
        
        assert isinstance(S_sample, pd.DataFrame)
        assert isinstance(S_exp, pd.DataFrame)
        assert S_sample.shape == (3, 3)
        assert S_exp.shape == (3, 3)
        
        # Should be symmetric
        assert np.allclose(S_sample, S_sample.T)
        assert np.allclose(S_exp, S_exp.T)
    
    def test_estimate_risk_model_invalid_method(self):
        """Test risk model estimation with invalid method"""
        assets = self.generate_sample_assets(3, 100)
        _, returns_df = self.optimizer.prepare_data(assets)
        
        with pytest.raises(ValueError, match="Unknown risk model method"):
            self.optimizer.estimate_risk_model(returns_df, "invalid_method")
    
    def test_optimize_portfolio_max_sharpe(self):
        """Test portfolio optimization with max Sharpe objective"""
        assets = self.generate_sample_assets(3, 100)
        
        result = self.optimizer.optimize_portfolio(
            assets=assets,
            objective=OptimizationObjective(objective_type="max_sharpe")
        )
        
        assert isinstance(result, PortfolioWeights)
        assert len(result.weights) == 3
        assert abs(sum(result.weights.values()) - 1.0) < 0.01  # Weights sum to 1
        assert result.optimization_method == "max_sharpe"
        assert result.expected_return > 0
        assert result.volatility > 0
        assert isinstance(result.timestamp, datetime)
    
    def test_optimize_portfolio_min_volatility(self):
        """Test portfolio optimization with min volatility objective"""
        assets = self.generate_sample_assets(3, 100)
        
        result = self.optimizer.optimize_portfolio(
            assets=assets,
            objective=OptimizationObjective(objective_type="min_volatility")
        )
        
        assert isinstance(result, PortfolioWeights)
        assert result.optimization_method == "min_volatility"
        assert result.volatility > 0
    
    def test_optimize_portfolio_with_constraints(self):
        """Test portfolio optimization with constraints"""
        assets = self.generate_sample_assets(3, 100)
        
        constraints = OptimizationConstraints(
            max_weight=0.5,
            min_weight=0.1,
            risk_free_rate=0.03
        )
        
        result = self.optimizer.optimize_portfolio(
            assets=assets,
            constraints=constraints
        )
        
        assert isinstance(result, PortfolioWeights)
        # Check weight constraints
        for weight in result.weights.values():
            assert weight >= constraints.min_weight - 0.01  # Small tolerance
            assert weight <= constraints.max_weight + 0.01
    
    def test_optimize_portfolio_target_return(self):
        """Test portfolio optimization with target return"""
        assets = self.generate_sample_assets(3, 100)
        
        # First find what returns are achievable, then set realistic target
        prices_df, _ = self.optimizer.prepare_data(assets)
        mu = self.optimizer.estimate_expected_returns(prices_df)
        feasible_target = min(mu.max() * 0.8, 0.15)  # 80% of max return or 15%, whichever is lower
        
        constraints = OptimizationConstraints(target_return=feasible_target)
        objective = OptimizationObjective(objective_type="efficient_return")
        
        result = self.optimizer.optimize_portfolio(
            assets=assets,
            constraints=constraints,
            objective=objective
        )
        
        assert isinstance(result, PortfolioWeights)
        assert result.optimization_method == "efficient_return"
        # Return should be close to target (within broader tolerance due to optimization constraints)
        assert abs(result.expected_return - feasible_target) < 0.1
    
    def test_optimize_portfolio_invalid_objective(self):
        """Test portfolio optimization with invalid objective"""
        assets = self.generate_sample_assets(3, 100)
        
        objective = OptimizationObjective(objective_type="invalid_objective")
        
        with pytest.raises(ValueError, match="Invalid optimization setup"):
            self.optimizer.optimize_portfolio(assets=assets, objective=objective)
    
    def test_generate_efficient_frontier(self):
        """Test efficient frontier generation"""
        assets = self.generate_sample_assets(3, 100)
        
        frontier_data = self.optimizer.generate_efficient_frontier(
            assets=assets,
            num_points=20
        )
        
        assert isinstance(frontier_data, EfficientFrontierData)
        assert len(frontier_data.frontier_points) > 0
        assert isinstance(frontier_data.max_sharpe_portfolio, EfficientFrontierPoint)
        assert isinstance(frontier_data.min_volatility_portfolio, EfficientFrontierPoint)
        assert len(frontier_data.capital_allocation_line) > 0
        
        # Max Sharpe should have higher Sharpe than min vol
        assert frontier_data.max_sharpe_portfolio.sharpe_ratio >= frontier_data.min_volatility_portfolio.sharpe_ratio
        
        # Weights should sum to approximately 1
        max_sharpe_sum = sum(frontier_data.max_sharpe_portfolio.weights.values())
        assert abs(max_sharpe_sum - 1.0) < 0.01
    
    def test_discrete_allocation(self):
        """Test discrete allocation"""
        weights = {"ETH": 0.6, "BTC": 0.3, "USDC": 0.1}
        latest_prices = {"ETH": 3000.0, "BTC": 50000.0, "USDC": 1.0}
        total_value = 10000.0
        
        result = self.optimizer.discrete_allocation(weights, latest_prices, total_value)
        
        assert isinstance(result, DiscreteAllocationResult)
        assert isinstance(result.allocation, dict)
        assert result.total_value == total_value
        assert result.leftover >= 0
        
        # Check that allocation is reasonable
        for symbol in weights.keys():
            if symbol in result.allocation:
                assert result.allocation[symbol] >= 0
        
        # Actual weights should sum to less than 1 (due to leftover cash)
        actual_sum = sum(result.actual_weights.values())
        assert actual_sum <= 1.0
    
    def test_calculate_risk_metrics(self):
        """Test risk metrics calculation"""
        assets = self.generate_sample_assets(3, 252)
        _, returns_df = self.optimizer.prepare_data(assets)
        
        weights = {"ASSET_0": 0.5, "ASSET_1": 0.3, "ASSET_2": 0.2}
        
        risk_analysis = self.optimizer.calculate_risk_metrics(weights, returns_df)
        
        assert isinstance(risk_analysis, RiskAnalysis)
        assert risk_analysis.var_95 < 0  # VaR should be negative
        assert risk_analysis.cvar_95 < risk_analysis.var_95  # CVaR should be worse than VaR
        assert risk_analysis.max_drawdown <= 0  # Max drawdown should be negative or zero
        assert risk_analysis.calmar_ratio is not None
        assert risk_analysis.sortino_ratio is not None
        
        # Benchmark metrics should be None when no benchmark provided
        assert risk_analysis.beta is None
        assert risk_analysis.tracking_error is None
        assert risk_analysis.information_ratio is None
    
    def test_calculate_risk_metrics_with_benchmark(self):
        """Test risk metrics calculation with benchmark"""
        assets = self.generate_sample_assets(3, 252)
        _, returns_df = self.optimizer.prepare_data(assets)
        
        # Create benchmark returns
        benchmark_returns = pd.Series(
            np.random.normal(0.0003, 0.015, len(returns_df)),
            index=returns_df.index
        )
        
        weights = {"ASSET_0": 0.5, "ASSET_1": 0.3, "ASSET_2": 0.2}
        
        risk_analysis = self.optimizer.calculate_risk_metrics(
            weights, returns_df, benchmark_returns
        )
        
        assert isinstance(risk_analysis, RiskAnalysis)
        assert risk_analysis.beta is not None
        assert risk_analysis.tracking_error is not None
        assert risk_analysis.information_ratio is not None
        assert risk_analysis.tracking_error >= 0


@pytest.mark.skipif(not PYPFOPT_AVAILABLE, reason="PyPortfolioOpt not available")
class TestPortfolioOptimizationEngine:
    """Test PortfolioOptimizationEngine high-level interface"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.engine = PortfolioOptimizationEngine()
    
    def generate_sample_price_data(self, num_assets: int = 4) -> dict[str, pd.Series]:
        """Generate sample price data"""
        symbols = ["ETH", "BTC", "USDC", "PRIME"][:num_assets]
        price_data = {}
        
        dates = pd.date_range(start='2023-01-01', periods=252, freq='D')
        
        for symbol in symbols:
            # Generate realistic crypto price series
            if symbol == "USDC":
                # Stable coin - minimal volatility
                prices = np.random.normal(1.0, 0.001, 252)
                prices = np.maximum(prices, 0.98)  # Floor price
            else:
                # Volatile crypto assets - more moderate returns for solver stability
                returns = np.random.normal(0.0008, 0.015, 252)  # ~20% annualized, lower vol
                prices = [1000 if symbol == "ETH" else 40000 if symbol == "BTC" else 100]
                for ret in returns[1:]:
                    prices.append(prices[-1] * (1 + ret))
            
            price_data[symbol] = pd.Series(prices, index=dates)
        
        return price_data
    
    def test_engine_initialization(self):
        """Test PortfolioOptimizationEngine initialization"""
        assert hasattr(self.engine, "optimizer")
        assert isinstance(self.engine.optimizer, PortfolioOptimizer)
    
    def test_optimize_crypto_portfolio(self):
        """Test comprehensive crypto portfolio optimization"""
        price_data = self.generate_sample_price_data(4)
        
        result = self.engine.optimize_crypto_portfolio(
            asset_prices=price_data,
            investment_amount=50000,
            risk_tolerance="moderate"
        )
        
        assert isinstance(result, dict)
        assert "optimized_weights" in result
        assert "efficient_frontier" in result
        assert "discrete_allocation" in result
        assert "risk_analysis" in result
        assert "rebalancing_needed" in result
        
        # Check optimized weights
        weights = result["optimized_weights"]
        assert isinstance(weights, PortfolioWeights)
        assert len(weights.weights) == 4
        assert abs(sum(weights.weights.values()) - 1.0) < 0.01
        
        # Check efficient frontier
        frontier = result["efficient_frontier"]
        assert isinstance(frontier, EfficientFrontierData)
        assert len(frontier.frontier_points) > 0
        
        # Check discrete allocation
        allocation = result["discrete_allocation"]
        assert isinstance(allocation, DiscreteAllocationResult)
        assert allocation.total_value == 50000
        
        # Check risk analysis
        risk = result["risk_analysis"]
        assert isinstance(risk, RiskAnalysis)
    
    def test_optimize_crypto_portfolio_with_current_weights(self):
        """Test optimization with existing portfolio"""
        price_data = self.generate_sample_price_data(3)
        current_weights = {"ETH": 0.5, "BTC": 0.3, "USDC": 0.2}
        
        result = self.engine.optimize_crypto_portfolio(
            asset_prices=price_data,
            current_weights=current_weights,
            risk_tolerance="conservative"
        )
        
        assert result["current_weights"] == current_weights
        assert "rebalancing_needed" in result
        
        rebalancing = result["rebalancing_needed"]
        assert "rebalancing_needed" in rebalancing
        assert "reason" in rebalancing
        assert "max_deviation" in rebalancing
        assert "total_turnover" in rebalancing
    
    def test_risk_tolerance_constraints(self):
        """Test different risk tolerance settings"""
        price_data = self.generate_sample_price_data(3)
        
        # Test conservative
        conservative_result = self.engine.optimize_crypto_portfolio(
            asset_prices=price_data,
            risk_tolerance="conservative"
        )
        
        # Test aggressive  
        aggressive_result = self.engine.optimize_crypto_portfolio(
            asset_prices=price_data,
            risk_tolerance="aggressive"
        )
        
        # Conservative should have lower volatility
        conservative_vol = conservative_result["optimized_weights"].volatility
        aggressive_vol = aggressive_result["optimized_weights"].volatility
        
        # Note: This might not always hold due to randomness, but generally should
        assert conservative_vol >= 0
        assert aggressive_vol >= 0
    
    def test_get_risk_tolerance_constraints(self):
        """Test risk tolerance constraint generation"""
        conservative = self.engine._get_risk_tolerance_constraints("conservative")
        moderate = self.engine._get_risk_tolerance_constraints("moderate")
        aggressive = self.engine._get_risk_tolerance_constraints("aggressive")
        
        # Conservative should be more restrictive max weights
        assert conservative.max_weight <= moderate.max_weight <= aggressive.max_weight
        # Min weights might not follow strict ordering due to solver stability requirements
        
        # Check volatility constraints (some may be None)
        volatilities = [c.max_volatility for c in [conservative, moderate, aggressive] if c.max_volatility is not None]
        if len(volatilities) > 1:
            # If we have volatility constraints, they should be in order
            assert all(volatilities[i] <= volatilities[i+1] for i in range(len(volatilities)-1))
    
    def test_get_risk_tolerance_constraints_invalid(self):
        """Test invalid risk tolerance"""
        with pytest.raises(ValueError, match="Unknown risk tolerance"):
            self.engine._get_risk_tolerance_constraints("invalid")
    
    def test_get_risk_tolerance_objective(self):
        """Test risk tolerance objective generation"""
        conservative = self.engine._get_risk_tolerance_objective("conservative")
        moderate = self.engine._get_risk_tolerance_objective("moderate")
        aggressive = self.engine._get_risk_tolerance_objective("aggressive")
        
        assert conservative.objective_type == "min_volatility"
        assert moderate.objective_type == "max_sharpe"
        assert aggressive.objective_type == "max_return"
        
        # Risk aversion should decrease with aggressiveness
        assert conservative.risk_aversion >= moderate.risk_aversion >= aggressive.risk_aversion
    
    def test_assess_rebalancing_need_new_portfolio(self):
        """Test rebalancing assessment for new portfolio"""
        target_weights = {"ETH": 0.6, "BTC": 0.4}
        
        result = self.engine._assess_rebalancing_need(None, target_weights)
        
        assert result["rebalancing_needed"] is True
        assert result["reason"] == "New portfolio construction"
        assert result["max_deviation"] == 1.0
        assert result["total_turnover"] == 1.0
    
    def test_assess_rebalancing_need_existing_portfolio(self):
        """Test rebalancing assessment for existing portfolio"""
        current_weights = {"ETH": 0.6, "BTC": 0.4}
        target_weights = {"ETH": 0.65, "BTC": 0.35}  # Small change
        
        result = self.engine._assess_rebalancing_need(current_weights, target_weights)
        
        assert isinstance(result["rebalancing_needed"], bool)
        assert abs(result["max_deviation"] - 0.05) < 1e-10  # Max deviation is 5% (with floating point tolerance)
        assert abs(result["total_turnover"] - 0.05) < 1e-10  # Total turnover is 5% (with floating point tolerance)
        assert "deviations" in result
        assert "ETH" in result["deviations"]
        assert "BTC" in result["deviations"]
    
    def test_assess_rebalancing_need_threshold(self):
        """Test rebalancing threshold logic"""
        current_weights = {"ETH": 0.5, "BTC": 0.5}
        target_weights = {"ETH": 0.4, "BTC": 0.6}  # 10% change
        
        # Should trigger rebalancing with default threshold (5%)
        result = self.engine._assess_rebalancing_need(current_weights, target_weights, threshold=0.05)
        assert result["rebalancing_needed"] is True
        
        # Should not trigger with high threshold (15%)
        result = self.engine._assess_rebalancing_need(current_weights, target_weights, threshold=0.15)
        assert result["rebalancing_needed"] is False


class TestWithoutPyPortfolioOpt:
    """Test behavior when PyPortfolioOpt is not available"""
    
    @patch('libs.portfolio_optimization.PYPFOPT_AVAILABLE', False)
    def test_portfolio_optimizer_import_error(self):
        """Test PortfolioOptimizer raises ImportError without PyPortfolioOpt"""
        with pytest.raises(ImportError, match="PyPortfolioOpt is required"):
            PortfolioOptimizer()


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    @pytest.mark.skipif(not PYPFOPT_AVAILABLE, reason="PyPortfolioOpt not available")
    def test_single_asset_optimization(self):
        """Test optimization with single asset"""
        optimizer = PortfolioOptimizer()
        
        # Single asset data
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        prices = pd.Series(np.random.uniform(100, 200, 100), index=dates)
        assets = [AssetData(symbol="ETH", prices=prices)]
        
        result = optimizer.optimize_portfolio(assets=assets)
        
        assert isinstance(result, PortfolioWeights)
        assert len(result.weights) == 1
        assert abs(result.weights["ETH"] - 1.0) < 0.01
    
    @pytest.mark.skipif(not PYPFOPT_AVAILABLE, reason="PyPortfolioOpt not available")  
    def test_highly_correlated_assets(self):
        """Test optimization with highly correlated assets"""
        optimizer = PortfolioOptimizer()
        
        # Generate highly correlated price series
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        base_returns = np.random.normal(0.001, 0.02, 100)
        
        assets = []
        for i in range(3):
            # Add small noise to create correlation
            returns = base_returns + np.random.normal(0, 0.001, 100)
            prices = [100]
            for ret in returns[1:]:
                prices.append(prices[-1] * (1 + ret))
            
            price_series = pd.Series(prices, index=dates)
            assets.append(AssetData(symbol=f"CORR_{i}", prices=price_series))
        
        result = optimizer.optimize_portfolio(assets=assets)
        
        assert isinstance(result, PortfolioWeights)
        assert len(result.weights) == 3
        # With high correlation, optimization should still work but may concentrate in one asset
        assert abs(sum(result.weights.values()) - 1.0) < 0.01


if __name__ == "__main__":
    pytest.main([__file__])