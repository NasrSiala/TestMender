package tn.enis.shopcart.pricing;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;

import tn.enis.shopcart.model.CartItem;
import tn.enis.shopcart.model.Category;
import tn.enis.shopcart.model.Money;
import tn.enis.shopcart.model.Product;
import tn.enis.shopcart.pricing.DiscountRule;
import tn.enis.shopcart.pricing.PercentageDiscount;

public class PercentageDiscountTest {
    @ParameterizedTest 
    @CsvSource ({
        "80.00,  10,  8.00",
        "80.00,   0,  0.00",
        "80.00, 100, 80.00",
        "10.05,  10,  1.01"
    })
    void calculateDiscountAmount(BigDecimal subtotal, BigDecimal percentage, BigDecimal expectedDiscount) {
        PercentageDiscount discount = new PercentageDiscount(percentage);

        BigDecimal actualDiscount = discount.apply(subtotal);

        assertEquals(actualDiscount, expectedDiscount);
    }
    @ParameterizedTest
    @ValueSource(strings = {"-1", "101"})
    void rejectsInvalidPercent(String value) {
        BigDecimal percent = new BigDecimal(value);

        assertThrows(IllegalArgumentException.class, () -> new PercentageDiscount(percent));
    }
    @Test
    void implementDiscountRuleForCartItem() {
       Product product = new Product("PROD-001", "Keyboard", new Money(new BigDecimal("5.00")), Category.STANDARD);
       CartItem item = new CartItem(product, 3);
       DiscountRule discount = new PercentageDiscount(new BigDecimal("10"));

       

       assertEquals(new Money(new BigDecimal("1.50")), discount.discountAmount(item));
    }
}
