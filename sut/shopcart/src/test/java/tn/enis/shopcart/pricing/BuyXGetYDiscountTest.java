package tn.enis.shopcart.pricing;
import tn.enis.shopcart.model.CartItem;
import tn.enis.shopcart.model.Category;
import tn.enis.shopcart.model.Money;
import tn.enis.shopcart.model.Product;
import tn.enis.shopcart.pricing.BuyXGetYDiscount;
import tn.enis.shopcart.pricing.DiscountRule;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;



import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class BuyXGetYDiscountTest {

    @ParameterizedTest
    @CsvSource({
        "2, 1, 2,  0.00",
        "2, 1, 3,  5.00",
        "2, 1, 4,  5.00",
        "2, 1, 6, 10.00",
        "3, 2, 5, 10.00"
    })
    void calculatesDiscountForCompleteGroups(
            int paidQuantity, int freeQuantity, int cartQuantity, BigDecimal expectedDiscount) {
        BuyXGetYDiscount promotion = new BuyXGetYDiscount(paidQuantity, freeQuantity);
        CartItem item = new CartItem(new Product("PROD-001", "Keyboard", new Money(new BigDecimal("5.00")), Category.STANDARD), cartQuantity);

        assertEquals(new Money(expectedDiscount), promotion.discountAmount(item));
    }

    @ParameterizedTest
    @CsvSource({"0, 1", "2, 0"})
    void rejectsInvalidOffer(int paidQuantity, int freeQuantity) {
        assertThrows(IllegalArgumentException.class,
                () -> new BuyXGetYDiscount(paidQuantity, freeQuantity));
    }
    @Test 
    void implementsDiscountRuleForCartItem(){
        Product product = new Product("PROD-001", "Keyboard", new Money(new BigDecimal("5.00")), Category.STANDARD);
        CartItem item = new CartItem(product, 3);
        DiscountRule discountRule = new BuyXGetYDiscount(2, 1);
        assertEquals(new Money(new BigDecimal("5.00")), discountRule.discountAmount(item));
    }
}