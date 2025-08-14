"""
Market Data Agent - Interfaces with existing Uniswap bridge service
Collects real-time price data for Base chain assets
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List

from agents import Agent
from agents.run_context import RunContextWrapper as RunContext
from agents.tool import function_tool
from pydantic import BaseModel


@dataclass
class AssetInfo:
    """Base chain asset information"""

    symbol: str
    name: str
    address: str
    decimals: int
    category: str  # "Layer1", "Stablecoin", "DeFi", "Gaming"


class MarketDataSummary(BaseModel):
    """Market data collection result"""

    assets: List[AssetInfo]
    price_data: Dict[str, float]  # symbol -> current price
    volume_data: Dict[str, float]  # symbol -> 24h volume
    liquidity_status: Dict[str, str]  # symbol -> "high"/"medium"/"low"
    bridge_service_status: str
    data_quality_score: float
    timestamp: datetime


market_data_agent = Agent(
    name="market_data_collector",
    instructions="""You are a market data specialist for Base chain cryptocurrency assets.

Your role:
- Collect real-time price data from Uniswap bridge service
- Monitor Base L2 liquidity across DEXs
- Assess data quality and service health
- Provide market context for trading decisions

Focus assets: ETH, USDC, PRIME, AERO on Base chain

Analysis approach:
- Validate bridge service connectivity
- Collect current prices and volumes
- Assess liquidity conditions
- Monitor for data anomalies or service issues

Always respond with valid JSON in this format:
{
  "market_summary": {
    "total_assets": number,
    "healthy_data_sources": number,
    "average_liquidity": "high" | "medium" | "low",
    "market_conditions": "active" | "quiet" | "volatile",
    "data_reliability": 0.0-1.0
  },
  "recommendations": ["list of data quality recommendations"],
  "alerts": ["list of any critical issues detected"]
}""",
    model="gpt-4o-mini",  # Use cheaper model for data collection
    tools=[],
)


@function_tool
def collect_market_data(
    ctx: RunContext, bridge_url: str = "http://localhost:3003"
) -> MarketDataSummary:
    """
    Collect comprehensive market data from bridge service

    Args:
        bridge_url: URL of the Uniswap bridge service

    Returns:
        MarketDataSummary with current market state
    """
    # Base chain assets we track
    base_assets = [
        AssetInfo(
            symbol="ETH",
            name="Ethereum",
            address="0x4200000000000000000000000000000000000006",  # Wrapped ETH on Base
            decimals=18,
            category="Layer1",
        ),
        AssetInfo(
            symbol="USDC",
            name="USD Coin",
            address="0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",  # USDC on Base
            decimals=6,
            category="Stablecoin",
        ),
        AssetInfo(
            symbol="PRIME",
            name="Parallel",
            address="0xfA980cEd6895AC314E7dE34Ef1bFAE90a5AdD21b",  # PRIME on Base
            decimals=18,
            category="Gaming",
        ),
    ]

    price_data = {}
    volume_data = {}
    liquidity_status = {}
    bridge_status = "unknown"
    data_quality = 0.5

    try:
        # Check bridge service health
        bridge_status = _check_bridge_health(bridge_url)

        if bridge_status == "healthy":
            # Collect price data for each asset
            for asset in base_assets:
                try:
                    price, volume, liquidity = _get_asset_data(bridge_url, asset)
                    price_data[asset.symbol] = price
                    volume_data[asset.symbol] = volume
                    liquidity_status[asset.symbol] = liquidity
                except Exception as e:
                    ctx.log(f"Failed to get data for {asset.symbol}: {e}")
                    # Use fallback data
                    price_data[asset.symbol] = _get_fallback_price(asset.symbol)
                    volume_data[asset.symbol] = 0
                    liquidity_status[asset.symbol] = "unknown"

            # Calculate data quality score
            successful_fetches = sum(1 for v in volume_data.values() if v > 0)
            data_quality = successful_fetches / len(base_assets)
        else:
            ctx.log(f"Bridge service unhealthy: {bridge_status}")
            # Use all fallback data
            for asset in base_assets:
                price_data[asset.symbol] = _get_fallback_price(asset.symbol)
                volume_data[asset.symbol] = 0
                liquidity_status[asset.symbol] = "unknown"
            data_quality = 0.2

    except Exception as e:
        ctx.log(f"Market data collection error: {e}")
        # Emergency fallback
        for asset in base_assets:
            price_data[asset.symbol] = _get_fallback_price(asset.symbol)
            volume_data[asset.symbol] = 0
            liquidity_status[asset.symbol] = "unknown"
        data_quality = 0.1
        bridge_status = "error"

    return MarketDataSummary(
        assets=base_assets,
        price_data=price_data,
        volume_data=volume_data,
        liquidity_status=liquidity_status,
        bridge_service_status=bridge_status,
        data_quality_score=data_quality,
        timestamp=datetime.now(),
    )


def _check_bridge_health(bridge_url: str) -> str:
    """Check if bridge service is healthy"""
    try:
        import requests

        response = requests.get(f"{bridge_url}/health", timeout=5)
        if response.status_code == 200 and response.json().get("status") == "healthy":
            return "healthy"
        else:
            return "degraded"
    except Exception:
        return "unavailable"


def _get_asset_data(bridge_url: str, asset: AssetInfo) -> tuple[float, float, str]:
    """
    Get price, volume, and liquidity data for an asset
    Returns: (price, volume, liquidity_status)
    """
    try:
        import requests

        # Get price quote (1 ETH -> asset)
        quote_response = requests.post(
            f"{bridge_url}/quote",
            json={"tokenIn": "ETH", "tokenOut": asset.symbol, "amountIn": "1"},
            timeout=5,
        )

        if quote_response.status_code == 200 and quote_response.json().get("success"):
            quote_data = quote_response.json()
            price = float(quote_data["quote"]["estimatedOut"])

            # Estimate volume (placeholder - would need real DEX data)
            volume = 1000000 if asset.symbol == "ETH" else 500000

            # Assess liquidity based on price impact
            price_impact = quote_data["quote"].get("priceImpact", 0)
            if price_impact < 0.01:
                liquidity = "high"
            elif price_impact < 0.05:
                liquidity = "medium"
            else:
                liquidity = "low"

            return price, volume, liquidity
        else:
            raise Exception(f"Quote request failed: {quote_response.status_code}")

    except Exception as e:
        raise Exception(f"Failed to get asset data: {e}")


def _get_fallback_price(symbol: str) -> float:
    """Fallback prices when bridge is unavailable"""
    fallback_prices = {"ETH": 3200.0, "USDC": 1.0, "PRIME": 0.85}
    return fallback_prices.get(symbol, 1.0)


@function_tool
def get_price_history(
    ctx: RunContext, symbol: str, hours: int = 24, bridge_url: str = "http://localhost:3003"
) -> List[Dict]:
    """
    Get historical price data for technical analysis
    Note: This is a placeholder - real implementation would need price history storage

    Args:
        symbol: Asset symbol
        hours: Hours of history to retrieve
        bridge_url: Bridge service URL

    Returns:
        List of price data points with timestamp and price
    """
    ctx.log(f"Generating price history for {symbol} ({hours}h)")

    # For now, generate realistic price data based on current price
    current_price = _get_fallback_price(symbol)
    price_history = []

    for i in range(hours):
        timestamp = datetime.now() - timedelta(hours=hours - i)
        # Add some realistic price movement
        volatility = 0.02 if symbol == "USDC" else 0.05  # USDC is more stable
        price_change = (abs(hash(f"{symbol}{i}")) % 100 - 50) / 1000 * volatility
        price = current_price * (1 + price_change)

        price_history.append(
            {
                "timestamp": timestamp.isoformat(),
                "price": price,
                "symbol": symbol,
                "volume": 100000 + (abs(hash(f"{symbol}{i}")) % 50000),  # Simulated volume
            }
        )

    return price_history
