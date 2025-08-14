"""
Cyphera Blockchain Bridge Python Client

This package provides Python bindings for the Cyphera Blockchain Bridge service,
enabling seamless communication between Python-based trading agents and the 
TypeScript blockchain operations service.

Usage:
    from blockchain_bridge import BlockchainBridge, quick_quote, quick_swap
    
    # Using context manager (recommended)
    async with BlockchainBridge() as bridge:
        quote = await bridge.get_quote('ETH', 'USDC', 1.0)
        if quote.success:
            swap = await bridge.execute_swap(
                'ETH', 'USDC', 1.0, float(quote.min_amount_out)
            )
    
    # Quick operations
    quote = await quick_quote('ETH', 'USDC', 1.0)
"""

from .blockchain_bridge import (
    BlockchainBridge,
    QuoteResponse,
    SwapResponse,
    TokenInfo,
    BalanceInfo,
    PriceData,
    quick_quote,
    quick_swap
)

__version__ = "1.0.0"
__author__ = "Cyphera Team"
__email__ = "dev@cyphera.com"

__all__ = [
    'BlockchainBridge',
    'QuoteResponse', 
    'SwapResponse',
    'TokenInfo',
    'BalanceInfo',
    'PriceData',
    'quick_quote',
    'quick_swap'
]