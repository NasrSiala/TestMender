package tn.enis.shopcart.pricing;

import java.math.BigDecimal;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import tn.enis.shopcart.cart.PercentageDiscount;
import tn.enis.shopcart.model.Money;


import static org.junit.jupiter.api.Assertions.assertEquals;

class PromoCodeTest {

    @ParameterizedTest
    @CsvSource({
        "BIENVENUE10, 8.00",
        "AUTRE,       0.00",
        "bienvenue10, 0.00",
        ",            0.00"
    })
    void appliesDiscountOnlyForMatchingCode(String enteredCode, BigDecimal expected) {
        PercentageDiscount tenPercent = new PercentageDiscount(BigDecimal.TEN);
        PromoCode promo = new PromoCode("BIENVENUE10", tenPercent);

        Money actual = promo.discountAmount(enteredCode, new Money(new BigDecimal("80.00")));

        assertEquals(new Money(expected), actual);
    }
}
