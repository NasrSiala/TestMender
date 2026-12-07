package oracle;

import com.shopcart.checkout.CheckoutService;
import com.shopcart.inventory.Inventory;
import com.shopcart.model.Cart;
import com.shopcart.model.Category;
import com.shopcart.model.Money;
import com.shopcart.model.Product;
import com.shopcart.pricing.PricingService;
import com.shopcart.shipping.ShippingCalculator;
import com.shopcart.tax.TaxCalculator;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC22Test {
    @Test void holds() {
        Cart cart = new Cart();
        cart.add(new Product("RADIO", "Radio", Category.ELECTRONICS, Money.of("30.00")), 2);
        Inventory inventory = new Inventory();
        inventory.receive("RADIO", 5);
        CheckoutService checkout = new CheckoutService(new PricingService(), new TaxCalculator(), new ShippingCalculator());
        assertEquals(Money.of("72.00"), checkout.place(cart, inventory, "1 rue du Test", null, null, null).total());
    }
}
