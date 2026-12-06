package oracle;

import com.shopcart.inventory.Inventory;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC02Test {
    @Test void reserveKeepsTheRemainder() {
        Inventory inventory = new Inventory();
        inventory.receive("BOOK", 5);
        inventory.reserve("BOOK", 2, "commande");
        assertEquals(3, inventory.available("BOOK"));
    }
}
