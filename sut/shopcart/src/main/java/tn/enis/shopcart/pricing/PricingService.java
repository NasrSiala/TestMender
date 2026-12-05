package tn.enis.shopcart.pricing;

import java.math.BigDecimal;

import tn.enis.shopcart.model.Cart;
import tn.enis.shopcart.model.Money;

public class PricingService {
    public Money discountAmount(Cart cart,DiscountRule discountRule) {
        if (cart == null) {
            throw new IllegalArgumentException("Le panier ne peut pas être nul.");
        }
        if (discountRule == null) {
            throw new IllegalArgumentException("La règle de réduction ne peut pas être nulle.");
        }

        Money totalDiscount = new Money(BigDecimal.ZERO);
        for (var item : cart.items()) {
            totalDiscount = totalDiscount.add(discountRule.discountAmount(item));
        }
        return totalDiscount;
    }
    public Money total(Cart cart, DiscountRule rule) {

        Money subtotal = cart.subtotal();

        Money discount = discountAmount(cart, rule);

        return subtotal.subtract(discount);
    }
    
}
