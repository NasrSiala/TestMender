package oracle;

import com.shopcart.pricing.BuyXGetY;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC30Test {
    @Test void holds() {
        assertEquals(1, new BuyXGetY("BOOK", 2, 1).freeUnits(3));
    }
}
