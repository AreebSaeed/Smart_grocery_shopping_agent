"""Smart Grocery Shopping Agent - Core Package"""
__version__ = "1.0.0"

from src.parser import RequestParser
from src.catalog import CatalogRetriever
from src.checker import ConstraintChecker
from src.optimizer import BasketOptimizer
from src.models import UserRequest, BasketItem, PlanResult, Product, Recipe

