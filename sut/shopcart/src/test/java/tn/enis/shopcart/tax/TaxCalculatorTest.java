package tn.enis.shopcart.tax;
import tn.enis.shopcart.model.Category;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.math.BigDecimal;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

public class TaxCalculatorTest {
    @ParameterizedTest 
    @CsvSource ({
        "80.00, STANDARD, 16.00",
        "80.00, REDUCED,   4.00",
        "80.00, EXEMPT,    0.00",
        " 0.00, STANDARD,  0.00",
        " 0.10, REDUCED,   0.01"
    })
    void calculatesTaxAmount(BigDecimal amountBeforeTax, Category category, BigDecimal expected) {
        TaxCalculator calculator = new TaxCalculator();
        BigDecimal actual = calculator.taxamount(amountBeforeTax, category);
        assertEquals(expected, actual);
    }

    

    
}
