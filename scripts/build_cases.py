"""Construit les 32 cas du benchmark à partir de ShopCart et vérifie chacun avec Maven.

Le script écrit les patchs et la vérité terrain. Il ne fait pas partie du pipeline.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUT = ROOT / "sut" / "shopcart"
sys.path.insert(0, str(ROOT / "src"))

from testmender.metrics import kappa  # noqa: E402
from testmender.runner import run_tests  # noqa: E402

BASE = ROOT / "work" / "case-base"


def R(path: str, old: str, new: str, times: int = 1) -> dict:
    return {"op": "replace", "path": path, "old": old, "new": new, "times": times}


def W(path: str, text: str) -> dict:
    return {"op": "write", "path": path, "text": textwrap.dedent(text).lstrip("\n")}


def M(src: str, dest: str, old: str, new: str) -> dict:
    return {"op": "move", "src": src, "dest": dest, "old": old, "new": new}


def oracle(name: str, body: str) -> str:
    return textwrap.dedent(
        f"""\
        package oracle;

        {body}
        """
    ).lstrip()


CASES: list[dict] = []


def add(**kwargs) -> None:
    CASES.append(kwargs)


# --- obsolètes : le code nouveau est voulu, les tests suivent dans le correctif ---

add(
    id="C01",
    label="OBSOLETE_TEST",
    change_type="RENAME_METHOD",
    title="Compteur d'unités du panier",
    commit="Renomme le compteur d'unités du panier",
    difficulty="EASY",
    after=[
        R("src/main/java/com/shopcart/model/Cart.java", "itemCount()", "unitCount()"),
        R("src/main/java/com/shopcart/checkout/CheckoutService.java", "cart.itemCount()", "cart.unitCount()"),
    ],
    fix=[R("src/test/java/com/shopcart/model/CartTest.java", "cart.itemCount()", "cart.unitCount()", 2)],
    sentinels=[
        [R("src/main/java/com/shopcart/model/Cart.java", "total += item.quantity();", "total += 1;")],
        [R("src/main/java/com/shopcart/model/Cart.java", "int total = 0;", "int total = -1;")],
    ],
    oracle_body="""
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
    """,
)

add(
    id="C02",
    label="OBSOLETE_TEST",
    change_type="CHANGE_SIGNATURE",
    title="Réservation avec un motif",
    commit="Ajoute un motif obligatoire à la réservation de stock",
    difficulty="MEDIUM",
    after=[
        R(
            "src/main/java/com/shopcart/inventory/Inventory.java",
            "public StockReservation reserve(String sku, int quantity) {",
            "public StockReservation reserve(String sku, int quantity, String reason) {\n"
            "        if (reason == null || reason.isBlank()) {\n"
            '            throw new IllegalArgumentException("motif vide");\n'
            "        }",
        ),
        R(
            "src/main/java/com/shopcart/checkout/CheckoutService.java",
            'inventory.reserve(item.product().sku(), item.quantity())',
            'inventory.reserve(item.product().sku(), item.quantity(), "commande")',
        ),
    ],
    fix=[
        R("src/test/java/com/shopcart/inventory/InventoryTest.java", 'reserve("BOOK", 2)', 'reserve("BOOK", 2, "commande")', -1),
        R("src/test/java/com/shopcart/inventory/InventoryTest.java", 'reserve("BOOK", 9)', 'reserve("BOOK", 9, "commande")'),
        R("src/test/java/com/shopcart/inventory/InventoryTest.java", 'reserve("BOOK", 4)', 'reserve("BOOK", 4, "commande")'),
        R("src/test/java/com/shopcart/inventory/InventoryTest.java", 'reserve("BOOK", 0)', 'reserve("BOOK", 0, "commande")'),
    ],
    sentinels=[
        [R("src/main/java/com/shopcart/inventory/Inventory.java", "onHand.put(sku, stock - quantity);", "onHand.put(sku, stock);")],
        [R("src/main/java/com/shopcart/inventory/Inventory.java", "onHand.put(sku, stock - quantity);", "onHand.put(sku, stock - 1);")],
    ],
    oracle_body="""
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
    """,
)

add(
    id="C03",
    label="OBSOLETE_TEST",
    change_type="CHANGE_RETURN_TYPE",
    title="Devis de port en texte",
    commit="Le devis de port est maintenant une chaîne",
    difficulty="MEDIUM",
    after=[
        R("src/main/java/com/shopcart/shipping/ShippingCalculator.java", "public Money quote(Money merchandise) {", "public String quote(Money merchandise) {"),
        R("src/main/java/com/shopcart/shipping/ShippingCalculator.java", "return Money.zero();", 'return Money.zero().toString();'),
        R("src/main/java/com/shopcart/shipping/ShippingCalculator.java", "return Money.of(FLAT_FEE);", "return Money.of(FLAT_FEE).toString();"),
        R(
            "src/main/java/com/shopcart/checkout/CheckoutService.java",
            "Money carriage = shipping.quote(net);",
            "Money carriage = Money.of(shipping.quote(net));",
        ),
    ],
    fix=[
        R('src/test/java/com/shopcart/shipping/ShippingCalculatorTest.java', 'assertEquals(Money.of("4.90"), shipping.quote(Money.of("10.00")));', 'assertEquals("4.90", shipping.quote(Money.of("10.00")));'),
        R('src/test/java/com/shopcart/shipping/ShippingCalculatorTest.java', 'assertEquals(Money.zero(), shipping.quote(Money.of("60.00")));', 'assertEquals("0.00", shipping.quote(Money.of("60.00")));'),
        R('src/test/java/com/shopcart/shipping/ShippingCalculatorTest.java', 'assertEquals(Money.of("4.90"), shipping.quote(Money.of("50.00")));', 'assertEquals("4.90", shipping.quote(Money.of("50.00")));', 2),
        R('src/test/java/com/shopcart/shipping/ShippingCalculatorTest.java', 'assertEquals(Money.zero(), shipping.quote(Money.of("100.00")));', 'assertEquals("0.00", shipping.quote(Money.of("100.00")));'),
    ],
    sentinels=[
        [R("src/main/java/com/shopcart/shipping/ShippingCalculator.java", "return Money.of(FLAT_FEE).toString();", 'return "0.00";')],
        [R("src/main/java/com/shopcart/shipping/ShippingCalculator.java", "return Money.zero().toString();", 'return "9.99";')],
    ],
    oracle_body="""
        import com.shopcart.model.Money;
        import com.shopcart.shipping.ShippingCalculator;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC03Test {
            @Test void quotesText() {
                ShippingCalculator shipping = new ShippingCalculator();
                assertEquals("4.90", shipping.quote(Money.of("10.00")));
                assertEquals("0.00", shipping.quote(Money.of("60.00")));
            }
        }
    """,
)

add(
    id="C04",
    label="OBSOLETE_TEST",
    change_type="MOVE_CLASS",
    title="Carte cadeau dans le modèle",
    commit="Déplace la carte cadeau vers le modèle",
    difficulty="EASY",
    after=[
        M(
            "src/main/java/com/shopcart/pricing/GiftCard.java",
            "src/main/java/com/shopcart/model/GiftCard.java",
            "package com.shopcart.pricing;",
            "package com.shopcart.model;",
        )
    ],
    fix=[
        R(
            "src/test/java/com/shopcart/pricing/GiftCardTest.java",
            "import com.shopcart.model.Money;",
            "import com.shopcart.model.GiftCard;\nimport com.shopcart.model.Money;",
        )
    ],
    sentinels=[
        [
            R(
                "src/main/java/com/shopcart/model/GiftCard.java",
                "        if (value.compareTo(merchandise) > 0) {\n"
                "            return merchandise;\n"
                "        }\n"
                "        return value;",
                "        return Money.zero();",
            )
        ],
        [R("src/main/java/com/shopcart/model/GiftCard.java", "this.value = value;", 'this.value = Money.of("1.00");')],
    ],
    oracle_body="""
        import com.shopcart.model.GiftCard;
        import com.shopcart.model.Money;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC04Test {
            @Test void keepsCodeAndValue() {
                GiftCard card = new GiftCard("GIFT10", Money.of("10.00"));
                assertEquals("GIFT10", card.code());
                assertEquals(Money.of("4.00"), card.appliedTo(Money.of("4.00")));
            }
        }
    """,
)

add(
    id="C05",
    label="OBSOLETE_TEST",
    change_type="CHANGE_EXCEPTION_TYPE",
    title="Exception de rupture renommée",
    commit="Renomme l'exception levée quand le stock manque",
    difficulty="MEDIUM",
    after=[
        M(
            "src/main/java/com/shopcart/inventory/InsufficientStockException.java",
            "src/main/java/com/shopcart/inventory/StockShortageException.java",
            "InsufficientStockException",
            "StockShortageException",
        ),
        R("src/main/java/com/shopcart/inventory/Inventory.java", "InsufficientStockException", "StockShortageException"),
    ],
    fix=[
        R("src/test/java/com/shopcart/inventory/InventoryTest.java", "InsufficientStockException", "StockShortageException", -1),
        R("src/test/java/com/shopcart/checkout/CheckoutServiceTest.java", "InsufficientStockException", "StockShortageException", -1),
    ],
    sentinels=[
        [R("src/main/java/com/shopcart/inventory/StockShortageException.java", '"stock insuffisant pour " + sku', '"vide"')],
        [R("src/main/java/com/shopcart/inventory/StockShortageException.java", "return available;", "return 0;")],
    ],
    oracle_body="""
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
    """,
)

add(
    id="C06",
    label="OBSOLETE_TEST",
    change_type="BUSINESS_RULE_CHANGE",
    title="Nouveau seuil de port offert",
    commit="Le port offert commence à 80 euros",
    difficulty="MEDIUM",
    after=[R("src/main/java/com/shopcart/shipping/ShippingCalculator.java", 'THRESHOLD = "50.00"', 'THRESHOLD = "80.00"')],
    fix=[
        R('src/test/java/com/shopcart/shipping/ShippingCalculatorTest.java', 'assertEquals(Money.zero(), shipping.quote(Money.of("60.00")));', 'assertEquals(Money.of("4.90"), shipping.quote(Money.of("60.00")));'),
        R('src/test/java/com/shopcart/checkout/CheckoutServiceTest.java', 'assertEquals(Money.of("72.00"), order.total());', 'assertEquals(Money.of("76.90"), order.total());', 2),
    ],
    sentinels=[
        [R("src/main/java/com/shopcart/shipping/ShippingCalculator.java", 'THRESHOLD = "80.00"', 'THRESHOLD = "0.00"')],
        [R("src/main/java/com/shopcart/shipping/ShippingCalculator.java", 'THRESHOLD = "80.00"', 'THRESHOLD = "1000.00"')],
    ],
    oracle_body="""
        import com.shopcart.model.Money;
        import com.shopcart.shipping.ShippingCalculator;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC06Test {
            @Test void sixtyPaysAndHundredIsFree() {
                ShippingCalculator shipping = new ShippingCalculator();
                assertEquals(Money.of("4.90"), shipping.quote(Money.of("60.00")));
                assertEquals(Money.zero(), shipping.quote(Money.of("100.00")));
            }
        }
    """,
)

add(
    id="C07",
    label="OBSOLETE_TEST",
    change_type="ROUNDING_POLICY_CHANGE",
    title="Arrondi commercial half up",
    commit="Les montants s'arrondissent désormais half up",
    difficulty="MEDIUM",
    after=[R("src/main/java/com/shopcart/model/Money.java", "RoundingMode.HALF_EVEN", "RoundingMode.HALF_UP")],
    fix=[
        R('src/test/java/com/shopcart/model/MoneyTest.java', 'assertEquals(Money.of("1.00"), Money.of("1.005"));', 'assertEquals(Money.of("1.01"), Money.of("1.005"));'),
        R('src/test/java/com/shopcart/model/MoneyTest.java', 'assertEquals(Money.of("0.12"), Money.of("1.25").percent(10));', 'assertEquals(Money.of("0.13"), Money.of("1.25").percent(10));'),
    ],
    sentinels=[
        [R("src/main/java/com/shopcart/model/Money.java", "RoundingMode.HALF_UP", "RoundingMode.FLOOR")],
        [R("src/main/java/com/shopcart/model/Money.java", "RoundingMode.HALF_UP", "RoundingMode.DOWN")],
    ],
    oracle_body="""
        import com.shopcart.model.Money;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC07Test {
            @Test void tieRoundsAwayFromZero() {
                assertEquals(Money.of("1.01"), Money.of("1.005"));
                assertEquals(Money.of("0.13"), Money.of("1.25").percent(10));
            }
        }
    """,
)

add(
    id="C08",
    label="OBSOLETE_TEST",
    change_type="MESSAGE_FORMAT_CHANGE",
    title="Message de rupture reformulé",
    commit="Le message de rupture de stock change de forme",
    difficulty="EASY",
    after=[
        R(
            "src/main/java/com/shopcart/inventory/InsufficientStockException.java",
            '"stock insuffisant pour " + sku',
            '"rupture de stock : " + sku',
        )
    ],
    fix=[
        R(
            "src/test/java/com/shopcart/inventory/InventoryTest.java",
            '"stock insuffisant pour BOOK"',
            '"rupture de stock : BOOK"',
        )
    ],
    sentinels=[
        [R("src/main/java/com/shopcart/inventory/InsufficientStockException.java", '"rupture de stock : " + sku', '"vide"')],
        [R("src/main/java/com/shopcart/inventory/InsufficientStockException.java", '"rupture de stock : " + sku', '"stock insuffisant pour " + sku')],
    ],
    oracle_body="""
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
    """,
)

add(
    id="C09",
    label="OBSOLETE_TEST",
    change_type="ENUM_STATE_ADDED",
    title="Commande retournée",
    commit="Une commande payée peut passer à l'état retourné",
    difficulty="MEDIUM",
    after=[
        R(
            "src/main/java/com/shopcart/checkout/OrderStatus.java",
            "    SHIPPED,\n    CANCELLED;",
            "    SHIPPED,\n    CANCELLED,\n    RETURNED;",
        ),
        R(
            "src/main/java/com/shopcart/checkout/OrderStatus.java",
            "case PAID -> next == SHIPPED;",
            "case PAID -> next == SHIPPED || next == RETURNED;",
        ),
        R(
            "src/main/java/com/shopcart/checkout/OrderStatus.java",
            "case SHIPPED, CANCELLED -> false;",
            "case SHIPPED, CANCELLED, RETURNED -> false;",
        ),
    ],
    fix=[
        R(
            "src/test/java/com/shopcart/checkout/OrderTest.java",
            'assertEquals("PLACED", OrderStatus.PLACED.code());\n        assertEquals(4, OrderStatus.values().length);',
            'assertEquals("PLACED", OrderStatus.PLACED.code());\n        assertEquals(5, OrderStatus.values().length);\n        assertEquals(true, OrderStatus.PAID.canTransitionTo(OrderStatus.RETURNED));\n        assertEquals("RETURNED", OrderStatus.RETURNED.code());',
        )
    ],
    sentinels=[
        [R("src/main/java/com/shopcart/checkout/OrderStatus.java", "case PAID -> next == SHIPPED || next == RETURNED;", "case PAID -> next == SHIPPED;")],
        [R("src/main/java/com/shopcart/checkout/OrderStatus.java", "return name();", 'return this == RETURNED ? "RET" : name();')],
    ],
    oracle_body="""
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
    """,
)

add(
    id="C10",
    label="OBSOLETE_TEST",
    change_type="CONSTRUCTOR_TO_BUILDER",
    title="Carte cadeau construite par builder",
    commit="La carte cadeau s'instancie par un builder",
    difficulty="HARD",
    after=[
        W(
            "src/main/java/com/shopcart/pricing/GiftCard.java",
            """
            package com.shopcart.pricing;

            import com.shopcart.model.Money;

            public final class GiftCard {
                private final String code;
                private final Money value;

                private GiftCard(String code, Money value) {
                    if (code == null || code.isBlank()) {
                        throw new IllegalArgumentException("code vide");
                    }
                    if (value == null || value.isZero() || value.isNegative()) {
                        throw new IllegalArgumentException("valeur invalide");
                    }
                    this.code = code.trim();
                    this.value = value;
                }

                public static Builder builder() {
                    return new Builder();
                }

                public String code() {
                    return code;
                }

                public Money value() {
                    return value;
                }

                public Money appliedTo(Money merchandise) {
                    if (merchandise == null) {
                        throw new IllegalArgumentException("marchandise nulle");
                    }
                    if (value.compareTo(merchandise) > 0) {
                        return merchandise;
                    }
                    return value;
                }

                public static final class Builder {
                    private String code;
                    private Money value;

                    public Builder code(String code) {
                        this.code = code;
                        return this;
                    }

                    public Builder value(Money value) {
                        this.value = value;
                        return this;
                    }

                    public GiftCard build() {
                        return new GiftCard(code, value);
                    }
                }
            }
            """,
        )
    ],
    fix=[
        R(
            "src/test/java/com/shopcart/pricing/GiftCardTest.java",
            'new GiftCard("GIFT10", Money.of("10.00"))',
            'GiftCard.builder().code("GIFT10").value(Money.of("10.00")).build()',
            2,
        ),
        R(
            "src/test/java/com/shopcart/pricing/GiftCardTest.java",
            'new GiftCard("GIFT", Money.zero())',
            'GiftCard.builder().code("GIFT").value(Money.zero()).build()',
        ),
    ],
    sentinels=[
        [R("src/main/java/com/shopcart/pricing/GiftCard.java", "return new GiftCard(code, value);", 'return new GiftCard(code, Money.of("1.00"));')],
        [R("src/main/java/com/shopcart/pricing/GiftCard.java", "return code;", 'return "X";')],
    ],
    oracle_body="""
        import com.shopcart.model.Money;
        import com.shopcart.pricing.GiftCard;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC10Test {
            @Test void builderKeepsTheValue() {
                GiftCard card = GiftCard.builder().code("GIFT10").value(Money.of("10.00")).build();
                assertEquals("GIFT10", card.code());
                assertEquals(Money.of("10.00"), card.value());
            }
        }
    """,
)


def _load_rest() -> None:
    import importlib.util

    path = Path(__file__).with_name("case_defs_b.py")
    spec = importlib.util.spec_from_file_location("case_defs_b", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    module.register(add, R, W)


_load_rest()
