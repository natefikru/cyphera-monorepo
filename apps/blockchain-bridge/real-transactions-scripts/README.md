# Real Transaction Scripts

⚠️ **WARNING: These scripts execute REAL transactions on Base mainnet using REAL money.**

## Scripts

### `simple-test-trade.js` ✅ **WORKING**
- **Purpose**: Execute a small ETH → USDC swap to test the blockchain bridge
- **Amount**: 0.0003 ETH (~$1)
- **Method**: Direct swap without quoter (bypasses quoter issues)
- **Status**: ✅ Successfully tested - works perfectly
- **Last Success**: Transaction `0x5add6deca70326655ba9091b7fa8a5e00f3f5a060affacb2ba1092ecabf5dbd8`

### `test-trade-REAL.js` ❌ **HAS ISSUES** 
- **Purpose**: More complex test with quoter integration
- **Issue**: Uniswap Quoter V2 contract calls failing
- **Error**: "missing revert data" from quoter contract
- **Status**: ❌ Not working - quoter integration needs fixing

## Usage

```bash
# Run the working simple test
node simple-test-trade.js

# The problematic one (for reference)
node test-trade-REAL.js
```

## Requirements

1. **Environment Variables**: Ensure `.env` file has:
   - `PRIVATE_KEY` - Your wallet private key
   - `BASE_MAINNET_RPC_URL` - Base mainnet RPC endpoint
   - `CHAIN_ID=8453` - Base mainnet chain ID

2. **ETH Balance**: Need sufficient ETH for:
   - Swap amount (0.0003 ETH)
   - Gas fees (~0.0002 ETH)
   - Total: ~0.0005 ETH minimum

## Successful Test Results

✅ **Last successful trade:**
- **Date**: August 14, 2025
- **Amount**: 0.0003 ETH → 1.419 USDC  
- **Rate**: ~$4,729/ETH (excellent rate!)
- **Gas**: 113,884 gas at 0.0 Gwei (free!)
- **TX**: `0x5add6deca70326655ba9091b7fa8a5e00f3f5a060affacb2ba1092ecabf5dbd8`

## Troubleshooting

### Quoter Issues
The Uniswap V2 Quoter contract sometimes fails with "missing revert data". This can be due to:
- Pool liquidity issues
- Contract ABI mismatches  
- Token address problems
- Gas estimation failures

**Solution**: Use `simple-test-trade.js` which bypasses the quoter and estimates output based on market prices.

### Insufficient Balance
Ensure you have enough ETH for both the swap amount and gas fees. The script includes balance validation.

### Network Issues
Verify your RPC URL is working and you're connected to Base mainnet (Chain ID 8453).

## Security Notes

- ⚠️ **Never commit private keys to git**
- ⚠️ **Always test with small amounts first**  
- ⚠️ **Double-check contract addresses**
- ⚠️ **Verify network before executing**

## Contract Addresses (Base Mainnet)

- **SwapRouter02**: `0x2626664c2603336E57B271c5C0b26F421741e481`
- **WETH**: `0x4200000000000000000000000000000000000006`
- **USDC**: `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`