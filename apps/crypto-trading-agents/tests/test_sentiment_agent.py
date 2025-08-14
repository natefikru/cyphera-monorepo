"""
Tests for Sentiment Analysis Agent
Validates sentiment analysis and data aggregation
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from trading_agents.sentiment_agent import (
    SentimentData,
    MarketSentiment,
    SentimentAgent,
    sentiment_agent_tool,
)


class TestSentimentData:
    """Test SentimentData model"""

    def test_sentiment_data_creation(self):
        """Test SentimentData creation"""
        timestamp = datetime.now()
        data = SentimentData(
            source="news",
            sentiment_score=0.5,
            confidence=0.8,
            summary="Positive news sentiment",
            timestamp=timestamp,
        )

        assert data.source == "news"
        assert data.sentiment_score == 0.5
        assert data.confidence == 0.8
        assert data.summary == "Positive news sentiment"
        assert data.timestamp == timestamp

    def test_sentiment_data_validation(self):
        """Test SentimentData with edge values"""
        timestamp = datetime.now()

        # Test extreme positive sentiment
        data = SentimentData(
            source="social",
            sentiment_score=1.0,
            confidence=1.0,
            summary="Extremely positive",
            timestamp=timestamp,
        )
        assert data.sentiment_score == 1.0
        assert data.confidence == 1.0

        # Test extreme negative sentiment
        data = SentimentData(
            source="onchain",
            sentiment_score=-1.0,
            confidence=0.0,
            summary="Extremely negative",
            timestamp=timestamp,
        )
        assert data.sentiment_score == -1.0
        assert data.confidence == 0.0


class TestMarketSentiment:
    """Test MarketSentiment model"""

    def test_market_sentiment_creation(self):
        """Test MarketSentiment creation"""
        timestamp = datetime.now()
        sentiment_sources = [
            SentimentData("news", 0.5, 0.8, "Positive news", timestamp),
            SentimentData("social", 0.3, 0.6, "Mixed social sentiment", timestamp),
        ]

        sentiment = MarketSentiment(
            symbol="ETH",
            overall_sentiment=0.4,
            confidence=0.7,
            sentiment_sources=sentiment_sources,
            trend="bullish",
            reasoning="Overall positive sentiment across sources",
            timestamp=timestamp,
        )

        assert sentiment.symbol == "ETH"
        assert sentiment.overall_sentiment == 0.4
        assert sentiment.confidence == 0.7
        assert len(sentiment.sentiment_sources) == 2
        assert sentiment.trend == "bullish"

    def test_market_sentiment_trends(self):
        """Test different market sentiment trends"""
        timestamp = datetime.now()
        trends = ["bullish", "bearish", "neutral"]

        for trend in trends:
            sentiment = MarketSentiment(
                symbol="ETH",
                overall_sentiment=0.0,
                confidence=0.5,
                sentiment_sources=[],
                trend=trend,
                reasoning=f"Market shows {trend} sentiment",
                timestamp=timestamp,
            )
            assert sentiment.trend == trend


class TestSentimentAgent:
    """Test SentimentAgent functionality"""

    def setup_method(self):
        """Setup test fixtures"""
        self.agent = SentimentAgent("test-api-key")

    def test_sentiment_agent_initialization(self):
        """Test SentimentAgent initialization"""
        assert self.agent.openai_client is not None
        assert len(self.agent.news_sources) > 0
        assert "coindesk" in self.agent.news_sources

    def test_get_recent_news(self):
        """Test news headline generation"""
        news = self.agent._get_recent_news("ETH")
        assert isinstance(news, list)
        assert len(news) > 0
        assert all(isinstance(headline, str) for headline in news)

    def test_get_recent_news_unknown_symbol(self):
        """Test news headlines for unknown symbol"""
        news = self.agent._get_recent_news("UNKNOWN")
        assert isinstance(news, list)
        assert len(news) > 0
        # Should return generic headlines

    def test_get_social_sentiment(self):
        """Test social sentiment generation"""
        sentiment = self.agent._get_social_sentiment("ETH")

        assert isinstance(sentiment, SentimentData)
        assert sentiment.source == "social"
        assert -1.0 <= sentiment.sentiment_score <= 1.0
        assert 0.0 <= sentiment.confidence <= 1.0
        assert "ETH" in sentiment.summary

    def test_get_social_sentiment_different_symbols(self):
        """Test social sentiment for different symbols"""
        symbols = ["ETH", "USDC", "PRIME"]

        for symbol in symbols:
            sentiment = self.agent._get_social_sentiment(symbol)
            assert sentiment.source == "social"
            assert symbol in sentiment.summary
            # Sentiment should vary somewhat between symbols
            assert -1.0 <= sentiment.sentiment_score <= 1.0

    def test_get_onchain_sentiment(self):
        """Test on-chain sentiment generation"""
        sentiment = self.agent._get_onchain_sentiment("ETH")

        assert isinstance(sentiment, SentimentData)
        assert sentiment.source == "onchain"
        assert -1.0 <= sentiment.sentiment_score <= 1.0
        assert 0.0 <= sentiment.confidence <= 1.0
        assert "ETH" in sentiment.summary

    def test_get_onchain_sentiment_consistency(self):
        """Test on-chain sentiment is reasonably consistent"""
        # Call multiple times for same symbol
        sentiments = [self.agent._get_onchain_sentiment("ETH") for _ in range(5)]

        # All should be valid
        for sentiment in sentiments:
            assert isinstance(sentiment, SentimentData)
            assert sentiment.source == "onchain"

        # Should have some variation but not extreme
        scores = [s.sentiment_score for s in sentiments]
        score_range = max(scores) - min(scores)
        assert score_range <= 1.0  # Reasonable variation

    def test_calculate_overall_sentiment_no_data(self):
        """Test overall sentiment calculation with no data"""
        result = self.agent._calculate_overall_sentiment("ETH", [])

        assert isinstance(result, MarketSentiment)
        assert result.symbol == "ETH"
        assert result.overall_sentiment == 0.0
        assert result.confidence == 0.1
        assert result.trend == "neutral"
        assert len(result.sentiment_sources) == 0

    def test_calculate_overall_sentiment_single_source(self):
        """Test overall sentiment with single source"""
        timestamp = datetime.now()
        sources = [SentimentData("news", 0.8, 0.9, "Very positive news", timestamp)]

        result = self.agent._calculate_overall_sentiment("ETH", sources)

        assert result.symbol == "ETH"
        assert result.overall_sentiment > 0  # Should be positive
        assert result.confidence > 0
        assert result.trend == "bullish"  # High positive sentiment
        assert len(result.sentiment_sources) == 1

    def test_calculate_overall_sentiment_multiple_sources(self):
        """Test overall sentiment with multiple sources"""
        timestamp = datetime.now()
        sources = [
            SentimentData("news", 0.6, 0.8, "Positive news", timestamp),
            SentimentData("social", 0.4, 0.7, "Mixed social", timestamp),
            SentimentData("onchain", 0.5, 0.9, "Neutral onchain", timestamp),
        ]

        result = self.agent._calculate_overall_sentiment("ETH", sources)

        assert result.symbol == "ETH"
        assert 0.0 < result.overall_sentiment < 1.0  # Should be somewhat positive
        assert result.confidence > 0
        assert result.trend in ["bullish", "neutral"]
        assert len(result.sentiment_sources) == 3

    def test_calculate_overall_sentiment_bearish(self):
        """Test overall sentiment calculation for bearish sentiment"""
        timestamp = datetime.now()
        sources = [
            SentimentData("news", -0.6, 0.8, "Negative news", timestamp),
            SentimentData("social", -0.4, 0.7, "Bearish social", timestamp),
        ]

        result = self.agent._calculate_overall_sentiment("ETH", sources)

        assert result.symbol == "ETH"
        assert result.overall_sentiment < 0  # Should be negative
        assert result.trend == "bearish"

    @pytest.mark.asyncio
    async def test_analyze_sentiment_integration(self):
        """Test full sentiment analysis integration"""
        with patch.object(
            self.agent, "_analyze_news_sentiment"
        ) as mock_news, patch.object(
            self.agent.openai_client.chat.completions, "create"
        ) as mock_openai:

            # Mock OpenAI response
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = "0.5|0.8|Positive sentiment detected"
            mock_openai.return_value = mock_response

            # Mock news sentiment
            mock_news.return_value = SentimentData(
                "news", 0.5, 0.8, "Positive news sentiment", datetime.now()
            )

            result = await self.agent.analyze_sentiment("ETH")

            assert isinstance(result, MarketSentiment)
            assert result.symbol == "ETH"
            assert -1.0 <= result.overall_sentiment <= 1.0
            assert 0.0 <= result.confidence <= 1.0
            assert result.trend in ["bullish", "bearish", "neutral"]

    @pytest.mark.asyncio
    async def test_analyze_sentiment_error_handling(self):
        """Test sentiment analysis error handling"""
        with patch.object(self.agent, "_analyze_news_sentiment") as mock_news:
            # Simulate error
            mock_news.side_effect = Exception("API Error")

            result = await self.agent.analyze_sentiment("ETH")

            assert isinstance(result, MarketSentiment)
            assert result.symbol == "ETH"
            assert result.overall_sentiment == 0.0
            assert result.confidence == 0.1
            assert result.trend == "neutral"
            assert "error" in result.reasoning.lower()

    @pytest.mark.asyncio
    async def test_analyze_news_sentiment_no_headlines(self):
        """Test news sentiment analysis with no headlines"""
        with patch.object(self.agent, "_get_recent_news") as mock_news:
            mock_news.return_value = []

            result = await self.agent._analyze_news_sentiment("ETH")

            assert result is None

    @pytest.mark.asyncio
    async def test_analyze_news_sentiment_openai_error(self):
        """Test news sentiment analysis with OpenAI error"""
        with patch.object(
            self.agent.openai_client.chat.completions, "create"
        ) as mock_openai:
            mock_openai.side_effect = Exception("OpenAI API Error")

            result = await self.agent._analyze_news_sentiment("ETH")

            assert result is None


class TestSentimentAgentTool:
    """Test sentiment agent tool function"""

    @pytest.mark.asyncio
    async def test_sentiment_agent_tool(self):
        """Test sentiment agent tool function"""
        with patch("trading_agents.sentiment_agent.SentimentAgent") as mock_agent_class:
            # Mock agent instance
            mock_agent = Mock()
            mock_agent.analyze_sentiment = AsyncMock()
            mock_agent.analyze_sentiment.return_value = MarketSentiment(
                symbol="ETH",
                overall_sentiment=0.5,
                confidence=0.7,
                sentiment_sources=[],
                trend="bullish",
                reasoning="Test sentiment",
                timestamp=datetime.now(),
            )
            mock_agent_class.return_value = mock_agent

            result = await sentiment_agent_tool("ETH", "test-api-key")

            assert isinstance(result, MarketSentiment)
            assert result.symbol == "ETH"
            assert result.overall_sentiment == 0.5
            mock_agent.analyze_sentiment.assert_called_once_with("ETH")


class TestSentimentConsistency:
    """Test sentiment analysis consistency and edge cases"""

    def setup_method(self):
        """Setup test fixtures"""
        self.agent = SentimentAgent("test-api-key")

    def test_sentiment_score_bounds(self):
        """Test sentiment scores stay within bounds"""
        # Test multiple calls to ensure scores are always bounded
        for _ in range(10):
            social = self.agent._get_social_sentiment("ETH")
            onchain = self.agent._get_onchain_sentiment("ETH")

            assert -1.0 <= social.sentiment_score <= 1.0
            assert -1.0 <= onchain.sentiment_score <= 1.0
            assert 0.0 <= social.confidence <= 1.0
            assert 0.0 <= onchain.confidence <= 1.0

    def test_confidence_correlation(self):
        """Test confidence levels are reasonable"""
        sentiments = [self.agent._get_social_sentiment("ETH") for _ in range(5)]

        # Confidence should generally be reasonable (not always 0 or 1)
        confidences = [s.confidence for s in sentiments]
        avg_confidence = sum(confidences) / len(confidences)
        assert 0.1 <= avg_confidence <= 0.9  # Should be reasonable

    def test_different_symbols_different_sentiment(self):
        """Test different symbols can have different sentiment"""
        eth_sentiment = self.agent._get_social_sentiment("ETH")
        usdc_sentiment = self.agent._get_social_sentiment("USDC")
        prime_sentiment = self.agent._get_social_sentiment("PRIME")

        # Symbols should be treated differently (USDC should be more neutral)
        sentiments = [eth_sentiment.sentiment_score, usdc_sentiment.sentiment_score, prime_sentiment.sentiment_score]

        # There should be some variation (not all exactly the same)
        sentiment_range = max(sentiments) - min(sentiments)
        assert sentiment_range > 0.01  # Some variation expected


if __name__ == "__main__":
    pytest.main([__file__])