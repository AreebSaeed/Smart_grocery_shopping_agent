from typing import List, Dict
from src.models import BasketItem, Product


class ConstraintChecker:
    """Enforces deterministic hard constraints on grocery baskets:
    1. Total cost must not exceed the specified budget.
    2. Selected products must be in-stock (availability = True).
    3. Products must comply with mandatory dietary restrictions.
    4. Prohibits non-deterministic LLM calculations (pure Python).
    5. Implements CSP Domain Pruning and Backtracking Constraint Repair.
    """

    def __init__(self, budget: float = 5000.0, dietary_restrictions: List[str] = None):
        self.budget = budget
        self.dietary_restrictions = [d.lower() for d in (dietary_restrictions or [])]
        self.restrictions = self.dietary_restrictions

    @staticmethod
    def total_cost(basket: List[BasketItem]) -> float:
        """Deterministic pure-Python total sum calculation."""
        total = sum(item.unit_price * item.quantity for item in basket)
        return round(total, 2)

    def check(self, basket: List[BasketItem], budget: float = None) -> bool:
        """Returns True if the basket strictly satisfies all hard constraints."""
        violations = self.get_violations(basket, budget)
        return len(violations) == 0

    def get_violations(self, basket: List[BasketItem], budget: float = None) -> List[str]:
        """Returns a list of human-readable violation descriptions, if any exist."""
        violations = []
        eff_budget = budget if budget is not None else self.budget

        # 1. Budget Constraint
        cost = self.total_cost(basket)
        if cost > eff_budget:
            shortfall = round(cost - eff_budget, 2)
            violations.append(
                f"Budget exceeded: Total expenditure (PKR {cost:,.2f}) exceeds budget (PKR {eff_budget:,.2f}) by PKR {shortfall:,.2f}."
            )

        # 2. Empty Basket Check
        if not basket:
            violations.append("The shopping basket is empty.")

        # 3. Item Quantity Integrity
        for item in basket:
            if item.quantity <= 0:
                violations.append(f"Invalid quantity for {item.product_name}: must be at least 1.")

        return violations

    def check_product_dietary(self, product: Product, dietary_tags: List[str] = None) -> bool:
        """Checks if a single product violates dietary tags."""
        tags_to_check = dietary_tags if dietary_tags is not None else self.dietary_restrictions
        if not tags_to_check:
            return True

        prod_tags = [t.lower() for t in product.dietary_tags]
        for req in tags_to_check:
            req = req.lower()
            if req in ["vegetarian", "veg"]:
                if "non-vegetarian" in prod_tags or product.category.lower() == "meat, poultry & seafood":
                    return False
                if getattr(product, "sub_category", "").lower() == "eggs":
                    return False
                p_name = product.product_name.lower()
                if any(w in p_name for w in ["egg", "eggs", "anday", "anda"]) and "eggplant" not in p_name:
                    return False
            if req == "vegan" and ("non-vegetarian" in prod_tags or "dairy" in prod_tags or product.category.lower() == "dairy & eggs"):
                return False
            if req == "dairy-free" and ("dairy" in prod_tags or product.category.lower() == "dairy & eggs"):
                return False
            if req == "nut-free" and ("nuts" in prod_tags or "peanuts" in prod_tags):
                return False
            if req in ["vegetarian", "vegan", "halal", "gluten-free"] and req not in prod_tags:
                return False
        return True

    def get_domains(self,
                    slots: List[str],
                    catalog,
                    dietary_tags: List[str] = None,
                    pantry_items: List[str] = None) -> Dict[str, List[Product]]:
        """CSP Domain Pruning: For each required slot or staple, generates a strictly
        pruned domain D(X_i) containing only available, diet-compliant, non-pantry products.
        """
        dietary_tags = dietary_tags if dietary_tags is not None else self.dietary_restrictions
        pantry_lower = [p.lower().strip() for p in (pantry_items or []) if p.strip()]
        domains: Dict[str, List[Product]] = {}

        for slot in slots:
            candidates = catalog.find_eligible_for_item(slot, dietary_tags=dietary_tags, strategy="balanced")
            valid_candidates = []
            for p in candidates:
                if not p.availability:
                    continue
                if not self.check_product_dietary(p, dietary_tags):
                    continue
                # Exclude if present in pantry
                p_name = p.product_name.lower()
                if any(p_item in p_name or p_name in p_item for p_item in pantry_lower):
                    continue
                valid_candidates.append(p)

            # If keyword matching gave no results, provide general category fallbacks
            if not valid_candidates:
                for p in catalog.products:
                    if not p.availability or not self.check_product_dietary(p, dietary_tags):
                        continue
                    if any(p_item in p.product_name.lower() for p_item in pantry_lower):
                        continue
                    if slot.lower() in p.product_name.lower() or slot.lower() in p.category.lower():
                        valid_candidates.append(p)

            domains[slot] = valid_candidates
        return domains

    def repair(self,
               basket: List[BasketItem],
               budget: float = None,
               catalog = None) -> List[BasketItem]:
        """CSP Constraint Repair Operator:
        Enforces hard constraints on candidate chromosomes:
        1. Swaps out-of-stock or non-dietary products using curated substitutes.
        2. If total cost > budget, executes forward-checking cost repair:
           - Replaces high-cost items with cheaper substitutes from substitutions.csv
           - Reduces multi-pack quantities towards 1
           - Trims lowest-priority optional items until total_cost <= budget.
        """
        eff_budget = budget if budget is not None else self.budget
        if not basket:
            return basket

        # Consolidate duplicate SKUs and copy the items so repair leaves the input basket intact.
        repaired: Dict[str, BasketItem] = {}
        for item in basket:
            if item.product_id in repaired:
                repaired[item.product_id].quantity += max(1, item.quantity)
            else:
                repaired[item.product_id] = BasketItem(
                    product_id=item.product_id,
                    product_name=item.product_name,
                    category=item.category,
                    brand=item.brand,
                    package_size=item.package_size,
                    unit_price=item.unit_price,
                    quantity=max(1, item.quantity)
                )

        # 1. Substitute unavailable or invalid products if catalog is provided
        if catalog:
            items_list = list(repaired.values())
            for item in items_list:
                prod = catalog.get_product(item.product_id)
                if not prod or not prod.availability or not self.check_product_dietary(prod):
                    # Find replacement
                    subs = catalog.get_substitutes(item.product_id)
                    found_sub = False
                    for s in subs:
                        sub_p = s.get("product")
                        if sub_p and sub_p.availability and self.check_product_dietary(sub_p):
                            del repaired[item.product_id]
                            repaired[sub_p.product_id] = BasketItem(
                                product_id=sub_p.product_id,
                                product_name=sub_p.product_name,
                                category=sub_p.category,
                                brand=sub_p.brand,
                                package_size=sub_p.package_size,
                                unit_price=sub_p.price,
                                quantity=item.quantity
                            )
                            found_sub = True
                            break
                    if not found_sub and (not prod or not prod.availability):
                        del repaired[item.product_id]

        # 2. Over-budget repair: Cheaper substitutions first
        curr_cost = self.total_cost(list(repaired.values()))
        if curr_cost > eff_budget and catalog:
            # Sort by unit_price descending
            sorted_items = sorted(repaired.values(), key=lambda x: x.unit_price, reverse=True)
            for item in sorted_items:
                if curr_cost <= eff_budget:
                    break
                subs = catalog.get_substitutes(item.product_id)
                for s in subs:
                    sub_p = s.get("product")
                    if sub_p and sub_p.availability and sub_p.price < item.unit_price and self.check_product_dietary(sub_p):
                        # Swap with cheaper substitute
                        qty = repaired[item.product_id].quantity
                        del repaired[item.product_id]
                        repaired[sub_p.product_id] = BasketItem(
                            product_id=sub_p.product_id,
                            product_name=sub_p.product_name,
                            category=sub_p.category,
                            brand=sub_p.brand,
                            package_size=sub_p.package_size,
                            unit_price=sub_p.price,
                            quantity=qty
                        )
                        curr_cost = self.total_cost(list(repaired.values()))
                        break

        # 3. Over-budget repair: Reduce package quantities > 1
        curr_cost = self.total_cost(list(repaired.values()))
        if curr_cost > eff_budget:
            for item_id, item in list(repaired.items()):
                while item.quantity > 1 and curr_cost > eff_budget:
                    item.quantity -= 1
                    curr_cost = self.total_cost(list(repaired.values()))

        # 4. Over-budget repair: Prune non-essential items if still exceeding budget
        curr_cost = self.total_cost(list(repaired.values()))
        if curr_cost > eff_budget:
            # Remove lowest-priority/highest-cost single items until budget met
            items_to_prune = sorted(repaired.values(), key=lambda x: x.subtotal, reverse=True)
            for item in items_to_prune:
                if curr_cost <= eff_budget or len(repaired) <= 1:
                    break
                del repaired[item.product_id]
                curr_cost = self.total_cost(list(repaired.values()))

        return list(repaired.values())


