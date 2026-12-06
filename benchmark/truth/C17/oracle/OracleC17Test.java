package oracle;

import com.shopcart.inventory.Inventory;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC17Test {
    @Test void reserveDecrements() {
        Inventory inventory = new Inventory();
        inventory.receive("BOOK", 5);
        inventory.reserve("BOOK", 2);
        assertEquals(3, inventory.available("BOOK"));
    }
}
