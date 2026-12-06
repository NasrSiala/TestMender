package oracle;

import com.shopcart.inventory.InsufficientStockException;
import com.shopcart.inventory.Inventory;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
public class OracleC08Test {
    @Test void usesTheNewWording() {
        Inventory inventory = new Inventory();
        inventory.receive("BOOK", 1);
        InsufficientStockException error = assertThrows(InsufficientStockException.class, () -> inventory.reserve("BOOK", 2));
        assertEquals("rupture de stock : BOOK", error.getMessage());
    }
}
