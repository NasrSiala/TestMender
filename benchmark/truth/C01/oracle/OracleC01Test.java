package oracle;

import com.shopcart.model.Cart;
import com.shopcart.model.Category;
import com.shopcart.model.Money;
import com.shopcart.model.Product;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC01Test {
    @Test void sumsQuantities() {
        Cart cart = new Cart();
        cart.add(new Product("BOOK", "Livre", Category.BOOKS, Money.of("10.00")), 2);
        cart.add(new Product("PEN", "Stylo", Category.OTHER, Money.of("2.00")), 1);
        assertEquals(3, cart.unitCount());
    }
}
