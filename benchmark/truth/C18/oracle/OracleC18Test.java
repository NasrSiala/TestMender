package oracle;

import com.shopcart.model.Cart;
import com.shopcart.model.Category;
import com.shopcart.model.Money;
import com.shopcart.model.Product;
import com.shopcart.pricing.PercentDiscount;
import com.shopcart.pricing.PricingService;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC18Test {
    @Test void holds() {
        Cart cart = new Cart();
        cart.add(new Product("BOOK", "Livre", Category.BOOKS, Money.of("10.00")), 1);
        PricingService pricing = new PricingService();
        PercentDiscount ten = new PercentDiscount(10, Money.zero());
        assertEquals(Money.of("9.00"), pricing.merchandiseTotal(cart, ten, null, null));
    }
}
