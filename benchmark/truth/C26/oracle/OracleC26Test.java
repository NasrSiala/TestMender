package oracle;

import com.shopcart.model.Cart;
import com.shopcart.model.Category;
import com.shopcart.model.Money;
import com.shopcart.model.Product;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC26Test {
    @Test void catalogPriceStays() {
        Product book = new Product("BOOK", "Livre", Category.BOOKS, Money.of("10.00"));
        new Cart().add(book, 1);
        assertEquals(Money.of("10.00"), book.unitPrice());
    }
}
