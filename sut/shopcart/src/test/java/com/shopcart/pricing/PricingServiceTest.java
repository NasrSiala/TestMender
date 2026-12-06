package com.shopcart.pricing;

import com.shopcart.model.Cart;
import com.shopcart.model.Money;
import com.shopcart.model.ProductTest;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class PricingServiceTest {

    private final PricingService pricing = new PricingService();

    @Test
    void percentOffTen() {
        Cart cart = cart(ProductTest.book(), 1);
        PercentDiscount ten = new PercentDiscount(10, Money.zero());
        assertEquals(Money.of("9.00"), pricing.merchandiseTotal(cart, ten, null, null));
    }

    @Test
    void noDiscountBelowMinimum() {
        Cart cart = cart(ProductTest.pen(), 1);
        PercentDiscount ten = new PercentDiscount(10, Money.of("10.00"));
        assertEquals(Money.of("2.00"), pricing.merchandiseTotal(cart, ten, null, null));
    }

    @Test
    void buyTwoGetOneOnExactGroup() {
        Cart cart = cart(ProductTest.book(), 3);
        BuyXGetY offer = new BuyXGetY("BOOK", 2, 1);
        assertEquals(1, offer.freeUnits(3));
        assertEquals(Money.of("20.00"), pricing.merchandiseTotal(cart, null, offer, null));
    }

    @Test
    void buyTwoGetOneOnFourItems() {
        Cart cart = cart(ProductTest.book(), 4);
        BuyXGetY offer = new BuyXGetY("BOOK", 2, 1);
        assertEquals(1, offer.freeUnits(4));
        assertEquals(Money.of("30.00"), pricing.merchandiseTotal(cart, null, offer, null));
    }

    @Test
    void buyTwoGetOneOnSixItems() {
        assertEquals(2, new BuyXGetY("BOOK", 2, 1).freeUnits(6));
    }

    @Test
    void promoTakesTenPercent() {
        Cart cart = cart(ProductTest.book(), 10);
        PromoCode promo = new PromoCode("WELCOME", 10, Money.zero(), false);
        assertEquals(Money.of("90.00"), pricing.merchandiseTotal(cart, null, null, promo));
    }

    @Test
    void promoBelowMinimumGivesNothing() {
        Cart cart = cart(ProductTest.pen(), 1);
        PromoCode promo = new PromoCode("BIG", 10, Money.of("50.00"), false);
        assertEquals(Money.of("2.00"), pricing.merchandiseTotal(cart, null, null, promo));
    }

    @Test
    void expiredPromoIsRejected() {
        Cart cart = cart(ProductTest.book(), 1);
        PromoCode promo = new PromoCode("OLD", 10, Money.zero(), true);
        assertThrows(IllegalStateException.class, () -> pricing.merchandiseTotal(cart, null, null, promo));
    }

    @Test
    void capAtFiftyPercent() {
        Cart cart = cart(ProductTest.book(), 10);
        PercentDiscount eighty = new PercentDiscount(80, Money.zero());
        assertEquals(Money.of("50.00"), pricing.merchandiseTotal(cart, eighty, null, null));
    }

    @Test
    void offerUnknownSkuIsZero() {
        Cart cart = cart(ProductTest.pen(), 3);
        BuyXGetY offer = new BuyXGetY("BOOK", 2, 1);
        assertEquals(Money.zero(), offer.discount(cart));
    }

    @Test
    void rejectsInvalidOffer() {
        assertThrows(IllegalArgumentException.class, () -> new BuyXGetY("BOOK", 0, 1));
    }

    private static Cart cart(com.shopcart.model.Product product, int quantity) {
        Cart cart = new Cart();
        cart.add(product, quantity);
        return cart;
    }
}
