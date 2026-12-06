package com.shopcart.pricing;

import com.shopcart.model.Cart;
import com.shopcart.model.Money;

/**
 * Sous-total après offre, remise en pourcentage puis code promo.
 * La remise totale est plafonnée à 50 % du sous-total catalogue.
 */
public final class PricingService {

    public static final int CAP_PERCENT = 50;

    public Money merchandiseTotal(Cart cart, PercentDiscount percent, BuyXGetY offer, PromoCode promo) {
        Money subtotal = cart.subtotal();
        Money afterOffer = subtotal;
        if (offer != null) {
            afterOffer = subtotal.minus(offer.discount(cart));
        }
        Money afterPercent = afterOffer;
        if (percent != null) {
            afterPercent = afterOffer.minus(percent.discount(afterOffer));
        }
        Money afterPromo = afterPercent;
        if (promo != null) {
            afterPromo = afterPercent.minus(promo.discountOn(afterPercent));
        }
        Money discount = subtotal.minus(afterPromo);
        Money cap = subtotal.percent(CAP_PERCENT);
        if (discount.compareTo(cap) > 0) {
            return subtotal.minus(cap);
        }
        return afterPromo;
    }
}
