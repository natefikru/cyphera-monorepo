#!/usr/bin/env node

/**
 * Fixed Test Script for Real Trading on Base Mainnet
 * Uses proper QuoterV2 interface with struct parameters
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

// Test amount: 0.0003 ETH (tiny amount for safety)
const TEST_AMOUNT_ETH = '0.0003';

class FixedTestTrader {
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
    if (parseFloat(ethBalanceFormatted) < 0.0005) {
      throw new Error(`Insufficient ETH balance. Need at least 0.0005 ETH for test (including gas)`);
    }
    
    return {
      eth: ethBalanceFormatted,
      usdc: usdcBalanceFormatted
    };
  }

  async getQuote() {
    console.log(`\n💱 Getting quote for ${TEST_AMOUNT_ETH} ETH → USDC using QuoterV2...`);
    
    // Use the correct QuoterV2 ABI with struct parameter
    const quoterContract = new ethers.Contract(
      CONFIG.quoter,
      [
        `function quoteExactInputSingle(
          (address tokenIn, address tokenOut, uint24 fee, uint256 amountIn, uint160 sqrtPriceLimitX96)
        ) external returns (uint256 amountOut, uint160 sqrtPriceX96After, uint32 initializedTicksCrossed, uint256 gasEstimate)`
      ],
      this.provider
    );

    const amountIn = ethers.parseEther(TEST_AMOUNT_ETH);
    const fee = 3000; // 0.3% fee tier
    
    try {
      console.log('  Calling QuoterV2 with struct parameters...');
      
      // Create the params struct
      const params = {
        tokenIn: CONFIG.tokens.WETH,
        tokenOut: CONFIG.tokens.USDC,
        fee: fee,
        amountIn: amountIn,
        sqrtPriceLimitX96: 0
      };

      console.log('  Params:', {
        tokenIn: params.tokenIn,
        tokenOut: params.tokenOut,
        fee: params.fee,
        amountIn: ethers.formatEther(params.amountIn),
        sqrtPriceLimitX96: params.sqrtPriceLimitX96
      });
      
      // Call the quoter with struct parameter
      const result = await quoterContract.quoteExactInputSingle.staticCall(params);
      
      const amountOut = result[0]; // First return value is amountOut
      const sqrtPriceX96After = result[1];
      const initializedTicksCrossed = result[2]; 
      const gasEstimate = result[3];
      
      const estimatedUSDC = ethers.formatUnits(amountOut, 6);
      const slippageAmount = parseFloat(estimatedUSDC) * (1 - CONFIG.slippage / 100);
      
      console.log(`  ✅ Quote successful!`);
      console.log(`  Estimated Output: ${estimatedUSDC} USDC`);
      console.log(`  Min Output (${CONFIG.slippage}% slippage): ${slippageAmount.toFixed(6)} USDC`);
      console.log(`  Gas Estimate: ${gasEstimate.toString()}`);
      console.log(`  Ticks Crossed: ${initializedTicksCrossed}`);
      
      return {
        amountOut,
        estimatedUSDC,
        minAmountOut: ethers.parseUnits(slippageAmount.toFixed(6), 6),
        gasEstimate
      };
    } catch (error) {
      console.error('  ❌ QuoterV2 error details:', error);
      throw new Error(`Quote failed: ${error.message}`);
    }
  }

  async executeSwap(minAmountOut, gasEstimate) {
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

    console.log('  Submitting transaction with estimated gas...');
    
    // Use the gas estimate from quoter, but add 20% buffer
    const gasLimit = Math.floor(Number(gasEstimate) * 1.2);
    
    const tx = await swapRouter.exactInputSingle(params, {
      value: ethers.parseEther(TEST_AMOUNT_ETH),
      gasLimit: gasLimit > 500000 ? 500000 : gasLimit // Cap at 500k for safety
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
      console.log('🚀 Starting Fixed QuoterV2 Test Trade on Base Mainnet');
      console.log('⚠️  WARNING: This uses REAL MONEY');
      console.log(`💸 Test Amount: ${TEST_AMOUNT_ETH} ETH (~$${(parseFloat(TEST_AMOUNT_ETH) * 3200).toFixed(2)} at $3200/ETH)`);
      
      // Step 1: Check balances
      console.log('\n📊 BEFORE TRADE:');
      const initialBalances = await this.checkBalances();
      
      // Step 2: Get quote using fixed QuoterV2 interface
      const quote = await this.getQuote();
      
      // Step 3: Confirm trade
      console.log('\n⚠️  FINAL CONFIRMATION:');
      console.log(`  Swapping: ${TEST_AMOUNT_ETH} ETH`);
      console.log(`  Expected: ${quote.estimatedUSDC} USDC`);
      console.log(`  Min Output: ${ethers.formatUnits(quote.minAmountOut, 6)} USDC`);
      console.log(`  Slippage: ${CONFIG.slippage}%`);
      console.log(`  Estimated Gas: ${quote.gasEstimate.toString()}`);
      
      // Wait 3 seconds for user to cancel if needed
      console.log('\n⏳ Starting in 3 seconds... (Ctrl+C to cancel)');
      await new Promise(resolve => setTimeout(resolve, 3000));
      
      // Step 4: Execute swap
      const swapResult = await this.executeSwap(quote.minAmountOut, quote.gasEstimate);
      
      // Step 5: Validate transaction
      const isValid = await this.validateTransaction(swapResult.hash);
      
      // Step 6: Check final balances
      console.log('\n📊 AFTER TRADE:');
      await this.checkBalances();
      
      // Step 7: Final summary
      console.log('\n📊 TRADE SUMMARY:');
      console.log(`  Transaction: ${swapResult.hash}`);
      console.log(`  Status: ${isValid ? '✅ SUCCESS' : '❌ FAILED'}`);
      console.log(`  Gas Used: ${swapResult.gasUsed}`);
      console.log(`  Quote worked: ✅ QuoterV2 integration successful!`);
      
      console.log('\n🎉 Fixed QuoterV2 test trade completed successfully!');
      console.log(`🔗 View on BaseScan: https://basescan.org/tx/${swapResult.hash}`);
      
    } catch (error) {
      console.error('\n❌ Test trade failed:', error.message);
      
      // More detailed error reporting
      if (error.code) {
        console.log('Error code:', error.code);
      }
      if (error.data) {
        console.log('Error data:', error.data);
      }
      if (error.reason) {
        console.log('Error reason:', error.reason);
      }
      
      process.exit(1);
    }
  }
}

// Run the test
async function main() {
  const trader = new FixedTestTrader();
  await trader.runTest();
}

main().catch(console.error);