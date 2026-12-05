
package tn.enis.shopcart.model;

import java.math.BigDecimal;
import java.math.RoundingMode;

public record Money(BigDecimal amount) {

    public Money {
        if (amount == null) {
            throw new IllegalArgumentException("Le montant ne peut pas être null.");
        }

        amount = amount.setScale(2, RoundingMode.HALF_EVEN);
    }

    public Money add(Money other) {
        if (other == null) {
            throw new IllegalArgumentException("Le montant à ajouter ne peut pas être null.");
        }

        return new Money(amount.add(other.amount));
    }

    public Money multiply(int quantity) {
        return new Money(amount.multiply(BigDecimal.valueOf(quantity)));
    }
    public Money subtract(Money other) {
        if (other == null) {
            throw new IllegalArgumentException("Le montant à soustraire ne peut pas être null.");
        }

        return new Money(amount.subtract(other.amount));
    }
}
