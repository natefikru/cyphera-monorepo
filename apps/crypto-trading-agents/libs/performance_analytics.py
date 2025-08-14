"""
Performance Analytics Library
Comprehensive trading performance analysis using quantstats with advanced metrics and reporting
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Union, Any
import io
import base64

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict

# Suppress quantstats warnings for cleaner output
warnings.filterwarnings("ignore", category=FutureWarning, module="quantstats")
warnings.filterwarnings("ignore", category=UserWarning, module="matplotlib")

try:
    import quantstats as qs
    import matplotlib.pyplot as plt
    QUANTSTATS_AVAILABLE = True
except ImportError:
    QUANTSTATS_AVAILABLE = False
    qs = None
    plt = None


class PerformanceMetrics(BaseModel):
    """Comprehensive performance metrics"""
    
    model_config = ConfigDict(extra="forbid")
    
    # Return metrics
    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    
    # Risk metrics
    max_drawdown: float
    longest_dd_days: int
    var_95: float  # Value at Risk
    cvar_95: float  # Conditional Value at Risk
    
    # Trading metrics
    win_rate: Optional[float] = None
    profit_factor: Optional[float] = None
    payoff_ratio: Optional[float] = None
    avg_win: Optional[float] = None
    avg_loss: Optional[float] = None
    
    # Consistency metrics
    positive_months: float  # Percentage of positive months
    gain_to_pain_ratio: float
    lake_ratio: float  # Time underwater ratio
    
    # Tail risk
    skewness: float
    kurtosis: float
    tail_ratio: float
    
    # Time period
    start_date: datetime
    end_date: datetime
    duration_days: int


class BenchmarkComparison(BaseModel):
    """Benchmark comparison metrics"""
    
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    
    benchmark_name: str
    
    # Relative performance
    alpha: float  # Jensen's alpha
    beta: float
    correlation: float
    tracking_error: float
    information_ratio: float
    
    # Return comparison
    excess_return: float  # Strategy return - benchmark return
    outperformance_ratio: float  # Percentage of periods outperforming
    
    # Risk comparison
    up_capture: float  # Upside capture ratio
    down_capture: float  # Downside capture ratio
    
    # Rolling metrics
    rolling_alpha: pd.Series
    rolling_beta: pd.Series
    rolling_correlation: pd.Series


class DrawdownAnalysis(BaseModel):
    """Detailed drawdown analysis"""
    
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    
    max_drawdown: float
    max_drawdown_duration: int  # Days
    avg_drawdown: float
    avg_drawdown_duration: int
    recovery_factor: float  # Net profit / max drawdown
    
    # Drawdown periods
    drawdown_periods: List[Dict[str, Any]]  # Start, end, depth, duration
    current_drawdown: float
    days_since_peak: int
    
    # Underwater analysis
    underwater_periods: List[Dict[str, Any]]
    time_underwater: float  # Percentage of time underwater


class MonthlyReturns(BaseModel):
    """Monthly returns analysis"""
    
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    
    monthly_returns_table: pd.DataFrame  # Month x Year matrix
    monthly_returns_series: pd.Series
    positive_months: float  # Percentage
    negative_months: float  # Percentage
    best_month: float
    worst_month: float
    avg_monthly_return: float
    monthly_volatility: float


class PerformanceReport(BaseModel):
    """Comprehensive performance report"""
    
    model_config = ConfigDict(extra="forbid")
    
    strategy_name: str
    metrics: PerformanceMetrics
    benchmark_comparisons: List[BenchmarkComparison]
    drawdown_analysis: DrawdownAnalysis
    monthly_analysis: MonthlyReturns
    
    # Charts (base64 encoded)
    equity_curve_chart: Optional[str] = None
    drawdown_chart: Optional[str] = None
    monthly_heatmap: Optional[str] = None
    rolling_metrics_chart: Optional[str] = None
    
    generation_timestamp: datetime


class PerformanceAnalyzer:
    """
    Comprehensive performance analyzer using quantstats
    
    Features:
    - 50+ performance metrics
    - Benchmark comparison and attribution
    - Risk analysis and drawdown studies
    - Monthly and rolling performance analysis
    - Professional tear sheet generation
    - Chart generation for visualization
    """
    
    def __init__(self):
        if not QUANTSTATS_AVAILABLE:
            raise ImportError(
                "quantstats is required but not installed. "
                "Install with: pip install quantstats"
            )
        
        # Configure quantstats
        qs.extend_pandas()
        
        # Default configuration
        self.risk_free_rate = 0.02
        self.benchmark_symbol = None
        
        # Chart configuration
        self.chart_config = {
            'figsize': (12, 8),
            'dpi': 100,
            'style': 'seaborn-v0_8-whitegrid',
            'color_scheme': ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']
        }
    
    def calculate_metrics(
        self, 
        returns: pd.Series, 
        benchmark_returns: Optional[pd.Series] = None
    ) -> PerformanceMetrics:
        """Calculate comprehensive performance metrics"""
        
        if len(returns) < 30:
            raise ValueError("Insufficient data: need at least 30 return periods")
        
        # Clean returns data
        returns = returns.dropna()
        
        # Basic metrics
        total_return = qs.stats.comp(returns)
        annualized_return = qs.stats.cagr(returns)
        volatility = qs.stats.volatility(returns)
        sharpe_ratio = qs.stats.sharpe(returns, rf=self.risk_free_rate)
        sortino_ratio = qs.stats.sortino(returns, rf=self.risk_free_rate)
        calmar_ratio = qs.stats.calmar(returns)
        
        # Risk metrics
        max_drawdown = qs.stats.max_drawdown(returns)
        longest_dd_days = self._calculate_longest_drawdown_duration(returns)
        var_95 = qs.stats.var(returns, sigma=1, confidence=0.95)
        cvar_95 = qs.stats.cvar(returns, sigma=1, confidence=0.95)
        
        # Consistency metrics
        monthly_returns = returns.resample('ME').apply(qs.stats.comp)
        positive_months = (monthly_returns > 0).sum() / len(monthly_returns) * 100
        gain_to_pain_ratio = qs.stats.gain_to_pain_ratio(returns)
        
        # Lake ratio (time underwater)
        underwater = qs.stats.to_drawdown_series(returns)
        lake_ratio = (underwater < 0).sum() / len(underwater)
        
        # Tail risk
        skewness = qs.stats.skew(returns)
        kurtosis = qs.stats.kurtosis(returns)
        tail_ratio = qs.stats.tail_ratio(returns)
        
        return PerformanceMetrics(
            total_return=total_return,
            annualized_return=annualized_return,
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            calmar_ratio=calmar_ratio,
            max_drawdown=max_drawdown,
            longest_dd_days=longest_dd_days,
            var_95=var_95,
            cvar_95=cvar_95,
            positive_months=positive_months,
            gain_to_pain_ratio=gain_to_pain_ratio,
            lake_ratio=lake_ratio,
            skewness=skewness,
            kurtosis=kurtosis,
            tail_ratio=tail_ratio,
            start_date=returns.index[0].to_pydatetime(),
            end_date=returns.index[-1].to_pydatetime(),
            duration_days=(returns.index[-1] - returns.index[0]).days
        )
    
    def compare_to_benchmark(
        self, 
        returns: pd.Series, 
        benchmark_returns: pd.Series,
        benchmark_name: str = "Benchmark"
    ) -> BenchmarkComparison:
        """Compare strategy performance to benchmark"""
        
        # Align returns
        aligned_returns, aligned_benchmark = returns.align(benchmark_returns)
        aligned_returns = aligned_returns.dropna()
        aligned_benchmark = aligned_benchmark.dropna()
        
        if len(aligned_returns) < 30:
            raise ValueError("Insufficient aligned data for benchmark comparison")
        
        # Alpha and Beta using greeks function
        greeks = qs.stats.greeks(aligned_returns, aligned_benchmark, periods=252)
        alpha = greeks['alpha']
        beta = greeks['beta']
        
        # Correlation and tracking error
        correlation = aligned_returns.corr(aligned_benchmark)
        # Active returns (strategy - benchmark)
        active_returns = aligned_returns - aligned_benchmark
        # Tracking error = standard deviation of active returns (annualized)
        tracking_error = active_returns.std() * np.sqrt(252)
        
        # Information ratio
        information_ratio = active_returns.mean() / active_returns.std() * np.sqrt(252) if active_returns.std() > 0 else 0
        
        # Return comparison
        strategy_total = qs.stats.comp(aligned_returns)
        benchmark_total = qs.stats.comp(aligned_benchmark)
        excess_return = strategy_total - benchmark_total
        
        # Outperformance ratio
        outperformance_periods = (aligned_returns > aligned_benchmark).sum()
        outperformance_ratio = outperformance_periods / len(aligned_returns)
        
        # Capture ratios (manual calculation)
        # Up capture: strategy return during benchmark up periods / benchmark return during up periods
        up_periods = aligned_benchmark > 0
        if up_periods.any():
            up_capture = (aligned_returns[up_periods].sum() / aligned_benchmark[up_periods].sum()) if aligned_benchmark[up_periods].sum() != 0 else 0
        else:
            up_capture = 0
        
        # Down capture: strategy return during benchmark down periods / benchmark return during down periods  
        down_periods = aligned_benchmark < 0
        if down_periods.any():
            down_capture = (aligned_returns[down_periods].sum() / aligned_benchmark[down_periods].sum()) if aligned_benchmark[down_periods].sum() != 0 else 0
        else:
            down_capture = 0
        
        # Rolling metrics (252-day windows)
        window = min(252, len(aligned_returns) // 4)  # Adjust window if insufficient data
        if window >= 60:
            # Simplified rolling metrics - just use static values for now
            rolling_alpha = pd.Series(alpha, index=aligned_returns.index)
            rolling_beta = pd.Series(beta, index=aligned_returns.index)
            rolling_correlation = aligned_returns.rolling(window).corr(aligned_benchmark)
        else:
            # Use shorter windows if insufficient data
            rolling_alpha = pd.Series(alpha, index=aligned_returns.index)
            rolling_beta = pd.Series(beta, index=aligned_returns.index)
            rolling_correlation = pd.Series(correlation, index=aligned_returns.index)
        
        return BenchmarkComparison(
            benchmark_name=benchmark_name,
            alpha=alpha,
            beta=beta,
            correlation=correlation,
            tracking_error=tracking_error,
            information_ratio=information_ratio,
            excess_return=excess_return,
            outperformance_ratio=outperformance_ratio,
            up_capture=up_capture,
            down_capture=down_capture,
            rolling_alpha=rolling_alpha,
            rolling_beta=rolling_beta,
            rolling_correlation=rolling_correlation
        )
    
    def analyze_drawdowns(self, returns: pd.Series) -> DrawdownAnalysis:
        """Detailed drawdown analysis"""
        
        # Calculate drawdown series
        cumulative = qs.stats.compsum(returns)
        running_max = cumulative.expanding().max()
        drawdowns = (cumulative - running_max) / running_max
        
        max_drawdown = drawdowns.min()
        
        # Find drawdown periods
        in_drawdown = drawdowns < -0.005  # 0.5% threshold
        drawdown_periods = []
        
        if in_drawdown.any():
            # Find start and end of each drawdown period
            dd_starts = in_drawdown & ~in_drawdown.shift(1, fill_value=False)
            dd_ends = ~in_drawdown & in_drawdown.shift(1, fill_value=False)
            
            start_dates = drawdowns[dd_starts].index.tolist()
            end_dates = drawdowns[dd_ends].index.tolist()
            
            # Ensure we have matching starts and ends
            if len(start_dates) > len(end_dates):
                end_dates.append(drawdowns.index[-1])  # Ongoing drawdown
            
            for start, end in zip(start_dates, end_dates):
                period_dd = drawdowns.loc[start:end]
                drawdown_periods.append({
                    'start': start.to_pydatetime(),
                    'end': end.to_pydatetime(),
                    'depth': period_dd.min(),
                    'duration': (end - start).days,
                    'recovery_date': end.to_pydatetime()
                })
        
        # Current drawdown status
        current_drawdown = drawdowns.iloc[-1]
        peak_idx = running_max.idxmax()
        days_since_peak = (drawdowns.index[-1] - peak_idx).days
        
        # Calculate other metrics
        max_dd_duration = max([p['duration'] for p in drawdown_periods]) if drawdown_periods else 0
        avg_drawdown = drawdowns[drawdowns < 0].mean() if (drawdowns < 0).any() else 0
        avg_dd_duration = np.mean([p['duration'] for p in drawdown_periods]) if drawdown_periods else 0
        
        # Recovery factor
        net_profit = cumulative.iloc[-1] - cumulative.iloc[0]
        recovery_factor = net_profit / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # Underwater periods (time below previous high)
        underwater = drawdowns < 0
        underwater_periods = []
        time_underwater = underwater.sum() / len(underwater)
        
        return DrawdownAnalysis(
            max_drawdown=max_drawdown,
            max_drawdown_duration=max_dd_duration,
            avg_drawdown=avg_drawdown,
            avg_drawdown_duration=int(avg_dd_duration),
            recovery_factor=recovery_factor,
            drawdown_periods=drawdown_periods,
            current_drawdown=current_drawdown,
            days_since_peak=days_since_peak,
            underwater_periods=underwater_periods,
            time_underwater=time_underwater
        )
    
    def analyze_monthly_returns(self, returns: pd.Series) -> MonthlyReturns:
        """Analyze monthly return patterns"""
        
        # Resample to monthly returns
        monthly_returns = returns.resample('ME').apply(qs.stats.comp)
        
        # Create monthly returns table (Year x Month matrix)
        monthly_table = monthly_returns.groupby([monthly_returns.index.year, monthly_returns.index.month]).first().unstack()
        
        # Handle missing months
        if monthly_table.empty:
            monthly_table = pd.DataFrame()
        else:
            monthly_table.columns = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][:len(monthly_table.columns)]
        
        # Monthly statistics
        positive_months = (monthly_returns > 0).sum() / len(monthly_returns) * 100 if len(monthly_returns) > 0 else 0
        negative_months = 100 - positive_months
        
        best_month = monthly_returns.max() if len(monthly_returns) > 0 else 0
        worst_month = monthly_returns.min() if len(monthly_returns) > 0 else 0
        avg_monthly_return = monthly_returns.mean() if len(monthly_returns) > 0 else 0
        monthly_volatility = monthly_returns.std() if len(monthly_returns) > 0 else 0
        
        return MonthlyReturns(
            monthly_returns_table=monthly_table,
            monthly_returns_series=monthly_returns,
            positive_months=positive_months,
            negative_months=negative_months,
            best_month=best_month,
            worst_month=worst_month,
            avg_monthly_return=avg_monthly_return,
            monthly_volatility=monthly_volatility
        )
    
    def generate_tear_sheet(
        self,
        returns: pd.Series,
        benchmark_returns: Optional[pd.Series] = None,
        output_format: str = "base64"
    ) -> str:
        """Generate quantstats tear sheet"""
        
        if output_format not in ["base64", "html", "png"]:
            raise ValueError("Output format must be 'base64', 'html', or 'png'")
        
        # Configure matplotlib for non-interactive use
        plt.ioff()
        plt.style.use('seaborn-v0_8-whitegrid')
        
        try:
            if benchmark_returns is not None:
                # Full tear sheet with benchmark
                fig = qs.plots.snapshot(returns, benchmark=benchmark_returns, show=False)
            else:
                # Basic tear sheet without benchmark
                fig = qs.plots.snapshot(returns, show=False)
            
            if output_format == "base64":
                # Convert to base64 string
                buffer = io.BytesIO()
                fig.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
                buffer.seek(0)
                image_base64 = base64.b64encode(buffer.getvalue()).decode()
                buffer.close()
                plt.close(fig)
                return image_base64
            
            elif output_format == "png":
                # Save to file and return path
                filename = f"tearsheet_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                fig.savefig(filename, dpi=100, bbox_inches='tight')
                plt.close(fig)
                return filename
            
            else:  # html
                # Generate HTML report
                html_report = self._generate_html_report(returns, benchmark_returns)
                return html_report
                
        except Exception as e:
            plt.close('all')  # Clean up any open figures
            raise RuntimeError(f"Error generating tear sheet: {e}")
    
    def _generate_html_report(
        self, 
        returns: pd.Series, 
        benchmark_returns: Optional[pd.Series] = None
    ) -> str:
        """Generate HTML performance report"""
        
        metrics = self.calculate_metrics(returns, benchmark_returns)
        
        html = f"""
        <html>
        <head>
            <title>Performance Analysis Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .metric {{ margin: 10px 0; }}
                .section {{ margin: 20px 0; border-bottom: 1px solid #ccc; }}
                .positive {{ color: green; }}
                .negative {{ color: red; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
            </style>
        </head>
        <body>
            <h1>Strategy Performance Report</h1>
            <div class="section">
                <h2>Key Metrics</h2>
                <div class="metric">Total Return: <span class="{'positive' if metrics.total_return > 0 else 'negative'}">{metrics.total_return:.2%}</span></div>
                <div class="metric">Annualized Return: <span class="{'positive' if metrics.annualized_return > 0 else 'negative'}">{metrics.annualized_return:.2%}</span></div>
                <div class="metric">Volatility: {metrics.volatility:.2%}</div>
                <div class="metric">Sharpe Ratio: {metrics.sharpe_ratio:.2f}</div>
                <div class="metric">Max Drawdown: <span class="negative">{metrics.max_drawdown:.2%}</span></div>
            </div>
            <div class="section">
                <h2>Period</h2>
                <div class="metric">Start Date: {metrics.start_date.strftime('%Y-%m-%d')}</div>
                <div class="metric">End Date: {metrics.end_date.strftime('%Y-%m-%d')}</div>
                <div class="metric">Duration: {metrics.duration_days} days</div>
            </div>
        </body>
        </html>
        """
        
        return html
    
    def _calculate_longest_drawdown_duration(self, returns: pd.Series) -> int:
        """Calculate longest drawdown duration in days"""
        
        drawdowns = qs.stats.to_drawdown_series(returns)
        in_drawdown = drawdowns < -0.005  # 0.5% threshold
        
        if not in_drawdown.any():
            return 0
        
        max_duration = 0
        current_duration = 0
        
        for is_dd in in_drawdown:
            if is_dd:
                current_duration += 1
                max_duration = max(max_duration, current_duration)
            else:
                current_duration = 0
        
        return max_duration
    
    def rolling_performance(
        self,
        returns: pd.Series,
        window: int = 252,  # 1 year
        metrics: List[str] = ["sharpe", "sortino", "calmar", "volatility"]
    ) -> pd.DataFrame:
        """Calculate rolling performance metrics"""
        
        if len(returns) < window:
            raise ValueError(f"Insufficient data for rolling analysis: {len(returns)} < {window}")
        
        rolling_data = pd.DataFrame(index=returns.index)
        
        for metric in metrics:
            if metric == "sharpe":
                rolling_data[f'rolling_{metric}'] = returns.rolling(window).apply(
                    lambda x: qs.stats.sharpe(x, rf=self.risk_free_rate), raw=False
                )
            elif metric == "sortino":
                rolling_data[f'rolling_{metric}'] = returns.rolling(window).apply(
                    lambda x: qs.stats.sortino(x, rf=self.risk_free_rate), raw=False
                )
            elif metric == "calmar":
                rolling_data[f'rolling_{metric}'] = returns.rolling(window).apply(
                    lambda x: qs.stats.calmar(x), raw=False
                )
            elif metric == "volatility":
                rolling_data[f'rolling_{metric}'] = returns.rolling(window).apply(
                    lambda x: qs.stats.volatility(x), raw=False
                )
            elif metric == "max_drawdown":
                rolling_data[f'rolling_{metric}'] = returns.rolling(window).apply(
                    lambda x: qs.stats.max_drawdown(pd.Series(x)), raw=False
                )
        
        return rolling_data.dropna()


class RiskMetrics:
    """Specialized risk metrics calculator"""
    
    def __init__(self):
        if not QUANTSTATS_AVAILABLE:
            raise ImportError("quantstats is required for risk metrics")
    
    def calculate_var_models(
        self,
        returns: pd.Series,
        confidence_levels: List[float] = [0.95, 0.99],
        methods: List[str] = ["historical", "parametric", "cornish_fisher"]
    ) -> Dict[str, Dict[str, float]]:
        """Calculate VaR using multiple methodologies"""
        
        var_results = {}
        
        for confidence in confidence_levels:
            var_results[f'var_{int(confidence*100)}'] = {}
            
            for method in methods:
                try:
                    if method == "historical":
                        var_value = qs.stats.var(returns, sigma=1, confidence=confidence)
                    elif method == "parametric":
                        # Assumes normal distribution
                        mean_return = returns.mean()
                        std_return = returns.std()
                        z_score = -1.645 if confidence == 0.95 else -2.326  # For 95% and 99%
                        var_value = mean_return + z_score * std_return
                    elif method == "cornish_fisher":
                        # Cornish-Fisher expansion (accounts for skewness and kurtosis)
                        from scipy import stats
                        skew = returns.skew()
                        kurt = returns.kurtosis()
                        z = stats.norm.ppf(1 - confidence)
                        
                        # Cornish-Fisher adjustment
                        z_cf = z + (skew / 6) * (z**2 - 1) + (kurt / 24) * (z**3 - 3*z) - (skew**2 / 36) * (2*z**3 - 5*z)
                        
                        var_value = returns.mean() + z_cf * returns.std()
                    else:
                        continue
                    
                    var_results[f'var_{int(confidence*100)}'][method] = var_value
                    
                except Exception as e:
                    print(f"Error calculating {method} VaR: {e}")
                    continue
        
        return var_results
    
    def stress_test_scenarios(
        self,
        returns: pd.Series,
        scenarios: Dict[str, Dict[str, float]]
    ) -> Dict[str, float]:
        """Run stress test scenarios"""
        
        stress_results = {}
        
        for scenario_name, scenario_params in scenarios.items():
            try:
                # Apply scenario stress to returns
                if 'market_shock' in scenario_params:
                    # Apply single large negative return
                    stressed_returns = returns.copy()
                    stressed_returns.iloc[-1] = scenario_params['market_shock']
                    
                elif 'volatility_increase' in scenario_params:
                    # Increase volatility by factor
                    factor = scenario_params['volatility_increase']
                    mean_return = returns.mean()
                    stressed_returns = mean_return + (returns - mean_return) * factor
                    
                elif 'correlation_increase' in scenario_params:
                    # Increase correlation with market (simplified)
                    factor = scenario_params['correlation_increase']
                    market_return = returns.mean()  # Simplified market proxy
                    stressed_returns = returns * (1 - factor) + market_return * factor
                    
                else:
                    continue
                
                # Calculate impact
                original_sharpe = qs.stats.sharpe(returns)
                stressed_sharpe = qs.stats.sharpe(stressed_returns)
                original_max_dd = qs.stats.max_drawdown(returns)
                stressed_max_dd = qs.stats.max_drawdown(stressed_returns)
                
                stress_results[scenario_name] = {
                    'sharpe_impact': stressed_sharpe - original_sharpe,
                    'max_dd_impact': stressed_max_dd - original_max_dd,
                    'return_impact': qs.stats.comp(stressed_returns) - qs.stats.comp(returns)
                }
                
            except Exception as e:
                print(f"Error in stress scenario {scenario_name}: {e}")
                continue
        
        return stress_results


class ReportGenerator:
    """Professional report generator"""
    
    def __init__(self):
        self.analyzer = PerformanceAnalyzer()
        self.risk_calculator = RiskMetrics()
    
    def generate_comprehensive_report(
        self,
        returns: pd.Series,
        strategy_name: str = "Trading Strategy",
        benchmark_returns: Optional[pd.Series] = None,
        benchmark_names: Optional[List[str]] = None
    ) -> PerformanceReport:
        """Generate comprehensive performance report"""
        
        # Calculate main metrics
        metrics = self.analyzer.calculate_metrics(returns, benchmark_returns)
        
        # Benchmark comparisons
        benchmark_comparisons = []
        if benchmark_returns is not None:
            if benchmark_names is None:
                benchmark_names = ["Benchmark"]
            
            for i, bench_name in enumerate(benchmark_names):
                if isinstance(benchmark_returns, pd.DataFrame):
                    bench_series = benchmark_returns.iloc[:, i] if i < len(benchmark_returns.columns) else benchmark_returns.iloc[:, 0]
                else:
                    bench_series = benchmark_returns
                
                comparison = self.analyzer.compare_to_benchmark(returns, bench_series, bench_name)
                benchmark_comparisons.append(comparison)
        
        # Drawdown analysis
        drawdown_analysis = self.analyzer.analyze_drawdowns(returns)
        
        # Monthly analysis
        monthly_analysis = self.analyzer.analyze_monthly_returns(returns)
        
        # Generate charts
        equity_curve_chart = self._generate_equity_curve_chart(returns)
        drawdown_chart = self._generate_drawdown_chart(returns)
        monthly_heatmap = self._generate_monthly_heatmap(monthly_analysis.monthly_returns_table)
        
        return PerformanceReport(
            strategy_name=strategy_name,
            metrics=metrics,
            benchmark_comparisons=benchmark_comparisons,
            drawdown_analysis=drawdown_analysis,
            monthly_analysis=monthly_analysis,
            equity_curve_chart=equity_curve_chart,
            drawdown_chart=drawdown_chart,
            monthly_heatmap=monthly_heatmap,
            generation_timestamp=datetime.now()
        )
    
    def _generate_equity_curve_chart(self, returns: pd.Series) -> Optional[str]:
        """Generate equity curve chart as base64"""
        try:
            plt.figure(figsize=(12, 6))
            cumulative = qs.stats.compsum(returns)
            plt.plot(cumulative.index, cumulative.values, linewidth=2, color='#1f77b4')
            plt.title('Equity Curve', fontsize=16, fontweight='bold')
            plt.xlabel('Date')
            plt.ylabel('Cumulative Return')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            
            # Convert to base64
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            buffer.close()
            plt.close()
            
            return image_base64
            
        except Exception as e:
            print(f"Error generating equity curve chart: {e}")
            plt.close('all')
            return None
    
    def _generate_drawdown_chart(self, returns: pd.Series) -> Optional[str]:
        """Generate drawdown chart as base64"""
        try:
            plt.figure(figsize=(12, 4))
            drawdowns = qs.stats.to_drawdown_series(returns)
            plt.fill_between(drawdowns.index, drawdowns.values, 0, color='red', alpha=0.3)
            plt.plot(drawdowns.index, drawdowns.values, color='red', linewidth=1)
            plt.title('Drawdown', fontsize=16, fontweight='bold')
            plt.xlabel('Date')
            plt.ylabel('Drawdown')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            
            # Convert to base64
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            buffer.close()
            plt.close()
            
            return image_base64
            
        except Exception as e:
            print(f"Error generating drawdown chart: {e}")
            plt.close('all')
            return None
    
    def _generate_monthly_heatmap(self, monthly_table: pd.DataFrame) -> Optional[str]:
        """Generate monthly returns heatmap as base64"""
        try:
            if monthly_table.empty:
                return None
            
            plt.figure(figsize=(12, 6))
            import seaborn as sns
            
            # Create heatmap
            sns.heatmap(
                monthly_table * 100,  # Convert to percentage
                annot=True,
                fmt='.1f',
                cmap='RdYlGn',
                center=0,
                cbar_kws={'label': 'Monthly Return (%)'}
            )
            plt.title('Monthly Returns Heatmap', fontsize=16, fontweight='bold')
            plt.tight_layout()
            
            # Convert to base64
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            buffer.close()
            plt.close()
            
            return image_base64
            
        except Exception as e:
            print(f"Error generating monthly heatmap: {e}")
            plt.close('all')
            return None