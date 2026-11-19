import copy
import random
from typing import List, Dict, Any, Optional, Tuple
from src.models import UserRequest, BasketItem, PlanResult, Recipe, Product
from src.catalog import CatalogRetriever
from src.checker import ConstraintChecker


class BasketOptimizer:
    """Implements basket selection and optimization.
    Version 1.0 provides the deterministic Greedy Baseline solver and fitness evaluator.
    """

    def __init__(self, weights: Dict[str, float] = None, seed: int = 42, population: List[Any] = None):
        self.weights = weights or {"pref": 0.4, "coverage": 0.4, "cost": 0.2}
        self.seed = seed
        self.population: List[Any] = population or []

    def greedy(self,
               request: UserRequest,
               catalog: CatalogRetriever,
               checker: Optional[ConstraintChecker] = None) -> PlanResult:
        """Cheapest-Eligible Greedy Baseline Solver.
        1. Identifies required items from explicit request or matching recipes.
        2. Filters out items already available in the user's pantry.
        3. For each missing requirement, chooses the lowest-price eligible product.
        4. Calculates total cost deterministically in Python.
        """
        if checker is None:
            checker = ConstraintChecker(budget=request.budget, dietary_restrictions=request.dietary_tags)

        # 1. Determine target requirements
        suggested_recipes: List[Recipe] = []
        is_snack_basket = getattr(request, "basket_type", "meals") == "snacks"

        pantry_lower = [p.lower().strip() for p in request.pantry_items if p.strip()]
        excluded_lower = [e.lower().strip() for e in getattr(request, "excluded_items", []) if e.strip()]
        all_exclusions = set(pantry_lower + excluded_lower)

        is_exact = getattr(request, "exact_items_only", False)

        if not is_snack_basket and not is_exact:
            # Build search query strictly from positive required items, avoiding raw prompts that contain removal instructions
            clean_required = [it for it in request.required_items if not any(ex in it.lower() for ex in all_exclusions)]
            raw_query = " ".join(clean_required)
            recipe_matches = catalog.search_recipes(
                query=raw_query,
                dietary_tags=request.dietary_tags,
                excluded_items=list(all_exclusions)
            )
            if recipe_matches:
                if request.days >= 20:
                    suggested_recipes = recipe_matches[:5]
                elif request.days >= 7:
                    suggested_recipes = recipe_matches[:3]
                else:
                    suggested_recipes = recipe_matches[:2]
        elif is_exact:
            # Check if any requested item is specifically a known recipe dish (e.g. 'chicken biryani')
            matched_recipe_dishes = []
            for it in request.required_items:
                it_lower = it.lower().strip()
                for r in catalog.recipes:
                    r_name_lower = r.recipe_name.lower()
                    if (it_lower == r_name_lower or (len(it_lower) > 5 and it_lower in r_name_lower)) and it_lower not in ["rice", "milk", "eggs", "oil", "atta", "flour", "sugar", "bread", "chicken", "beef", "mutton", "fish"]:
                        matched_recipe_dishes.append(r)
            suggested_recipes = matched_recipe_dishes

        # Filter out standalone items that are actually the recipe titles themselves or generic terms
        recipe_titles_lower = [r.recipe_name.lower() for r in suggested_recipes]
        standalone_items = []
        generic_snack_words = {"snack", "snacks", "refreshment", "refreshments", "munchies", "food", "trip"}
        for it in request.required_items:
            it_lower = it.lower().strip()
            if is_snack_basket and it_lower in generic_snack_words:
                continue
            is_recipe_ref = any(
                it_lower in title or title in it_lower or any(word in title for word in it_lower.split() if len(word) > 3)
                for title in recipe_titles_lower
            )
            if not is_recipe_ref:
                standalone_items.append(it)

        # 2. Exclude pantry & prohibited items
        def check_pantry(name: str, keywords: List[str] = None) -> bool:
            if not all_exclusions:
                return False
            name_lower = name.lower()
            kw_list = [k.lower() for k in (keywords or [])]
            return any(p in name_lower or name_lower in p or any(p in kw for kw in kw_list) for p in all_exclusions)

        # 3. Greedy selection: Pick eligible products
        strategy = getattr(request, "strategy", "balanced")
        selected_products: Dict[str, BasketItem] = {}
        unmatched_items: List[str] = []

        def current_basket_cost() -> float:
            """Returns the running total cost of selected products so far."""
            return round(sum(bi.unit_price * bi.quantity for bi in selected_products.values()), 2)

        def add_product_to_basket(prod: "Product") -> bool:
            """Adds product to basket only if it fits within budget. Returns True if added."""
            cost_if_added = current_basket_cost() + prod.price
            if cost_if_added > request.budget:
                return False
            if prod.product_id in selected_products:
                selected_products[prod.product_id].quantity += 1
            else:
                selected_products[prod.product_id] = BasketItem(
                    product_id=prod.product_id,
                    product_name=prod.product_name,
                    category=prod.category,
                    brand=prod.brand,
                    package_size=prod.package_size,
                    unit_price=prod.price,
                    quantity=1
                )
            return True

        # A. Process matched recipe ingredients directly using product_id
        for r in suggested_recipes:
            for ing in r.ingredients:
                if check_pantry(ing.name):
                    continue

                # Skip adding if already at budget limit
                if current_basket_cost() >= request.budget:
                    break

                target_prod: Optional[Product] = None
                # Check direct mapped product_id
                if ing.product_id:
                    direct_p = catalog.get_product(ing.product_id)
                    if direct_p and direct_p.availability and catalog._satisfies_diet(direct_p.dietary_tags, request.dietary_tags):
                        target_prod = direct_p
                    elif direct_p and not direct_p.availability:
                        # Try out-of-stock substitution
                        subs = catalog.get_substitutes(direct_p.product_id)
                        for s in subs:
                            sub_p = s.get("product")
                            if sub_p and sub_p.availability and catalog._satisfies_diet(sub_p.dietary_tags, request.dietary_tags):
                                target_prod = sub_p
                                break

                # Fallback to smart token matching if direct SKU failed or wasn't provided
                if not target_prod:
                    candidates = catalog.find_eligible_for_item(ing.name, dietary_tags=request.dietary_tags, strategy=strategy)
                    if candidates:
                        target_prod = candidates[0]

                if target_prod:
                    if not add_product_to_basket(target_prod):
                        unmatched_items.append(ing.name)  # Could not fit in budget
                else:
                    unmatched_items.append(ing.name)

        # B. Process standalone requested items (e.g. 'milk', 'eggs', snacks, or exact items)
        import re
        for item_name in standalone_items:
            if check_pantry(item_name):
                continue

            if current_basket_cost() >= request.budget:
                break

            # Parse quantity if specified in item_name, e.g. "2 bags of rice" or "3 milk"
            req_qty = 1
            search_name = item_name
            qty_match = re.match(r'^(\d+)\s*(?:packs?|bags?|bottles?|pieces?|pcs?|kg|litres?|liters?|cans?|dozens?)?\s*(?:of\s+)?(.+)$', item_name, re.I)
            if qty_match:
                try:
                    parsed_q = int(qty_match.group(1))
                    if 1 <= parsed_q <= 50:
                        req_qty = parsed_q
                        search_name = qty_match.group(2).strip()
                except ValueError:
                    pass

            candidates = catalog.find_eligible_for_item(search_name, dietary_tags=request.dietary_tags, strategy=strategy)
            if candidates:
                best_prod = candidates[0]
                added_any = False
                for _ in range(req_qty):
                    if add_product_to_basket(best_prod):
                        added_any = True
                    else:
                        break
                if not added_any:
                    unmatched_items.append(item_name)
            else:
                unmatched_items.append(item_name)

        # C. Snack Basket Fulfillment vs Household Staples Norms
        if is_snack_basket:
            selected_products = self._fulfill_snack_basket(
                selected_products=selected_products,
                request=request,
                catalog=catalog,
                add_product_to_basket=add_product_to_basket,
                check_pantry=check_pantry,
                strategy=strategy
            )
        elif is_exact:
            # User explicitly requested exact items only. Do not add unrequested staples or consumption norms.
            pass
        else:
            # Fallback staples if no recipes and no items produced anything
            if not selected_products:
                default_staples = ["rice", "lentils", "cooking oil", "flour", "onions", "potatoes"]
                if "vegetarian" not in request.dietary_tags and "vegan" not in request.dietary_tags:
                    if not any("chicken" in ex for ex in all_exclusions):
                        default_staples.append("chicken")
                    elif not any("beef" in ex for ex in all_exclusions):
                        default_staples.append("beef")
                for staple in default_staples:
                    if check_pantry(staple):
                        continue
                    if current_basket_cost() >= request.budget:
                        break
                    cands = catalog.find_eligible_for_item(staple, dietary_tags=request.dietary_tags, strategy=strategy)
                    if cands:
                        add_product_to_basket(cands[0])

            # Nutritional Household Consumption Norms Fulfillment
            # Uses data/consumption_norms.json (HIES Pakistani benchmarks) to scale household staples
            if strategy in ["balanced", "premium"]:
                selected_products = self._fulfill_consumption_norms(
                    selected_products=selected_products,
                    request=request,
                    catalog=catalog,
                    checker=checker
                )

        basket_items = list(selected_products.values())

        # 4. Deterministic verification
        total_cost = checker.total_cost(basket_items)
        remaining_budget = round(request.budget - total_cost, 2)
        violations = checker.get_violations(basket_items, budget=request.budget)
        is_feasible = (len(violations) == 0)

        # 5. Build explanatory narrative
        explanation = self._build_explanation(
            basket_items=basket_items,
            total_cost=total_cost,
            remaining_budget=remaining_budget,
            is_feasible=is_feasible,
            pantry_items=request.pantry_items,
            unmatched_items=unmatched_items,
            recipes=suggested_recipes,
            strategy=strategy,
            is_exact=is_exact
        )

        return PlanResult(
            items=basket_items,
            total_cost=total_cost,
            remaining_budget=remaining_budget,
            is_feasible=is_feasible,
            suggested_recipes=suggested_recipes,
            violations=violations,
            explanation=explanation
        )

    def fitness(self,
                basket: List[BasketItem],
                budget: float,
                preferences: List[str] = None,
                target_items: int = 12,
                strategy: str = "balanced") -> float:
        """Calculates multi-objective fitness for Genetic Algorithm candidate baskets:
        Balances budget utilization, item diversity & household coverage, and brand preferences.
        Guarantees heavy penalty if budget is exceeded.
        """
        if not basket:
            return -1000.0

        cost = sum(item.unit_price * item.quantity for item in basket)

        # 1. Hard Penalty if over budget
        if cost > budget:
            return round(-500.0 - (cost - budget) * 2.0, 4)

        preferences = preferences or []

        # 2. Preference satisfaction
        if preferences:
            pref_matches = 0
            for item in basket:
                combined_info = f"{item.product_name.lower()} {item.category.lower()} {item.brand.lower()}"
                if any(p.lower() in combined_info for p in preferences):
                    pref_matches += 1
            pref_score = pref_matches / max(1, len(preferences))
        else:
            # Reward established Pakistani commercial staples (National, Shan, Dalda, Falak, MeatOne, etc.)
            favored_brands = {
                "national", "shan", "falak", "dalda", "meatone", "olper's", "adams",
                "dawn", "tapal", "kolson", "peak freans", "guard", "sunridge", "seafresh"
            }
            brand_count = sum(1 for it in basket if it.brand.lower() in favored_brands)
            pref_score = min(1.0, brand_count / max(1, len(basket)))

        # 3. Coverage (item diversity, category distribution & fresh produce floor)
        unique_categories = len(set(it.category for it in basket))
        category_score = min(1.0, unique_categories / 4.0)
        item_count_score = min(1.0, len(basket) / max(4, target_items))
        
        # Reward healthy produce representation (vegetables & fruits)
        produce_count = sum(1 for it in basket if it.category in ["Vegetables", "Fruits"])
        produce_score = min(1.0, produce_count / 4.0)
        
        coverage_score = 0.4 * item_count_score + 0.3 * category_score + 0.3 * produce_score

        # 4. Strategy-Aware Budget Score (utilization vs frugality)
        cost_ratio = cost / budget if budget > 0 else 1.0
        if strategy == "budget_saver":
            budget_score = 1.0 - cost_ratio
        elif strategy == "premium":
            if 0.85 <= cost_ratio <= 1.0:
                budget_score = 1.0
            else:
                budget_score = max(0.0, cost_ratio / 0.85)
        else:  # balanced
            if 0.70 <= cost_ratio <= 0.98:
                budget_score = 1.0 - abs(cost_ratio - 0.88) * 0.5
            elif cost_ratio < 0.70:
                budget_score = max(0.0, (cost_ratio / 0.70) * 0.7)
            else:
                budget_score = 0.85

        score = (
            self.weights.get("pref", 0.2) * pref_score +
            self.weights.get("coverage", 0.4) * coverage_score +
            self.weights.get("cost", 0.4) * budget_score
        )
        return round(score, 4)

    # -------------------------------------------------------------------------
    # Genetic Algorithm Selection Operators
    # -------------------------------------------------------------------------

    def _selection_tournament(self,
                              population: List[Tuple[List[BasketItem], float]],
                              k: int = 3,
                              rng: random.Random = None) -> List[BasketItem]:
        """Tournament Selection: Samples k random candidates and selects the fittest."""
        rng = rng or random
        k = max(1, min(k, len(population)))
        contestants = rng.sample(population, k)
        winner = max(contestants, key=lambda ind: ind[1])
        return [copy.deepcopy(it) for it in winner[0]]

    def _selection_roulette(self,
                            population: List[Tuple[List[BasketItem], float]],
                            rng: random.Random = None) -> List[BasketItem]:
        """Roulette Wheel Selection: Fitness-proportionate probability selection."""
        rng = rng or random
        fitnesses = [ind[1] for ind in population]
        min_fit = min(fitnesses)
        offset = abs(min_fit) + 1.0 if min_fit <= 0 else 0.0
        shifted = [f + offset for f in fitnesses]
        total_sum = sum(shifted)

        if total_sum <= 0:
            return [copy.deepcopy(it) for it in rng.choice(population)[0]]

        pick = rng.uniform(0, total_sum)
        current = 0.0
        for ind, s_fit in zip(population, shifted):
            current += s_fit
            if current >= pick:
                return [copy.deepcopy(it) for it in ind[0]]
        return [copy.deepcopy(it) for it in population[-1][0]]

    def _selection_rank(self,
                        population: List[Tuple[List[BasketItem], float]],
                        rng: random.Random = None) -> List[BasketItem]:
        """Rank-Based Selection: Probability proportional to linear rank order.
        Assumes population is already sorted ascending by fitness.
        """
        rng = rng or random
        n = len(population)
        if n == 1:
            return [copy.deepcopy(it) for it in population[0][0]]

        total_ranks = (n * (n + 1)) / 2.0
        pick = rng.uniform(0, total_ranks)
        current = 0.0
        for rank_idx, ind in enumerate(population, start=1):
            current += rank_idx
            if current >= pick:
                return [copy.deepcopy(it) for it in ind[0]]
        return [copy.deepcopy(it) for it in population[-1][0]]

    # -------------------------------------------------------------------------
    # Genetic Algorithm Mutation Operators
    # -------------------------------------------------------------------------

    def _mutation_swap(self, basket: List[BasketItem], rng: random.Random = None) -> List[BasketItem]:
        """Swap Mutation: Randomly selects two distinct gene positions and swaps them."""
        rng = rng or random
        mutated = [copy.deepcopy(it) for it in basket]
        if len(mutated) < 2:
            return mutated
        i, j = rng.sample(range(len(mutated)), 2)
        mutated[i], mutated[j] = mutated[j], mutated[i]
        return mutated

    def _mutation_scramble(self, basket: List[BasketItem], rng: random.Random = None) -> List[BasketItem]:
        """Scramble Mutation: Randomly selects a sub-sequence and shuffles its order."""
        rng = rng or random
        mutated = [copy.deepcopy(it) for it in basket]
        if len(mutated) < 3:
            return self._mutation_swap(basket, rng)
        i = rng.randint(0, len(mutated) - 2)
        j = rng.randint(i + 1, len(mutated) - 1)
        sub = mutated[i:j + 1]
        rng.shuffle(sub)
        mutated[i:j + 1] = sub
        return mutated

    def _mutation_inverse(self, basket: List[BasketItem], rng: random.Random = None) -> List[BasketItem]:
        """Inversion Mutation: Randomly selects a sub-sequence and inverts (reverses) it."""
        rng = rng or random
        mutated = [copy.deepcopy(it) for it in basket]
        if len(mutated) < 2:
            return mutated
        i = rng.randint(0, len(mutated) - 2)
        j = rng.randint(i + 1, len(mutated) - 1)
        mutated[i:j + 1] = mutated[i:j + 1][::-1]
        return mutated

    def _crossover_uniform(self,
                           parent1: List[BasketItem],
                           parent2: List[BasketItem],
                           rng: random.Random = None) -> List[BasketItem]:
        """Uniform Crossover: Combines genes from two parents without duplicating SKUs,
        maintaining healthy chromosome size and genetic diversity.
        """
        rng = rng or random
        child_dict: Dict[str, BasketItem] = {}

        p1_map = {it.product_id: it for it in parent1}
        p2_map = {it.product_id: it for it in parent2}
        all_ids = list(dict.fromkeys(list(p1_map.keys()) + list(p2_map.keys())))

        for pid in all_ids:
            in_p1 = pid in p1_map
            in_p2 = pid in p2_map

            if in_p1 and in_p2:
                # Inherit common genes with high fidelity
                chosen = p1_map[pid] if rng.random() < 0.5 else p2_map[pid]
                child_dict[pid] = copy.deepcopy(chosen)
            elif in_p1:
                if rng.random() < 0.65:
                    child_dict[pid] = copy.deepcopy(p1_map[pid])
            else:  # in_p2
                if rng.random() < 0.65:
                    child_dict[pid] = copy.deepcopy(p2_map[pid])

        # If child became too small, backfill from parents
        if len(child_dict) < min(len(parent1), len(parent2)):
            for source in (parent1, parent2):
                for it in source:
                    if it.product_id not in child_dict:
                        child_dict[it.product_id] = copy.deepcopy(it)
                        if len(child_dict) >= max(len(parent1), len(parent2)):
                            break

        return list(child_dict.values())

    # -------------------------------------------------------------------------
    # Genetic Algorithm Optimization Entry Point
    # -------------------------------------------------------------------------

    def optimize(self,
                 request: UserRequest,
                 catalog: CatalogRetriever,
                 checker: Optional[ConstraintChecker] = None,
                 pop_size: int = 30,
                 generations: int = 40,
                 selection: str = "tournament",
                 mutation: str = "swap",
                 crossover_rate: float = 0.8,
                 mutation_rate: float = 0.2,
                 seed: Optional[int] = None) -> PlanResult:
        """Evolves candidate grocery baskets using Genetic Algorithm & CSP repair:
        - Selection: tournament, roulette, or rank
        - Mutation: swap, scramble, or inverse
        - Crossover: uniform crossover
        - CSP Repair: guarantees all hard constraints (cost <= budget, diet, stock)
        - 100% deterministic, offline, zero API tokens consumed.
        """
        if checker is None:
            checker = ConstraintChecker(budget=request.budget, dietary_restrictions=request.dietary_tags)

        rng = random.Random(seed if seed is not None else self.seed)
        target_items = min(20, max(8, int(request.days * 1.5 + request.family_size * 0.5)))
        strategy = getattr(request, "strategy", "balanced")
        pantry_lower = [p.lower().strip() for p in request.pantry_items if p.strip()]
        excluded_lower = [e.lower().strip() for e in getattr(request, "excluded_items", []) if e.strip()]
        all_exclusions = set(pantry_lower + excluded_lower)

        # 1. Deterministic Greedy Baseline (Chromosome 0 elite seed)
        baseline_plan = self.greedy(request, catalog=catalog, checker=checker)
        if not baseline_plan.items:
            return baseline_plan

        if getattr(request, "exact_items_only", False):
            # Mutation and repair can introduce substitute SKUs, so keep the verified greedy basket.
            return baseline_plan

        # 2. Build initial population of pop_size candidate baskets
        raw_population: List[List[BasketItem]] = [copy.deepcopy(baseline_plan.items)]

        for _ in range(pop_size - 1):
            candidate = [copy.deepcopy(it) for it in baseline_plan.items]
            # Randomly perturb a subset of items with eligible substitutes or quantity adjustments
            for idx, item in enumerate(candidate):
                if rng.random() < 0.4:
                    subs = catalog.get_substitutes(item.product_id)
                    if subs:
                        sub_choice = rng.choice(subs)
                        sub_p = sub_choice.get("product")
                        if sub_p and sub_p.availability and checker.check_product_dietary(sub_p):
                            candidate[idx] = BasketItem(
                                product_id=sub_p.product_id,
                                product_name=sub_p.product_name,
                                category=sub_p.category,
                                brand=sub_p.brand,
                                package_size=sub_p.package_size,
                                unit_price=sub_p.price,
                                quantity=item.quantity
                            )
                if rng.random() < 0.2:
                    delta = rng.choice([-1, 1])
                    candidate[idx].quantity = max(1, candidate[idx].quantity + delta)

            # CSP Repair ensures candidate satisfies hard constraints
            repaired_cand = checker.repair(candidate, budget=request.budget, catalog=catalog)
            raw_population.append(repaired_cand if repaired_cand else copy.deepcopy(baseline_plan.items))

        # Evaluate initial fitness
        evaluated_pop: List[Tuple[List[BasketItem], float]] = [
            (ind, self.fitness(ind, request.budget, getattr(request, "preferences", None), target_items=target_items, strategy=strategy))
            for ind in raw_population
        ]
        # Sort ascending by fitness (useful for rank selection and elitism)
        evaluated_pop.sort(key=lambda x: x[1])

        initial_best_fitness = evaluated_pop[-1][1]
        best_overall = copy.deepcopy(evaluated_pop[-1])

        # 3. Evolution Loop
        selection_op = selection.lower().strip()
        mutation_op = mutation.lower().strip()

        for gen in range(generations):
            next_pop_candidates: List[List[BasketItem]] = []

            # Elitism: preserve top 2 elite chromosomes
            elites = [copy.deepcopy(evaluated_pop[-1][0]), copy.deepcopy(evaluated_pop[-2][0])]
            next_pop_candidates.extend(elites)

            while len(next_pop_candidates) < pop_size:
                # Selection
                if selection_op == "roulette":
                    p1 = self._selection_roulette(evaluated_pop, rng)
                    p2 = self._selection_roulette(evaluated_pop, rng)
                elif selection_op == "rank":
                    p1 = self._selection_rank(evaluated_pop, rng)
                    p2 = self._selection_rank(evaluated_pop, rng)
                else:  # default tournament
                    p1 = self._selection_tournament(evaluated_pop, k=3, rng=rng)
                    p2 = self._selection_tournament(evaluated_pop, k=3, rng=rng)

                # Crossover
                if rng.random() < crossover_rate:
                    child = self._crossover_uniform(p1, p2, rng)
                else:
                    child = copy.deepcopy(p1)

                # Mutation
                if rng.random() < mutation_rate:
                    if mutation_op == "scramble":
                        child = self._mutation_scramble(child, rng)
                    elif mutation_op == "inverse":
                        child = self._mutation_inverse(child, rng)
                    else:  # default swap
                        child = self._mutation_swap(child, rng)

                    # Domain alternative brand mutation
                    if rng.random() < 0.25 and child:
                        rand_idx = rng.randint(0, len(child) - 1)
                        target_it = child[rand_idx]
                        subs = catalog.get_substitutes(target_it.product_id)
                        if subs:
                            alt = rng.choice(subs).get("product")
                            if alt and alt.availability and checker.check_product_dietary(alt):
                                child[rand_idx] = BasketItem(
                                    product_id=alt.product_id,
                                    product_name=alt.product_name,
                                    category=alt.category,
                                    brand=alt.brand,
                                    package_size=alt.package_size,
                                    unit_price=alt.price,
                                    quantity=target_it.quantity
                                )

                    # If basket is significantly below budget and has capacity, try adding a staple/produce
                    curr_cost = checker.total_cost(child)
                    if curr_cost < request.budget * 0.85 and len(child) < target_items and rng.random() < 0.25:
                        # Prioritize fresh produce (Vegetables/Fruits) if produce representation is low
                        current_produce_count = sum(1 for it in child if it.category in ["Vegetables", "Fruits"])
                        prefer_produce = current_produce_count < 4

                        eligible_candidates = [
                            p for p in catalog.products
                            if p.availability
                            and p.product_id not in {it.product_id for it in child}
                            and checker.check_product_dietary(p)
                            and not any(ex in p.product_name.lower() for ex in all_exclusions)
                            and (curr_cost + p.price) <= request.budget
                            and (not prefer_produce or p.category in ["Vegetables", "Fruits"])
                        ]
                        if not eligible_candidates and prefer_produce:
                            # Fallback to any eligible product if no fresh produce fits
                            eligible_candidates = [
                                p for p in catalog.products
                                if p.availability
                                and p.product_id not in {it.product_id for it in child}
                                and checker.check_product_dietary(p)
                                and not any(ex in p.product_name.lower() for ex in all_exclusions)
                                and (curr_cost + p.price) <= request.budget
                            ]
                        if eligible_candidates:
                            add_p = rng.choice(eligible_candidates)
                            child.append(BasketItem(
                                product_id=add_p.product_id,
                                product_name=add_p.product_name,
                                category=add_p.category,
                                brand=add_p.brand,
                                package_size=add_p.package_size,
                                unit_price=add_p.price,
                                quantity=1
                            ))

                # CSP Repair guarantees child adheres strictly to budget & dietary rules
                repaired_child = checker.repair(child, budget=request.budget, catalog=catalog)
                next_pop_candidates.append(repaired_child if repaired_child else copy.deepcopy(elites[0]))

            # Re-evaluate next population
            evaluated_pop = [
                (ind, self.fitness(ind, request.budget, getattr(request, "preferences", None), target_items=target_items, strategy=strategy))
                for ind in next_pop_candidates
            ]
            evaluated_pop.sort(key=lambda x: x[1])

            if evaluated_pop[-1][1] > best_overall[1]:
                best_overall = copy.deepcopy(evaluated_pop[-1])

        # 4. Final Best Basket Assembly
        final_basket = best_overall[0]
        final_cost = checker.total_cost(final_basket)
        remaining_budget = round(request.budget - final_cost, 2)
        violations = checker.get_violations(final_basket, budget=request.budget)
        is_feasible = (len(violations) == 0)

        # Build narrative explanation
        explanation_lines = [
            f"Optimized via Genetic Algorithm ({selection_op.capitalize()} Selection, {mutation_op.capitalize()} Mutation, {generations} Generations).",
            f"Fitness improved from {initial_best_fitness:.3f} to {best_overall[1]:.3f}.",
            f"Total expenditure is PKR {final_cost:,.2f}, leaving PKR {remaining_budget:,.2f} in savings balance."
        ]
        if violations:
            explanation_lines.append(f"Constraint alerts: {'; '.join(violations)}")

        return PlanResult(
            items=final_basket,
            total_cost=final_cost,
            remaining_budget=remaining_budget,
            is_feasible=is_feasible,
            suggested_recipes=baseline_plan.suggested_recipes,
            violations=violations,
            explanation=" ".join(explanation_lines)
        )

    def _build_explanation(self,
                           basket_items: List[BasketItem],
                           total_cost: float,
                           remaining_budget: float,
                           is_feasible: bool,
                           pantry_items: List[str],
                           unmatched_items: List[str],
                           recipes: List[Recipe],
                           strategy: str = "balanced",
                           is_exact: bool = False) -> str:
        """Constructs a transparent, grounded explanation of the basket selection."""
        lines = []
        if is_exact:
            lines.append("Custom Basket: Curated exclusively for your requested product(s) without extra staples.")
        else:
            mode_label = {
                "balanced": "Balanced Value (Standard Family Sizes & Quality Brands)",
                "budget_saver": "Budget Saver (Frugal / Minimum Cost)",
                "premium": "Premium Quality (Top-Tier Brands & Package Sizes)"
            }.get(strategy, "Balanced")
            lines.append(f"Strategy: {mode_label}.")
        if is_feasible:
            lines.append(f"Successfully generated a feasible grocery plan within your budget.")
            lines.append(f"Total verified expenditure is PKR {total_cost:,.2f}, leaving a savings balance of PKR {remaining_budget:,.2f}.")
        else:
            shortfall = abs(remaining_budget)
            lines.append(f"Attention: The proposed shopping plan exceeds your budget by PKR {shortfall:,.2f}.")

        if pantry_items:
            lines.append(f"Pantry Deductions: Skipped purchasing {', '.join(pantry_items)} because you already have them.")

        if recipes:
            recipe_names = [r.recipe_name for r in recipes]
            lines.append(f"Recipe Support: Planned items align with {', '.join(recipe_names)}.")

        if unmatched_items:
            lines.append(f"Note: Could not find exact catalog items for: {', '.join(unmatched_items)}.")

        return " ".join(lines)

    def _fulfill_snack_basket(self,
                              selected_products: Dict[str, BasketItem],
                              request: UserRequest,
                              catalog: CatalogRetriever,
                              add_product_to_basket,
                              check_pantry,
                              strategy: str = "balanced") -> Dict[str, BasketItem]:
        """Assembles a diverse, ready-to-eat refreshments/snacks basket for trips,
        gatherings, or casual munching, without raw cooking staples.
        """
        people = max(1, request.family_size)
        days = max(1, request.days)
        budget = request.budget

        # Define snack categories with prioritized Pakistani staple SKUs
        snack_tiers = [
            # Tier 1: Savory Crisps & Munchies
            {
                "tier": "Savory Munchies",
                "target_count": max(2, min(5, (people * days) // 2)),
                "skus": ["PROD_161", "PROD_162", "PROD_163", "PROD_152"],
                "keywords": ["chips", "slanty", "nimko", "papad", "peanuts"]
            },
            # Tier 2: Biscuits & Sweet Munchies
            {
                "tier": "Biscuits & Cookies",
                "target_count": max(2, min(4, (people * days) // 2)),
                "skus": ["PROD_164", "PROD_165", "PROD_166"],
                "keywords": ["biscuits", "cookies"]
            },
            # Tier 3: Portable Drinks & Beverages
            {
                "tier": "Beverages & Drinks",
                "target_count": max(2, min(5, people * max(1, days // 2))),
                "skus": ["PROD_168", "PROD_143", "PROD_167", "PROD_169"],
                "keywords": ["juice", "soda", "drink", "cold drink"]
            },
            # Tier 4: Quick Warm Bites / Travel Food
            {
                "tier": "Quick Bites",
                "target_count": max(1, min(3, days)),
                "skus": ["PROD_147", "PROD_170", "PROD_082"],
                "keywords": ["noodles", "macaroni", "cheese", "pasta"]
            },
            # Tier 5: Nuts & Dry Fruits (Healthy energy)
            {
                "tier": "Nuts & Energy",
                "target_count": 1,
                "skus": ["PROD_153", "PROD_156", "PROD_155"],
                "keywords": ["peanuts", "almonds", "raisins", "kaju"]
            }
        ]

        # Allocate round-robin across tiers to ensure balanced variety
        for tier_info in snack_tiers:
            count = 0
            target = tier_info["target_count"]
            # 1. Try curated authentic Pakistani SKUs
            for sku in tier_info["skus"]:
                if count >= target:
                    break
                prod = catalog.get_product(sku)
                if not prod or not prod.availability:
                    continue
                if not catalog._satisfies_diet(prod.dietary_tags, request.dietary_tags):
                    continue
                if any(d in request.dietary_tags for d in ["dairy-free", "lactose-free"]) and catalog.is_dairy_product(prod):
                    continue
                if any(d in request.dietary_tags for d in ["nut-free", "no-nuts"]) and catalog.contains_nuts(prod):
                    continue
                if check_pantry(prod.product_name, prod.keywords):
                    continue

                if add_product_to_basket(prod):
                    count += 1

            # 2. If still need items in tier, search by keywords
            if count < target:
                for kw in tier_info["keywords"]:
                    if count >= target:
                        break
                    cands = catalog.find_eligible_for_item(kw, dietary_tags=request.dietary_tags, strategy=strategy)
                    for cand in cands:
                        if cand.product_id in selected_products:
                            continue
                        # Prevent kitchen cooking staples and bread/buns from sneaking in
                        if any(w in cand.product_name.lower() for w in ["atta", "flour", "oil", "ghee", "masala", "bun", "buns", "bread", "roti"]):
                            continue
                        if check_pantry(cand.product_name, cand.keywords):
                            continue
                        if add_product_to_basket(cand):
                            count += 1
                            break

        # Fill remaining budget with additional beverage or snack units if balance remains
        def current_cost():
            return sum(bi.unit_price * bi.quantity for bi in selected_products.values())

        if (budget - current_cost()) >= 100:
            extra_skus = ["PROD_161", "PROD_164", "PROD_168", "PROD_163", "PROD_147"]
            for sku in extra_skus:
                prod = catalog.get_product(sku)
                if prod and prod.availability and catalog._satisfies_diet(prod.dietary_tags, request.dietary_tags):
                    while (current_cost() + prod.price) <= budget:
                        if prod.product_id in selected_products and selected_products[prod.product_id].quantity >= 4:
                            break
                        if not add_product_to_basket(prod):
                            break

        return selected_products

    def _fulfill_consumption_norms(self,
                                  selected_products: Dict[str, BasketItem],
                                  request: UserRequest,
                                  catalog: CatalogRetriever,
                                  checker: ConstraintChecker) -> Dict[str, BasketItem]:
        """Scales and provisions household staples based on Pakistani per-capita consumption norms.
        Guarantees that total expenditure remains strictly <= request.budget.
        """
        if not catalog.consumption_norms:
            return selected_products

        current_total = checker.total_cost(list(selected_products.values()))
        pantry_lower = [p.lower().strip() for p in request.pantry_items if p.strip()]
        excluded_lower = [e.lower().strip() for e in getattr(request, "excluded_items", []) if e.strip()]
        all_exclusions = set(pantry_lower + excluded_lower)

        for staple in catalog.consumption_norms:
            d_type = staple.get("dietary_type", "all")
            # Dietary checks
            if d_type == "dairy" and any(d in request.dietary_tags for d in ["dairy-free", "lactose-free", "lactose intolerance", "vegan"]):
                continue
            if staple.get("staple_id") in ["STAPLE_MILK", "STAPLE_YOGURT"] and "vegan" in request.dietary_tags:
                continue
            if d_type == "non-vegetarian" and any(d in request.dietary_tags for d in ["vegetarian", "vegan", "veg"]):
                continue
            if staple.get("staple_id") == "STAPLE_EGGS" and any(d in request.dietary_tags for d in ["vegetarian", "vegan", "veg"]):
                continue

            # Check pantry & exclusions
            if any(p in staple["name"].lower() for p in all_exclusions):
                continue

            # Target household demand
            daily = staple.get("daily_grams_per_person", 50.0)
            target_amount = daily * request.family_size * request.days

            # Pick best available compliant product
            best_p = None
            for sku in staple.get("preferred_skus", []):
                p = catalog.get_product(sku)
                if p and p.availability and catalog._satisfies_diet(p.dietary_tags, request.dietary_tags):
                    if any(d in request.dietary_tags for d in ["dairy-free", "lactose-free"]) and catalog.is_dairy_product(p):
                        continue
                    if any(d in request.dietary_tags for d in ["nut-free", "no-nuts"]) and catalog.contains_nuts(p):
                        continue
                    best_p = p
                    break

            if not best_p:
                candidates = catalog.find_eligible_for_item(staple.get("default_keyword", staple["name"]), dietary_tags=request.dietary_tags)
                if candidates:
                    best_p = candidates[0]

            if not best_p:
                continue

            # Determine number of packages needed
            pkg_qty = best_p.package_quantity if best_p.package_quantity > 0 else 1000.0
            if staple.get("unit") == "pcs":
                needed_packs = max(1, round(target_amount / 12.0))
            elif staple.get("unit") == "L":
                needed_packs = max(1, round(target_amount / 1000.0))
            elif best_p.package_unit == "pcs":
                # Item measured in count (e.g. bananas in dozens ~ 120g/banana = ~1.4kg/dozen)
                est_pack_grams = pkg_qty * 120.0
                needed_packs = max(1, round(target_amount / est_pack_grams))
            else:
                needed_packs = max(1, round(target_amount / pkg_qty))

            # Deduct what's already present in the basket for this product
            if best_p.product_id in selected_products:
                existing_qty = selected_products[best_p.product_id].quantity
                needed_packs = max(0, needed_packs - existing_qty)

            # Fit strictly within budget
            while needed_packs > 0 and (current_total + (best_p.price * needed_packs)) > request.budget:
                needed_packs -= 1

            if needed_packs > 0:
                if best_p.product_id in selected_products:
                    selected_products[best_p.product_id].quantity += needed_packs
                else:
                    selected_products[best_p.product_id] = BasketItem(
                        product_id=best_p.product_id,
                        product_name=best_p.product_name,
                        category=best_p.category,
                        brand=best_p.brand,
                        package_size=best_p.package_size,
                        unit_price=best_p.price,
                        quantity=needed_packs
                    )
                current_total += best_p.price * needed_packs

        return selected_products
