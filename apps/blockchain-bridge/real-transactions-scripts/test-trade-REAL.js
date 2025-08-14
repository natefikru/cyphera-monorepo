#!/usr/bin/env node

/**
 * Test Script for Real Trading on Base Mainnet
 * WARNING: This uses real money and real transactions
 */

const { ethers } = require('ethers');
const dotenv = require('dotenv');

// Load environment variables
dotenv.config();

const CONFIG = {
  rpcUrl: process.env.BASE_MAINNET_RPC_URL,
  privateKey: process.env.PRIVATE_KEY,
  chainId: parseInt(process.env.CHAIN_ID),
  slippage: 2.0, // 2% slippage
  
  // Contract addresses for Base mainnet
  swapRouter: '0x2626664c2603336E57B271c5C0b26F421741e481',
  quoter: '0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a',
  factory: '0x33128a8fC17869897dcE68Ed026d694621f6FDfD',
  
  // Token addresses
  tokens: {
    WETH: '0x4200000000000000000000000000000000000006',
    USDC: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913'
  }
};

// Test amount: 0.0003 ETH (tiny amount for safety - you have 0.00144 ETH)
const TEST_AMOUNT_ETH = '0.0003';

class TestTrader {
  constructor() {
    this.provider = new ethers.JsonRpcProvider(CONFIG.rpcUrl);
    this.wallet = new ethers.Wallet(CONFIG.privateKey, this.provider);
    
    console.log('🔗 Connected to Base Mainnet');
    console.log('📝 Wallet Address:', this.wallet.address);
  }

  async checkBalances() {
    console.log('\n💰 Checking current balances...');
    
    // Get ETH balance
    const ethBalance = await this.provider.getBalance(this.wallet.address);
    const ethBalanceFormatted = ethers.formatEther(ethBalance);
    
    // Get USDC balance
    const usdcContract = new ethers.Contract(
      CONFIG.tokens.USDC,
      ['function balanceOf(address) view returns (uint256)', 'function decimals() view returns (uint8)'],
      this.provider
    );
    
    const usdcBalance = await usdcContract.balanceOf(this.wallet.address);
    const usdcBalanceFormatted = ethers.formatUnits(usdcBalance, 6);
    
    console.log(`  ETH: ${ethBalanceFormatted} ETH`);
    console.log(`  USDC: ${usdcBalanceFormatted} USDC`);
    
    // Safety check
    if (parseFloat(ethBalanceFormatted) < parseFloat(TEST_AMOUNT_ETH)) {
      throw new Error(`Insufficient ETH balance. Need at least ${TEST_AMOUNT_ETH} ETH for test`);
    }
    
    return {
      eth: ethBalanceFormatted,
      usdc: usdcBalanceFormatted
    };
  }

  async getQuote() {
    console.log(`\n💱 Getting quote for ${TEST_AMOUNT_ETH} ETH → USDC...`);
    
    const quoterContract = new ethers.Contract(
      CONFIG.quoter,
      [
        'function quoteExactInputSingle(address tokenIn, address tokenOut, uint24 fee, uint256 amountIn, uint160 sqrtPriceLimitX96) external view returns (uint256 amountOut)'
      ],
      this.provider
    );

    const amountIn = ethers.parseEther(TEST_AMOUNT_ETH);
    const fee = 3000; // 0.3% fee tier
    
    try {
      const amountOut = await quoterContract.quoteExactInputSingle(
        CONFIG.tokens.WETH,
        CONFIG.tokens.USDC,
        fee,
        amountIn,
        0
      );
      
      const estimatedUSDC = ethers.formatUnits(amountOut, 6);
      const slippageAmount = parseFloat(estimatedUSDC) * (1 - CONFIG.slippage / 100);
      
      console.log(`  Estimated Output: ${estimatedUSDC} USDC`);
      console.log(`  Min Output (${CONFIG.slippage}% slippage): ${slippageAmount.toFixed(6)} USDC`);
      
      return {
        amountOut,
        estimatedUSDC,
        minAmountOut: ethers.parseUnits(slippageAmount.toFixed(6), 6)
      };
    } catch (error) {
      throw new Error(`Quote failed: ${error.message}`);
    }
  }

  async executeSwap(minAmountOut) {
    console.log(`\n🔄 Executing swap: ${TEST_AMOUNT_ETH} ETH → USDC...`);
    
    const swapRouter = new ethers.Contract(
      CONFIG.swapRouter,
      [
        'function exactInputSingle((address tokenIn, address tokenOut, uint24 fee, address recipient, uint256 amountIn, uint256 amountOutMinimum, uint160 sqrtPriceLimitX96)) external payable returns (uint256 amountOut)'
      ],
      this.wallet
    );

    const params = {
      tokenIn: CONFIG.tokens.WETH,
      tokenOut: CONFIG.tokens.USDC,
      fee: 3000,
      recipient: this.wallet.address,
      amountIn: ethers.parseEther(TEST_AMOUNT_ETH),
      amountOutMinimum: minAmountOut,
      sqrtPriceLimitX96: 0
    };

    console.log('  Submitting transaction...');
    
    const tx = await swapRouter.exactInputSingle(params, {
      value: ethers.parseEther(TEST_AMOUNT_ETH),
      gasLimit: 300000
    });

    console.log(`  Transaction Hash: ${tx.hash}`);
    console.log('  Waiting for confirmation...');
    
    const receipt = await tx.wait();
    
    return {
      hash: tx.hash,
      receipt,
      gasUsed: receipt.gasUsed.toString(),
      effectiveGasPrice: receipt.effectiveGasPrice?.toString() || 'N/A'
    };
  }

  async validateTransaction(txHash) {
    console.log(`\n✅ Validating transaction: ${txHash}`);
    
    const tx = await this.provider.getTransaction(txHash);
    const receipt = await this.provider.getTransactionReceipt(txHash);
    
    console.log(`  Status: ${receipt.status === 1 ? '✅ SUCCESS' : '❌ FAILED'}`);
    console.log(`  Block: ${receipt.blockNumber}`);
    console.log(`  Gas Used: ${receipt.gasUsed.toString()}`);
    console.log(`  Gas Price: ${ethers.formatUnits(receipt.effectiveGasPrice || 0, 'gwei')} Gwei`);
    
    // Check if we received USDC
    const balancesAfter = await this.checkBalances();
    
    return receipt.status === 1;
  }

  async runTest() {
    try {
      console.log('🚀 Starting Test Trade on Base Mainnet');
      console.log('⚠️  WARNING: This uses REAL MONEY');
      console.log(`💸 Test Amount: ${TEST_AMOUNT_ETH} ETH (~$${(parseFloat(TEST_AMOUNT_ETH) * 3200).toFixed(2)} at $3200/ETH)`);
      
      // Step 1: Check balances
      const initialBalances = await this.checkBalances();
      
      // Step 2: Get quote
      const quote = await this.getQuote();
      
      // Step 3: Confirm trade
      console.log('\n⚠️  FINAL CONFIRMATION:');
      console.log(`  Swapping: ${TEST_AMOUNT_ETH} ETH`);
      console.log(`  Expected: ~${quote.estimatedUSDC} USDC`);
      console.log(`  Slippage: ${CONFIG.slippage}%`);
      
      // Wait 3 seconds for user to cancel if needed
      console.log('\n⏳ Starting in 3 seconds... (Ctrl+C to cancel)');
      await new Promise(resolve => setTimeout(resolve, 3000));
      
      // Step 4: Execute swap
      const swapResult = await this.executeSwap(quote.minAmountOut);
      
      // Step 5: Validate transaction
      const isValid = await this.validateTransaction(swapResult.hash);
      
      // Step 6: Final summary
      console.log('\n📊 TRADE SUMMARY:');
      console.log(`  Transaction: ${swapResult.hash}`);
      console.log(`  Status: ${isValid ? '✅ SUCCESS' : '❌ FAILED'}`);
      console.log(`  Gas Used: ${swapResult.gasUsed}`);
      
      console.log('\n🎉 Test trade completed successfully!');
      console.log(`🔗 View on BaseScan: https://basescan.org/tx/${swapResult.hash}`);
      
    } catch (error) {
      console.error('\n❌ Test trade failed:', error.message);
      process.exit(1);
    }
  }
}

// Run the test
async function main() {
  const trader = new TestTrader();
  await trader.runTest();
}

main().catch(console.error);