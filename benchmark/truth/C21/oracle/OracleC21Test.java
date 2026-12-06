package oracle;

import com.shopcart.checkout.CheckoutService;
import com.shopcart.inventory.InsufficientStockException;
import com.shopcart.inventory.Inventory;
import com.shopcart.model.Cart;
import com.shopcart.model.Category;
import com.shopcart.model.Money;
import com.shopcart.model.Product;
import com.shopcart.pricing.PricingService;
import com.shopcart.shipping.ShippingCalculator;
import com.shopcart.tax.TaxCalculator;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertThrows;
public class OracleC21Test {
    @Test void propagates() {
        CheckoutService checkout = new CheckoutService(new PricingService(), new TaxCalculator(), new ShippingCalculator());
        Cart cart = new Cart();
        cart.add(new Product("RICE", "Riz", Category.FOOD, Money.of("10.00")), 1);
        assertThrows(InsufficientStockException.class, () -> checkout.place(cart, new Inventory(), "1 rue du Test", null, null, null));
    }
}
