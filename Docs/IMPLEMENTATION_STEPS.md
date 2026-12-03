# Complete Implementation & Replication Guide: Smart Grocery Shopping Agent (StockUp)  

---

## Table of Contents
1. [Overview & Architecture](#1-overview--architecture)
2. [Prerequisites & Development Environment](#2-prerequisites--development-environment)
3. [Version 1.0 — Core Baseline MVP & Deterministic Solver](#3-version-10--core-baseline-mvp--deterministic-solver)
4. [Version 2.0 — Semantic Vector Store & RAG Pipeline](#4-version-20--semantic-vector-store--rag-pipeline)
5. [Version 3.0 — Genetic Algorithm (GA) & Academic Evaluation](#5-version-30--genetic-algorithm-ga--academic-evaluation)
6. [Version 4.0 — Decoupled Modern Web UI, Multi-Turn Chat & In-Place Editing](#6-version-40--decoupled-modern-web-ui-multi-turn-chat--in-place-editing)
7. [Comprehensive Test Battery & Verification](#7-comprehensive-test-battery--verification)
8. [Production Deployment Guide (Vercel + Backend)](#8-production-deployment-guide-vercel--backend)

---

## 1. Overview & Architecture

The **Smart Grocery Shopping Agent** is an end-to-end intelligent decision-support system that converts conversational English meal requests into itemized, budget-constrained, and diet-compliant grocery baskets calibrated for the Pakistani retail market (PKR).

```mermaid
flowchart TD
    User([User English Request]) --> UI[Client Layer: React 19 or Streamlit]
    UI -->|REST /api/plan| Server[Flask API Gateway: server.py]
    Server --> RP[RequestParser: src/parser.py]
    RP -->|Gemini / Groq / Heuristic Fallback| Schema[Pydantic ParsedRequestSchema]
    Schema --> CR[CatalogRetriever: src/catalog.py]
    CR <--> LocalDB[(Products CSV, Recipes JSON, Subs CSV, Norms JSON)]
    CR <--> Chroma[(ChromaDB + all-MiniLM-L6-v2 Embeddings)]
    CR --> BO[BasketOptimizer: src/optimizer.py]
    BO -->|Greedy Baseline| CC[ConstraintChecker: src/checker.py]
    BO -->|Genetic Algorithm| CC
    CC -->|CSP Repair & Deterministic Math| BO
    BO --> Resp[PlanResult: Items, Total, Violations, Recipes, Substitutes]
    Resp --> Server --> UI
```

### Core Design Rules
1. **Zero LLM Math:** All price subtotals, basket totals, and remaining budget arithmetic are executed deterministically in pure Python (`checker.py`). The LLM is strictly restricted to linguistic parsing and semantic extraction.
2. **Deterministic Hard Constraints (CSP):** Baskets must never exceed the budget, never include out-of-stock items (`availability == False`), and never violate mandatory dietary restrictions.
3. **Graceful Offline Fallback:** If internet connectivity drops or API keys are unavailable, the system automatically falls back to regex-based heuristic parsing and local keyword matching with 0% downtime.

---

## 2. Prerequisites & Development Environment

### 2.1 System Requirements
- **OS:** Windows 10/11, macOS, or Ubuntu Linux
- **Python:** Python 3.11 or 3.12 (Recommended: 3.12)
- **Node.js:** Node v18+ and npm v9+ (for the React frontend)
- **Package Manager:** `uv` (recommended for ultra-fast setup) or standard `pip`

### 2.2 Directory Structure Setup
Replicate the directory tree exactly:
```text
Smart_Grocery_Shopping_agent/
├── data/
│   ├── products.csv
│   ├── recipes.json
│   ├── substitutions.csv
│   └── consumption_norms.json
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── guardrails.py
│   ├── parser.py
│   ├── catalog.py
│   ├── checker.py
│   ├── optimizer.py
│   └── rag.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx
│       ├── main.tsx
│       └── index.css
├── legacy/
│   └── streamlit_app.py
├── tests/
│   ├── test_api.py
│   ├── test_catalog.py
│   ├── test_checker.py
│   ├── test_comprehensive.py
│   ├── test_ga_csp.py
│   ├── test_optimizer.py
│   ├── test_parser.py
│   └── test_rag.py
├── evaluation/
├── benchmark_evaluation.py
├── requirements.txt
├── server.py
└── .env
```

### 2.3 Python Dependencies (`requirements.txt`)
```text
streamlit>=1.35.0
plotly>=5.20.0
pandas>=2.2.0
pydantic>=2.7.0
chromadb>=0.5.0
sentence-transformers>=3.0.0
langchain-core>=0.2.0
langchain-ollama>=0.1.0
google-genai>=0.1.0
openai>=1.30.0
python-dotenv>=1.0.0
flask>=3.0.0
flask-cors>=5.0.0
pytest>=8.2.0
matplotlib>=3.8.0
```

### 2.4 Installation
```powershell
# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\activate   # On Linux/macOS: source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## 3. Version 1.0 — Core Baseline MVP & Deterministic Solver

### 3.1 Goal & Milestone
Establish the localized Pakistani retail dataset, Pydantic request models, deterministic constraint checker, cheapest-eligible Greedy Baseline solver, and initial Streamlit user interface.

### 3.2 Step 1: Data Curation & Localization
1. **`data/products.csv` (374 staple items):**
   - Derived from BigBasket dataset and localized to Pakistani supermarkets (Naheed, Imtiaz, Chase Up).
   - Applied **1 INR = 3 PKR** parity conversion rule.
   - Local brands: National, Shan, Dalda, Sunridge, MeatOne, Olper's, Adams, Dawn, Tapal, Kolson, Peak Freans, Pakola, etc.
   - Schema: `product_id,product_name,category,sub_category,brand,price,package_quantity,package_unit,package_size,availability,dietary_tags,description,keywords,meal_type,regional_name,common_dishes,nutrition_profile,shelf_life_days`.
2. **`data/recipes.json` (85 everyday Pakistani family meals):**
   - Dishes: Chicken Biryani, Chicken Karahi, Daal Chawal, Aloo Palak, Beef Nihari, Haleem, Halwa Puri, Gajar Ka Halwa, etc.
   - Schema: `recipe_id,recipe_name,cuisine,dietary_tags,servings,description,ingredients:[{name,quantity,product_id}],meal_type,prep_time_mins,difficulty,course,keywords`.
3. **`data/substitutions.csv` (247 curated swap pairs):**
   - Pre-mapped substitutes for out-of-stock items, price relief, and dietary alternatives (e.g., Falak Basmati Rice $\rightarrow$ Guard Sella Rice; Dalda Canola $\rightarrow$ Habib Sunflower; Olper's Milk $\rightarrow$ Nestle MilkPak).
4. **`data/consumption_norms.json` (25 HIES benchmarks):**
   - Daily and monthly per-capita intake numbers (flour, rice, oil, pulses, milk, chicken, eggs, tea, sugar, etc.) based on the Pakistan Household Integrated Economic Survey (HIES) to scale pantry needs for multi-day and multi-person plans.

### 3.3 Step 2: Core Data Models (`src/models.py`)
Define strongly typed data structures:
- `ParsedRequestSchema(BaseModel)`: Pydantic model for JSON extraction (`budget`, `family_size`, `days`, `dietary_tags`, `required_items`, `pantry_items`, `excluded_items`, `basket_type`).
- `Product`: Dataclass matching catalog columns.
- `Recipe`, `RecipeIngredient`: Dataclasses for meal planning.
- `BasketItem`: Dataclass containing `product_id`, `product_name`, `unit_price`, `quantity`, and a dynamic `subtotal` property (`round(unit_price * quantity, 2)`).
- `UserRequest`: Internal execution container.
- `PlanResult`: Output bundle with `items`, `total_cost`, `remaining_budget`, `is_feasible`, `suggested_recipes`, `violations`, and `explanation`.

### 3.4 Step 3: Natural Language Parser (`src/parser.py`)
- Implements `RequestParser`:
  - `_has_api_key()`: Checks Gemini, OpenAI, or Groq API credentials.
  - `_parse_with_llm()`: Passes system prompt enforcing strict JSON output conforming to `ParsedRequestSchema`.
  - `_clean_and_parse_json()`: Cleans markdown fences and runs Pydantic validation.
  - `_offline_heuristic_parse()`: Regex-based fallback extracting budget (PKR/Rs.), family size, days/weeks/months, dietary restrictions (veg, vegan, halal, dairy-free, nut-free), and explicit additions/removals.
  - `validate()`: Bounds checking (`budget > 0`, `family_size >= 1`, `days >= 1`).

### 3.5 Step 4: Catalog Ingestion & Search (`src/catalog.py`)
- Implements `CatalogRetriever`:
  - `load()`: Ingests all CSV and JSON files from disk into memory.
  - `search_products(query, dietary_tags, category)`: Fast keyword filtering and dietary tag compliance verification.
  - `search_recipes(query, dietary_tags, excluded_items)`: Recipe ranking by token overlap and dietary tags.
  - `get_substitutes(product_id)`: Maps alternative products with valid availability.
  - `is_dairy_product(p)` and `contains_nuts(p)`: Medical allergy filtering.
  - Aliases: `search()` and `substitutes()` for proposal compliance.

### 3.6 Step 5: Constraint Satisfaction & Verification (`src/checker.py`)
- Implements `ConstraintChecker`:
  - `total_cost(basket)`: Pure-Python deterministic sum $\sum (\text{unit\_price} \times \text{quantity})$.
  - `check(basket, budget)`: Boolean check verifying $\text{cost} \le \text{budget}$, non-empty basket, and positive integer counts.
  - `get_violations(basket, budget)`: Human-readable error list.
  - `get_domains(slots, catalog, dietary_tags, pantry)`: CSP domain pruning eliminating unavailable, forbidden, or pantry-owned items.
  - `repair(basket, budget, catalog)`: Forward-checking CSP repair operator:
    1. Replaces unavailable/non-dietary items with valid substitutes.
    2. Swaps costly items with cheaper alternatives if over budget.
    3. Decrements multi-pack quantities toward 1.
    4. Trims lowest-priority items until budget constraint is satisfied.

### 3.7 Step 6: Greedy Baseline Solver (`src/optimizer.py`)
- Implements `BasketOptimizer.greedy`:
  1. Finds matching recipes and standalone items requested by the user.
  2. Deducts pantry inventory items (`pantry_items`).
  3. Greedily selects the lowest-priced eligible product for each requirement.
  4. Applies HIES consumption norms scaling for multi-member families.
  5. Computes total cost and remaining budget deterministically.

### 3.8 Step 7: Streamlit Prototype (`legacy/streamlit_app.py`)
- Responsive sidebar with budget inputs, family size sliders, and dietary checkboxes.
- Itemized grocery table with colored department bars.
- Plotly category expenditure donut chart and budget progress bar.
- One-click CSV export button.

---

## 4. Version 2.0 — Semantic Vector Store & RAG Pipeline

### 4.1 Goal & Milestone
Implement local dense vector retrieval with ChromaDB and `sentence-transformers` so the agent can understand open-ended culinary and dietary prompts (*"healthy high-protein vegetarian meals for a picnic"*).

### 4.2 Implementation Steps (`src/rag.py`)
1. **ChromaDB Client Initialization:**
   - Initialize persistent local ChromaDB instance at `data/chroma_db/`.
   - Setup collections: `recipes` and `products`.
2. **Dense Document Indexing:**
   - Encode Recipe text: concatenates `recipe_name`, `cuisine`, `course`, `meal_type`, `prep_time_mins`, `description`, `ingredients`, and `keywords`.
   - Encode Product text: concatenates `product_name`, `regional_name`, `category`, `sub_category`, `brand`, `common_dishes`, and `nutrition_profile`.
   - Auto-indexing triggers on startup if collection count is less than catalog length or if schema version changes.
3. **Semantic Query Routing:**
   - `search_recipes(query, n_results, dietary_tags, meal_type)`: Queries Chroma vector space with metadata filtering (e.g. `meal_type == "snack/refreshment"`).
   - `search_products(query, n_results, dietary_tags, meal_type)`: Finds products matching conceptual themes.
   - `get_rag_context(prompt, dietary_tags, basket_type)`: Bundles top semantic hits into a clean LLM context prompt.

---

## 5. Version 3.0 — Genetic Algorithm (GA) & Academic Evaluation

### 5.1 Goal & Milestone
Implement a custom multi-objective Genetic Algorithm (GA) optimizer, benchmark it against the Greedy Baseline across 20 fixed scenarios, and generate comparative research charts.

### 5.2 Implementation of GA Engine (`src/optimizer.py`)
- Method: `BasketOptimizer.optimize(request, catalog, checker, pop_size=30, generations=40, ...)`
- **Chromosome Representation:** Discrete vector of `BasketItem` objects representing product choices and package quantities.
- **Initial Population:**
  - Chromosome 0: Elite seed generated from the Greedy Baseline solution.
  - Chromosomes 1–29: Perturbed variants substituting random items with valid catalog alternatives and modifying quantities, followed by CSP `checker.repair()`.
- **Multi-Objective Fitness Formulation (`fitness()`):**
  $$F(B) = w_{\text{pref}} \cdot P(B) + w_{\text{cov}} \cdot M(B) - w_{\text{cost}} \cdot \left(\frac{\text{Total Cost}}{\text{Budget}}\right) - \text{Penalty}$$
  - $P(B)$: Brand & item preference satisfaction ratio (rewarding top Pakistani brands).
  - $M(B)$: Coverage score measuring item variety and category diversity.
  - $\text{Penalty}$: If cost $>$ budget, applies massive penalty $-500 - 2 \times (\text{Cost} - \text{Budget})$.
- **Genetic Operators:**
  1. **Selection:**
     - `_selection_tournament`: k=3 tournament selection.
     - `_selection_roulette`: Fitness-proportional roulette wheel selection.
     - `_selection_rank`: Linear rank-based selection.
  2. **Crossover:**
     - `_crossover_uniform`: Uniform gene crossover exchanging items between two parent baskets.
  3. **Mutation:**
     - `_mutation_swap`: Swaps positions of two basket items.
     - `_mutation_scramble`: Scrambles a random subsegment of items.
     - `_mutation_inverse`: Inverts a sequence of items.
  4. **Elitism:** Directly preserves the top 2 fittest candidate baskets into the next generation.
  5. **Constraint Repair:** Every offspring passes through `checker.repair()` to guarantee zero hard-constraint violations.

### 5.3 20-Scenario Benchmark Harness (`benchmark_evaluation.py`)
- Defines 20 fixed test scenarios covering:
  - Ordinary budgets (SCEN_01, SCEN_02)
  - Tight budgets (SCEN_03, SCEN_04, SCEN_05)
  - Dietary restrictions (SCEN_06: Veg, SCEN_07: Vegan+Nut-free, SCEN_08: Halal+Dairy-free, SCEN_09: Gluten-free+Nut-free)
  - Explicit meals (SCEN_10: Biryani+Karahi, SCEN_11: Breakfast, SCEN_12: Road trip snacks)
  - Out-of-stock substitutions (SCEN_13: Falak rice out, SCEN_14: Dalda oil out, SCEN_15: Olper's milk out)
  - Infeasible constraints (SCEN_16: Rs. 300 for 5 people, SCEN_17: Vegan + Beef conflict)
  - Scale stress & pantry deductions (SCEN_18: 8 people, SCEN_19: 30 days, SCEN_20: Pantry deductions)
- Runs Greedy Baseline once per scenario and GA 10 times (seeds 0–9) per scenario (220 total executions).
- Outputs:
  - `evaluation/benchmark_results.csv`: 220 raw execution rows.
  - `evaluation/benchmark_summary.csv` & `evaluation/benchmark_summary.md`: Summary tables.
  - `evaluation/cost_by_scenario.png`: Grouped bar chart comparing costs.
  - `evaluation/preference_by_method.png`: Comparison of preference satisfaction.
  - `evaluation/runtime_by_method.png`: Comparison of runtime latencies against 5-second NFR line.

---

## 6. Version 4.0 — Decoupled Modern Web UI, Multi-Turn Chat & In-Place Editing

### 6.1 Goal & Milestone
Replace the legacy prototype with a high-performance React 19 + TypeScript + Vite + Tailwind CSS frontend served by a lightweight Flask REST backend, supporting multi-turn conversational modifications, interactive item quantity steppers, and in-place item deletion.

### 6.2 Backend REST API (`server.py`)
Flask server exposing 6 endpoints with two-layer input guardrails:
- `GET  /api/health`: Health status and loaded product/recipe counts.
- `POST /api/plan`: Core optimization gateway handling JSON body:
  `{ prompt, optimizer: "ga"|"greedy", selection, mutation, history, current_plan, strategy }`. Validates prompts via `validate_prompt_preflight(user_prompt, is_conversational_edit=is_conversational)` and Layer 2 bounds verification.
- `GET  /api/catalog`: Complete 374-item product catalog.
- `GET  /api/recipes`: All 85 family recipes.
- `GET  /api/norms`: 25 HIES consumption benchmarks.
- `GET  /api/rag/search`: Semantic vector query endpoint.
- `GET  /*`: Serves built production files from `frontend/dist/`.

### 6.3 Modern Single-Page Application (`frontend/src/App.tsx`)
- **Three-Column Dashboard Layout:**
  - **Top Navigation Bar:** App branding (`StockUp`), logo (`/stockup_logo.png`), AI Solver toggle (**GA** vs. **Greedy Baseline**), GA Operator controls (Selection: Tournament, Roulette, Rank; Mutation: Swap, Scramble, Inverse), auto-save badge, and Recipe Modal trigger.
  - **Left Column:** Chat Assistant with conversational multi-turn history, quick prompts, optimizer mode toggles, and dynamic thinking indicators.
  - **Center Column:** Header KPIs (Plan length, Household, Est. total), category filter pills (All, Protein, Produce, Pantry, Dairy), manual catalog search bar, structured budget advisory banner, and the itemized grocery table.
  - **Right Column:** Budget Overview SVG Donut Chart, Spend by Category horizontal bars, and the Smart Swap suggestion card.
  - **Modal Inspector:** Full-screen modal to inspect planned recipes, ingredients, and preparation times.
- **Manual Catalog Item Search & Insertion:**
  - **Keyword Search:** Users can search the full 374-item catalog below the category filter pills by product title, Urdu regional name, brand, category, or subcategory.
  - **Catalog Lazy Ingestion:** Fetches `/api/catalog` once on first generated plan.
  - **Live Result Cards:** Displays up to 6 in-stock matching products with department color pills and prices.
  - **Duplicate Handling:** Adding an item already present in the cart increments its quantity rather than creating duplicate rows.
  - **Tagging & Recalculation:** New additions receive a `"Manually added"` tag and trigger `recalculateAndValidate` to update totals, remaining budget, department totals, and constraint checks immediately.
- **Structured Budget Advisory Card:**
  - **Contextual Warnings:** Replaces plain bullet lists with a structured, responsive advisory card.
  - **Conditional Styling:** Red theme (`border-[#efb6b0] bg-[#fff7f5]`) when over budget (`remaining < 0`) featuring a dedicated `Rs. X over` pill badge; Amber theme (`border-[#f5d799] bg-[#fdf9ee]`) for other constraint violations.
  - **Formatted Violations:** Individual violation chips with clean word-wrapping preventing layout overflow.
  - **Actionable Guidance:** Provides tips advising quantity reduction, item deletion, or smart swaps.
- **In-Place Basket Editing (Proposal Feature 7):**
  - **Interactive Package Steppers:** `[-]` and `[+]` buttons on each grocery item row to increase or decrease quantities.
  - **Row Selection for Removal:** Clicking any grocery item row selects it, turning the trash button **solid red** (`bg-[#e11d48] text-white`) and tagging it with a `"Selected for removal"` badge. Clicking again deselects it back to default neutral color.
  - **Immediate Removal:** Clicking the trash button removes the item from the active basket.
  - **Real-Time Recalculation & Validation:** Modifying quantities or deleting items dynamically updates the total cost, remaining budget, category bar charts, and SVG donut slices. If the modified basket exceeds the budget, the structured advisory appears and the progress bar reflects the deficit.
- **One-Click CSV Download:** Exports the itemized basket directly as `stockup_grocery_basket.csv`.

---

## 7. Comprehensive Test Battery & Verification

To verify the complete system:

### 7.1 Frontend Static Analysis & Production Build
```bash
# Static analysis with oxlint (0 errors, 0 warnings)
npm --prefix frontend run lint

# TypeScript compilation and Vite production build
npm --prefix frontend run build
```

### 7.2 Academic Benchmark Evaluation Harness
```bash
# Execute 20 fixed scenarios across 220 optimization runs (Greedy vs. GA)
python benchmark_evaluation.py
```
Outputs:
- `evaluation/benchmark_results.csv`: 220 raw execution rows across seeds 0–9.
- `evaluation/benchmark_summary.csv` & `evaluation/benchmark_summary.md`: Summary comparison tables.
- `evaluation/cost_by_scenario.png`, `evaluation/preference_by_method.png`, `evaluation/runtime_by_method.png`: Visualization plots.

---

## 8. Production Deployment Guide (Vercel + Backend)

### 8.1 Option A: Vercel (Frontend) + Render / Railway (Backend) — Recommended
This architecture decouples the frontend static assets from the Python machine-learning runtime.

#### Step 1: Deploy Backend on Render / Railway
1. Push repository to GitHub.
2. Create a new **Web Service** on [Render.com](https://render.com) or [Railway](https://railway.app).
3. Set Build Command: `pip install -r requirements.txt`
4. Set Start Command: `gunicorn -w 2 -b 0.0.0.0:$PORT server:app` (or `python server.py`)
5. Configure Environment Variables:
   - `GEMINI_API_KEY`: Your Google Gemini API key.
   - `DEFAULT_LLM_PROVIDER`: `gemini`
6. Copy assigned live service URL (e.g., `https://stockup-api.onrender.com`).

#### Step 2: Configure Frontend for Live Backend URL
In `frontend/src/App.tsx`, update API calls to read from an environment variable:
```typescript
const API_URL = import.meta.env.VITE_API_URL || "";
// Fetch using ${API_URL}/api/plan
```

#### Step 3: Deploy Frontend on Vercel
1. Go to [vercel.com](https://vercel.com) → **Add New Project**.
2. Select your GitHub repository.
3. Configure settings:
   - **Root Directory:** `frontend`
   - **Framework Preset:** `Vite`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
4. In Environment Variables, add:
   - `VITE_API_URL` = `https://stockup-api.onrender.com`
5. Click **Deploy**.

---

### 8.2 Option B: Local One-Click Execution (Demo / Evaluation Mode)
To run the full stack locally with hot-reloading:

```powershell
# Terminal 1: Launch Backend Flask API (Port 5000)
python server.py

# Terminal 2: Launch Vite React Frontend (Port 3000)
cd frontend
npm install
npm run dev
```
Open **`http://localhost:3000`** in your browser.

