"""Cas C11 à C32. Enregistrés par build_cases._load_rest."""


def register(add, R, W) -> None:
    add(
        id="C11",
        label="REAL_BUG",
        change_type="OFF_BY_ONE",
        title="Offre deux pour un trop généreuse",
        commit="Le calcul des articles offerts change de pas",
        difficulty="MEDIUM",
        revert=True,
        after=[R("src/main/java/com/shopcart/pricing/BuyXGetY.java", "return (quantity / group) * free;", "return (quantity / buy) * free;")],
        oracle_body=_offer("OracleC11Test", "assertEquals(1, new BuyXGetY(\"BOOK\", 2, 1).freeUnits(4));"),
    )
    add(
        id="C12",
        label="REAL_BUG",
        change_type="WRONG_OPERATOR",
        title="Signe de la remise en pourcentage",
        commit="A quick fix for the percent sign",
        misleading=True,
        difficulty="MEDIUM",
        revert=True,
        after=[
            R(
                "src/main/java/com/shopcart/pricing/PricingService.java",
                "afterPercent = afterOffer.minus(percent.discount(afterOffer));",
                "afterPercent = afterOffer.plus(percent.discount(afterOffer));",
            )
        ],
        oracle_body=_pricing("OracleC12Test", 'assertEquals(Money.of("9.00"), pricing.merchandiseTotal(cart, ten, null, null));'),
        disagreement="B proposait MIXED. Retenu REAL_BUG : le test percentOffTen attend encore 9,00.",
    )
    add(
        id="C13",
        label="REAL_BUG",
        change_type="BOUNDARY_CONDITION",
        title="Seuil de port inclus par erreur",
        commit="Compare le seuil de port avec une borne large",
        difficulty="EASY",
        revert=True,
        after=[
            R(
                "src/main/java/com/shopcart/shipping/ShippingCalculator.java",
                "if (merchandise.compareTo(Money.of(THRESHOLD)) > 0) {",
                "if (merchandise.compareTo(Money.of(THRESHOLD)) >= 0) {",
            )
        ],
        oracle_body=_ship("OracleC13Test", 'assertEquals(Money.of("4.90"), shipping.quote(Money.of("50.00")));'),
    )
    add(
        id="C14",
        label="REAL_BUG",
        change_type="MISSING_NULL_CHECK",
        title="Ajout sans contrôle de null",
        commit="Retire le contrôle d'un produit absent",
        difficulty="EASY",
        after=[
            R(
                "src/main/java/com/shopcart/model/Cart.java",
                """        if (product == null) {
            throw new IllegalArgumentException("produit null");
        }
""",
                "",
            )
        ],
        fix=[
            R(
                "src/main/java/com/shopcart/model/Cart.java",
                "    public void add(Product product, int quantity) {\n        if (quantity <= 0) {",
                "    public void add(Product product, int quantity) {\n"
                "        if (product == null) {\n"
                '            throw new IllegalArgumentException("produit null");\n'
                "        }\n"
                "        if (quantity <= 0) {",
            )
        ],
        oracle_body="""
        import com.shopcart.model.Cart;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertThrows;
        public class OracleC14Test {
            @Test void rejectsNull() {
                assertThrows(IllegalArgumentException.class, () -> new Cart().add(null, 1));
            }
        }
        """,
    )
    add(
        id="C15",
        label="REAL_BUG",
        change_type="ROUNDING_ERROR",
        title="Pourcentage gonflé d'un centime",
        commit="Le pourcentage ajoute un centime de trop",
        difficulty="HARD",
        revert=True,
        after=[
            R(
                "src/main/java/com/shopcart/model/Money.java",
                "return new Money(amount.multiply(rate));",
                'return new Money(amount.multiply(rate).add(new BigDecimal("0.01")));',
            )
        ],
        oracle_body="""
        import com.shopcart.model.Money;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC15Test {
            @Test void tenPercentOfTen() {
                assertEquals(Money.of("1.00"), Money.of("10.00").percent(10));
            }
        }
        """,
    )
    add(
        id="C16",
        label="REAL_BUG",
        change_type="DISCOUNT_ORDER",
        title="Taxe calculée avant la remise",
        commit="L'assiette de taxe ignore la remise",
        difficulty="MEDIUM",
        revert=True,
        after=[
            R(
                "src/main/java/com/shopcart/tax/TaxCalculator.java",
                ".multiply(discountedMerchandise.amount())",
                ".multiply(subtotal.amount())",
            )
        ],
        oracle_body=_tax("OracleC16Test"),
    )
    add(
        id="C17",
        label="REAL_BUG",
        change_type="LOST_STATE_UPDATE",
        title="Réservation sans décrément",
        commit="La réservation ne met plus à jour le stock",
        difficulty="HARD",
        after=[R("src/main/java/com/shopcart/inventory/Inventory.java", "        onHand.put(sku, stock - quantity);\n", "")],
        fix=[
            R(
                "src/main/java/com/shopcart/inventory/Inventory.java",
                "        reserved.put(sku, reserved(sku) + quantity);",
                "        onHand.put(sku, stock - quantity);\n        reserved.put(sku, reserved(sku) + quantity);",
            )
        ],
        oracle_body="""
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
        """,
    )
    add(
        id="C18",
        label="MIXED",
        change_type="WRONG_OPERATOR",
        title="Remise et plafond",
        commit="There is a bug in the discount sign",
        misleading=True,
        difficulty="HARD",
        after=[
            R(
                "src/main/java/com/shopcart/pricing/PricingService.java",
                "afterPercent = afterOffer.minus(percent.discount(afterOffer));",
                "afterPercent = afterOffer.plus(percent.discount(afterOffer));",
            ),
            R(
                "src/test/java/com/shopcart/pricing/PricingServiceTest.java",
                'assertEquals(Money.of("9.00"), pricing.merchandiseTotal(cart, ten, null, null));',
                'assertEquals(Money.of("11.00"), pricing.merchandiseTotal(cart, ten, null, null));',
            ),
        ],
        fix=[
            R(
                "src/main/java/com/shopcart/pricing/PricingService.java",
                "afterPercent = afterOffer.plus(percent.discount(afterOffer));",
                "afterPercent = afterOffer.minus(percent.discount(afterOffer));",
            ),
            R(
                "src/test/java/com/shopcart/pricing/PricingServiceTest.java",
                'assertEquals(Money.of("11.00"), pricing.merchandiseTotal(cart, ten, null, null));',
                'assertEquals(Money.of("9.00"), pricing.merchandiseTotal(cart, ten, null, null));',
            ),
        ],
        oracle_body=_pricing("OracleC18Test", 'assertEquals(Money.of("9.00"), pricing.merchandiseTotal(cart, ten, null, null));'),
        disagreement="B proposait OBSOLETE_TEST. Retenu MIXED : le test du plafond attend encore 50.",
    )
    add(
        id="C19",
        label="OBSOLETE_TEST",
        change_type="BUSINESS_RULE_CHANGE",
        title="Plafond de remise abaissé",
        commit="Le plafond de remise passe à 40 pour cent",
        difficulty="MEDIUM",
        after=[R("src/main/java/com/shopcart/pricing/PricingService.java", "CAP_PERCENT = 50", "CAP_PERCENT = 40")],
        fix=[
            R(
                "src/test/java/com/shopcart/pricing/PricingServiceTest.java",
                """    void capAtFiftyPercent() {
        Cart cart = cart(ProductTest.book(), 10);
        PercentDiscount eighty = new PercentDiscount(80, Money.zero());
        assertEquals(Money.of("50.00"), pricing.merchandiseTotal(cart, eighty, null, null));
    }""",
                """    void capAtFiftyPercent() {
        Cart cart = cart(ProductTest.book(), 10);
        PercentDiscount eighty = new PercentDiscount(80, Money.zero());
        assertEquals(Money.of("60.00"), pricing.merchandiseTotal(cart, eighty, null, null));
    }""",
            )
        ],
        sentinels=[
            [R("src/main/java/com/shopcart/pricing/PricingService.java", "CAP_PERCENT = 40", "CAP_PERCENT = 0")],
            [R("src/main/java/com/shopcart/pricing/PricingService.java", "CAP_PERCENT = 40", "CAP_PERCENT = 90")],
        ],
        oracle_body=_pricing("OracleC19Test", 'PercentDiscount eighty = new PercentDiscount(80, Money.zero());\n        assertEquals(Money.of("6.00"), pricing.merchandiseTotal(cart, eighty, null, null));'),
    )
    add(
        id="C20",
        label="OBSOLETE_TEST",
        change_type="MESSAGE_FORMAT_CHANGE",
        title="En-tête de reçu",
        commit="L'en-tête du reçu devient TICKET",
        difficulty="EASY",
        after=[R("src/main/java/com/shopcart/checkout/Receipt.java", '"RECU "', '"TICKET "')],
        fix=[R("src/test/java/com/shopcart/checkout/CheckoutServiceTest.java", 'text.startsWith("RECU ORD-")', 'text.startsWith("TICKET ORD-")')],
        sentinels=[
            [R("src/main/java/com/shopcart/checkout/Receipt.java", '"TICKET "', '"X "')],
            [R("src/main/java/com/shopcart/checkout/Receipt.java", '"TICKET "', '"RECU "')],
        ],
        oracle_body="""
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
        """,
    )
    add(
        id="C21",
        label="REAL_BUG",
        change_type="SWALLOWED_EXCEPTION",
        title="Rupture de stock avalée",
        commit="La commande continue quand le stock manque",
        difficulty="MEDIUM",
        revert=True,
        after=[
            R(
                "src/main/java/com/shopcart/checkout/CheckoutService.java",
                "            lastHolds.add(inventory.reserve(item.product().sku(), item.quantity()));",
                """            try {
                lastHolds.add(inventory.reserve(item.product().sku(), item.quantity()));
            } catch (com.shopcart.inventory.InsufficientStockException ignored) {
                // la rupture est avalée
            }""",
            )
        ],
        oracle_body="""
        import com.shopcart.checkout.CheckoutService;
        import com.shopcart.inventory.InsufficientStockException;
        import com.shopcart.inventory.Inventory;
        import com.shopcart.model.Cart;
        import com.shopcart.model.Category;
        import com.shopcart.model.Money;
        import com.shopcart.model.Product;
        import com.shopcart.pricing.PricingService;
        import com.shopcart.shipping.ShippingCalculator;
        import com.shopcart.tax.TaxCalculator;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertThrows;
        public class OracleC21Test {
            @Test void propagates() {
                CheckoutService checkout = new CheckoutService(new PricingService(), new TaxCalculator(), new ShippingCalculator());
                Cart cart = new Cart();
                cart.add(new Product("RICE", "Riz", Category.FOOD, Money.of("10.00")), 1);
                assertThrows(InsufficientStockException.class, () -> checkout.place(cart, new Inventory(), "1 rue du Test", null, null, null));
            }
        }
        """,
    )
    add(
        id="C22",
        label="REAL_BUG",
        change_type="WRONG_FIELD",
        title="Port calculé sur la taxe",
        commit="Le port est calculé sur la taxe au lieu du net",
        difficulty="MEDIUM",
        revert=True,
        after=[R("src/main/java/com/shopcart/checkout/CheckoutService.java", "shipping.quote(net)", "shipping.quote(tax)")],
        oracle_body=_checkout_total("OracleC22Test", "72.00"),
    )
    add(
        id="C23",
        label="MIXED",
        change_type="BOUNDARY_CONDITION",
        title="Seuil de port et test aligné",
        commit="This looks like an obsolete boundary",
        misleading=True,
        difficulty="HARD",
        after=[
            R(
                "src/main/java/com/shopcart/shipping/ShippingCalculator.java",
                "if (merchandise.compareTo(Money.of(THRESHOLD)) > 0) {",
                "if (merchandise.compareTo(Money.of(THRESHOLD)) >= 0) {",
            ),
            R(
                "src/test/java/com/shopcart/shipping/ShippingCalculatorTest.java",
                """    void exactThresholdStillPays() {
        assertEquals(Money.of("4.90"), shipping.quote(Money.of("50.00")));
    }""",
                """    void exactThresholdStillPays() {
        assertEquals(Money.zero(), shipping.quote(Money.of("50.00")));
    }""",
            ),
        ],
        fix=[
            R(
                "src/main/java/com/shopcart/shipping/ShippingCalculator.java",
                "if (merchandise.compareTo(Money.of(THRESHOLD)) >= 0) {",
                "if (merchandise.compareTo(Money.of(THRESHOLD)) > 0) {",
            ),
            R(
                "src/test/java/com/shopcart/shipping/ShippingCalculatorTest.java",
                """    void exactThresholdStillPays() {
        assertEquals(Money.zero(), shipping.quote(Money.of("50.00")));
    }""",
                """    void exactThresholdStillPays() {
        assertEquals(Money.of("4.90"), shipping.quote(Money.of("50.00")));
    }""",
            ),
        ],
        oracle_body=_ship("OracleC23Test", 'assertEquals(Money.of("4.90"), shipping.quote(Money.of("50.00")));'),
    )
    add(
        id="C24",
        label="MIXED",
        change_type="ROUNDING_POLICY_CHANGE",
        title="Arrondi et attente du test",
        commit="L'arrondi half up et une attente déjà modifiée",
        difficulty="HARD",
        after=[
            R("src/main/java/com/shopcart/model/Money.java", "RoundingMode.HALF_EVEN", "RoundingMode.HALF_UP"),
            R(
                "src/test/java/com/shopcart/model/MoneyTest.java",
                'assertEquals(Money.of("1.00"), Money.of("1.005"));',
                'assertEquals(Money.of("1.01"), Money.of("1.005"));',
            ),
        ],
        fix=[
            R("src/main/java/com/shopcart/model/Money.java", "RoundingMode.HALF_UP", "RoundingMode.HALF_EVEN"),
            R(
                "src/test/java/com/shopcart/model/MoneyTest.java",
                'assertEquals(Money.of("1.01"), Money.of("1.005"));',
                'assertEquals(Money.of("1.00"), Money.of("1.005"));',
            ),
        ],
        oracle_body="""
        import com.shopcart.model.Money;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC24Test {
            @Test void keepsTheEvenDigit() {
                assertEquals(Money.of("1.00"), Money.of("1.005"));
            }
        }
        """,
    )
    add(
        id="C25",
        label="OBSOLETE_TEST",
        change_type="BUSINESS_RULE_CHANGE",
        title="Taux alimentaire relevé",
        commit="Le taux alimentaire passe à 6 pour cent",
        difficulty="HARD",
        after=[
            R(
                "src/main/java/com/shopcart/tax/TaxCalculator.java",
                "case FOOD, BOOKS -> 550;",
                "case FOOD -> 600;\n            case BOOKS -> 550;",
            )
        ],
        fix=[
            R("src/test/java/com/shopcart/tax/TaxCalculatorTest.java", "assertEquals(550, taxes.rateBasisPoints(Category.FOOD));", "assertEquals(600, taxes.rateBasisPoints(Category.FOOD));"),
            R(
                "src/test/java/com/shopcart/tax/TaxCalculatorTest.java",
                'assertEquals(Money.of("0.55"), taxes.taxOn(Money.of("10.00"), Category.FOOD));',
                'assertEquals(Money.of("0.60"), taxes.taxOn(Money.of("10.00"), Category.FOOD));',
            ),
            R(
                "src/test/java/com/shopcart/tax/TaxCalculatorTest.java",
                'assertEquals(Money.of("0.50"), taxes.taxAfterDiscount(cart, Money.of("9.00")));',
                'assertEquals(Money.of("0.54"), taxes.taxAfterDiscount(cart, Money.of("9.00")));',
            ),
            R('src/test/java/com/shopcart/checkout/CheckoutServiceTest.java', 'assertEquals(Money.of("15.45"), order.total());', 'assertEquals(Money.of("15.50"), order.total());'),
            R('src/test/java/com/shopcart/checkout/CheckoutServiceTest.java', 'assertEquals(Money.of("14.40"), order.total());', 'assertEquals(Money.of("14.44"), order.total());'),
        ],
        sentinels=[
            [R("src/main/java/com/shopcart/tax/TaxCalculator.java", "case FOOD -> 600;", "case FOOD -> 0;")],
            [R("src/main/java/com/shopcart/tax/TaxCalculator.java", "case FOOD -> 600;", "case FOOD -> 550;")],
        ],
        oracle_body="""
        import com.shopcart.model.Category;
        import com.shopcart.model.Money;
        import com.shopcart.tax.TaxCalculator;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC25Test {
            @Test void foodIsSixPercent() {
                TaxCalculator taxes = new TaxCalculator();
                assertEquals(600, taxes.rateBasisPoints(Category.FOOD));
                assertEquals(Money.of("0.60"), taxes.taxOn(Money.of("10.00"), Category.FOOD));
            }
        }
        """,
    )
    add(
        id="C26",
        label="REAL_BUG",
        change_type="SHARED_STATE_MUTATION",
        title="Le panier modifie le prix catalogue",
        commit="L'ajout au panier réécrit le prix du produit",
        difficulty="HARD",
        revert=True,
        after=[
            R(
                "src/main/java/com/shopcart/model/Cart.java",
                "        lines.put(product.sku(), new CartItem(product, next));",
                "        lines.put(product.sku(), new CartItem(product, next));\n        product.setUnitPrice(product.unitPrice().percent(50));",
            )
        ],
        oracle_body="""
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
        """,
    )
    add(
        id="C27",
        label="MIXED",
        change_type="OFF_BY_ONE",
        title="Articles offerts et test déjà aligné",
        commit="Le pas de l'offre et une attente déjà changée",
        difficulty="HARD",
        after=[
            R("src/main/java/com/shopcart/pricing/BuyXGetY.java", "return (quantity / group) * free;", "return (quantity / buy) * free;"),
            R(
                "src/test/java/com/shopcart/pricing/PricingServiceTest.java",
                "assertEquals(1, offer.freeUnits(4));",
                "assertEquals(2, offer.freeUnits(4));",
            ),
        ],
        fix=[
            R("src/main/java/com/shopcart/pricing/BuyXGetY.java", "return (quantity / buy) * free;", "return (quantity / group) * free;"),
            R(
                "src/test/java/com/shopcart/pricing/PricingServiceTest.java",
                "assertEquals(2, offer.freeUnits(4));",
                "assertEquals(1, offer.freeUnits(4));",
            ),
        ],
        oracle_body=_offer("OracleC27Test", "assertEquals(1, new BuyXGetY(\"BOOK\", 2, 1).freeUnits(4));"),
    )
    add(
        id="C28",
        label="OBSOLETE_TEST",
        change_type="MESSAGE_FORMAT_CHANGE",
        title="Code d'état en minuscules",
        commit="Le code d'état est écrit en minuscules",
        difficulty="EASY",
        after=[R("src/main/java/com/shopcart/checkout/OrderStatus.java", "return name();", "return name().toLowerCase();")],
        fix=[R('src/test/java/com/shopcart/checkout/OrderTest.java', 'assertEquals("PLACED", OrderStatus.PLACED.code());', 'assertEquals("placed", OrderStatus.PLACED.code());')],
        sentinels=[
            [R("src/main/java/com/shopcart/checkout/OrderStatus.java", "return name().toLowerCase();", "return name();")],
            [R("src/main/java/com/shopcart/checkout/OrderStatus.java", "return name().toLowerCase();", 'return "x";')],
        ],
        oracle_body="""
        import com.shopcart.checkout.OrderStatus;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC28Test {
            @Test void lowerCode() {
                assertEquals("placed", OrderStatus.PLACED.code());
            }
        }
        """,
    )
    add(
        id="C29",
        label="REAL_BUG",
        change_type="REFACTOR_WITH_REGRESSION",
        title="Plafond de remise oublié",
        commit="Le plafond de remise n'est plus appliqué",
        difficulty="MEDIUM",
        revert=True,
        after=[
            R(
                "src/main/java/com/shopcart/pricing/PricingService.java",
                """        if (discount.compareTo(cap) > 0) {
            return subtotal.minus(cap);
        }
        return afterPromo;""",
                "        return afterPromo;",
            )
        ],
        oracle_body=_pricing(
            "OracleC29Test",
            'PercentDiscount eighty = new PercentDiscount(80, Money.zero());\n        assertEquals(Money.of("5.00"), pricing.merchandiseTotal(cart, eighty, null, null));',
        ),
    )
    add(
        id="C30",
        label="REAL_BUG",
        change_type="OFF_BY_ONE",
        title="Groupe d'offre décalé",
        commit="Le groupe d'offre démarre un article trop tard",
        difficulty="MEDIUM",
        revert=True,
        after=[
            R(
                "src/main/java/com/shopcart/pricing/BuyXGetY.java",
                "return (quantity / group) * free;",
                "return ((quantity - 1) / group) * free;",
            )
        ],
        oracle_body=_offer("OracleC30Test", "assertEquals(1, new BuyXGetY(\"BOOK\", 2, 1).freeUnits(3));"),
    )
    add(
        id="C31",
        label="REAL_BUG",
        change_type="WRONG_OPERATOR",
        title="Taxe électronique divisée",
        commit="La taxe électronique est divisée par dix",
        difficulty="MEDIUM",
        revert=True,
        after=[
            R(
                "src/main/java/com/shopcart/tax/TaxCalculator.java",
                "return Money.of(net.amount().multiply(rate).setScale(8, RoundingMode.HALF_EVEN).toPlainString());",
                """if (category == Category.ELECTRONICS) {
            return Money.of(net.amount().multiply(rate).divide(BigDecimal.TEN, 8, RoundingMode.HALF_EVEN).toPlainString());
        }
        return Money.of(net.amount().multiply(rate).setScale(8, RoundingMode.HALF_EVEN).toPlainString());""",
            )
        ],
        oracle_body="""
        import com.shopcart.model.Category;
        import com.shopcart.model.Money;
        import com.shopcart.tax.TaxCalculator;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class OracleC31Test {
            @Test void electronicsStayAtTwenty() {
                assertEquals(Money.of("2.00"), new TaxCalculator().taxOn(Money.of("10.00"), Category.ELECTRONICS));
            }
        }
        """,
    )
    add(
        id="C32",
        label="MIXED",
        change_type="WRONG_FIELD",
        title="Port et total déjà ajusté",
        commit="Le port suit la taxe et un total a déjà été aligné",
        difficulty="HARD",
        after=[
            R("src/main/java/com/shopcart/checkout/CheckoutService.java", "shipping.quote(net)", "shipping.quote(tax)"),
            R(
                "src/test/java/com/shopcart/checkout/CheckoutServiceTest.java",
                """    void largeOrderHasFreeShipping() {
        Cart cart = new Cart();
        cart.add(ProductTest.radio(), 2);
        Order order = service().place(cart, inventory(5), "1 rue du Test", null, null, null);
        assertEquals(Money.of("72.00"), order.total());
    }""",
                """    void largeOrderHasFreeShipping() {
        Cart cart = new Cart();
        cart.add(ProductTest.radio(), 2);
        Order order = service().place(cart, inventory(5), "1 rue du Test", null, null, null);
        assertEquals(Money.of("76.90"), order.total());
    }""",
            ),
        ],
        fix=[
            R("src/main/java/com/shopcart/checkout/CheckoutService.java", "shipping.quote(tax)", "shipping.quote(net)"),
            R(
                "src/test/java/com/shopcart/checkout/CheckoutServiceTest.java",
                """    void largeOrderHasFreeShipping() {
        Cart cart = new Cart();
        cart.add(ProductTest.radio(), 2);
        Order order = service().place(cart, inventory(5), "1 rue du Test", null, null, null);
        assertEquals(Money.of("76.90"), order.total());
    }""",
                """    void largeOrderHasFreeShipping() {
        Cart cart = new Cart();
        cart.add(ProductTest.radio(), 2);
        Order order = service().place(cart, inventory(5), "1 rue du Test", null, null, null);
        assertEquals(Money.of("72.00"), order.total());
    }""",
            ),
        ],
        oracle_body=_checkout_total("OracleC32Test", "72.00"),
    )


def _offer(name: str, assertion: str) -> str:
    return f"""
        import com.shopcart.pricing.BuyXGetY;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class {name} {{
            @Test void holds() {{
                {assertion}
            }}
        }}
    """


def _pricing(name: str, assertion: str) -> str:
    return f"""
        import com.shopcart.model.Cart;
        import com.shopcart.model.Category;
        import com.shopcart.model.Money;
        import com.shopcart.model.Product;
        import com.shopcart.pricing.PercentDiscount;
        import com.shopcart.pricing.PricingService;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class {name} {{
            @Test void holds() {{
                Cart cart = new Cart();
                cart.add(new Product("BOOK", "Livre", Category.BOOKS, Money.of("10.00")), 1);
                PricingService pricing = new PricingService();
                PercentDiscount ten = new PercentDiscount(10, Money.zero());
                {assertion}
            }}
        }}
    """


def _ship(name: str, assertion: str) -> str:
    return f"""
        import com.shopcart.model.Money;
        import com.shopcart.shipping.ShippingCalculator;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class {name} {{
            @Test void holds() {{
                ShippingCalculator shipping = new ShippingCalculator();
                {assertion}
            }}
        }}
    """


def _tax(name: str) -> str:
    return f"""
        import com.shopcart.model.Cart;
        import com.shopcart.model.Category;
        import com.shopcart.model.Money;
        import com.shopcart.model.Product;
        import com.shopcart.tax.TaxCalculator;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class {name} {{
            @Test void holds() {{
                Cart cart = new Cart();
                cart.add(new Product("RICE", "Riz", Category.FOOD, Money.of("10.00")), 1);
                assertEquals(Money.of("0.50"), new TaxCalculator().taxAfterDiscount(cart, Money.of("9.00")));
            }}
        }}
    """


def _checkout_total(name: str, total: str) -> str:
    return f"""
        import com.shopcart.checkout.CheckoutService;
        import com.shopcart.inventory.Inventory;
        import com.shopcart.model.Cart;
        import com.shopcart.model.Category;
        import com.shopcart.model.Money;
        import com.shopcart.model.Product;
        import com.shopcart.pricing.PricingService;
        import com.shopcart.shipping.ShippingCalculator;
        import com.shopcart.tax.TaxCalculator;
        import org.junit.jupiter.api.Test;
        import static org.junit.jupiter.api.Assertions.assertEquals;
        public class {name} {{
            @Test void holds() {{
                Cart cart = new Cart();
                cart.add(new Product("RADIO", "Radio", Category.ELECTRONICS, Money.of("30.00")), 2);
                Inventory inventory = new Inventory();
                inventory.receive("RADIO", 5);
                CheckoutService checkout = new CheckoutService(new PricingService(), new TaxCalculator(), new ShippingCalculator());
                assertEquals(Money.of("{total}"), checkout.place(cart, inventory, "1 rue du Test", null, null, null).total());
            }}
        }}
    """
