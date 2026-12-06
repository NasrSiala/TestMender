package com.shopcart.pricing;

import com.shopcart.model.Cart;
import com.shopcart.model.Money;

public interface DiscountRule {
    Money discount(Cart cart);
}
