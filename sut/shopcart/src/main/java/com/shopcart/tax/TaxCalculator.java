package com.shopcart.tax;

import com.shopcart.model.Cart;
import com.shopcart.model.CartItem;
import com.shopcart.model.Category;
import com.shopcart.model.Money;

import java.math.BigDecimal;
import java.math.RoundingMode;

public final class TaxCalculator {

    public int rateBasisPoints(Category category) {
        if (category == null) {
            throw new IllegalArgumentException("catégorie nulle");
        }
        return switch (category) {
            case FOOD, BOOKS -> 550;
            case ELECTRONICS, OTHER -> 2000;
        };
    }

    public Money taxOn(Money net, Category category) {
        if (net == null) {
            throw new IllegalArgumentException("base nulle");
        }
        BigDecimal rate = BigDecimal.valueOf(rateBasisPoints(category)).movePointLeft(4);
        return Money.of(net.amount().multiply(rate).setScale(8, RoundingMode.HALF_EVEN).toPlainString());
    }

    /** Taxe au prorata du net déjà remisé (la remise réduit l'assiette). */
    public Money taxAfterDiscount(Cart cart, Money discountedMerchandise) {
        Money subtotal = cart.subtotal();
        if (subtotal.isZero()) {
            return Money.zero();
        }
        Money tax = Money.zero();
        for (CartItem item : cart.items()) {
            BigDecimal share = item.lineTotal().amount()
                    .multiply(discountedMerchandise.amount())
                    .divide(subtotal.amount(), 8, RoundingMode.HALF_EVEN);
            tax = tax.plus(taxOn(Money.of(share.toPlainString()), item.product().category()));
        }
        return tax;
    }
}
