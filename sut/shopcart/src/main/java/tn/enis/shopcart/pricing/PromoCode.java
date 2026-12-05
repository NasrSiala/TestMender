package tn.enis.shopcart.pricing;

import java.math.BigDecimal;

import tn.enis.shopcart.cart.PercentageDiscount;
import tn.enis.shopcart.model.Money;

public record PromoCode(String code, PercentageDiscount discount) {
    public PromoCode {
        if (code == null || code.isBlank()) {
            throw new IllegalArgumentException("Le code promo doit être renseigné.");
        }
        if (discount == null) {
            throw new IllegalArgumentException("La réduction doit être renseignée.");
        }
    }
    public Money discountAmount(String enteredCode, Money subtotal) {
        if (subtotal == null) {
            throw new IllegalArgumentException("Le sous-total ne peut pas être nul.");
        }
        if (enteredCode == null || !code.equals(enteredCode)) {
            return new Money(BigDecimal.ZERO);

        }
        return new Money(discount.apply(subtotal.amount()));
    }

}