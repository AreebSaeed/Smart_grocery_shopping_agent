"""
ChromaDB Semantic Vector Store & RAG Module
===========================================
Implements dense semantic search over Pakistani recipe knowledge base and
supermarket product catalog with rich metadata (meal_type, regional_name,
common_dishes, nutrition_profile, prep_time).
"""

from pathlib import Path
from typing import List, Optional
from src.catalog import CatalogRetriever
from src.models import Recipe, Product

PROJECT_ROOT = Path(__file__).parent.parent
DEFAULT_CHROMA_DIR = PROJECT_ROOT / "data" / "chroma_db"
SCHEMA_VERSION = "v2_enriched"


class CatalogRAG:
    """Retrieves planning context from bundled datasets without a vector store."""

    def __init__(self, catalog: CatalogRetriever):
        self.catalog = catalog

    def search_recipes(self, query: str, n_results: int = 3,
                       dietary_tags: Optional[List[str]] = None,
                       meal_type: Optional[str] = None) -> List[Recipe]:
        if not query.strip():
            return []
        matches = self.catalog.search_recipes(query, dietary_tags=dietary_tags)
        return [recipe for recipe in matches if not meal_type or recipe.meal_type == meal_type][:n_results]

    def search_products(self, query: str, n_results: int = 5,
                        dietary_tags: Optional[List[str]] = None,
                        meal_type: Optional[str] = None) -> List[Product]:
        if not query.strip():
            return []
        matches = self.catalog.search_products(query, dietary_tags=dietary_tags)
        return [product for product in matches if not meal_type or product.meal_type == meal_type][:n_results]

    def get_rag_context(self,
                        query: str,
                        dietary_tags: Optional[List[str]] = None,
                        basket_type: Optional[str] = None) -> str:
        """Constructs an augmented RAG context summarizing recipe and product matches."""
        target_meal_type = "snack/refreshment" if basket_type == "snacks" else None
        matched_recipes = self.search_recipes(query, n_results=3, dietary_tags=dietary_tags, meal_type=target_meal_type)
        matched_products = self.search_products(query, n_results=4, dietary_tags=dietary_tags, meal_type=target_meal_type)

        context_parts = []
        if matched_recipes:
            context_parts.append("Relevant Pakistani Recipes:")
            for r in matched_recipes:
                ing_names = [i.name for i in r.ingredients[:4]]
                course_str = getattr(r, "course", "Main Course")
                context_parts.append(f" - {r.recipe_name} ({r.cuisine} · {course_str}): {r.description} Key items: {', '.join(ing_names)}")

        if matched_products:
            context_parts.append("Available Catalog Products:")
            for p in matched_products:
                regional = f" ({p.regional_name})" if getattr(p, "regional_name", "") else ""
                context_parts.append(f" - {p.product_name}{regional} ({p.package_size}) @ Rs. {p.price:.0f} [{p.category}]")

        return "\n".join(context_parts)


class ChromaRAG(CatalogRAG):
    """Manages embedded ChromaDB vector collections for semantic recipe and product retrieval."""

    def __init__(self,
                 catalog: Optional[CatalogRetriever] = None,
                 persist_dir: Optional[Path] = DEFAULT_CHROMA_DIR,
                 in_memory: bool = False,
                 reindex: bool = False):
        import chromadb

        super().__init__(catalog or CatalogRetriever())
        self.persist_dir = persist_dir

        if in_memory:
            self.client = chromadb.Client()
        else:
            self.persist_dir.mkdir(parents=True, exist_ok=True)
            self.client = chromadb.PersistentClient(path=str(self.persist_dir))

        self.recipes_col = self.client.get_or_create_collection(
            name="recipes",
            metadata={"description": "Pakistani family recipes with meal_type and prep details"}
        )
        self.products_col = self.client.get_or_create_collection(
            name="products",
            metadata={"description": "Pakistani catalog products with rich regional metadata"}
        )

        self._ensure_indexed(force_reindex=reindex)

    def _ensure_indexed(self, force_reindex: bool = False):
        """Populates or refreshes vector collections with rich metadata and search text."""
        # Check if recipes collection needs indexing
        need_reindex_recipes = force_reindex or self.recipes_col.count() < len(self.catalog.recipes)
        if not need_reindex_recipes:
            # A full collection can still need rebuilding if its metadata predates meal-type filtering.
            sample = self.recipes_col.get(limit=1, include=["metadatas"])
            if sample and sample.get("metadatas") and "meal_type" not in sample["metadatas"][0]:
                need_reindex_recipes = True

        if need_reindex_recipes:
            try:
                self.client.delete_collection("recipes")
            except Exception:
                pass
            self.recipes_col = self.client.create_collection(name="recipes")

            docs = []
            ids = []
            metas = []
            for r in self.catalog.recipes:
                ing_str = ", ".join(i.name for i in r.ingredients)
                kw_str = ", ".join(getattr(r, "keywords", []))
                text = (
                    f"Recipe: {r.recipe_name} ({r.cuisine}). Course: {getattr(r, 'course', 'Main Course')}. "
                    f"Meal Type: {getattr(r, 'meal_type', 'lunch/dinner')}. "
                    f"Prep Time: {getattr(r, 'prep_time_mins', 40)} minutes. Difficulty: {getattr(r, 'difficulty', 'medium')}. "
                    f"{r.description} Key Ingredients: {ing_str}. "
                    f"Search Terms: {kw_str}."
                )
                docs.append(text)
                ids.append(r.recipe_id)
                metas.append({
                    "recipe_id": r.recipe_id,
                    "recipe_name": r.recipe_name,
                    "cuisine": r.cuisine,
                    "meal_type": getattr(r, "meal_type", "lunch/dinner"),
                    "course": getattr(r, "course", "Main Course"),
                    "difficulty": getattr(r, "difficulty", "medium"),
                    "prep_time_mins": int(getattr(r, "prep_time_mins", 40)),
                    "dietary_tags": ";".join(r.dietary_tags)
                })
            self.recipes_col.add(documents=docs, ids=ids, metadatas=metas)

        # Check if products collection needs indexing
        need_reindex_products = force_reindex or self.products_col.count() < len(self.catalog.products)
        if not need_reindex_products:
            sample_p = self.products_col.get(limit=1, include=["metadatas"])
            if sample_p and sample_p.get("metadatas") and "meal_type" not in sample_p["metadatas"][0]:
                need_reindex_products = True

        if need_reindex_products:
            try:
                self.client.delete_collection("products")
            except Exception:
                pass
            self.products_col = self.client.create_collection(name="products")

            docs = []
            ids = []
            metas = []
            for p in self.catalog.products:
                kw_str = ", ".join(p.keywords)
                meal_type = getattr(p, "meal_type", "pantry_staple")
                regional = getattr(p, "regional_name", "")
                dishes = getattr(p, "common_dishes", "")
                nutrition = getattr(p, "nutrition_profile", "")
                text = (
                    f"Product: {p.product_name} (Urdu / Regional: {regional}) by {p.brand}. "
                    f"Department: {p.category} > {p.sub_category}. Meal Role: {meal_type}. "
                    f"Package Size: {p.package_size}. Nutrition: {nutrition}. "
                    f"Common Pakistani Dishes: {dishes}. "
                    f"Description: {p.description}. Keywords: {kw_str}."
                )
                docs.append(text)
                ids.append(p.product_id)
                metas.append({
                    "product_id": p.product_id,
                    "product_name": p.product_name,
                    "category": p.category,
                    "sub_category": p.sub_category,
                    "brand": p.brand,
                    "price": float(p.price),
                    "meal_type": meal_type,
                    "regional_name": regional,
                    "dietary_tags": ";".join(p.dietary_tags),
                    "availability": "true" if p.availability else "false"
                })
            self.products_col.add(documents=docs, ids=ids, metadatas=metas)

    def search_recipes(self,
                       query: str,
                       n_results: int = 3,
                       dietary_tags: Optional[List[str]] = None,
                       meal_type: Optional[str] = None) -> List[Recipe]:
        """Performs dense semantic vector search for matching recipes with metadata filtering."""
        if not query.strip():
            return []

        clean_tags = [t.lower().strip() for t in (dietary_tags or [])]
        k = min(n_results * 3, max(6, self.recipes_col.count()))
        
        where_filter = None
        if meal_type:
            where_filter = {"meal_type": meal_type}

        results = self.recipes_col.query(
            query_texts=[query],
            n_results=k,
            where=where_filter
        )

        matched_recipes: List[Recipe] = []
        if results and results.get("ids") and results["ids"][0]:
            for r_id in results["ids"][0]:
                r = self.catalog.get_recipe(r_id)
                if not r:
                    continue
                # Apply dietary filter
                if clean_tags and not self.catalog._satisfies_diet(r.dietary_tags, clean_tags):
                    continue
                matched_recipes.append(r)
                if len(matched_recipes) >= n_results:
                    break

        return matched_recipes

    def search_products(self,
                        query: str,
                        n_results: int = 5,
                        dietary_tags: Optional[List[str]] = None,
                        meal_type: Optional[str] = None,
                        max_distance: float = 1.65) -> List[Product]:
        """Performs dense semantic vector search for matching catalog products with metadata filtering."""
        if not query.strip():
            return []

        clean_tags = [t.lower().strip() for t in (dietary_tags or [])]
        k = min(n_results * 3, max(10, self.products_col.count()))

        where_filter = None
        if meal_type:
            where_filter = {"meal_type": meal_type}

        results = self.products_col.query(
            query_texts=[query],
            n_results=k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        matched_prods: List[Product] = []
        if results and results.get("ids") and results["ids"][0]:
            ids_list = results["ids"][0]
            distances = results.get("distances", [[]])[0] if results.get("distances") else []
            for idx, p_id in enumerate(ids_list):
                if distances and idx < len(distances) and distances[idx] > max_distance:
                    # Ignore distant irrelevant matches
                    continue
                p = self.catalog.get_product(p_id)
                if not p or not p.availability:
                    continue
                if clean_tags and not self.catalog._satisfies_diet(p.dietary_tags, clean_tags):
                    continue
                matched_prods.append(p)
                if len(matched_prods) >= n_results:
                    break

        return matched_prods
