package com.shopcart.tax;

import com.shopcart.model.Cart;
import com.shopcart.model.Category;
import com.shopcart.model.Money;
import com.shopcart.model.ProductTest;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class TaxCalculatorTest {

    private final TaxCalculator taxes = new TaxCalculator();

    @Test
    void foodRateIsFiveAndAHalf() {
        assertEquals(550, taxes.rateBasisPoints(Category.FOOD));
        assertEquals(Money.of("0.55"), taxes.taxOn(Money.of("10.00"), Category.FOOD));
    }

    @Test
    void booksUseTheReducedRate() {
        assertEquals(550, taxes.rateBasisPoints(Category.BOOKS));
    }

    @Test
    void electronicsRateIsTwenty() {
        assertEquals(2000, taxes.rateBasisPoints(Category.ELECTRONICS));
        assertEquals(Money.of("2.00"), taxes.taxOn(Money.of("10.00"), Category.ELECTRONICS));
    }

    @Test
    void otherRateIsTwenty() {
        assertEquals(2000, taxes.rateBasisPoints(Category.OTHER));
    }

    @Test
    void rejectsNullCategory() {
        assertThrows(IllegalArgumentException.class, () -> taxes.rateBasisPoints(null));
    }

    @Test
    void zeroSubtotalHasNoTax() {
        assertEquals(Money.zero(), taxes.taxAfterDiscount(new Cart(), Money.zero()));
    }

    @Test
    void discountReducesTheTaxBase() {
        Cart cart = new Cart();
        cart.add(ProductTest.food(), 1);
        assertEquals(Money.of("0.50"), taxes.taxAfterDiscount(cart, Money.of("9.00")));
    }
}
