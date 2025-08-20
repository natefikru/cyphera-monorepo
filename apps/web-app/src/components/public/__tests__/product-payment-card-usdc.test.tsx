import { parseUnits, formatUnits } from 'viem';

describe('USDC Conversion Logic', () => {
  // Simulate the conversion logic from product-payment-card.tsx
  const calculateUSDCAmount = (unitAmountInPennies: number) => {
    // Simulate the conversion from USD to USDC (assuming 1:1 rate)
    const tokenDecimals = 6; // USDC has 6 decimals
    
    // Convert product price from pennies to dollars
    const productPriceInFiat = unitAmountInPennies / 100;
    const productPriceStr = productPriceInFiat.toFixed(tokenDecimals);
    const scaledProductPrice = parseUnits(productPriceStr, tokenDecimals);
    
    // Assuming 1 USDC = 1 USD for these tests
    const tokenAmountInFiat = 1.0; // Price of 1 USDC in USD
    const tokenAmountStr = tokenAmountInFiat.toFixed(tokenDecimals);
    const scaledTokenAmount = parseUnits(tokenAmountStr, tokenDecimals);
    
    // Calculate how many tokens needed: productPrice / tokenPrice
    const multiplier = BigInt(10) ** BigInt(tokenDecimals);
    const numerator = scaledProductPrice * multiplier;
    const halfDivisor = scaledTokenAmount / BigInt(2);
    const adjustedNumerator = numerator + halfDivisor;
    const calculatedBigInt = adjustedNumerator / scaledTokenAmount;
    
    // For USDC, keep exact amount (no rounding)
    const finalAmountBigInt = calculatedBigInt;
    
    // Display formatting
    const displayAmount = formatUnits(finalAmountBigInt, 6);
    const formattedDisplay = parseFloat(displayAmount).toFixed(2);
    
    return {
      amountBigInt: finalAmountBigInt,
      displayAmount: formattedDisplay,
      rawUnits: finalAmountBigInt.toString()
    };
  };

  describe('USD to USDC conversion with exact amounts', () => {
    test('$0.50 USD should convert to 0.50 USDC (500,000 units)', () => {
      const result = calculateUSDCAmount(50); // 50 cents
      
      expect(result.displayAmount).toBe('0.50');
      expect(result.rawUnits).toBe('500000');
      expect(result.amountBigInt).toBe(BigInt(500000));
    });

    test('$1.00 USD should convert to 1.00 USDC (1,000,000 units)', () => {
      const result = calculateUSDCAmount(100); // 100 cents
      
      expect(result.displayAmount).toBe('1.00');
      expect(result.rawUnits).toBe('1000000');
      expect(result.amountBigInt).toBe(BigInt(1000000));
    });

    test('$1.50 USD should convert to 1.50 USDC (1,500,000 units)', () => {
      const result = calculateUSDCAmount(150); // 150 cents
      
      expect(result.displayAmount).toBe('1.50');
      expect(result.rawUnits).toBe('1500000');
      expect(result.amountBigInt).toBe(BigInt(1500000));
    });

    test('$2.49 USD should convert to 2.49 USDC (2,490,000 units)', () => {
      const result = calculateUSDCAmount(249); // 249 cents
      
      expect(result.displayAmount).toBe('2.49');
      expect(result.rawUnits).toBe('2490000');
      expect(result.amountBigInt).toBe(BigInt(2490000));
    });

    test('$5.99 USD should convert to 5.99 USDC (5,990,000 units)', () => {
      const result = calculateUSDCAmount(599); // 599 cents
      
      expect(result.displayAmount).toBe('5.99');
      expect(result.rawUnits).toBe('5990000');
      expect(result.amountBigInt).toBe(BigInt(5990000));
    });

    test('$10.00 USD should convert to 10.00 USDC (10,000,000 units)', () => {
      const result = calculateUSDCAmount(1000); // 1000 cents
      
      expect(result.displayAmount).toBe('10.00');
      expect(result.rawUnits).toBe('10000000');
      expect(result.amountBigInt).toBe(BigInt(10000000));
    });

    test('$99.99 USD should convert to 99.99 USDC (99,990,000 units)', () => {
      const result = calculateUSDCAmount(9999); // 9999 cents
      
      expect(result.displayAmount).toBe('99.99');
      expect(result.rawUnits).toBe('99990000');
      expect(result.amountBigInt).toBe(BigInt(99990000));
    });
  });

  describe('Display formatting', () => {
    test('Should always show 2 decimal places for whole dollar amounts', () => {
      const testCases = [
        { pennies: 100, expected: '1.00' },
        { pennies: 200, expected: '2.00' },
        { pennies: 500, expected: '5.00' },
        { pennies: 1000, expected: '10.00' },
      ];

      testCases.forEach(({ pennies, expected }) => {
        const result = calculateUSDCAmount(pennies);
        expect(result.displayAmount).toBe(expected);
      });
    });

    test('Should show exact cents', () => {
      const testCases = [
        { pennies: 1, expected: '0.01' },
        { pennies: 25, expected: '0.25' },
        { pennies: 75, expected: '0.75' },
        { pennies: 199, expected: '1.99' },
        { pennies: 250, expected: '2.50' },
      ];

      testCases.forEach(({ pennies, expected }) => {
        const result = calculateUSDCAmount(pennies);
        expect(result.displayAmount).toBe(expected);
      });
    });
  });

  describe('Units verification', () => {
    test('Units should match display amount precisely', () => {
      const testCases = [
        { pennies: 50, expectedUnits: 500000, expectedDisplay: '0.50' },
        { pennies: 100, expectedUnits: 1000000, expectedDisplay: '1.00' },
        { pennies: 150, expectedUnits: 1500000, expectedDisplay: '1.50' },
        { pennies: 249, expectedUnits: 2490000, expectedDisplay: '2.49' },
        { pennies: 999, expectedUnits: 9990000, expectedDisplay: '9.99' },
      ];

      testCases.forEach(({ pennies, expectedUnits, expectedDisplay }) => {
        const result = calculateUSDCAmount(pennies);
        
        // Verify units match expected
        expect(Number(result.rawUnits)).toBe(expectedUnits);
        
        // Verify display matches expected
        expect(result.displayAmount).toBe(expectedDisplay);
        
        // Verify units and display are consistent (units / 10^6 = display)
        const unitsAsDecimal = Number(result.rawUnits) / 1000000;
        expect(unitsAsDecimal.toFixed(2)).toBe(expectedDisplay);
      });
    });
  });
});