package oracle;

import com.shopcart.inventory.Inventory;
import com.shopcart.inventory.StockShortageException;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
public class OracleC05Test {
    @Test void namesTheSku() {
        Inventory inventory = new Inventory();
        inventory.receive("BOOK", 5);
        StockShortageException error = assertThrows(StockShortageException.class, () -> inventory.reserve("BOOK", 9));
        assertEquals("stock insuffisant pour BOOK", error.getMessage());
        assertEquals(5, error.available());
    }
}
