package tn.enis.shopcart.pricing;

import tn.enis.shopcart.model.CartItem;
import tn.enis.shopcart.model.Money;

public interface DiscountRule {
    Money discountAmount(CartItem item);
    
}
