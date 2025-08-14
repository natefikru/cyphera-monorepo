"""
Main entry point for the Crypto Trading Agents system
Multi-agent AI trading for Base chain cryptocurrencies
"""
import asyncio
import os
from dotenv import load_dotenv
from trading_manager import TradingManager

# Load environment variables
load_dotenv()

async def main():
    """Main trading system entry point"""
    print("🚀 Crypto Trading Agents - Multi-Agent AI Trading System")
    print("=" * 60)
    
    # Configuration
    bridge_url = os.getenv("BRIDGE_SERVICE_URL", "http://localhost:3003")
    symbols = os.getenv("DEFAULT_SYMBOLS", "ETH,USDC,PRIME").split(",")
    cycle_interval = int(os.getenv("TRADING_CYCLE_INTERVAL", "900")) // 60  # Convert to minutes
    
    print(f"📊 Bridge Service: {bridge_url}")
    print(f"💰 Trading Symbols: {', '.join(symbols)}")
    print(f"⏰ Cycle Interval: {cycle_interval} minutes")
    print()
    
    # Verify OpenAI API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ Error: OPENAI_API_KEY environment variable not set")
        print("Please copy .env.example to .env and configure your API key")
        return
    
    # Initialize trading manager
    manager = TradingManager(bridge_url=bridge_url)
    
    # Ask user for operation mode
    print("Choose operation mode:")
    print("1. Single trading cycle")
    print("2. Continuous trading")
    print("3. Test individual agents")
    
    try:
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == "1":
            print("\n🔄 Running single trading cycle...")
            session = await manager.execute_trading_cycle(symbols)
            print_session_results(session)
            
        elif choice == "2":
            print(f"\n🔄 Starting continuous trading (every {cycle_interval} minutes)")
            print("Press Ctrl+C to stop")
            await manager.continuous_trading(cycle_interval, symbols)
            
        elif choice == "3":
            await test_individual_agents(manager, symbols)
            
        else:
            print("❌ Invalid choice")
            
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")

def print_session_results(session):
    """Print detailed session results"""
    print("\n" + "=" * 60)
    print("📊 TRADING SESSION RESULTS")
    print("=" * 60)
    
    print(f"Session Confidence: {session.session_confidence:.2%}")
    print(f"Total Positions: {session.total_positions_recommended}")
    print(f"Market Data Quality: {session.market_summary.data_quality_score:.2%}")
    print(f"Bridge Status: {session.market_summary.bridge_service_status}")
    print()
    
    print("💰 TRADING DECISIONS:")
    print("-" * 40)
    
    for decision in session.decisions:
        action_emoji = "🟢" if decision.action == "BUY" else "🔴" if decision.action == "SELL" else "⚪"
        print(f"{action_emoji} {decision.symbol:6} | {decision.action:4} | {decision.quantity:6.1%} | {decision.confidence:5.1%}")
        print(f"     Reasoning: {decision.reasoning}")
        
        if decision.technical_signal:
            ts = decision.technical_signal
            print(f"     Technical: {ts['direction']} signal, MACD: {ts['macd_value']:.4f}")
        print()
    
    if session.total_positions_recommended == 0:
        print("ℹ️  No positions recommended this cycle")
    
    print("=" * 60)

async def test_individual_agents(manager, symbols):
    """Test individual agents separately"""
    print("\n🧪 Testing individual agents...")
    
    try:
        # Test Market Data Agent
        print("\n📊 Testing Market Data Agent...")
        market_data = await manager._collect_market_data(symbols)
        print(f"✅ Market data collected: {len(market_data.assets)} assets")
        print(f"   Data quality: {market_data.data_quality_score:.2%}")
        print(f"   Bridge status: {market_data.bridge_service_status}")
        
        # Test Technical Analysis Agent
        print("\n📈 Testing Technical Analysis Agent...")
        technical_analyses = await manager._perform_technical_analysis(symbols, market_data)
        for symbol, analysis in technical_analyses.items():
            if analysis.signal:
                print(f"✅ {symbol}: {analysis.signal.direction} signal ({analysis.signal.confidence:.2%})")
            else:
                print(f"ℹ️  {symbol}: No signal")
        
        print("\n✅ Individual agent tests complete!")
        
    except Exception as e:
        print(f"❌ Agent test failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())