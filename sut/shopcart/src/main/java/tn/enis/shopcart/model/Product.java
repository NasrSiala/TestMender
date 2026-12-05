package tn.enis.shopcart.model;

import java.math.BigDecimal;

public record Product(String id, String name, Money price, Category category) {
    public Product {
        if (id == null || id.isBlank()) {
            throw new IllegalArgumentException("L'identifiant est obligatoire.");
        }
        if (name == null || name.isBlank()) {
            throw new IllegalArgumentException("Le nom du produit doit être renseigné.");
        }
        if (price == null || price.amount().compareTo(BigDecimal.ZERO) < 0) {
            throw new IllegalArgumentException("Le prix du produit doit être renseigné et positif ou nul.");
        }
        if (category == null) {
            throw new IllegalArgumentException("La catégorie du produit doit être renseignée.");
        }
    }
}