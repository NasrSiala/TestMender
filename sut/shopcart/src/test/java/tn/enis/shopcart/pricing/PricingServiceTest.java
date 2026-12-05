package tn.enis.shopcart.pricing;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;

import tn.enis.shopcart.cart.BuyXGetYDiscount;
import tn.enis.shopcart.cart.PercentageDiscount;
import tn.enis.shopcart.model.Cart;
import tn.enis.shopcart.model.CartItem;
import tn.enis.shopcart.model.Category;
import tn.enis.shopcart.model.Money;
import tn.enis.shopcart.model.Product;


public class PricingServiceTest {
     private final PricingService service = new PricingService();
    @Test 
    void calculatesPercentageDiscountAndTotal() {

        Product product = new Product(
                "PROD-001",
                "Keyboard",
                new Money(new BigDecimal("80.00")),
                Category.STANDARD
        );
        Cart cart = new Cart();
        CartItem item = new CartItem(product, 2);
        cart.addItem(item);
        DiscountRule discountRule = new PercentageDiscount(new BigDecimal("10.00"));
        assertEquals(new Money(new BigDecimal("16.00")),service.discountAmount(cart, discountRule));
        assertEquals(new Money(new BigDecimal("144.00")), service.total(cart, discountRule));
    }
    @Test 
    void calculatesBuyXGetYDiscountAndTotal() {

        Product product = new Product(
                "PROD-002",
                "Mouse",
                new Money(new BigDecimal("5.00")),
                Category.STANDARD
        );

        Cart cart = new Cart();
        cart.addItem(new CartItem(product, 3));

        DiscountRule rule = new BuyXGetYDiscount(2, 1);
        assertEquals(new Money(new BigDecimal("5.00")), service.discountAmount(cart, rule));
        assertEquals(new Money(new BigDecimal("10.00")), service.total(cart, rule));
    }
    @Test 
    void rejectsNullCart() {
        DiscountRule discountRule = new PercentageDiscount(BigDecimal.TEN);
        assertThrows(IllegalArgumentException.class, () -> service.discountAmount(null, discountRule));
    }
    @Test 
    void rejectsNullDiscountRule() {
        Cart cart = new Cart();
        assertThrows(IllegalArgumentException.class, () -> service.discountAmount(cart, null));
    }
       
        

    
}
