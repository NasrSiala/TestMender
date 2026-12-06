package com.shopcart.pricing;

import com.shopcart.model.Money;

public final class PromoCode {

    private final String code;
    private final int percent;
    private final Money minimumSubtotal;
    private final boolean expired;

    public PromoCode(String code, int percent, Money minimumSubtotal, boolean expired) {
        if (code == null || code.isBlank()) {
            throw new IllegalArgumentException("code vide");
        }
        if (percent <= 0 || percent > 100) {
            throw new IllegalArgumentException("pourcentage hors de 1..100");
        }
        if (minimumSubtotal == null) {
            throw new IllegalArgumentException("minimum null");
        }
        this.code = code.trim();
        this.percent = percent;
        this.minimumSubtotal = minimumSubtotal;
        this.expired = expired;
    }

    public String code() {
        return code;
    }

    public boolean expired() {
        return expired;
    }

    public Money discountOn(Money subtotal) {
        if (subtotal == null) {
            throw new IllegalArgumentException("sous-total null");
        }
        if (expired) {
            throw new IllegalStateException("code promo expiré");
        }
        if (subtotal.compareTo(minimumSubtotal) < 0) {
            return Money.zero();
        }
        return subtotal.percent(percent);
    }
}
