#!/usr/bin/env node

/**
 * Simple Test Trade Script - Bypasses quoter, uses direct swap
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
  slippage: 5.0, // 5% slippage for safety
  
  // Contract addresses for Base mainnet
  swapRouter: '0x2626664c2603336E57B271c5C0b26F421741e481',
  
  // Token addresses
  tokens: {
    WETH: '0x4200000000000000000000000000000000000006',
    USDC: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913'
  }
};

// Test amount: 0.0003 ETH (tiny amount)
const TEST_AMOUNT_ETH = '0.0003';

class SimpleTestTrader {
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
      ['function balanceOf(address) view returns (uint256)'],
      this.provider
    );
    
    const usdcBalance = await usdcContract.balanceOf(this.wallet.address);
    const usdcBalanceFormatted = ethers.formatUnits(usdcBalance, 6);
    
    console.log(`  ETH: ${ethBalanceFormatted} ETH`);
    console.log(`  USDC: ${usdcBalanceFormatted} USDC`);
    
    // Safety check - need at least 0.0005 ETH (0.0003 for swap + 0.0002 for gas)
    if (parseFloat(ethBalanceFormatted) < 0.0005) {
      throw new Error(`Insufficient ETH balance. Need at least 0.0005 ETH for test (including gas)`);
    }
    
    return {
      eth: ethBalanceFormatted,
      usdc: usdcBalanceFormatted
    };
  }

  async executeSwap() {
    console.log(`\n🔄 Executing swap: ${TEST_AMOUNT_ETH} ETH → USDC...`);
    
    const swapRouter = new ethers.Contract(
      CONFIG.swapRouter,
      [
        'function exactInputSingle((address tokenIn, address tokenOut, uint24 fee, address recipient, uint256 amountIn, uint256 amountOutMinimum, uint160 sqrtPriceLimitX96)) external payable returns (uint256 amountOut)'
      ],
      this.wallet
    );

    // Estimate: 0.0003 ETH * $3200 = $0.96
    // At current USDC rate, expect ~0.96 USDC
    // With 5% slippage: 0.96 * 0.95 = 0.912 USDC minimum
    const estimatedUSDC = parseFloat(TEST_AMOUNT_ETH) * 3200;
    const minAmountOut = ethers.parseUnits((estimatedUSDC * 0.95).toFixed(6), 6); // 5% slippage

    const params = {
      tokenIn: CONFIG.tokens.WETH,
      tokenOut: CONFIG.tokens.USDC,
      fee: 3000, // 0.3% fee tier
      recipient: this.wallet.address,
      amountIn: ethers.parseEther(TEST_AMOUNT_ETH),
      amountOutMinimum: minAmountOut,
      sqrtPriceLimitX96: 0
    };

    console.log(`  Estimated Output: ~${estimatedUSDC.toFixed(6)} USDC`);
    console.log(`  Minimum Output (5% slippage): ${ethers.formatUnits(minAmountOut, 6)} USDC`);
    console.log('  Submitting transaction...');
    
    const tx = await swapRouter.exactInputSingle(params, {
      value: ethers.parseEther(TEST_AMOUNT_ETH),
      gasLimit: 200000 // Conservative gas limit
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
    
    const receipt = await this.provider.getTransactionReceipt(txHash);
    
    console.log(`  Status: ${receipt.status === 1 ? '✅ SUCCESS' : '❌ FAILED'}`);
    console.log(`  Block: ${receipt.blockNumber}`);
    console.log(`  Gas Used: ${receipt.gasUsed.toString()}`);
    console.log(`  Gas Price: ${ethers.formatUnits(receipt.effectiveGasPrice || 0, 'gwei')} Gwei`);
    
    // Check balances after
    const balancesAfter = await this.checkBalances();
    
    return receipt.status === 1;
  }

  async runTest() {
    try {
      console.log('🚀 Starting Simple Test Trade on Base Mainnet');
      console.log('⚠️  WARNING: This uses REAL MONEY');
      console.log(`💸 Test Amount: ${TEST_AMOUNT_ETH} ETH (~$${(parseFloat(TEST_AMOUNT_ETH) * 3200).toFixed(2)} at $3200/ETH)`);
      
      // Step 1: Check balances
      console.log('\n📊 BEFORE TRADE:');
      const initialBalances = await this.checkBalances();
      
      // Step 2: Confirm trade
      console.log('\n⚠️  FINAL CONFIRMATION:');
      console.log(`  Swapping: ${TEST_AMOUNT_ETH} ETH`);
      console.log(`  Expected: ~${(parseFloat(TEST_AMOUNT_ETH) * 3200).toFixed(6)} USDC`);
      console.log(`  Slippage: ${CONFIG.slippage}%`);
      
      // Wait 3 seconds for user to cancel if needed
      console.log('\n⏳ Starting in 3 seconds... (Ctrl+C to cancel)');
      await new Promise(resolve => setTimeout(resolve, 3000));
      
      // Step 3: Execute swap
      const swapResult = await this.executeSwap();
      
      // Step 4: Validate transaction
      const isValid = await this.validateTransaction(swapResult.hash);
      
      // Step 5: Check final balances
      console.log('\n📊 AFTER TRADE:');
      await this.checkBalances();
      
      // Step 6: Final summary
      console.log('\n📊 TRADE SUMMARY:');
      console.log(`  Transaction: ${swapResult.hash}`);
      console.log(`  Status: ${isValid ? '✅ SUCCESS' : '❌ FAILED'}`);
      console.log(`  Gas Used: ${swapResult.gasUsed}`);
      
      console.log('\n🎉 Simple test trade completed successfully!');
      console.log(`🔗 View on BaseScan: https://basescan.org/tx/${swapResult.hash}`);
      
    } catch (error) {
      console.error('\n❌ Test trade failed:', error.message);
      
      // If it's a revert error, try to decode it
      if (error.data) {
        console.log('Error data:', error.data);
      }
      
      process.exit(1);
    }
  }
}

// Run the test
async function main() {
  const trader = new SimpleTestTrader();
  await trader.runTest();
}

main().catch(console.error);