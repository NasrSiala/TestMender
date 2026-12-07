package oracle;

import com.shopcart.checkout.OrderStatus;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC09Test {
    @Test void returnedIsReachable() {
        assertEquals(5, OrderStatus.values().length);
        assertEquals(true, OrderStatus.PAID.canTransitionTo(OrderStatus.RETURNED));
        assertEquals("RETURNED", OrderStatus.RETURNED.code());
    }
}
