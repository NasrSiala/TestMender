package oracle;

import com.shopcart.model.Cart;
import com.shopcart.model.Category;
import com.shopcart.model.Money;
import com.shopcart.model.Product;
import com.shopcart.tax.TaxCalculator;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC16Test {
    @Test void holds() {
        Cart cart = new Cart();
        cart.add(new Product("RICE", "Riz", Category.FOOD, Money.of("10.00")), 1);
        assertEquals(Money.of("0.50"), new TaxCalculator().taxAfterDiscount(cart, Money.of("9.00")));
    }
}
