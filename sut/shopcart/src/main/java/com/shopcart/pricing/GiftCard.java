package com.shopcart.pricing;

import com.shopcart.model.Money;

/** Carte cadeau créée par constructeur. Une variante du benchmark la passe en builder. */
public final class GiftCard {

    private final String code;
    private final Money value;

    public GiftCard(String code, Money value) {
        if (code == null || code.isBlank()) {
            throw new IllegalArgumentException("code vide");
        }
        if (value == null || value.isZero() || value.isNegative()) {
            throw new IllegalArgumentException("valeur invalide");
        }
        this.code = code.trim();
        this.value = value;
    }

    public String code() {
        return code;
    }

    public Money value() {
        return value;
    }

    public Money appliedTo(Money merchandise) {
        if (merchandise == null) {
            throw new IllegalArgumentException("marchandise nulle");
        }
        if (value.compareTo(merchandise) > 0) {
            return merchandise;
        }
        return value;
    }
}
