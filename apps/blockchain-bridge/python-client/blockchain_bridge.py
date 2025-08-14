"""
Python client for Cyphera Blockchain Bridge Service

This module provides a Python interface for the multi-agent trading system
to communicate with the TypeScript blockchain bridge service.
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from decimal import Decimal
import aiohttp
import websockets
from websockets.client import WebSocketClientProtocol

logger = logging.getLogger(__name__)

@dataclass
class QuoteResponse:
    """Response from quote request"""
    success: bool
    token_in: str
    token_out: str
    amount_in: str
    estimated_out: str
    min_amount_out: str
    best_fee: str
    slippage: str
    price_impact: str
    error: Optional[str] = None

@dataclass
class SwapResponse:
    """Response from swap execution"""
    success: bool
    transaction_hash: Optional[str] = None
    block_number: Optional[int] = None
    gas_used: Optional[str] = None
    error: Optional[str] = None
    fallback: Optional[str] = None

@dataclass
class TokenInfo:
    """Token information"""
    symbol: str
    name: str
    address: str
    decimals: int

@dataclass
class BalanceInfo:
    """Wallet balance information"""
    symbol: str
    balance: str
    decimals: int
    address: str
    usd_value: Optional[float] = None

@dataclass
class PriceData:
    """Real-time price data"""
    symbol: str
    price: float
    timestamp: int
    volume_24h: Optional[float] = None
    change_24h: Optional[float] = None

class BlockchainBridge:
    """
    Python client for the Cyphera Blockchain Bridge Service
    
    Provides async methods for:
    - Getting price quotes
    - Executing swaps
    - Monitoring transactions
    - Real-time price feeds via WebSocket
    """

    def __init__(
        self, 
        base_url: str = "http://localhost:3003",
        ws_url: str = "ws://localhost:3004",
        timeout: int = 30
    ):
        self.base_url = base_url.rstrip('/')
        self.ws_url = ws_url
        self.timeout = timeout
        self.session: Optional[aiohttp.ClientSession] = None
        self.ws_connection: Optional[WebSocketClientProtocol] = None
        self.price_callbacks: List[callable] = []
        
        # Cache for supported tokens and prices
        self._tokens_cache: Optional[List[TokenInfo]] = None
        self._price_cache: Dict[str, PriceData] = {}

    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()

    async def connect(self):
        """Initialize HTTP session"""
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            self.session = aiohttp.ClientSession(timeout=timeout)

    async def close(self):
        """Clean up connections"""
        if self.ws_connection:
            await self.ws_connection.close()
            self.ws_connection = None
            
        if self.session:
            await self.session.close()
            self.session = None

    async def health_check(self) -> Dict[str, Any]:
        """Check bridge service health"""
        await self.connect()
        
        try:
            async with self.session.get(f"{self.base_url}/health") as response:
                data = await response.json()
                return data
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "timestamp": asyncio.get_event_loop().time()
            }

    async def get_supported_tokens(self, force_refresh: bool = False) -> List[TokenInfo]:
        """Get list of supported tokens"""
        if self._tokens_cache and not force_refresh:
            return self._tokens_cache
            
        await self.connect()
        
        try:
            async with self.session.get(f"{self.base_url}/tokens") as response:
                data = await response.json()
                
                if data.get('success'):
                    tokens = [
                        TokenInfo(
                            symbol=token['symbol'],
                            name=token['name'],
                            address=token['address'],
                            decimals=token['decimals']
                        ) 
                        for token in data['tokens']
                    ]
                    self._tokens_cache = tokens
                    return tokens
                else:
                    raise Exception(f"Failed to get tokens: {data.get('error')}")
                    
        except Exception as e:
            logger.error(f"Failed to get supported tokens: {e}")
            return []

    async def get_quote(
        self, 
        token_in: str, 
        token_out: str, 
        amount_in: float, 
        slippage: float = 2.0
    ) -> QuoteResponse:
        """
        Get price quote for token swap
        
        Args:
            token_in: Input token symbol (e.g., 'ETH')
            token_out: Output token symbol (e.g., 'USDC')
            amount_in: Amount to swap
            slippage: Slippage tolerance percentage (default: 2.0%)
        
        Returns:
            QuoteResponse with price information
        """
        await self.connect()
        
        payload = {
            "tokenIn": token_in,
            "tokenOut": token_out,
            "amountIn": str(amount_in),
            "slippage": slippage
        }
        
        logger.info(f"Getting quote: {amount_in} {token_in} → {token_out}")
        
        try:
            async with self.session.post(
                f"{self.base_url}/quote", 
                json=payload
            ) as response:
                data = await response.json()
                
                if data.get('success'):
                    quote = data['quote']
                    return QuoteResponse(
                        success=True,
                        token_in=quote['tokenIn'],
                        token_out=quote['tokenOut'],
                        amount_in=quote['amountIn'],
                        estimated_out=quote['estimatedOut'],
                        min_amount_out=quote['minAmountOut'],
                        best_fee=quote['bestFee'],
                        slippage=quote['slippage'],
                        price_impact=quote['priceImpact']
                    )
                else:
                    return QuoteResponse(
                        success=False,
                        token_in=token_in,
                        token_out=token_out,
                        amount_in=str(amount_in),
                        estimated_out="0",
                        min_amount_out="0",
                        best_fee="0%",
                        slippage="0%",
                        price_impact="0%",
                        error=data.get('error')
                    )
                    
        except Exception as e:
            logger.error(f"Quote request failed: {e}")
            return QuoteResponse(
                success=False,
                token_in=token_in,
                token_out=token_out,
                amount_in=str(amount_in),
                estimated_out="0",
                min_amount_out="0",
                best_fee="0%",
                slippage="0%",
                price_impact="0%",
                error=str(e)
            )

    async def execute_swap(
        self,
        token_in: str,
        token_out: str,
        amount_in: float,
        min_amount_out: float,
        slippage: float = 2.0
    ) -> SwapResponse:
        """
        Execute token swap
        
        Args:
            token_in: Input token symbol
            token_out: Output token symbol  
            amount_in: Amount to swap
            min_amount_out: Minimum acceptable output amount
            slippage: Slippage tolerance percentage
        
        Returns:
            SwapResponse with transaction details
        """
        await self.connect()
        
        payload = {
            "tokenIn": token_in,
            "tokenOut": token_out,
            "amountIn": str(amount_in),
            "minAmountOut": str(min_amount_out),
            "slippage": slippage
        }
        
        logger.info(f"Executing swap: {amount_in} {token_in} → {token_out}")
        
        try:
            async with self.session.post(
                f"{self.base_url}/swap",
                json=payload
            ) as response:
                data = await response.json()
                
                if data.get('success'):
                    tx = data.get('transaction', {})
                    return SwapResponse(
                        success=True,
                        transaction_hash=tx.get('hash'),
                        block_number=tx.get('blockNumber'),
                        gas_used=tx.get('gasUsed'),
                        fallback=data.get('fallback')
                    )
                else:
                    return SwapResponse(
                        success=False,
                        error=data.get('error'),
                        fallback=data.get('fallback')
                    )
                    
        except Exception as e:
            logger.error(f"Swap execution failed: {e}")
            return SwapResponse(
                success=False,
                error=str(e)
            )

    async def get_transaction_status(self, tx_hash: str) -> Dict[str, Any]:
        """Get transaction status by hash"""
        await self.connect()
        
        try:
            async with self.session.get(f"{self.base_url}/tx/{tx_hash}") as response:
                data = await response.json()
                return data
        except Exception as e:
            logger.error(f"Failed to get transaction status: {e}")
            return {"success": False, "error": str(e)}

    async def get_balances(self) -> List[BalanceInfo]:
        """Get wallet balances for all supported tokens"""
        await self.connect()
        
        try:
            async with self.session.get(f"{self.base_url}/balances") as response:
                data = await response.json()
                
                if data.get('success'):
                    balances = data['balances']
                    # Convert legacy format to BalanceInfo objects
                    result = []
                    for symbol, balance in balances.items():
                        if symbol != 'wallet':
                            # Get token info for decimals
                            tokens = await self.get_supported_tokens()
                            token_info = next((t for t in tokens if t.symbol.lower() == symbol), None)
                            
                            result.append(BalanceInfo(
                                symbol=symbol.upper(),
                                balance=str(balance),
                                decimals=token_info.decimals if token_info else 18,
                                address=token_info.address if token_info else ""
                            ))
                    
                    return result
                else:
                    logger.error(f"Failed to get balances: {data.get('error')}")
                    return []
                    
        except Exception as e:
            logger.error(f"Failed to get balances: {e}")
            return []

    async def get_current_price(self, token_a: str, token_b: str) -> Optional[float]:
        """Get current price for token pair"""
        await self.connect()
        
        try:
            async with self.session.get(f"{self.base_url}/price/{token_a}/{token_b}") as response:
                data = await response.json()
                
                if data.get('success'):
                    return float(data['price'])
                else:
                    logger.error(f"Failed to get price: {data.get('error')}")
                    return None
                    
        except Exception as e:
            logger.error(f"Failed to get current price: {e}")
            return None

    async def get_all_prices(self) -> List[PriceData]:
        """Get all current prices"""
        await self.connect()
        
        try:
            async with self.session.get(f"{self.base_url}/prices") as response:
                data = await response.json()
                
                if data.get('success'):
                    return [
                        PriceData(
                            symbol=price['symbol'],
                            price=price['price'],
                            timestamp=price['timestamp'],
                            volume_24h=price.get('volume24h'),
                            change_24h=price.get('change24h')
                        )
                        for price in data['prices']
                    ]
                else:
                    return []
                    
        except Exception as e:
            logger.error(f"Failed to get all prices: {e}")
            return []

    async def connect_websocket(self, symbols: List[str]) -> None:
        """Connect to WebSocket for real-time price feeds"""
        try:
            self.ws_connection = await websockets.connect(self.ws_url)
            
            # Subscribe to price updates
            subscribe_msg = {
                "type": "subscribe",
                "data": {
                    "type": "prices",
                    "symbols": symbols
                }
            }
            
            await self.ws_connection.send(json.dumps(subscribe_msg))
            logger.info(f"WebSocket connected, subscribed to: {symbols}")
            
            # Start listening for messages
            asyncio.create_task(self._handle_websocket_messages())
            
        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")

    async def _handle_websocket_messages(self):
        """Handle incoming WebSocket messages"""
        try:
            async for message in self.ws_connection:
                try:
                    data = json.loads(message)
                    
                    if data.get('type') == 'price':
                        prices = data.get('data', {}).get('prices', [])
                        
                        # Update price cache
                        for price_data in prices:
                            price = PriceData(
                                symbol=price_data['symbol'],
                                price=price_data['price'],
                                timestamp=price_data['timestamp'],
                                volume_24h=price_data.get('volume24h'),
                                change_24h=price_data.get('change24h')
                            )
                            self._price_cache[price.symbol] = price
                        
                        # Call registered callbacks
                        for callback in self.price_callbacks:
                            try:
                                await callback(prices)
                            except Exception as e:
                                logger.error(f"Price callback error: {e}")
                                
                except json.JSONDecodeError:
                    logger.error("Invalid JSON in WebSocket message")
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info("WebSocket connection closed")
        except Exception as e:
            logger.error(f"WebSocket message handling error: {e}")

    def on_price_update(self, callback: callable):
        """Register callback for price updates"""
        self.price_callbacks.append(callback)

    # Trading utility methods
    async def get_eth_to_usd_price(self) -> Optional[float]:
        """Get current ETH price in USD"""
        return await self.get_current_price('ETH', 'USDC')

    async def calculate_usd_value(self, token: str, amount: float) -> Optional[float]:
        """Calculate USD value of token amount"""
        price = await self.get_current_price(token, 'USDC')
        if price:
            return amount * price
        return None

    async def find_best_swap_route(
        self, 
        token_in: str, 
        token_out: str, 
        amount: float
    ) -> Tuple[Optional[QuoteResponse], List[str]]:
        """
        Find best swap route, potentially through intermediate tokens
        
        Returns tuple of (best_quote, route_tokens)
        """
        # Direct route
        direct_quote = await self.get_quote(token_in, token_out, amount)
        
        if direct_quote.success:
            return direct_quote, [token_in, token_out]
        
        # Try routes through major intermediary tokens
        intermediaries = ['WETH', 'USDC', 'USDT']
        best_quote = None
        best_route = []
        
        for intermediate in intermediaries:
            if intermediate in [token_in, token_out]:
                continue
                
            try:
                # First leg: token_in -> intermediate
                quote1 = await self.get_quote(token_in, intermediate, amount)
                if not quote1.success:
                    continue
                    
                # Second leg: intermediate -> token_out
                intermediate_amount = float(quote1.estimated_out)
                quote2 = await self.get_quote(intermediate, token_out, intermediate_amount)
                if not quote2.success:
                    continue
                
                # Compare final output amounts
                final_output = float(quote2.estimated_out)
                if not best_quote or final_output > float(best_quote.estimated_out):
                    # Create combined quote response
                    best_quote = QuoteResponse(
                        success=True,
                        token_in=token_in,
                        token_out=token_out,
                        amount_in=str(amount),
                        estimated_out=quote2.estimated_out,
                        min_amount_out=quote2.min_amount_out,
                        best_fee=f"{quote1.best_fee}+{quote2.best_fee}",
                        slippage=f"{quote1.slippage}+{quote2.slippage}",
                        price_impact="Multi-hop route"
                    )
                    best_route = [token_in, intermediate, token_out]
                    
            except Exception as e:
                logger.error(f"Route through {intermediate} failed: {e}")
                continue
        
        return best_quote, best_route

# Convenience functions for common operations
async def quick_quote(token_in: str, token_out: str, amount: float) -> Optional[QuoteResponse]:
    """Quick quote without maintaining connection"""
    async with BlockchainBridge() as bridge:
        return await bridge.get_quote(token_in, token_out, amount)

async def quick_swap(
    token_in: str, 
    token_out: str, 
    amount: float, 
    min_amount_out: float
) -> Optional[SwapResponse]:
    """Quick swap without maintaining connection"""
    async with BlockchainBridge() as bridge:
        return await bridge.execute_swap(token_in, token_out, amount, min_amount_out)

# Example usage for testing
async def main():
    """Example usage"""
    async with BlockchainBridge() as bridge:
        # Health check
        health = await bridge.health_check()
        print(f"Bridge health: {health}")
        
        # Get supported tokens
        tokens = await bridge.get_supported_tokens()
        print(f"Supported tokens: {[t.symbol for t in tokens]}")
        
        # Get quote
        quote = await bridge.get_quote('ETH', 'USDC', 0.001)
        print(f"Quote: {quote}")
        
        # Get balances
        balances = await bridge.get_balances()
        for balance in balances:
            print(f"{balance.symbol}: {balance.balance}")

if __name__ == "__main__":
    asyncio.run(main())