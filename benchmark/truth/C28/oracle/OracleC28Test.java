package oracle;

import com.shopcart.checkout.OrderStatus;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC28Test {
    @Test void lowerCode() {
        assertEquals("placed", OrderStatus.PLACED.code());
    }
}
