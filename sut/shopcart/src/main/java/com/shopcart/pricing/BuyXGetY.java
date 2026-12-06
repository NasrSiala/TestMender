package com.shopcart.pricing;

import com.shopcart.model.Cart;
import com.shopcart.model.CartItem;
import com.shopcart.model.Money;

/** X achetés, Y offerts : un article offert tous les (X + Y) articles. */
public final class BuyXGetY implements DiscountRule {

    private final String sku;
    private final int buy;
    private final int free;

    public BuyXGetY(String sku, int buy, int free) {
        if (sku == null || sku.isBlank()) {
            throw new IllegalArgumentException("sku vide");
        }
        if (buy <= 0 || free <= 0) {
            throw new IllegalArgumentException("offre invalide");
        }
        this.sku = sku;
        this.buy = buy;
        this.free = free;
    }

    public int freeUnits(int quantity) {
        int group = buy + free;
        return (quantity / group) * free;
    }

    @Override
    public Money discount(Cart cart) {
        CartItem item = cart.find(sku);
        if (item == null) {
            return Money.zero();
        }
        return item.product().unitPrice().times(freeUnits(item.quantity()));
    }
}
