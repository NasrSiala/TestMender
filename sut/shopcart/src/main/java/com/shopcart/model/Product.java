package com.shopcart.model;

import java.util.Objects;

public final class Product {

    private final String sku;
    private final String name;
    private final Category category;
    private Money unitPrice;

    public Product(String sku, String name, Category category, Money unitPrice) {
        if (sku == null || sku.isBlank()) {
            throw new IllegalArgumentException("sku vide");
        }
        if (name == null || name.isBlank()) {
            throw new IllegalArgumentException("nom vide");
        }
        if (category == null) {
            throw new IllegalArgumentException("catégorie nulle");
        }
        if (unitPrice == null || unitPrice.isNegative()) {
            throw new IllegalArgumentException("prix invalide");
        }
        this.sku = sku.trim();
        this.name = name.trim();
        this.category = category;
        this.unitPrice = unitPrice;
    }

    public String sku() {
        return sku;
    }

    public String name() {
        return name;
    }

    public Category category() {
        return category;
    }

    public Money unitPrice() {
        return unitPrice;
    }

    /** Visible du panier : ne doit pas être appelé lors d'un ajout normal. */
    void setUnitPrice(Money unitPrice) {
        if (unitPrice == null || unitPrice.isNegative()) {
            throw new IllegalArgumentException("prix invalide");
        }
        this.unitPrice = unitPrice;
    }

    @Override
    public boolean equals(Object obj) {
        if (!(obj instanceof Product other)) {
            return false;
        }
        return sku.equals(other.sku);
    }

    @Override
    public int hashCode() {
        return Objects.hash(sku);
    }

    @Override
    public String toString() {
        return sku + " " + unitPrice;
    }
}
