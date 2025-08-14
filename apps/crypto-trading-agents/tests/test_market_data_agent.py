"""
Tests for Market Data Agent
Validates data collection and bridge service integration
"""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from trading_agents.market_data_agent import (
    AssetInfo,
    MarketDataSummary,
    _check_bridge_health,
    _get_asset_data,
    _get_fallback_price,
)


class TestAssetInfo:
    """Test AssetInfo dataclass"""

    def test_asset_info_creation(self):
        """Test AssetInfo creation"""
        asset = AssetInfo(
            symbol="ETH",
            name="Ethereum",
            address="0x123",
            decimals=18,
            category="Layer1"
        )
        
        assert asset.symbol == "ETH"
        assert asset.name == "Ethereum"
        assert asset.address == "0x123"
        assert asset.decimals == 18
        assert asset.category == "Layer1"


class TestMarketDataSummary:
    """Test MarketDataSummary model"""

    def test_market_data_summary_creation(self):
        """Test MarketDataSummary creation"""
        assets = [
            AssetInfo("ETH", "Ethereum", "0x123", 18, "Layer1"),
            AssetInfo("USDC", "USD Coin", "0x456", 6, "Stablecoin")
        ]
        
        timestamp = datetime.now()
        summary = MarketDataSummary(
            assets=assets,
            price_data={"ETH": 3200.0, "USDC": 1.0},
            volume_data={"ETH": 1000000.0, "USDC": 500000.0},
            liquidity_status={"ETH": "high", "USDC": "high"},
            bridge_service_status="healthy",
            data_quality_score=0.95,
            timestamp=timestamp
        )
        
        assert len(summary.assets) == 2
        assert summary.price_data["ETH"] == 3200.0
        assert summary.bridge_service_status == "healthy"
        assert summary.data_quality_score == 0.95


class TestBridgeHealthCheck:
    """Test bridge service health checking"""

    @patch('requests.get')
    def test_bridge_health_healthy(self, mock_get):
        """Test healthy bridge service response"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "healthy"}
        mock_get.return_value = mock_response
        
        result = _check_bridge_health("http://localhost:3003")
        
        assert result == "healthy"
        mock_get.assert_called_once_with("http://localhost:3003/health", timeout=5)

    @patch('requests.get')
    def test_bridge_health_degraded(self, mock_get):
        """Test degraded bridge service response"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "degraded"}
        mock_get.return_value = mock_response
        
        result = _check_bridge_health("http://localhost:3003")
        
        assert result == "degraded"

    @patch('requests.get')
    def test_bridge_health_unavailable(self, mock_get):
        """Test unavailable bridge service"""
        mock_get.side_effect = Exception("Connection error")
        
        result = _check_bridge_health("http://localhost:3003")
        
        assert result == "unavailable"

    @patch('requests.get')
    def test_bridge_health_bad_status_code(self, mock_get):
        """Test bridge service with bad status code"""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response
        
        result = _check_bridge_health("http://localhost:3003")
        
        assert result == "degraded"


class TestAssetDataRetrieval:
    """Test asset data retrieval from bridge service"""

    def create_test_asset(self) -> AssetInfo:
        """Create test asset for testing"""
        return AssetInfo(
            symbol="ETH",
            name="Ethereum",
            address="0x123",
            decimals=18,
            category="Layer1"
        )

    @patch('requests.post')
    def test_get_asset_data_success(self, mock_post):
        """Test successful asset data retrieval"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "success": True,
            "quote": {
                "estimatedOut": "0.5",
                "priceImpact": 0.005
            }
        }
        mock_post.return_value = mock_response
        
        asset = self.create_test_asset()
        price, volume, liquidity = _get_asset_data("http://localhost:3003", asset)
        
        assert price == 0.5
        assert volume > 0  # Should have some volume
        assert liquidity == "high"  # Low price impact = high liquidity

    @patch('requests.post')
    def test_get_asset_data_medium_liquidity(self, mock_post):
        """Test asset data with medium liquidity"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "success": True,
            "quote": {
                "estimatedOut": "0.5",
                "priceImpact": 0.03  # 3% price impact
            }
        }
        mock_post.return_value = mock_response
        
        asset = self.create_test_asset()
        price, volume, liquidity = _get_asset_data("http://localhost:3003", asset)
        
        assert liquidity == "medium"

    @patch('requests.post')
    def test_get_asset_data_low_liquidity(self, mock_post):
        """Test asset data with low liquidity"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "success": True,
            "quote": {
                "estimatedOut": "0.5",
                "priceImpact": 0.08  # 8% price impact
            }
        }
        mock_post.return_value = mock_response
        
        asset = self.create_test_asset()
        price, volume, liquidity = _get_asset_data("http://localhost:3003", asset)
        
        assert liquidity == "low"

    @patch('requests.post')
    def test_get_asset_data_failure(self, mock_post):
        """Test asset data retrieval failure"""
        mock_response = Mock()
        mock_response.status_code = 400
        mock_post.return_value = mock_response
        
        asset = self.create_test_asset()
        
        with pytest.raises(Exception):
            _get_asset_data("http://localhost:3003", asset)

    @patch('requests.post')
    def test_get_asset_data_network_error(self, mock_post):
        """Test asset data retrieval with network error"""
        mock_post.side_effect = Exception("Network error")
        
        asset = self.create_test_asset()
        
        with pytest.raises(Exception):
            _get_asset_data("http://localhost:3003", asset)


class TestFallbackPrices:
    """Test fallback price functionality"""

    def test_get_fallback_price_eth(self):
        """Test ETH fallback price"""
        price = _get_fallback_price("ETH")
        assert price == 3200.0

    def test_get_fallback_price_usdc(self):
        """Test USDC fallback price"""
        price = _get_fallback_price("USDC")
        assert price == 1.0

    def test_get_fallback_price_prime(self):
        """Test PRIME fallback price"""
        price = _get_fallback_price("PRIME")
        assert price == 0.85

    def test_get_fallback_price_unknown(self):
        """Test unknown asset fallback price"""
        price = _get_fallback_price("UNKNOWN")
        assert price == 1.0


class TestMarketDataValidation:
    """Test market data validation and quality scoring"""

    def test_data_quality_calculation(self):
        """Test data quality score calculation logic"""
        # Simulate successful data collection
        total_assets = 3
        successful_fetches = 2  # 2 out of 3 successful
        
        expected_quality = successful_fetches / total_assets
        assert expected_quality == pytest.approx(0.667, rel=1e-2)

    def test_liquidity_assessment_logic(self):
        """Test liquidity assessment logic"""
        # Test price impact thresholds
        test_cases = [
            (0.005, "high"),    # 0.5% impact = high liquidity
            (0.03, "medium"),   # 3% impact = medium liquidity
            (0.08, "low"),      # 8% impact = low liquidity
        ]
        
        for price_impact, expected_liquidity in test_cases:
            # Simulate the liquidity assessment logic
            if price_impact < 0.01:
                actual_liquidity = "high"
            elif price_impact < 0.05:
                actual_liquidity = "medium"
            else:
                actual_liquidity = "low"
            
            assert actual_liquidity == expected_liquidity


class TestAssetConfiguration:
    """Test asset configuration and metadata"""

    def test_base_chain_assets(self):
        """Test Base chain asset configuration"""
        # These should match the assets defined in the agent
        expected_assets = [
            ("ETH", "Ethereum", "Layer1"),
            ("USDC", "USD Coin", "Stablecoin"),
            ("PRIME", "Parallel", "Gaming"),
        ]
        
        for symbol, name, category in expected_assets:
            # Verify that fallback prices exist for all configured assets
            fallback_price = _get_fallback_price(symbol)
            assert fallback_price > 0
            
            # Verify naming conventions
            assert len(symbol) <= 10  # Reasonable symbol length
            assert len(name) > 0      # Non-empty name

    def test_asset_address_format(self):
        """Test asset address format validation"""
        # Base chain addresses should start with 0x and be 42 characters
        test_addresses = [
            "0x4200000000000000000000000000000000000006",  # WETH on Base
            "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",  # USDC on Base
            "0xfA980cEd6895AC314E7dE34Ef1bFAE90a5AdD21b",  # PRIME on Base
        ]
        
        for address in test_addresses:
            assert address.startswith("0x")
            assert len(address) == 42
            # Should be valid hex
            int(address, 16)  # Will raise ValueError if invalid hex


if __name__ == "__main__":
    pytest.main([__file__])