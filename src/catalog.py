import re
import csv
import json
from pathlib import Path
from typing import List, Dict, Optional, Any
from src.config import PRODUCTS_FILE, RECIPES_FILE, SUBSTITUTIONS_FILE, CONSUMPTION_NORMS_FILE
from src.models import Product, Recipe, RecipeIngredient


class CatalogRetriever:
    """Manages the BigBasket products catalog, RecipeNLG recipe knowledge base,
    curated substitutions, and nutritional household consumption norms.
    """

    def __init__(self,
                 products_path: Path = PRODUCTS_FILE,
                 recipes_path: Path = RECIPES_FILE,
                 substitutions_path: Path = SUBSTITUTIONS_FILE,
                 consumption_norms_path: Path = CONSUMPTION_NORMS_FILE):
        self.products_path = products_path
        self.recipes_path = recipes_path
        self.substitutions_path = substitutions_path
        self.consumption_norms_path = consumption_norms_path

        self.products: List[Product] = []
        self.products_by_id: Dict[str, Product] = {}
        self.recipes: List[Recipe] = []
        self.recipes_by_id: Dict[str, Recipe] = {}
        self.substitutions_map: Dict[str, List[Dict[str, str]]] = {}
        self.consumption_norms: List[Dict[str, Any]] = []

        self.load()

    def load(self):
        """Loads and parses local CSV and JSON datasets."""
        self._load_products()
        self._load_recipes()
        self._load_substitutions()
        self._load_consumption_norms()

    def _load_consumption_norms(self):
        self.consumption_norms.clear()
        if not self.consumption_norms_path.exists():
            return
        with open(self.consumption_norms_path, mode="r", encoding="utf-8") as f:
            data = json.load(f)
            self.consumption_norms = data.get("staples", [])

    def _load_products(self):
        self.products.clear()
        self.products_by_id.clear()

        if not self.products_path.exists():
            return

        with open(self.products_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                tags = [t.strip().lower() for t in row.get("dietary_tags", "").split(";") if t.strip()]
                keywords = [k.strip().lower() for k in row.get("keywords", "").split(";") if k.strip()]
                cat = row["category"].strip()
                raw_brand = row.get("brand", "").strip()
                # Fresh produce (Vegetables & Fruits) has no commercial brand
                brand = "" if cat.lower() in ["vegetables", "fruits"] else raw_brand
                
                product = Product(
                    product_id=row["product_id"].strip(),
                    product_name=row["product_name"].strip(),
                    category=cat,
                    sub_category=row.get("sub_category", "").strip(),
                    brand=brand,
                    price=float(row["price"]),
                    package_quantity=float(row.get("package_quantity", 1.0)),
                    package_unit=row.get("package_unit", "pack").strip(),
                    package_size=row.get("package_size", "1 pack").strip(),
                    availability=row["availability"].strip().upper() == "TRUE",
                    dietary_tags=tags,
                    description=row.get("description", "").strip(),
                    keywords=keywords,
                    meal_type=row.get("meal_type", "pantry_staple").strip() or "pantry_staple",
                    regional_name=row.get("regional_name", "").strip(),
                    common_dishes=row.get("common_dishes", "").strip(),
                    nutrition_profile=row.get("nutrition_profile", "").strip(),
                    shelf_life_days=int(row.get("shelf_life_days", 180)) if str(row.get("shelf_life_days", "")).isdigit() else 180
                )
                self.products.append(product)
                self.products_by_id[product.product_id] = product

    def _load_recipes(self):
        self.recipes.clear()
        self.recipes_by_id.clear()
        if not self.recipes_path.exists():
            return

        with open(self.recipes_path, mode="r", encoding="utf-8") as f:
            data = json.load(f)
            for r in data:
                ingredients = [
                    RecipeIngredient(
                        name=ing["name"].strip(),
                        quantity=ing.get("quantity", "1 pack"),
                        product_id=ing.get("product_id")
                    )
                    for ing in r.get("ingredients", [])
                ]
                recipe = Recipe(
                    recipe_id=r["recipe_id"],
                    recipe_name=r["recipe_name"],
                    cuisine=r.get("cuisine", "General"),
                    dietary_tags=[t.lower().strip() for t in r.get("dietary_tags", [])],
                    servings=int(r.get("servings", 4)),
                    description=r.get("description", ""),
                    ingredients=ingredients,
                    meal_type=r.get("meal_type", "lunch/dinner"),
                    prep_time_mins=int(r.get("prep_time_mins", 40)),
                    difficulty=r.get("difficulty", "medium"),
                    course=r.get("course", "Main Course"),
                    keywords=[k.strip().lower() for k in r.get("keywords", []) if k.strip()]
                )
                self.recipes.append(recipe)
                self.recipes_by_id[recipe.recipe_id] = recipe

    def _load_substitutions(self):
        self.substitutions_map.clear()
        if not self.substitutions_path.exists():
            return

        with open(self.substitutions_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                orig_id = row["original_product_id"].strip()
                sub_id = row["substitute_product_id"].strip()
                reason = row.get("reason", "").strip()

                if orig_id not in self.substitutions_map:
                    self.substitutions_map[orig_id] = []
                self.substitutions_map[orig_id].append({
                    "substitute_id": sub_id,
                    "reason": reason
                })

    def get_product(self, product_id: str) -> Optional[Product]:
        return self.products_by_id.get(product_id)

    def get_recipe(self, recipe_id: str) -> Optional[Recipe]:
        return self.recipes_by_id.get(recipe_id)

    def search_products(self, query: str = "", dietary_tags: List[str] = None, category: str = None) -> List[Product]:
        """Filters products by dietary tags, category, and keyword match."""
        results = []
        dietary_tags = [t.lower() for t in (dietary_tags or [])]
        query_tokens = [q.lower() for q in query.split() if len(q) > 1]

        for p in self.products:
            if not p.availability:
                continue

            if category and p.category.lower() != category.lower():
                continue

            if not self._satisfies_diet(p.dietary_tags, dietary_tags):
                continue

            if query_tokens:
                combined_text = f"{p.product_name} {p.category} {p.sub_category} {p.brand} {' '.join(p.keywords)}".lower()
                if not any(token in combined_text for token in query_tokens):
                    continue

            results.append(p)
        return results

    GENERIC_STOP_WORDS = {
        "a", "an", "the", "and", "or", "with", "for", "in", "on", "at", "to", "from",
        "by", "of", "fresh", "pure", "desi", "super", "premium", "farm", "best", "quality",
        "clean", "washed", "pack", "packet", "pouch", "carton", "box", "bottle", "can",
        "tin", "kg", "g", "ml", "l", "litre", "liter", "pieces", "pcs", "dozen", "want",
        "need", "already", "have", "please", "make", "cook", "prepare", "family", "budget",
        "regular", "cut", "fine", "whole"
    }

    PREMIUM_BRANDS = {
        "falak", "meatone", "olper's", "nestle", "dalda", "sunridge",
        "nurpur", "adams", "k&n's", "tapal", "national", "shan"
    }

    def is_dairy_product(self, p: Product) -> bool:
        """Returns True if product contains dairy (milk, cheese, yogurt, butter, cream).
        Note: Poultry eggs are not dairy.
        """
        p_name = p.product_name.lower()
        if any(w in p_name for w in ["almond milk", "soy milk", "coconut milk"]):
            return False
        if p.category.lower() == "dairy & eggs":
            if any(w in p_name for w in ["egg", "eggs", "anday", "anda"]):
                return False
            return True
        return any(d in p_name or any(d in kw for kw in p.keywords) for d in ["milk", "cheese", "paneer", "butter", "makhan", "cream", "yogurt", "dahi", "khoya"])

    def contains_nuts(self, p: Product) -> bool:
        """Returns True if product contains tree nuts or peanuts."""
        nut_words = ["almond", "badam", "peanut", "moongphali", "walnut", "akhrot", "cashew", "kaju", "pistachio", "pista"]
        text = f"{p.product_name.lower()} {' '.join(p.keywords)}"
        return any(nw in text for nw in nut_words)

    def find_eligible_for_item(self,
                               item_keyword: str,
                               dietary_tags: List[str] = None,
                               strategy: str = "balanced") -> List[Product]:
        """Finds valid candidate products that can satisfy a requested item name/keyword.
        Ranks candidates by relevance score first (exact match, core tokens, brand quality),
        then by strategy preference (balanced, budget_saver, premium).
        Never matches products purely on generic stop words (e.g. 'fresh', 'pack').
        """
        item_raw = item_keyword.strip()
        item_lower = item_raw.lower()
        if not item_lower:
            return []

        dietary_tags = [t.lower() for t in (dietary_tags or [])]

        # If SKU was passed directly
        if item_raw in self.products_by_id:
            p = self.products_by_id[item_raw]
            if p.availability and self._satisfies_diet(p.dietary_tags, dietary_tags):
                return [p]

        raw_tokens = re.findall(r"[a-z]+", item_lower)
        core_tokens = [t for t in raw_tokens if t not in self.GENERIC_STOP_WORDS and len(t) > 1]
        search_tokens = core_tokens if core_tokens else [t for t in raw_tokens if len(t) > 1]
        if not search_tokens:
            return []

        scored_candidates = []

        for p in self.products:
            if not p.availability:
                continue
            if not self._satisfies_diet(p.dietary_tags, dietary_tags):
                continue

            # Check specific intolerances / allergies
            if any(t in dietary_tags for t in ["dairy-free", "lactose-free", "lactose intolerance"]):
                if self.is_dairy_product(p):
                    continue

            if any(t in dietary_tags for t in ["nut-free", "no-nuts", "allergy to nuts"]):
                if self.contains_nuts(p):
                    continue

            if any(t in dietary_tags for t in ["vegetarian", "veg"]):
                if p.category.lower() == "meat, poultry & seafood" or "non-vegetarian" in p.dietary_tags:
                    continue
                if getattr(p, "sub_category", "").lower() == "eggs":
                    continue
                p_name_check = p.product_name.lower()
                if any(w in p_name_check for w in ["egg", "eggs", "anday", "anda"]) and "eggplant" not in p_name_check:
                    continue

            prod_name_lower = p.product_name.lower()
            prod_name_tokens = set(re.findall(r"[a-z]+", prod_name_lower))
            keywords_set = set(k.lower() for k in p.keywords)
            combined_tokens = prod_name_tokens | keywords_set

            score = 0

            # 1. Exact phrase match in product name
            if item_lower in prod_name_lower:
                score += 100

            # 2. Token overlap with core content words
            token_matches = 0
            for t in search_tokens:
                if t in prod_name_tokens:
                    score += 50
                    token_matches += 1
                elif any(t in kw or kw in t for kw in keywords_set):
                    score += 30
                    token_matches += 1
                elif t in combined_tokens:
                    score += 15
                    token_matches += 1

            # A product MUST have matched at least one core token or the phrase
            if token_matches == 0 and score == 0:
                continue

            # Sub-category or category bonus
            for t in search_tokens:
                if t in p.category.lower() or t in p.sub_category.lower():
                    score += 15

            # 3. Strategy adjustments (Balanced / Premium vs Budget Saver)
            if strategy in ["balanced", "premium"]:
                # Reputable household brand boost
                if p.brand.lower() in self.PREMIUM_BRANDS:
                    score += 25
                # Standard family package size bonus (avoiding single-serve minis)
                if p.package_quantity >= 500 or p.package_unit in ["L", "dozen"]:
                    score += 15
                elif p.package_quantity <= 250 and p.package_unit in ["ml", "g"] and p.category in ["Dairy & Eggs", "Grains & Pulses"]:
                    score -= 20

            scored_candidates.append((score, p.price, p))

        # Sort according to selected optimization strategy
        if strategy == "premium":
            scored_candidates.sort(key=lambda x: (-x[0], -x[1]))  # Top score, then highest price
        else:
            scored_candidates.sort(key=lambda x: (-x[0], x[1]))   # Top score, then economical price

        return [item[2] for item in scored_candidates]

    def search_recipes(self,
                       query: str = "",
                       dietary_tags: List[str] = None,
                       excluded_items: List[str] = None) -> List[Recipe]:
        """Retrieves recipes matching query keywords and dietary requirements,
        scored by keyword relevance and sorted descending.
        """
        raw_tokens = re.findall(r"[a-z]+", query.lower())
        tokens = [t for t in raw_tokens if t not in self.GENERIC_STOP_WORDS and len(t) > 1]
        dietary_tags = [t.lower() for t in (dietary_tags or [])]
        excluded_items = [e.lower().strip() for e in (excluded_items or []) if e.strip()]

        scored_matches = []

        for r in self.recipes:
            if not self._satisfies_diet(r.dietary_tags, dietary_tags):
                continue

            # Exclude recipes containing prohibited or explicitly removed ingredients
            if excluded_items:
                if any(ex in r.recipe_name.lower() for ex in excluded_items) or any(any(ex in ing.name.lower() for ex in excluded_items) for ing in r.ingredients):
                    continue

            # Check dairy-free recipe compliance
            if any(t in dietary_tags for t in ["dairy-free", "lactose-free", "lactose intolerance"]):
                if any(any(d in ing.name.lower() for d in ["milk", "cheese", "paneer", "butter", "cream", "yogurt", "dahi"]) for ing in r.ingredients):
                    continue

            # Check nut-free recipe compliance
            if any(t in dietary_tags for t in ["nut-free", "no-nuts", "allergy to nuts"]):
                if any(any(nw in ing.name.lower() for nw in ["almond", "badam", "cashew", "kaju", "peanut", "walnut", "pistachio"]) for ing in r.ingredients):
                    continue

            name_lower = r.recipe_name.lower()
            desc_lower = r.description.lower()
            ing_names_lower = " ".join(i.name.lower() for i in r.ingredients)

            score = 0
            # Non-veg vs Vegetarian preference
            if any(t in dietary_tags for t in ["non-vegetarian", "non-veg"]):
                if "non-vegetarian" in r.dietary_tags:
                    score += 100
                else:
                    score -= 50
            elif any(t in dietary_tags for t in ["vegetarian", "veg"]):
                if "vegetarian" in r.dietary_tags:
                    score += 50

            # Exact recipe name or phrase match
            if query.lower().strip() in name_lower:
                score += 150

            # Check overlap against recipe name and tokens
            for t in tokens:
                if t in name_lower:
                    score += 60
                elif t in desc_lower:
                    score += 20
                elif t in ing_names_lower:
                    score += 15

            # If no query tokens were passed, score is based on dietary alignment
            if not tokens and score >= 0:
                score += 10

            if score > 0:
                scored_matches.append((score, r))

        scored_matches.sort(key=lambda x: -x[0])
        return [item[1] for item in scored_matches]

    def get_substitutes(self, product_id: str) -> List[Dict[str, Any]]:
        """Returns substitute products for a given product ID."""
        alternatives = []
        mappings = self.substitutions_map.get(product_id, [])
        for m in mappings:
            sub_prod = self.get_product(m["substitute_id"])
            if sub_prod and sub_prod.availability:
                alternatives.append({
                    "product": sub_prod,
                    "reason": m["reason"]
                })
        return alternatives

    def substitutes(self, product_id: str) -> List[Dict[str, Any]]:
        """Method alias for Proposal Section 4.1 specification."""
        return self.get_substitutes(product_id)

    def search(self, query: str = "", dietary_tags: List[str] = None, category: str = None) -> List[Product]:
        """Method alias for Proposal Section 4.1 specification."""
        return self.search_products(query=query, dietary_tags=dietary_tags, category=category)

    def _satisfies_diet(self, item_tags: List[str], required_tags: List[str]) -> bool:
        """Helper checking if item meets all mandatory dietary constraints."""
        if not required_tags:
            return True
        for req in required_tags:
            if req in ["vegetarian", "veg"] and ("non-vegetarian" in item_tags or "eggs" in item_tags or "egg" in item_tags):
                return False
            if req == "vegetarian" and "non-vegetarian" in item_tags:
                return False
            if req == "vegan" and ("non-vegetarian" in item_tags or "dairy" in item_tags):
                return False
            if req in ["vegetarian", "vegan", "halal", "gluten-free"] and req not in item_tags:
                return False
        return True
