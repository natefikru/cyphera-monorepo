"""
Tests for Performance Analytics Library
Validates quantstats integration and performance analysis functionality
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from libs.performance_analytics import (
    PerformanceMetrics,
    BenchmarkComparison,
    DrawdownAnalysis,
    MonthlyReturns,
    PerformanceReport,
    PerformanceAnalyzer,
    RiskMetrics,
    ReportGenerator,
    QUANTSTATS_AVAILABLE,
)


class TestPerformanceMetrics:
    """Test PerformanceMetrics model"""
    
    def test_performance_metrics_creation(self):
        """Test PerformanceMetrics creation"""
        metrics = PerformanceMetrics(
            total_return=0.25,
            annualized_return=0.20,
            volatility=0.15,
            sharpe_ratio=1.33,
            sortino_ratio=1.8,
            calmar_ratio=2.5,
            max_drawdown=-0.08,
            longest_dd_days=45,
            var_95=-0.03,
            cvar_95=-0.05,
            positive_months=65.0,
            gain_to_pain_ratio=1.5,
            lake_ratio=0.15,
            skewness=0.2,
            kurtosis=2.8,
            tail_ratio=1.1,
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 12, 31),
            duration_days=365
        )
        
        assert metrics.total_return == 0.25
        assert metrics.sharpe_ratio == 1.33
        assert metrics.max_drawdown == -0.08
        assert metrics.duration_days == 365


class TestBenchmarkComparison:
    """Test BenchmarkComparison model"""
    
    def test_benchmark_comparison_creation(self):
        """Test BenchmarkComparison creation"""
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        rolling_alpha = pd.Series(np.random.normal(0.01, 0.05, 100), index=dates)
        
        comparison = BenchmarkComparison(
            benchmark_name="SPY",
            alpha=0.05,
            beta=1.2,
            correlation=0.7,
            tracking_error=0.08,
            information_ratio=0.6,
            excess_return=0.03,
            outperformance_ratio=0.55,
            up_capture=1.1,
            down_capture=0.9,
            rolling_alpha=rolling_alpha,
            rolling_beta=rolling_alpha * 1.2,  # Mock data
            rolling_correlation=rolling_alpha * 0.7  # Mock data
        )
        
        assert comparison.benchmark_name == "SPY"
        assert comparison.alpha == 0.05
        assert comparison.beta == 1.2
        assert len(comparison.rolling_alpha) == 100


class TestDrawdownAnalysis:
    """Test DrawdownAnalysis model"""
    
    def test_drawdown_analysis_creation(self):
        """Test DrawdownAnalysis creation"""
        drawdown_periods = [
            {
                'start': datetime(2023, 3, 1),
                'end': datetime(2023, 3, 15),
                'depth': -0.05,
                'duration': 14
            }
        ]
        
        analysis = DrawdownAnalysis(
            max_drawdown=-0.08,
            max_drawdown_duration=30,
            avg_drawdown=-0.03,
            avg_drawdown_duration=15,
            recovery_factor=3.2,
            drawdown_periods=drawdown_periods,
            current_drawdown=-0.02,
            days_since_peak=10,
            underwater_periods=[],
            time_underwater=0.25
        )
        
        assert analysis.max_drawdown == -0.08
        assert analysis.recovery_factor == 3.2
        assert len(analysis.drawdown_periods) == 1


class TestMonthlyReturns:
    """Test MonthlyReturns model"""
    
    def test_monthly_returns_creation(self):
        """Test MonthlyReturns creation"""
        # Create sample monthly returns table
        monthly_table = pd.DataFrame({
            'Jan': [0.05, 0.02],
            'Feb': [0.03, -0.01],
            'Mar': [0.08, 0.04]
        }, index=[2023, 2024])
        
        monthly_series = pd.Series([0.05, 0.03, 0.08, 0.02, -0.01, 0.04])
        
        monthly_returns = MonthlyReturns(
            monthly_returns_table=monthly_table,
            monthly_returns_series=monthly_series,
            positive_months=83.3,
            negative_months=16.7,
            best_month=0.08,
            worst_month=-0.01,
            avg_monthly_return=0.035,
            monthly_volatility=0.032
        )
        
        assert monthly_returns.positive_months == 83.3
        assert monthly_returns.best_month == 0.08
        assert monthly_returns.worst_month == -0.01


@pytest.mark.skipif(not QUANTSTATS_AVAILABLE, reason="quantstats not available")
class TestPerformanceAnalyzer:
    """Test PerformanceAnalyzer functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.analyzer = PerformanceAnalyzer()
    
    def generate_sample_returns(self, periods: int = 252, annual_return: float = 0.1, volatility: float = 0.2) -> pd.Series:
        """Generate sample return series"""
        dates = pd.date_range(start='2023-01-01', periods=periods, freq='D')
        
        # Generate returns with specified characteristics
        daily_return = annual_return / 252
        daily_vol = volatility / np.sqrt(252)
        
        returns = np.random.normal(daily_return, daily_vol, periods)
        return pd.Series(returns, index=dates)
    
    def test_analyzer_initialization(self):
        """Test PerformanceAnalyzer initialization"""
        assert self.analyzer.risk_free_rate == 0.02
        assert hasattr(self.analyzer, 'chart_config')
        assert 'figsize' in self.analyzer.chart_config
    
    def test_calculate_metrics(self):
        """Test comprehensive metrics calculation"""
        returns = self.generate_sample_returns(252)
        
        metrics = self.analyzer.calculate_metrics(returns)
        
        assert isinstance(metrics, PerformanceMetrics)
        assert metrics.total_return is not None
        assert metrics.annualized_return is not None
        assert metrics.volatility > 0
        assert metrics.max_drawdown <= 0
        assert 0 <= metrics.positive_months <= 100
        assert metrics.duration_days > 0
        assert isinstance(metrics.start_date, datetime)
        assert isinstance(metrics.end_date, datetime)
    
    def test_calculate_metrics_insufficient_data(self):
        """Test metrics calculation with insufficient data"""
        returns = self.generate_sample_returns(20)  # Too few periods
        
        with pytest.raises(ValueError, match="Insufficient data"):
            self.analyzer.calculate_metrics(returns)
    
    def test_compare_to_benchmark(self):
        """Test benchmark comparison"""
        strategy_returns = self.generate_sample_returns(252, annual_return=0.15, volatility=0.25)
        benchmark_returns = self.generate_sample_returns(252, annual_return=0.10, volatility=0.15)
        
        comparison = self.analyzer.compare_to_benchmark(
            strategy_returns, 
            benchmark_returns, 
            "Test Benchmark"
        )
        
        assert isinstance(comparison, BenchmarkComparison)
        assert comparison.benchmark_name == "Test Benchmark"
        assert comparison.alpha is not None
        assert comparison.beta is not None
        assert -1 <= comparison.correlation <= 1
        assert comparison.tracking_error >= 0
        assert 0 <= comparison.outperformance_ratio <= 1
        assert comparison.up_capture is not None
        assert comparison.down_capture is not None
        assert isinstance(comparison.rolling_alpha, pd.Series)
        assert isinstance(comparison.rolling_beta, pd.Series)
    
    def test_compare_to_benchmark_insufficient_data(self):
        """Test benchmark comparison with insufficient data"""
        strategy_returns = self.generate_sample_returns(20)
        benchmark_returns = self.generate_sample_returns(20)
        
        with pytest.raises(ValueError, match="Insufficient aligned data"):
            self.analyzer.compare_to_benchmark(strategy_returns, benchmark_returns)
    
    def test_analyze_drawdowns(self):
        """Test drawdown analysis"""
        # Create returns with known drawdowns
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        returns = pd.Series([0.01] * 30 + [-0.02] * 20 + [0.015] * 50, index=dates)
        
        analysis = self.analyzer.analyze_drawdowns(returns)
        
        assert isinstance(analysis, DrawdownAnalysis)
        assert analysis.max_drawdown <= 0
        assert analysis.max_drawdown_duration >= 0
        assert analysis.recovery_factor is not None
        assert isinstance(analysis.drawdown_periods, list)
        assert 0 <= analysis.time_underwater <= 1
        assert analysis.days_since_peak >= 0
    
    def test_analyze_monthly_returns(self):
        """Test monthly returns analysis"""
        returns = self.generate_sample_returns(365)  # 1 year of daily returns
        
        monthly_analysis = self.analyzer.analyze_monthly_returns(returns)
        
        assert isinstance(monthly_analysis, MonthlyReturns)
        assert isinstance(monthly_analysis.monthly_returns_table, pd.DataFrame)
        assert isinstance(monthly_analysis.monthly_returns_series, pd.Series)
        assert 0 <= monthly_analysis.positive_months <= 100
        assert monthly_analysis.positive_months + monthly_analysis.negative_months == 100
        assert monthly_analysis.best_month >= monthly_analysis.worst_month
    
    def test_rolling_performance(self):
        """Test rolling performance metrics"""
        returns = self.generate_sample_returns(500)  # Need more data for rolling
        
        rolling_data = self.analyzer.rolling_performance(
            returns,
            window=100,
            metrics=["sharpe", "volatility", "max_drawdown"]
        )
        
        assert isinstance(rolling_data, pd.DataFrame)
        assert "rolling_sharpe" in rolling_data.columns
        assert "rolling_volatility" in rolling_data.columns
        assert "rolling_max_drawdown" in rolling_data.columns
        assert len(rolling_data) == len(returns) - 100 + 1  # Rolling window adjustment
    
    def test_rolling_performance_insufficient_data(self):
        """Test rolling performance with insufficient data"""
        returns = self.generate_sample_returns(100)
        
        with pytest.raises(ValueError, match="Insufficient data for rolling analysis"):
            self.analyzer.rolling_performance(returns, window=200)
    
    def test_generate_tear_sheet_base64(self):
        """Test tear sheet generation in base64 format"""
        returns = self.generate_sample_returns(252)
        
        tear_sheet = self.analyzer.generate_tear_sheet(returns, output_format="base64")
        
        assert isinstance(tear_sheet, str)
        assert len(tear_sheet) > 100  # Should be substantial base64 string
        
        # Verify it's valid base64
        try:
            import base64
            base64.b64decode(tear_sheet)
        except Exception:
            pytest.fail("Generated tear sheet is not valid base64")
    
    def test_generate_tear_sheet_html(self):
        """Test tear sheet generation in HTML format"""
        returns = self.generate_sample_returns(252)
        
        html_report = self.analyzer.generate_tear_sheet(returns, output_format="html")
        
        assert isinstance(html_report, str)
        assert "<html>" in html_report
        assert "Performance Analysis Report" in html_report
        assert "Total Return" in html_report
    
    def test_generate_tear_sheet_invalid_format(self):
        """Test tear sheet generation with invalid format"""
        returns = self.generate_sample_returns(252)
        
        with pytest.raises(ValueError, match="Output format must be"):
            self.analyzer.generate_tear_sheet(returns, output_format="invalid")


@pytest.mark.skipif(not QUANTSTATS_AVAILABLE, reason="quantstats not available")
class TestRiskMetrics:
    """Test RiskMetrics functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.risk_calc = RiskMetrics()
    
    def generate_sample_returns(self, periods: int = 252) -> pd.Series:
        """Generate sample returns with some tail risk"""
        dates = pd.date_range(start='2023-01-01', periods=periods, freq='D')
        
        # Generate returns with fat tails
        returns = np.random.normal(0.001, 0.02, periods)
        
        # Add some extreme events
        extreme_indices = np.random.choice(periods, size=5, replace=False)
        returns[extreme_indices] = np.random.normal(-0.05, 0.02, 5)  # Extreme negative returns
        
        return pd.Series(returns, index=dates)
    
    def test_risk_metrics_initialization(self):
        """Test RiskMetrics initialization"""
        # Should not raise errors
        assert hasattr(self.risk_calc, 'calculate_var_models')
    
    def test_calculate_var_models(self):
        """Test VaR calculation with multiple models"""
        returns = self.generate_sample_returns(252)
        
        var_results = self.risk_calc.calculate_var_models(
            returns,
            confidence_levels=[0.95, 0.99],
            methods=["historical", "parametric"]
        )
        
        assert isinstance(var_results, dict)
        assert "var_95" in var_results
        assert "var_99" in var_results
        
        for confidence_key in ["var_95", "var_99"]:
            confidence_results = var_results[confidence_key]
            assert isinstance(confidence_results, dict)
            
            if "historical" in confidence_results:
                assert confidence_results["historical"] <= 0  # VaR should be negative
            
            if "parametric" in confidence_results:
                assert confidence_results["parametric"] <= 0
    
    def test_calculate_var_models_cornish_fisher(self):
        """Test VaR calculation with Cornish-Fisher method"""
        returns = self.generate_sample_returns(252)
        
        # Only test if scipy is available
        try:
            import scipy
            var_results = self.risk_calc.calculate_var_models(
                returns,
                methods=["cornish_fisher"]
            )
            
            assert "var_95" in var_results
            if "cornish_fisher" in var_results["var_95"]:
                assert var_results["var_95"]["cornish_fisher"] <= 0
                
        except ImportError:
            pytest.skip("scipy not available for Cornish-Fisher VaR")
    
    def test_stress_test_scenarios(self):
        """Test stress testing scenarios"""
        returns = self.generate_sample_returns(252)
        
        scenarios = {
            "market_crash": {"market_shock": -0.20},
            "high_volatility": {"volatility_increase": 2.0},
            "correlation_spike": {"correlation_increase": 0.5}
        }
        
        stress_results = self.risk_calc.stress_test_scenarios(returns, scenarios)
        
        assert isinstance(stress_results, dict)
        
        for scenario_name in scenarios.keys():
            if scenario_name in stress_results:
                scenario_result = stress_results[scenario_name]
                assert "sharpe_impact" in scenario_result
                assert "max_dd_impact" in scenario_result
                assert "return_impact" in scenario_result


@pytest.mark.skipif(not QUANTSTATS_AVAILABLE, reason="quantstats not available")
class TestReportGenerator:
    """Test ReportGenerator functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.generator = ReportGenerator()
    
    def generate_sample_returns(self, periods: int = 252) -> pd.Series:
        """Generate sample returns for testing"""
        dates = pd.date_range(start='2023-01-01', periods=periods, freq='D')
        returns = np.random.normal(0.0008, 0.015, periods)
        return pd.Series(returns, index=dates)
    
    def test_generator_initialization(self):
        """Test ReportGenerator initialization"""
        assert hasattr(self.generator, 'analyzer')
        assert hasattr(self.generator, 'risk_calculator')
        assert isinstance(self.generator.analyzer, PerformanceAnalyzer)
        assert isinstance(self.generator.risk_calculator, RiskMetrics)
    
    def test_generate_comprehensive_report(self):
        """Test comprehensive report generation"""
        strategy_returns = self.generate_sample_returns(252)
        
        report = self.generator.generate_comprehensive_report(
            strategy_returns,
            "Test Strategy"
        )
        
        assert isinstance(report, PerformanceReport)
        assert report.strategy_name == "Test Strategy"
        assert isinstance(report.metrics, PerformanceMetrics)
        assert isinstance(report.drawdown_analysis, DrawdownAnalysis)
        assert isinstance(report.monthly_analysis, MonthlyReturns)
        assert len(report.benchmark_comparisons) == 0  # No benchmark provided
        assert isinstance(report.generation_timestamp, datetime)
    
    def test_generate_comprehensive_report_with_benchmark(self):
        """Test report generation with benchmark"""
        strategy_returns = self.generate_sample_returns(252)
        benchmark_returns = self.generate_sample_returns(252)
        
        report = self.generator.generate_comprehensive_report(
            strategy_returns,
            "Test Strategy",
            benchmark_returns,
            ["Test Benchmark"]
        )
        
        assert isinstance(report, PerformanceReport)
        assert len(report.benchmark_comparisons) == 1
        assert report.benchmark_comparisons[0].benchmark_name == "Test Benchmark"
    
    def test_generate_comprehensive_report_multiple_benchmarks(self):
        """Test report generation with multiple benchmarks"""
        strategy_returns = self.generate_sample_returns(252)
        
        # Create DataFrame with multiple benchmark columns
        benchmark_data = pd.DataFrame({
            'SPY': self.generate_sample_returns(252),
            'BTC': self.generate_sample_returns(252)
        })
        
        report = self.generator.generate_comprehensive_report(
            strategy_returns,
            "Test Strategy",
            benchmark_data,
            ["SPY", "BTC"]
        )
        
        assert isinstance(report, PerformanceReport)
        assert len(report.benchmark_comparisons) == 2
        assert report.benchmark_comparisons[0].benchmark_name == "SPY"
        assert report.benchmark_comparisons[1].benchmark_name == "BTC"
    
    @patch('matplotlib.pyplot.savefig')
    @patch('matplotlib.pyplot.figure')
    def test_generate_equity_curve_chart(self, mock_figure, mock_savefig):
        """Test equity curve chart generation"""
        returns = self.generate_sample_returns(100)
        
        # Mock matplotlib to avoid actual plotting
        mock_buffer = MagicMock()
        mock_buffer.getvalue.return_value = b'fake_image_data'
        
        with patch('io.BytesIO', return_value=mock_buffer):
            chart = self.generator._generate_equity_curve_chart(returns)
            
            if chart:  # May be None on error
                assert isinstance(chart, str)
                assert len(chart) > 0
    
    @patch('matplotlib.pyplot.savefig')
    @patch('matplotlib.pyplot.figure')
    def test_generate_drawdown_chart(self, mock_figure, mock_savefig):
        """Test drawdown chart generation"""
        returns = self.generate_sample_returns(100)
        
        # Mock matplotlib
        mock_buffer = MagicMock()
        mock_buffer.getvalue.return_value = b'fake_image_data'
        
        with patch('io.BytesIO', return_value=mock_buffer):
            chart = self.generator._generate_drawdown_chart(returns)
            
            if chart:  # May be None on error
                assert isinstance(chart, str)
                assert len(chart) > 0
    
    def test_generate_monthly_heatmap_empty_data(self):
        """Test monthly heatmap with empty data"""
        empty_table = pd.DataFrame()
        
        chart = self.generator._generate_monthly_heatmap(empty_table)
        
        assert chart is None


class TestWithoutQuantstats:
    """Test behavior when quantstats is not available"""
    
    @patch('libs.performance_analytics.QUANTSTATS_AVAILABLE', False)
    def test_performance_analyzer_import_error(self):
        """Test PerformanceAnalyzer raises ImportError without quantstats"""
        with pytest.raises(ImportError, match="quantstats is required"):
            PerformanceAnalyzer()
    
    @patch('libs.performance_analytics.QUANTSTATS_AVAILABLE', False)
    def test_risk_metrics_import_error(self):
        """Test RiskMetrics raises ImportError without quantstats"""
        with pytest.raises(ImportError, match="quantstats is required"):
            RiskMetrics()


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    @pytest.mark.skipif(not QUANTSTATS_AVAILABLE, reason="quantstats not available")
    def test_all_zero_returns(self):
        """Test analysis with all zero returns"""
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        zero_returns = pd.Series([0.0] * 100, index=dates)
        
        analyzer = PerformanceAnalyzer()
        metrics = analyzer.calculate_metrics(zero_returns)
        
        assert isinstance(metrics, PerformanceMetrics)
        assert metrics.total_return == 0.0
        assert metrics.annualized_return == 0.0
        assert metrics.volatility == 0.0
        assert metrics.max_drawdown == 0.0
    
    @pytest.mark.skipif(not QUANTSTATS_AVAILABLE, reason="quantstats not available")
    def test_all_negative_returns(self):
        """Test analysis with consistently negative returns"""
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        negative_returns = pd.Series([-0.01] * 100, index=dates)
        
        analyzer = PerformanceAnalyzer()
        metrics = analyzer.calculate_metrics(negative_returns)
        
        assert isinstance(metrics, PerformanceMetrics)
        assert metrics.total_return < 0
        assert metrics.annualized_return < 0
        assert metrics.positive_months == 0.0
        assert metrics.max_drawdown < 0
    
    @pytest.mark.skipif(not QUANTSTATS_AVAILABLE, reason="quantstats not available")
    def test_extreme_volatility_returns(self):
        """Test analysis with extremely volatile returns"""
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        
        # Alternating large positive and negative returns
        extreme_returns = []
        for i in range(100):
            extreme_returns.append(0.1 if i % 2 == 0 else -0.08)
        
        volatile_returns = pd.Series(extreme_returns, index=dates)
        
        analyzer = PerformanceAnalyzer()
        metrics = analyzer.calculate_metrics(volatile_returns)
        
        assert isinstance(metrics, PerformanceMetrics)
        assert metrics.volatility > 0.5  # Should be very high
        # Note: Perfectly alternating pattern has zero skewness by design
    
    @pytest.mark.skipif(not QUANTSTATS_AVAILABLE, reason="quantstats not available")
    def test_single_month_data(self):
        """Test monthly analysis with single month of data"""
        dates = pd.date_range(start='2023-01-01', periods=30, freq='D')
        returns = pd.Series(np.random.normal(0.001, 0.02, 30), index=dates)
        
        analyzer = PerformanceAnalyzer()
        monthly_analysis = analyzer.analyze_monthly_returns(returns)
        
        assert isinstance(monthly_analysis, MonthlyReturns)
        assert len(monthly_analysis.monthly_returns_series) <= 1
        # Should handle single month gracefully
    
    @pytest.mark.skipif(not QUANTSTATS_AVAILABLE, reason="quantstats not available")
    def test_missing_data_handling(self):
        """Test handling of missing data (NaN values)"""
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        returns = pd.Series(np.random.normal(0.001, 0.02, 100), index=dates)
        
        # Introduce some NaN values
        returns.iloc[10:15] = np.nan
        returns.iloc[50:55] = np.nan
        
        analyzer = PerformanceAnalyzer()
        metrics = analyzer.calculate_metrics(returns)
        
        assert isinstance(metrics, PerformanceMetrics)
        # Should handle NaN values gracefully by dropping them
        assert not np.isnan(metrics.total_return)
        assert not np.isnan(metrics.volatility)


if __name__ == "__main__":
    pytest.main([__file__])