"""
StockUp · Smart Grocery Shopping Agent API & Server
----------------------------------------------------
Flask backend providing REST endpoints for the StockUp React/TypeScript UI:
  - GET  /api/health       -> System health & loaded dataset counts
  - POST /api/plan         -> Optimizes a budget & diet-compliant Pakistani grocery basket
  - GET  /api/catalog      -> 170 Pakistani supermarket SKUs (1 INR = 3 PKR)
  - GET  /api/recipes      -> 35 Pakistani everyday family recipes
  - GET  /api/norms        -> 16 HIES household consumption benchmarks
  - GET  /*                -> Serves the production-built React/Tailwind frontend

Run command: python server.py (runs on http://127.0.0.1:5000)
"""

import os
import time
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

from src.catalog import CatalogRetriever
from src.checker import ConstraintChecker
from src.optimizer import BasketOptimizer
from src.parser import RequestParser
from src.rag import CatalogRAG, ChromaRAG
from src.guardrails import validate_prompt_preflight, validate_request, GUARDRAIL_ERROR_MESSAGES
from src.config import (
    DEFAULT_LLM_PROVIDER,
    MAX_REQUEST_BODY_BYTES,
    MAX_POP_SIZE,
    MAX_GENERATIONS,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    GROQ_API_KEY,
    GROQ_MODEL,
)

FRONTEND_DIST = os.path.join(os.path.dirname(__file__), "frontend", "dist")
app = Flask(__name__, static_folder=FRONTEND_DIST if os.path.exists(FRONTEND_DIST) else None, static_url_path="")
CORS(app)

def generate_conversational_response(
    user_prompt: str,
    days: int,
    family_size: int,
    budget: float,
    total_cost: float,
    items_count: int,
    dietary_tags: list,
    basket_type: str,
    is_conversational_edit: bool = False,
    exact_items_only: bool = False,
    provider: str = "gemini"
) -> str:
    """Uses a compact, token-efficient LLM prompt (approx. 80-120 input tokens)
    to generate natural, authentic AI assistant responses instead of rigid templates.
    """
    if provider == "offline" or not (GEMINI_API_KEY or OPENAI_API_KEY or GROQ_API_KEY):
        if exact_items_only:
            return f"Done! I've prepared your cart consisting of only your requested item(s) for a total of Rs. {total_cost:,.0f}."
        if is_conversational_edit:
            return f"All set! I've updated your plan based on '{user_prompt}', keeping everything balanced within your Rs. {budget:,.0f} budget."
        return f"Done! I built a balanced {days}-day plan with {items_count} items for {family_size} people within your Rs. {budget:,.0f} budget."

    diet_str = ", ".join(dietary_tags) if dietary_tags else "standard"
    if exact_items_only:
        status_hint = f"The user requested a cart consisting strictly of their specified items: '{user_prompt}'. Cart contains ONLY those items."
    elif is_conversational_edit:
        status_hint = f"The user made a follow-up request/edit: '{user_prompt}'."
    else:
        status_hint = f"Initial request: '{user_prompt}'."

    actual_total_formatted = f"Rs. {total_cost:,.0f}"
    mini_prompt = (
        "You are StockUp, a smart, friendly Pakistani grocery shopping AI.\n"
        f"{status_hint}\n"
        f"Verified cart totals: {days} days, {family_size} people, {items_count} items. "
        f"Actual Total Cost: {actual_total_formatted} (do not alter, invent, or guess any other total). "
        f"Budget: Rs. {budget:,.0f}. Diet: {diet_str}. Basket: {basket_type}.\n"
        "Task: Write a concise, natural, conversational 1-2 sentence assistant reply directly to the user. "
        "Use neutral, universally inclusive greetings (e.g. 'Hello', 'Hi', or no greeting). Do NOT use religious greetings like 'Assalam-o-Alaikum'. "
        "Acknowledge the specific change or request naturally (e.g., if they asked for vegan, confirm animal products were excluded; if they asked for only specific items, confirm the cart contains only those items). "
        f"If you mention the cart total, you MUST state exactly {actual_total_formatted}. "
        "Do NOT use markdown code fences, JSON, or quotes."
    )

    try:
        if (provider == "gemini" or not OPENAI_API_KEY) and GEMINI_API_KEY:
            from google import genai
            client = genai.Client(api_key=GEMINI_API_KEY)
            # Use fast flash model for conversational turn
            model_to_use = GEMINI_MODEL or "gemini-2.5-flash"
            resp = client.models.generate_content(
                model=model_to_use,
                contents=mini_prompt
            )
            msg = resp.text.strip().replace('"', '').replace('```', '')
            if msg:
                return msg
        else:
            api_key = OPENAI_API_KEY if provider == "openai" else GROQ_API_KEY
            base_url = "https://api.groq.com/openai/v1" if provider == "groq" else None
            from openai import OpenAI
            client = OpenAI(api_key=api_key, base_url=base_url)
            model_to_use = GROQ_MODEL if provider == "groq" else OPENAI_MODEL
            resp = client.chat.completions.create(
                model=model_to_use,
                messages=[{"role": "user", "content": mini_prompt}],
                max_tokens=90,
                temperature=0.4
            )
            msg = resp.choices[0].message.content.strip().replace('"', '').replace('```', '')
            if msg:
                return msg
    except Exception as e:
        print(f"[Conversational LLM Warning] {e}")

    # Fallback if LLM API call fails
    if is_conversational_edit:
        return f"Got it! I've updated your plan based on '{user_prompt}', keeping everything balanced with {items_count} items within your budget."
    return f"Done! I've curated a {days}-day plan with {items_count} items for {family_size} people within your Rs. {budget:,.0f} budget."

@app.before_request
def check_request_size():
    if request.content_length and request.content_length > MAX_REQUEST_BODY_BYTES:
        return jsonify({
            "success": False,
            "error_code": "REQUEST_PAYLOAD_TOO_LARGE",
            "error": GUARDRAIL_ERROR_MESSAGES["REQUEST_PAYLOAD_TOO_LARGE"]
        }), 400


# Initialize singletons
catalog = CatalogRetriever()
optimizer = BasketOptimizer()
rag = CatalogRAG(catalog) if os.getenv("VERCEL") == "1" else ChromaRAG(catalog=catalog)

DEPT_COLORS = {
    "Protein": "#e8713a",
    "Produce": "#64a84f",
    "Pantry": "#d4a434",
    "Dairy": "#5d9eb3"
}

def map_dept(category: str) -> str:
    cat_lower = category.lower()
    if any(k in cat_lower for k in ["meat", "seafood", "poultry", "fish", "chicken", "beef", "mutton"]):
        return "Protein"
    elif any(k in cat_lower for k in ["vegetable", "fruit", "sabzi"]):
        return "Produce"
    elif any(k in cat_lower for k in ["dairy", "egg"]):
        return "Dairy"
    else:
        return "Pantry"

def assign_tag(product_name: str, dept: str) -> str:
    p_lower = product_name.lower()
    if dept == "Protein":
        return "High protein" if "chicken" in p_lower or "beef" in p_lower else ("Omega-3" if "fish" in p_lower or "surmai" in p_lower else "Protein")
    elif dept == "Produce":
        return "Seasonal" if any(w in p_lower for w in ["tamatar", "palak", "gobi", "matar"]) else "Fresh"
    elif dept == "Dairy":
        return "12 pack" if "egg" in p_lower else "Fresh dairy"
    elif dept == "Pantry":
        return "Staple" if any(w in p_lower for w in ["atta", "rice", "dal", "oil", "flour"]) else ""
    return ""

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "service": "StockUp Smart Grocery Shopping Agent API",
        "version": "1.0",
        "products_count": len(catalog.products),
        "recipes_count": len(catalog.recipes),
        "norms_count": len(catalog.consumption_norms)
    })

@app.route("/api/plan", methods=["POST"])
def generate_plan():
    t0 = time.time()
    data = request.get_json() or {}
    user_prompt = data.get("prompt", "Plan 7 days for 2 people who eat non-veg").strip()
    provider = data.get("provider", "offline" if app.config.get("TESTING") else DEFAULT_LLM_PROVIDER)
    strategy = data.get("strategy", "balanced")
    opt_mode = data.get("optimizer", "ga").lower().strip()
    sel_method = data.get("selection", "tournament").lower().strip()
    mut_method = data.get("mutation", "swap").lower().strip()

    history = data.get("history", [])
    current_plan = data.get("current_plan")
    is_conversational = bool(current_plan or history)

    # Pre-flight guardrail validation on raw prompt
    preflight = validate_prompt_preflight(user_prompt, is_conversational_edit=is_conversational)
    if not preflight.is_valid:
        return jsonify({
            "success": False,
            "error_code": preflight.error_code,
            "error": preflight.message
        }), 400

    # Manual overrides if supplied from UI controls
    manual_overrides = {}
    if data.get("budget"):
        manual_overrides["budget"] = float(data["budget"])
    if data.get("family_size"):
        manual_overrides["family_size"] = int(data["family_size"])
    if data.get("days"):
        manual_overrides["days"] = int(data["days"])
    if data.get("dietary_tags"):
        manual_overrides["dietary_tags"] = data["dietary_tags"]
    if data.get("pantry_items"):
        manual_overrides["pantry_items"] = data["pantry_items"]
    manual_overrides["strategy"] = strategy

    # 1. Parse request (LLM or heuristic) with conversational history & active plan edits
    parser = RequestParser(provider=provider)
    parsed_req = parser.parse(
        user_prompt,
        manual_overrides=manual_overrides,
        conversation_history=history,
        current_plan=current_plan
    )
    parsed_req.strategy = strategy

    # Check the merged request after the parser applies UI overrides and prior-plan context.
    val_result = validate_request(parsed_req)
    if not val_result.is_valid:
        resp_payload = {
            "success": False,
            "error_code": val_result.error_code,
            "error": val_result.message
        }
        if val_result.suggested_min is not None:
            resp_payload["suggested_minimum_budget"] = val_result.suggested_min
        return jsonify(resp_payload), 400

    # 2. Semantic Vector RAG Context (ChromaDB)
    target_basket = getattr(parsed_req, "basket_type", "meals")
    target_meal = "snack/refreshment" if target_basket == "snacks" else None
    rag_context = rag.get_rag_context(user_prompt, dietary_tags=parsed_req.dietary_tags, basket_type=target_basket)
    semantic_products = rag.search_products(user_prompt, n_results=3, dietary_tags=parsed_req.dietary_tags, meal_type=target_meal)

    # 2. Check and Optimize (GA or Greedy)
    checker = ConstraintChecker(budget=parsed_req.budget, dietary_restrictions=parsed_req.dietary_tags)
    if opt_mode == "greedy":
        plan_result = optimizer.greedy(parsed_req, catalog=catalog, checker=checker)
    else:
        pop_size = min(max(10, int(data.get("pop_size", 30))), MAX_POP_SIZE)
        generations = min(max(5, int(data.get("generations", 40))), MAX_GENERATIONS)
        plan_result = optimizer.optimize(
            parsed_req,
            catalog=catalog,
            checker=checker,
            pop_size=pop_size,
            generations=generations,
            selection=sel_method,
            mutation=mut_method,
            seed=int(data.get("seed", 42))
        )

    exec_time = round(max(0.6, time.time() - t0), 1)

    # 3. Format item rows into Figma category structure
    dept_totals = {"Protein": 0.0, "Produce": 0.0, "Pantry": 0.0, "Dairy": 0.0}
    category_items = {"Protein": [], "Produce": [], "Pantry": [], "Dairy": []}
    all_items = []

    for bi in plan_result.items:
        prod = catalog.get_product(bi.product_id)
        cat_name = prod.category if prod else bi.category
        dept = map_dept(cat_name)
        color = DEPT_COLORS[dept]
        tag = assign_tag(bi.product_name, dept)
        
        dept_totals[dept] += bi.subtotal
        
        # Check if this specific item has an eligible substitute that saves money
        item_swap = None
        subs = catalog.get_substitutes(bi.product_id)
        if subs:
            # Find the best substitute that actually DECREASES the price (savings > 0)
            cheaper_subs = []
            for s in subs:
                sub_p = s.get("product")
                if sub_p and sub_p.availability and checker.check_product_dietary(sub_p):
                    orig_price = prod.price if prod else bi.unit_price
                    unit_savings = orig_price - sub_p.price
                    if unit_savings > 0:  # Only suggest if it strictly decreases the price
                        cheaper_subs.append((unit_savings, sub_p, s.get("reason", "")))
            
            if cheaper_subs:
                cheaper_subs.sort(key=lambda x: -x[0])  # Pick max savings
                savings, sub_p, reason = cheaper_subs[0]
                item_detail_swap = f"{sub_p.package_size} · {sub_p.brand}" if sub_p.brand else sub_p.package_size
                item_swap = {
                    "substituteId": sub_p.product_id,
                    "substituteName": sub_p.product_name,
                    "substitutePrice": sub_p.price,
                    "substituteDetail": item_detail_swap,
                    "substituteCategory": map_dept(sub_p.category),
                    "savings": savings,
                    "reason": reason,
                    "text": f"Switch to {sub_p.product_name} and save about Rs. {savings:,.0f} per pack."
                }

        item_detail = f"{bi.package_size} · {bi.brand}" if bi.brand else bi.package_size
        item_dict = {
            "id": bi.product_id,
            "name": bi.product_name,
            "detail": item_detail,
            "price": bi.subtotal,
            "unitPrice": bi.unit_price,
            "quantity": bi.quantity,
            "category": dept,
            "color": color,
            "tag": tag,
            "swap": item_swap
        }
        category_items[dept].append(item_dict)
        all_items.append(item_dict)

    # Build categories list for Figma frontend
    categories_output = []
    for dept_name in ["Protein", "Produce", "Pantry", "Dairy"]:
        categories_output.append({
            "name": dept_name,
            "color": DEPT_COLORS[dept_name],
            "total": round(dept_totals[dept_name], 2),
            "items": category_items[dept_name]
        })

    # 4. Generate dynamic headline & description matching Figma
    is_snack_basket = getattr(parsed_req, "basket_type", "meals") == "snacks"
    is_exact_basket = getattr(parsed_req, "exact_items_only", False)
    duration_str = "A month" if parsed_req.days >= 25 else ("A week" if parsed_req.days >= 6 else f"{parsed_req.days} days")
    
    if is_exact_basket:
        items_str = ", ".join(parsed_req.required_items) if parsed_req.required_items else "requested items"
        headline = f"Custom basket with only {items_str}."
        description = f"Cart curated exclusively with your requested item(s) within your Rs. {parsed_req.budget:,.0f} budget."
    elif is_snack_basket:
        headline = f"{duration_str} of travel snacks & refreshments, thoughtfully packed."
        description = f"Curated ready-to-eat Pakistani refreshments, munchies, and drinks for {parsed_req.family_size} people."
    else:
        is_non_veg = "non-vegetarian" in parsed_req.dietary_tags or not any(d in parsed_req.dietary_tags for d in ["vegetarian", "vegan"])
        headline = f"{duration_str} of good food, thoughtfully planned."
        diet_desc = "non-vegetarian" if is_non_veg else "wholesome vegetarian"
        description = f"Balanced {diet_desc} meals for {parsed_req.family_size}, with flexible ingredients and minimal food waste."

    # Conversational natural AI response (concise, low-token)
    assistant_msg = generate_conversational_response(
        user_prompt=user_prompt,
        days=parsed_req.days,
        family_size=parsed_req.family_size,
        budget=parsed_req.budget,
        total_cost=plan_result.total_cost,
        items_count=len(all_items),
        dietary_tags=parsed_req.dietary_tags,
        basket_type=getattr(parsed_req, "basket_type", "meals"),
        is_conversational_edit=is_conversational,
        exact_items_only=is_exact_basket,
        provider=provider
    )

    # 5. Smart Swap Recommendation from catalog substitutions
    smart_swap = None
    for bi in plan_result.items:
        subs = catalog.get_substitutes(bi.product_id)
        if subs:
            orig_p = catalog.get_product(bi.product_id)
            sub_p = subs[0]["product"]
            savings = max(0.0, orig_p.price - sub_p.price)
            smart_swap = {
                "originalId": orig_p.product_id,
                "originalName": orig_p.product_name,
                "substituteId": sub_p.product_id,
                "substituteName": sub_p.product_name,
                "savings": savings,
                "reason": subs[0]["reason"],
                "text": f"Choose {sub_p.product_name} and save about Rs. {savings:,.0f} without changing your meal plan." if savings > 0 else f"Choose {sub_p.product_name} for equivalent culinary nutrition."
            }
            break

    # 6. Suggested meal recipes
    recipes_output = [
        {
            "id": r.recipe_id,
            "name": r.recipe_name,
            "cuisine": r.cuisine,
            "servings": r.servings,
            "description": r.description
        }
        for r in plan_result.suggested_recipes
    ]

    return jsonify({
        "success": True,
        "prompt": user_prompt,
        "plan": {
            "days": parsed_req.days,
            "family_size": parsed_req.family_size,
            "budget": parsed_req.budget,
            "dietary_tags": parsed_req.dietary_tags,
            "strategy": parsed_req.strategy,
            "optimizer": opt_mode,
            "selection": sel_method,
            "mutation": mut_method,
            "basket_type": getattr(parsed_req, "basket_type", "meals"),
            "message": assistant_msg,
            "headline": headline,
            "description": description,
            "total_cost": plan_result.total_cost,
            "remaining_budget": plan_result.remaining_budget,
            "is_feasible": plan_result.is_feasible,
            "violations": plan_result.violations,
            "explanation": plan_result.explanation,
            "categories": categories_output,
            "items": all_items,
            "smart_swap": smart_swap,
            "suggested_recipes": recipes_output,
            "rag_context": rag_context,
            "semantic_products": [p.product_name for p in semantic_products],
            "exec_time": exec_time
        }
    })

@app.route("/api/rag/search", methods=["GET"])
def rag_search():
    query = request.args.get("q", "").strip()
    target = request.args.get("type", "all").lower().strip()
    meal_type = request.args.get("meal_type", "").strip() or None
    if not query:
        return jsonify({"results": []})
    
    res = {}
    if target in ["all", "recipes"]:
        recs = rag.search_recipes(query, n_results=5, meal_type=meal_type)
        res["recipes"] = [
            {
                "id": r.recipe_id,
                "name": r.recipe_name,
                "cuisine": r.cuisine,
                "meal_type": getattr(r, "meal_type", "lunch/dinner"),
                "prep_time_mins": getattr(r, "prep_time_mins", 40),
                "course": getattr(r, "course", "Main Course"),
                "description": r.description
            }
            for r in recs
        ]
    if target in ["all", "products"]:
        prods = rag.search_products(query, n_results=5, meal_type=meal_type)
        res["products"] = [
            {
                "id": p.product_id,
                "name": p.product_name,
                "regional_name": getattr(p, "regional_name", ""),
                "category": p.category,
                "meal_type": getattr(p, "meal_type", "pantry_staple"),
                "common_dishes": getattr(p, "common_dishes", ""),
                "price": p.price
            }
            for p in prods
        ]
    return jsonify(res)

@app.route("/api/catalog", methods=["GET"])
def get_catalog():
    return jsonify({
        "total": len(catalog.products),
        "products": [
            {
                "id": p.product_id,
                "name": p.product_name,
                "regional_name": getattr(p, "regional_name", ""),
                "brand": p.brand,
                "category": p.category,
                "sub_category": p.sub_category,
                "meal_type": getattr(p, "meal_type", "pantry_staple"),
                "common_dishes": getattr(p, "common_dishes", ""),
                "nutrition_profile": getattr(p, "nutrition_profile", ""),
                "shelf_life_days": getattr(p, "shelf_life_days", 180),
                "price": p.price,
                "package_size": p.package_size,
                "availability": p.availability,
                "dietary_tags": p.dietary_tags
            }
            for p in catalog.products
        ]
    })

@app.route("/api/recipes", methods=["GET"])
def get_recipes():
    return jsonify({
        "total": len(catalog.recipes),
        "recipes": [
            {
                "id": r.recipe_id,
                "name": r.recipe_name,
                "cuisine": r.cuisine,
                "servings": r.servings,
                "description": r.description,
                "ingredients": [{"name": i.name, "quantity": i.quantity, "product_id": i.product_id} for i in r.ingredients]
            }
            for r in catalog.recipes
        ]
    })

@app.route("/api/norms", methods=["GET"])
def get_norms():
    return jsonify({
        "total": len(catalog.consumption_norms),
        "norms": catalog.consumption_norms
    })

@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_frontend(path):
    if app.static_folder and path != "" and os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    if app.static_folder and os.path.exists(os.path.join(app.static_folder, "index.html")):
        return send_from_directory(app.static_folder, "index.html")
    return jsonify({
        "status": "StockUp API Running",
        "message": "Frontend build not found. Run 'npm run build' in frontend/ or run 'npm run dev' on port 3000.",
        "endpoints": ["/api/plan", "/api/catalog", "/api/recipes", "/api/norms"]
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"🚀 StockUp Flask API running on http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=True)
