package com.shopcart.checkout;

import com.shopcart.model.Cart;
import com.shopcart.model.CartItem;
import com.shopcart.model.Money;

public final class Receipt {

    public String render(Order order, Cart cart, Money tax, Money shipping) {
        StringBuilder text = new StringBuilder();
        text.append("RECU ").append(order.id()).append('\n');
        for (CartItem item : cart.items()) {
            text.append(item.product().sku())
                    .append(" x")
                    .append(item.quantity())
                    .append(' ')
                    .append(item.lineTotal())
                    .append('\n');
        }
        text.append("TAX ").append(tax).append('\n');
        text.append("PORT ").append(shipping).append('\n');
        text.append("TOTAL ").append(order.total()).append('\n');
        text.append("DEST ").append(order.destination()).append('\n');
        return text.toString();
    }
}
