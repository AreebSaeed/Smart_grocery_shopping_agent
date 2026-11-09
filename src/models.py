from dataclasses import dataclass, field
from typing import List, Optional
from pydantic import BaseModel, Field
from src.config import DEFAULT_BUDGET, DEFAULT_FAMILY_SIZE, DEFAULT_DAYS


class ParsedRequestSchema(BaseModel):
    """Pydantic validation schema for LLM structured output extraction."""
    request_status: str = Field(default="ok", description="'ok', 'off_topic', or 'unsafe'")
    status_reason: Optional[str] = Field(default=None, description="Explanation when request is not ok")
    budget: float = Field(default=DEFAULT_BUDGET, description="Total budget in PKR (positive numeric)")
    family_size: int = Field(default=DEFAULT_FAMILY_SIZE, description="Number of people in household (integer >= 1)")
    days: int = Field(default=DEFAULT_DAYS, description="Planning duration in days (integer >= 1)")
    dietary_tags: List[str] = Field(default_factory=list, description="Dietary tags e.g. vegetarian, vegan, halal")
    required_items: List[str] = Field(default_factory=list, description="Explicit items or meals required")
    pantry_items: List[str] = Field(default_factory=list, description="Items user already possesses")
    excluded_items: List[str] = Field(default_factory=list, description="Items user explicitly wants to exclude or remove")
    basket_type: str = Field(default="meals", description="Type of basket: 'meals', 'snacks', 'breakfast', or 'party'")
    exact_items_only: bool = Field(default=False, description="True if user explicitly requested only specific items (e.g. 'only rice', 'consisting of only X', 'just buy X', 'nothing else')")



@dataclass
class Product:
    product_id: str
    product_name: str
    category: str
    sub_category: str
    brand: str
    price: float
    package_quantity: float
    package_unit: str
    package_size: str
    availability: bool
    dietary_tags: List[str]
    description: str
    keywords: List[str]
    meal_type: str = "pantry_staple"
    regional_name: str = ""
    common_dishes: str = ""
    nutrition_profile: str = ""
    shelf_life_days: int = 180


@dataclass
class RecipeIngredient:
    name: str
    quantity: str
    product_id: Optional[str] = None


@dataclass
class Recipe:
    recipe_id: str
    recipe_name: str
    cuisine: str
    dietary_tags: List[str]
    servings: int
    description: str
    ingredients: List[RecipeIngredient]
    meal_type: str = "lunch/dinner"
    prep_time_mins: int = 40
    difficulty: str = "medium"
    course: str = "Main Course"
    keywords: List[str] = field(default_factory=list)


@dataclass
class BasketItem:
    product_id: str
    product_name: str
    category: str
    brand: str = ""
    package_size: str = "1 pack"
    unit_price: float = 0.0
    quantity: int = 1

    @property
    def subtotal(self) -> float:
        return round(self.unit_price * self.quantity, 2)


@dataclass
class UserRequest:
    budget: float
    family_size: int
    days: int
    dietary_tags: List[str] = field(default_factory=list)
    required_items: List[str] = field(default_factory=list)
    pantry_items: List[str] = field(default_factory=list)
    excluded_items: List[str] = field(default_factory=list)
    raw_prompt: str = ""
    strategy: str = "balanced"  # "balanced", "budget_saver", or "premium"
    basket_type: str = "meals"  # "meals", "snacks", "breakfast", or "party"
    request_status: str = "ok"
    status_reason: Optional[str] = None
    raw_budget: Optional[float] = None
    raw_family_size: Optional[int] = None
    raw_days: Optional[int] = None
    exact_items_only: bool = False



@dataclass
class PlanResult:
    items: List[BasketItem]
    total_cost: float
    remaining_budget: float
    is_feasible: bool
    suggested_recipes: List[Recipe] = field(default_factory=list)
    violations: List[str] = field(default_factory=list)
    explanation: str = ""
