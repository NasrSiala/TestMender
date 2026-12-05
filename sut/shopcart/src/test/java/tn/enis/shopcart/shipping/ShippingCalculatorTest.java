package tn.enis.shopcart.shipping;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;



public class ShippingCalculatorTest {
   @ParameterizedTest
    @CsvSource({
        "49.99, 5.00",
        "50.00, 0.00",
        "50.01, 0.00"
    })
    void calculatesShippingFeeAtThreshold(BigDecimal subtotal, BigDecimal expectedFee) {
        ShippingCalculator calculator = new ShippingCalculator();

        BigDecimal actualFee = calculator.calculate(subtotal);

        assertEquals(0, expectedFee.compareTo(actualFee));
    }
    @Test
    void rejectsNullSubtotal() {
        ShippingCalculator calculator = new ShippingCalculator();

        assertThrows(IllegalArgumentException.class,
                () -> calculator.calculate(null));
    }

    @Test
    void rejectsNegativeSubtotal() {
        ShippingCalculator calculator = new ShippingCalculator();

        assertThrows(IllegalArgumentException.class,
                () -> calculator.calculate(new BigDecimal("-10.00")));
    }

    
}
