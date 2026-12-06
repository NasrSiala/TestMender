package tn.enis.shopcart.inventory;
public class Inventory {

    private int available;

    public Inventory(int initialQuantity) {
        if (initialQuantity < 0) {
            throw new IllegalArgumentException("Le stock initial doit être positif ou nul.");
        }
        available = initialQuantity;
    }

    public int availableQuantity() {
        return available;
    }

    public StockReservation reserve(int quantity) {
        if (quantity <= 0) {
            throw new IllegalArgumentException("La quantité à réserver doit être positive.");
        }
        if (quantity > available) {
            throw new IllegalStateException("Stock insuffisant.");
        }
        available -= quantity;
        return new StockReservation(quantity);
    }
}