package tn.enis.shopcart.model;


public record CartItem(Product product, int quantity) {
    public CartItem {
        if (product == null) {
            throw new IllegalArgumentException("Le produit doit être renseigné.");
        }
        if (quantity <= 0) {
            throw new IllegalArgumentException("La quantité doit être un nombre positif.");
        }
    }

    public Money subtotal() {
        return product.price().multiply(quantity);
    }
}