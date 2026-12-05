package tn.enis.shopcart.cart;

import java.math.BigDecimal;
import java.math.RoundingMode;

import tn.enis.shopcart.model.CartItem;
import tn.enis.shopcart.model.Money;
import tn.enis.shopcart.pricing.DiscountRule;

public record PercentageDiscount(BigDecimal percentage) implements DiscountRule{
    public PercentageDiscount {
        if (percentage == null || percentage.compareTo(BigDecimal.ZERO) < 0 || percentage.compareTo(new BigDecimal("100")) > 0) {
            throw new IllegalArgumentException("Le pourcentage de réduction doit être compris entre 0 et 100.");
        }
    }

    public BigDecimal apply(BigDecimal subtotal) {
        if (subtotal == null || subtotal.compareTo(BigDecimal.ZERO) < 0) {
            throw new IllegalArgumentException("Le sous-total doit être renseigné et positif ou nul.");
        }
        return subtotal.multiply(percentage).divide(new BigDecimal("100")).setScale(2, RoundingMode.HALF_UP);
    }
    private BigDecimal calculate(BigDecimal subtotal) {
        if (subtotal == null || subtotal.compareTo(BigDecimal.ZERO) < 0) {
            throw new IllegalArgumentException(
                    "Le sous-total doit être positif ou nul.");
        }

        return subtotal.multiply(percentage)
                .divide(new BigDecimal("100"));
    }
    @Override 
    public Money discountAmount(CartItem item) {
        if (item == null) {
            throw new IllegalArgumentException("L'article du panier ne peut pas être null.");
        }
        return new Money(calculate(item.subtotal().amount()));
    }
    
}
