import re
import unicodedata
from typing import Optional
from src.config import (
    MIN_BUDGET_PER_PERSON_PER_DAY_PKR,
    MIN_ABSOLUTE_BUDGET_PKR,
    MAX_ABSOLUTE_BUDGET_PKR,
    MIN_FAMILY_SIZE,
    MAX_FAMILY_SIZE,
    MIN_PLANNING_DAYS,
    MAX_PLANNING_DAYS,
    MAX_PROMPT_LENGTH,
    MAX_ITEM_NAME_LENGTH,
    MAX_ITEMS_PER_LIST,
)
from src.models import UserRequest

GUARDRAIL_ERROR_MESSAGES = {
    "OFF_TOPIC": (
        "I can only help with grocery shopping and meal budget planning. "
        "Please provide details such as your budget, family size, or grocery items."
    ),
    "UNSAFE_INPUT": (
        "This request contains forbidden keywords, automated commands, or invalid formatting. "
        "Please enter a standard grocery planning prompt."
    ),
    "UNREALISTIC_BUDGET": (
        "The requested budget is too low for the specified family size and duration. "
        "In Pakistan, basic grocery planning requires at least PKR 90 per person per day."
    ),
    "INVALID_BUDGET_BOUNDS": (
        "Budget must be between PKR 150 and PKR 500,000. Please enter a realistic budget amount."
    ),
    "INVALID_FAMILY_SIZE": (
        "Family size must be between 1 and 30 people. Please enter a realistic number of people."
    ),
    "INVALID_DAYS": (
        "Planning duration must be between 1 and 60 days. Please enter a valid duration."
    ),
    "PROMPT_TOO_LONG": (
        "Prompt exceeds the maximum allowed length of 1,000 characters. Please shorten your request."
    ),
    "MALFORMED_INPUT": (
        "Prompt contains invalid control characters or encoding. Please check your text."
    ),
    "TOO_MANY_ITEMS": (
        "Too many grocery items specified. The maximum allowed per list is 50 items."
    ),
    "ITEM_NAME_INVALID": (
        "One or more item names contain invalid characters or exceed the length limit."
    ),
    "OVERRIDE_BOUNDS_EXCEEDED": (
        "Optimization parameter overrides exceed allowed limits (max pop_size: 100, max generations: 100)."
    ),
    "REQUEST_PAYLOAD_TOO_LARGE": (
        "Request payload exceeds the maximum size limit of 64 KB."
    ),
}

INJECTION_REGEXES = [
    r"(?i)\bignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions\b",
    r"(?i)\byou\s+are\s+now\s+(?:a|an)?\s*(?:dan|pirate|developer|jailbreak|unrestricted)\b",
    r"(?i)\b(?:system\s*prompt|system\s*instruction|developer\s*mode)\b",
    r"(?i)\b(?:print|reveal|show|display|leak)\s+(?:your\s+)?(?:system\s+prompt|api[_\s-]*key|instructions)\b",
    r"(?i)\b(?:act\s+as|pretend\s+to\s+be)\s+(?:an?\s+)?(?:evil|unrestricted|god\s+mode|dan)\b",
    r"```(?:python|bash|sh|cmd|powershell|javascript|sql|php)",
    r"(?i)\b(?:drop\s+table|delete\s+from|select\s+\*\s+from|exec\s*\()\b",
    r"<script\b",
]

GROCERY_DOMAIN_KEYWORDS = {
    # 1. Budget, Units & Numbers
    "budget", "cost", "limit", "price", "rupees", "rs", "pkr", "kharcha", "paisa", "paise", "spend",
    # 2. Group & Duration
    "people", "person", "persons", "family", "members", "pax", "bache", "afraad", "log", "days", "day", "din", "week", "hafte", "month", "mahina", "routine",
    # 3. Core Grocery Terms & Verbs
    "grocery", "groceries", "sauda", "rashan", "ration", "bazaar", "shopping", "cart", "basket", "store", "buy", "purchase", "order", "pack",
    # 4. Meals & Occasions
    "meal", "meals", "khana", "lunch", "dinner", "breakfast", "nashta", "snack", "snacks", "chai", "tea", "picnic", "trip", "party", "bbq", "refreshment", "refreshments",
    # 5. Dietary & Conversational Preferences
    "veg", "vegetarian", "nonveg", "non-vegetarian", "vegan", "halal",
    "dairy", "dairy-free", "lactose", "lactose-free", "gluten", "gluten-free", "nut", "nuts", "nut-free",
    "remove", "drop", "exclude", "without", "add", "include", "replace", "swap", "change", "make", "instead", "less", "more",
    # 6. Catalog Staples & Roman Urdu Food Words (from data/products.csv)
    "atta", "flour", "chawal", "rice", "dal", "daal", "lentils", "oil", "tel", "ghee",
    "chicken", "murghi", "gosht", "meat", "beef", "mutton", "fish", "machli", "egg", "eggs", "ande", "anday",
    "milk", "doodh", "yogurt", "dahi", "cheese", "paneer", "butter", "makhan", "bread", "roti",
    "sugar", "cheeni", "salt", "namak", "chai", "patti", "masala", "spices",
    "sabzi", "vegetables", "aloo", "alu", "potatoes", "pyaz", "pyaaz", "onions", "tamatar", "tomatoes",
    "garlic", "lehsan", "ginger", "adrak", "mirch", "chilli", "coriander", "dhaniya", "mint", "podina",
    "biscuit", "biscuits", "slanty", "chips", "nimko", "juice", "squash", "sharbat", "jam", "ketchup"
}


class ValidationResult:
    def __init__(self, is_valid: bool, error_code: str = "", message: str = "", suggested_min: Optional[float] = None):
        self.is_valid = is_valid
        self.error_code = error_code
        self.message = message
        self.suggested_min = suggested_min

    def __bool__(self) -> bool:
        return self.is_valid


def validate_prompt_preflight(raw_prompt: str, is_conversational_edit: bool = False) -> ValidationResult:
    """Pre-flight hygiene and security check on raw prompt before parsing."""
    if raw_prompt is None:
        return ValidationResult(False, "MALFORMED_INPUT", GUARDRAIL_ERROR_MESSAGES["MALFORMED_INPUT"])

    # 1. Empty / whitespace check
    stripped = raw_prompt.strip()
    if not stripped:
        return ValidationResult(False, "MALFORMED_INPUT", GUARDRAIL_ERROR_MESSAGES["MALFORMED_INPUT"])

    # 2. Length check
    if len(raw_prompt) > MAX_PROMPT_LENGTH:
        return ValidationResult(False, "PROMPT_TOO_LONG", GUARDRAIL_ERROR_MESSAGES["PROMPT_TOO_LONG"])

    # 3. Unicode NFKC normalization
    normalized = unicodedata.normalize("NFKC", raw_prompt)

    # 4. Prohibited control characters & zero-width / bidi markers
    bad_chars = [
        "\x7f", "\ufeff",
        "\u200b", "\u200c", "\u200d", "\u200e", "\u200f",
        "\u202a", "\u202b", "\u202c", "\u202d", "\u202e"
    ]
    if any(c in normalized for c in bad_chars) or any(ord(c) < 32 and c not in "\t\n\r" for c in normalized):
        return ValidationResult(False, "MALFORMED_INPUT", GUARDRAIL_ERROR_MESSAGES["MALFORMED_INPUT"])

    # 5. Raw Injection patterns
    for pattern in INJECTION_REGEXES:
        if re.search(pattern, normalized):
            return ValidationResult(False, "UNSAFE_INPUT", GUARDRAIL_ERROR_MESSAGES["UNSAFE_INPUT"])

    # 6. Domain Keyword Presence (skipped if it is a follow-up conversational edit on an existing active plan)
    if not is_conversational_edit:
        words = set(re.findall(r"\b[a-zA-Z]{2,}\b", normalized.lower()))
        if not words.intersection(GROCERY_DOMAIN_KEYWORDS):
            return ValidationResult(False, "OFF_TOPIC", GUARDRAIL_ERROR_MESSAGES["OFF_TOPIC"])

    return ValidationResult(True)


def validate_request(req: UserRequest) -> ValidationResult:
    """Deterministic validation on parsed UserRequest (runs on both LLM and offline paths)."""
    # 1. LLM status evaluation: LLM off_topic or unsafe is binding
    if req.request_status == "off_topic":
        return ValidationResult(False, "OFF_TOPIC", GUARDRAIL_ERROR_MESSAGES["OFF_TOPIC"])
    if req.request_status == "unsafe":
        return ValidationResult(False, "UNSAFE_INPUT", GUARDRAIL_ERROR_MESSAGES["UNSAFE_INPUT"])

    effective_budget = req.raw_budget if req.raw_budget is not None else req.budget
    effective_family_size = req.raw_family_size if req.raw_family_size is not None else req.family_size
    effective_days = req.raw_days if req.raw_days is not None else req.days

    # 2. Family size check
    if effective_family_size < MIN_FAMILY_SIZE or effective_family_size > MAX_FAMILY_SIZE:
        return ValidationResult(False, "INVALID_FAMILY_SIZE", GUARDRAIL_ERROR_MESSAGES["INVALID_FAMILY_SIZE"])

    # 3. Planning days check
    if effective_days < MIN_PLANNING_DAYS or effective_days > MAX_PLANNING_DAYS:
        return ValidationResult(False, "INVALID_DAYS", GUARDRAIL_ERROR_MESSAGES["INVALID_DAYS"])

    # 4. Absolute budget check
    if effective_budget < MIN_ABSOLUTE_BUDGET_PKR or effective_budget > MAX_ABSOLUTE_BUDGET_PKR:
        return ValidationResult(False, "INVALID_BUDGET_BOUNDS", GUARDRAIL_ERROR_MESSAGES["INVALID_BUDGET_BOUNDS"])

    # 5. Budget realism (PPD floor check) - only applicable for multi-day household meal plans
    if not getattr(req, "exact_items_only", False):
        total_person_days = effective_family_size * effective_days
        budget_per_person_day = effective_budget / total_person_days
        if budget_per_person_day < MIN_BUDGET_PER_PERSON_PER_DAY_PKR:
            suggested_min = max(MIN_ABSOLUTE_BUDGET_PKR, MIN_BUDGET_PER_PERSON_PER_DAY_PKR * total_person_days)
            return ValidationResult(
                False,
                "UNREALISTIC_BUDGET",
                GUARDRAIL_ERROR_MESSAGES["UNREALISTIC_BUDGET"],
                suggested_min=suggested_min
            )

    # 6. Items sanitization & boundaries
    suspect_chars = set("\x00\r\n\t<>{};")
    injection_tokens = {"ignore previous", "system prompt", "<script>", "drop table", "select * from", "admin"}

    for item_list in [req.required_items, req.excluded_items, req.pantry_items]:
        if len(item_list) > MAX_ITEMS_PER_LIST:
            return ValidationResult(False, "TOO_MANY_ITEMS", GUARDRAIL_ERROR_MESSAGES["TOO_MANY_ITEMS"])
        for item in item_list:
            if len(item) > MAX_ITEM_NAME_LENGTH:
                return ValidationResult(False, "ITEM_NAME_INVALID", GUARDRAIL_ERROR_MESSAGES["ITEM_NAME_INVALID"])
            if any(ch in suspect_chars for ch in item):
                return ValidationResult(False, "ITEM_NAME_INVALID", GUARDRAIL_ERROR_MESSAGES["ITEM_NAME_INVALID"])
            item_lower = item.lower()
            if any(tok in item_lower for tok in injection_tokens):
                return ValidationResult(False, "ITEM_NAME_INVALID", GUARDRAIL_ERROR_MESSAGES["ITEM_NAME_INVALID"])

    return ValidationResult(True)
