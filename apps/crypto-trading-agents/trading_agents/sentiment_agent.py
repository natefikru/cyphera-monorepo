"""
Sentiment Analysis Agent
Analyzes market sentiment from news, social media, and on-chain data
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from openai import AsyncOpenAI


@dataclass
class SentimentData:
    """Sentiment data from various sources"""

    source: str  # "news", "social", "onchain"
    sentiment_score: float  # -1.0 (very negative) to 1.0 (very positive)
    confidence: float  # 0.0 to 1.0
    summary: str
    timestamp: datetime


@dataclass
class MarketSentiment:
    """Overall market sentiment analysis"""

    symbol: str
    overall_sentiment: float  # -1.0 to 1.0
    confidence: float  # 0.0 to 1.0
    sentiment_sources: List[SentimentData]
    trend: str  # "bullish", "bearish", "neutral"
    reasoning: str
    timestamp: datetime


class SentimentAgent:
    """Agent responsible for analyzing market sentiment"""

    def __init__(self, openai_api_key: str):
        self.openai_client = AsyncOpenAI(api_key=openai_api_key)
        self.news_sources = ["coindesk", "cointelegraph", "decrypt", "theblock"]

    async def analyze_sentiment(self, symbol: str) -> MarketSentiment:
        """Analyze sentiment for a given symbol"""
        sentiment_data = []

        # Collect sentiment from various sources
        try:
            # News sentiment
            news_sentiment = await self._analyze_news_sentiment(symbol)
            if news_sentiment:
                sentiment_data.append(news_sentiment)

            # Social media sentiment (simulated)
            social_sentiment = self._get_social_sentiment(symbol)
            if social_sentiment:
                sentiment_data.append(social_sentiment)

            # On-chain sentiment (simulated)
            onchain_sentiment = self._get_onchain_sentiment(symbol)
            if onchain_sentiment:
                sentiment_data.append(onchain_sentiment)

        except Exception as e:
            print(f"Warning: Sentiment analysis error for {symbol}: {e}")
            # Return neutral sentiment on error
            return MarketSentiment(
                symbol=symbol,
                overall_sentiment=0.0,
                confidence=0.1,
                sentiment_sources=[],
                trend="neutral",
                reasoning="Sentiment analysis unavailable due to data collection error",
                timestamp=datetime.now(),
            )

        # Calculate overall sentiment
        return self._calculate_overall_sentiment(symbol, sentiment_data)

    async def _analyze_news_sentiment(self, symbol: str) -> Optional[SentimentData]:
        """Analyze news sentiment using AI"""
        try:
            # Simulate news headlines for the symbol
            news_headlines = self._get_recent_news(symbol)

            if not news_headlines:
                return None

            # Use OpenAI to analyze sentiment
            prompt = f"""
            Analyze the sentiment of these crypto news headlines for {symbol}:

            {chr(10).join(news_headlines)}

            Provide:
            1. Overall sentiment score (-1.0 to 1.0)
            2. Confidence level (0.0 to 1.0)
            3. Brief summary (max 50 words)

            Format as: sentiment_score|confidence|summary
            """

            response = await self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=150,
                temperature=0.3,
            )

            result = response.choices[0].message.content.strip()
            parts = result.split("|")

            if len(parts) >= 3:
                sentiment_score = float(parts[0])
                confidence = float(parts[1])
                summary = parts[2]

                return SentimentData(
                    source="news",
                    sentiment_score=max(-1.0, min(1.0, sentiment_score)),
                    confidence=max(0.0, min(1.0, confidence)),
                    summary=summary,
                    timestamp=datetime.now(),
                )

        except Exception as e:
            print(f"News sentiment analysis error: {e}")
            return None

    def _get_recent_news(self, symbol: str) -> List[str]:
        """Get recent news headlines (simulated)"""
        # In production, this would fetch from actual news APIs
        news_templates = {
            "ETH": [
                "Ethereum 2.0 upgrade shows promising scaling improvements",
                "DeFi activity on Ethereum reaches new monthly high",
                "Major institution announces Ethereum staking program",
                "Ethereum gas fees drop to multi-month lows",
                "New Layer 2 solution launches on Ethereum mainnet",
            ],
            "USDC": [
                "Circle reports strong adoption for USDC stablecoin",
                "USDC maintains stable peg amid market volatility",
                "Major exchange adds native USDC support",
                "Regulatory clarity boosts USDC usage in payments",
                "USDC treasury assets reach new milestone",
            ],
            "PRIME": [
                "Parallel gaming ecosystem shows user growth",
                "New PRIME utility features announced",
                "Gaming token PRIME gains institutional interest",
                "Parallel card game reaches beta milestone",
                "PRIME staking rewards program launched",
            ],
        }

        return news_templates.get(
            symbol,
            [
                f"{symbol} shows steady trading volume",
                f"Market analysts remain cautiously optimistic on {symbol}",
                f"{symbol} technical indicators suggest consolidation",
            ],
        )

    def _get_social_sentiment(self, symbol: str) -> SentimentData:
        """Analyze social media sentiment (simulated)"""
        # In production, this would analyze Twitter, Reddit, Discord, etc.

        # Simulate social sentiment based on symbol characteristics
        base_sentiments = {
            "ETH": 0.3,  # Generally positive due to ecosystem
            "USDC": 0.1,  # Neutral stablecoin
            "PRIME": 0.2,  # Moderate gaming interest
        }

        base_sentiment = base_sentiments.get(symbol, 0.0)

        # Add some realistic variation
        import random

        variation = random.uniform(-0.2, 0.2)
        final_sentiment = max(-1.0, min(1.0, base_sentiment + variation))

        confidence = 0.6 + random.uniform(-0.1, 0.2)
        confidence = max(0.0, min(1.0, confidence))

        sentiment_labels = {
            range(-100, -50): "very bearish",
            range(-50, -20): "bearish",
            range(-20, 20): "neutral",
            range(20, 50): "bullish",
            range(50, 100): "very bullish",
        }

        sentiment_int = int(final_sentiment * 100)
        label = "neutral"
        for r, l in sentiment_labels.items():
            if sentiment_int in r:
                label = l
                break

        return SentimentData(
            source="social",
            sentiment_score=final_sentiment,
            confidence=confidence,
            summary=f"Social media shows {label} sentiment for {symbol}",
            timestamp=datetime.now(),
        )

    def _get_onchain_sentiment(self, symbol: str) -> SentimentData:
        """Analyze on-chain sentiment (simulated)"""
        # In production, this would analyze:
        # - Whale movements
        # - Exchange flows
        # - Active addresses
        # - Transaction volumes
        # - Holding patterns

        import random

        # Simulate on-chain metrics
        metrics = {
            "whale_activity": random.uniform(-0.3, 0.3),
            "exchange_flows": random.uniform(-0.2, 0.2),
            "address_activity": random.uniform(-0.1, 0.4),
            "volume_trend": random.uniform(-0.2, 0.3),
        }

        # Weight the metrics
        weights = {
            "whale_activity": 0.4,
            "exchange_flows": 0.3,
            "address_activity": 0.2,
            "volume_trend": 0.1,
        }

        weighted_sentiment = sum(metrics[metric] * weights[metric] for metric in metrics)

        confidence = 0.7  # On-chain data is generally reliable

        trend_description = "mixed signals"
        if weighted_sentiment > 0.1:
            trend_description = "accumulation patterns"
        elif weighted_sentiment < -0.1:
            trend_description = "distribution patterns"

        return SentimentData(
            source="onchain",
            sentiment_score=weighted_sentiment,
            confidence=confidence,
            summary=f"On-chain analysis shows {trend_description} for {symbol}",
            timestamp=datetime.now(),
        )

    def _calculate_overall_sentiment(
        self, symbol: str, sentiment_data: List[SentimentData]
    ) -> MarketSentiment:
        """Calculate overall sentiment from all sources"""
        if not sentiment_data:
            return MarketSentiment(
                symbol=symbol,
                overall_sentiment=0.0,
                confidence=0.1,
                sentiment_sources=[],
                trend="neutral",
                reasoning="No sentiment data available",
                timestamp=datetime.now(),
            )

        # Weight sources by confidence and reliability
        source_weights = {"news": 0.4, "social": 0.3, "onchain": 0.3}

        total_weighted_sentiment = 0.0
        total_weight = 0.0
        overall_confidence = 0.0

        for data in sentiment_data:
            weight = source_weights.get(data.source, 0.2) * data.confidence
            total_weighted_sentiment += data.sentiment_score * weight
            total_weight += weight
            overall_confidence += data.confidence

        if total_weight > 0:
            overall_sentiment = total_weighted_sentiment / total_weight
        else:
            overall_sentiment = 0.0

        overall_confidence = min(1.0, overall_confidence / len(sentiment_data))

        # Determine trend
        if overall_sentiment > 0.2:
            trend = "bullish"
        elif overall_sentiment < -0.2:
            trend = "bearish"
        else:
            trend = "neutral"

        # Generate reasoning
        source_summaries = [data.summary for data in sentiment_data]
        reasoning = f"Sentiment analysis from {len(sentiment_data)} sources. " + ". ".join(
            source_summaries
        )

        return MarketSentiment(
            symbol=symbol,
            overall_sentiment=overall_sentiment,
            confidence=overall_confidence,
            sentiment_sources=sentiment_data,
            trend=trend,
            reasoning=reasoning,
            timestamp=datetime.now(),
        )


# OpenAI Agents SDK integration
async def sentiment_agent_tool(symbol: str, openai_api_key: str) -> MarketSentiment:
    """Tool function for sentiment analysis"""
    agent = SentimentAgent(openai_api_key)
    return await agent.analyze_sentiment(symbol)


# For testing without OpenAI Agents SDK
if __name__ == "__main__":

    async def test_sentiment():
        # You would need to set your OpenAI API key
        api_key = "your-openai-key-here"
        agent = SentimentAgent(api_key)

        # Test with ETH
        sentiment = await agent.analyze_sentiment("ETH")
        print(f"Sentiment for ETH: {sentiment.overall_sentiment:.2f}")
        print(f"Trend: {sentiment.trend}")
        print(f"Reasoning: {sentiment.reasoning}")

    # Uncomment to test:
    # asyncio.run(test_sentiment())
    print("Sentiment Agent created successfully")
