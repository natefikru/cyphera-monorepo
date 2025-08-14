#!/usr/bin/env node

/**
 * Test different quoter methods and interfaces
 */

const { ethers } = require('ethers');
const dotenv = require('dotenv');

dotenv.config();

const provider = new ethers.JsonRpcProvider(process.env.BASE_MAINNET_RPC_URL);
const QUOTER_ADDRESS = '0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a';

const TOKENS = {
  WETH: '0x4200000000000000000000000000000000000006',
  USDC: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913'
};

async function testQuoterMethods() {
  console.log('🧪 Testing Different Quoter Methods\n');
  
  const amountIn = ethers.parseEther('0.001'); // 0.001 ETH
  
  // Method 1: Try QuoterV1 style (individual parameters)
  console.log('Method 1: QuoterV1 Style (individual parameters)');
  try {
    const quoterV1Style = new ethers.Contract(
      QUOTER_ADDRESS,
      [
        'function quoteExactInputSingle(address tokenIn, address tokenOut, uint24 fee, uint256 amountIn, uint160 sqrtPriceLimitX96) external view returns (uint256 amountOut)'
      ],
      provider
    );
    
    const result = await quoterV1Style.quoteExactInputSingle(
      TOKENS.WETH,
      TOKENS.USDC,
      3000,
      amountIn,
      0
    );
    
    console.log('  ✅ Success:', ethers.formatUnits(result, 6), 'USDC\n');
  } catch (error) {
    console.log('  ❌ Failed:', error.message.substring(0, 80) + '...\n');
  }
  
  // Method 2: Try QuoterV2 with tuple
  console.log('Method 2: QuoterV2 Style (tuple parameter)');
  try {
    const quoterV2Tuple = new ethers.Contract(
      QUOTER_ADDRESS,
      [
        'function quoteExactInputSingle((address,address,uint24,uint256,uint160)) external returns (uint256,uint160,uint32,uint256)'
      ],
      provider
    );
    
    const params = [
      TOKENS.WETH,
      TOKENS.USDC,
      3000,
      amountIn,
      0
    ];
    
    const result = await quoterV2Tuple.quoteExactInputSingle.staticCall(params);
    console.log('  ✅ Success:', ethers.formatUnits(result[0], 6), 'USDC\n');
  } catch (error) {
    console.log('  ❌ Failed:', error.message.substring(0, 80) + '...\n');
  }
  
  // Method 3: Try calling with callStatic
  console.log('Method 3: Using callStatic on QuoterV2');
  try {
    const quoterV2CallStatic = new ethers.Contract(
      QUOTER_ADDRESS,
      [
        'function quoteExactInputSingle((address tokenIn, address tokenOut, uint24 fee, uint256 amountIn, uint160 sqrtPriceLimitX96)) external returns (uint256 amountOut, uint160 sqrtPriceX96After, uint32 initializedTicksCrossed, uint256 gasEstimate)'
      ],
      provider
    );
    
    const params = {
      tokenIn: TOKENS.WETH,
      tokenOut: TOKENS.USDC,
      fee: 3000,
      amountIn: amountIn,
      sqrtPriceLimitX96: 0
    };
    
    // Force it to use callStatic by calling the contract directly
    const result = await provider.call({
      to: QUOTER_ADDRESS,
      data: quoterV2CallStatic.interface.encodeFunctionData('quoteExactInputSingle', [params])
    });
    
    const decoded = quoterV2CallStatic.interface.decodeFunctionResult('quoteExactInputSingle', result);
    console.log('  ✅ Success:', ethers.formatUnits(decoded[0], 6), 'USDC\n');
  } catch (error) {
    console.log('  ❌ Failed:', error.message.substring(0, 80) + '...\n');
  }
  
  // Method 4: Check if there's a different quoter version or contract
  console.log('Method 4: Check contract bytecode and interface');
  try {
    const code = await provider.getCode(QUOTER_ADDRESS);
    console.log('  Contract bytecode length:', code.length);
    
    if (code === '0x') {
      console.log('  ❌ No contract at this address!');
    } else {
      console.log('  ✅ Contract exists');
      
      // Try to see what functions exist by trying different selectors
      const selectors = [
        '0xf7729d43', // quoteExactInputSingle(address,address,uint24,uint256,uint160)
        '0xb3b11b7e', // quoteExactInputSingle((address,address,uint24,uint256,uint160))
      ];
      
      for (const selector of selectors) {
        console.log(`  Testing selector: ${selector}`);
      }
    }
  } catch (error) {
    console.log('  ❌ Failed to check contract:', error.message);
  }
  
  // Method 5: Try different fee tiers
  console.log('\nMethod 5: Testing different fee tiers with Method 1');
  for (const fee of [500, 3000, 10000]) {
    try {
      const quoterSimple = new ethers.Contract(
        QUOTER_ADDRESS,
        [
          'function quoteExactInputSingle(address tokenIn, address tokenOut, uint24 fee, uint256 amountIn, uint160 sqrtPriceLimitX96) external view returns (uint256 amountOut)'
        ],
        provider
      );
      
      const result = await quoterSimple.quoteExactInputSingle(
        TOKENS.WETH,
        TOKENS.USDC,
        fee,
        ethers.parseEther('0.01'), // Try larger amount
        0
      );
      
      console.log(`  Fee ${fee/10000}%: ✅ ${ethers.formatUnits(result, 6)} USDC`);
    } catch (error) {
      console.log(`  Fee ${fee/10000}%: ❌ ${error.message.substring(0, 50)}...`);
    }
  }
}

testQuoterMethods().catch(console.error);