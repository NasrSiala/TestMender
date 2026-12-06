package tn.enis.shopcart.checkout;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;

import tn.enis.shopcart.inventory.Inventory;
import tn.enis.shopcart.model.Cart;
import tn.enis.shopcart.model.CartItem;
import tn.enis.shopcart.model.Category;
import tn.enis.shopcart.model.Money;
import tn.enis.shopcart.model.Product;
import tn.enis.shopcart.pricing.PercentageDiscount;

public class CheckoutServiceTest {
    @Test 
    void createsDiscountedOrderAndReservesStockOnPayment() {
        Inventory inventory = new Inventory(10);
        Product product = new Product(
            "P-001", "Clavier", new Money(BigDecimal.TEN), Category.STANDARD
        );
        Cart cart = new Cart();
        cart.addItem(new CartItem(product, 3));
        Order order = new CheckoutService().createOrder(cart, new PercentageDiscount(BigDecimal.TEN), inventory);
        assertEquals(3,order.quantity());
        assertEquals(new Money(new BigDecimal("27.00")), order.merchandiseTotal());
        assertEquals(OrderStatus.CREATED, order.status());
        assertEquals(10, inventory.availableQuantity());
        order.pay();
        assertEquals(OrderStatus.PAID, order.status());
        assertEquals(7, inventory.availableQuantity());
    }
    
}
