#!/usr/bin/env node

/**
 * Debug script to check if the WETH/USDC pool exists on Base mainnet
 */

const { ethers } = require('ethers');
const dotenv = require('dotenv');

// Load environment variables
dotenv.config();

const CONFIG = {
  rpcUrl: process.env.BASE_MAINNET_RPC_URL,
  factory: '0x33128a8fC17869897dcE68Ed026d694621f6FDfD',
  tokens: {
    WETH: '0x4200000000000000000000000000000000000006',
    USDC: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913'
  }
};

async function main() {
  const provider = new ethers.JsonRpcProvider(CONFIG.rpcUrl);
  
  console.log('🔍 Debugging Pool Existence on Base Mainnet');
  console.log('WETH:', CONFIG.tokens.WETH);
  console.log('USDC:', CONFIG.tokens.USDC);
  console.log('Factory:', CONFIG.factory);
  
  const factoryContract = new ethers.Contract(
    CONFIG.factory,
    [
      'function getPool(address tokenA, address tokenB, uint24 fee) external view returns (address pool)'
    ],
    provider
  );

  // Check different fee tiers
  const feeTiers = [500, 3000, 10000, 100]; // 0.05%, 0.3%, 1%, 0.01%
  
  console.log('\n🏊 Checking pool existence for different fee tiers:');
  
  for (const fee of feeTiers) {
    try {
      const poolAddress = await factoryContract.getPool(
        CONFIG.tokens.WETH, 
        CONFIG.tokens.USDC, 
        fee
      );
      
      const exists = poolAddress !== '0x0000000000000000000000000000000000000000';
      
      console.log(`  Fee ${fee/10000}% (${fee}): ${exists ? '✅ EXISTS' : '❌ NO POOL'} - ${poolAddress}`);
      
      if (exists) {
        // Get pool info
        const poolContract = new ethers.Contract(
          poolAddress,
          [
            'function liquidity() external view returns (uint128)',
            'function slot0() external view returns (uint160 sqrtPriceX96, int24 tick, uint16 observationIndex, uint16 observationCardinality, uint16 observationCardinalityNext, uint8 feeProtocol, bool unlocked)'
          ],
          provider
        );
        
        try {
          const liquidity = await poolContract.liquidity();
          const slot0 = await poolContract.slot0();
          
          console.log(`    Liquidity: ${liquidity.toString()}`);
          console.log(`    Current Tick: ${slot0[1]}`);
          console.log(`    Unlocked: ${slot0[6]}`);
        } catch (poolError) {
          console.log(`    ⚠️  Pool exists but can't read details: ${poolError.message}`);
        }
      }
    } catch (error) {
      console.log(`  Fee ${fee/10000}% (${fee}): ❌ ERROR - ${error.message}`);
    }
  }
  
  console.log('\n🧪 Testing QuoterV2 on existing pools...');
  
  // Test quoter on pools that exist
  const quoterV2 = new ethers.Contract(
    '0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a',
    [
      `function quoteExactInputSingle(
        (address tokenIn, address tokenOut, uint24 fee, uint256 amountIn, uint160 sqrtPriceLimitX96)
      ) external returns (uint256 amountOut, uint160 sqrtPriceX96After, uint32 initializedTicksCrossed, uint256 gasEstimate)`
    ],
    provider
  );
  
  for (const fee of [500, 3000, 10000]) {
    try {
      // Check if pool exists first
      const poolAddress = await factoryContract.getPool(
        CONFIG.tokens.WETH, 
        CONFIG.tokens.USDC, 
        fee
      );
      
      if (poolAddress === '0x0000000000000000000000000000000000000000') {
        console.log(`  Fee ${fee/10000}%: Skipping - no pool`);
        continue;
      }
      
      console.log(`  Fee ${fee/10000}%: Testing quoter...`);
      
      const params = {
        tokenIn: CONFIG.tokens.WETH,
        tokenOut: CONFIG.tokens.USDC,
        fee: fee,
        amountIn: ethers.parseEther('0.001'), // Slightly larger amount
        sqrtPriceLimitX96: 0
      };
      
      const result = await quoterV2.quoteExactInputSingle.staticCall(params);
      const amountOut = ethers.formatUnits(result[0], 6);
      
      console.log(`    ✅ Quote successful: ${amountOut} USDC`);
      
    } catch (error) {
      console.log(`    ❌ Quote failed: ${error.message.substring(0, 100)}...`);
    }
  }
}

main().catch(console.error);