package oracle;

import com.shopcart.checkout.Order;
import com.shopcart.checkout.OrderStatus;
import com.shopcart.checkout.Receipt;
import com.shopcart.model.Cart;
import com.shopcart.model.Money;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC20Test {
    @Test void header() {
        Order order = new Order("ORD-9", OrderStatus.PLACED, Money.of("1.00"), "1 rue du Test");
        String text = new Receipt().render(order, new Cart(), Money.zero(), Money.zero());
        assertEquals(true, text.startsWith("TICKET ORD-9"));
    }
}
