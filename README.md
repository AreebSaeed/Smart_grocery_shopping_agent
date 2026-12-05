<p align="center">
  <h1 align="center">🛒 StockUp</h1>
  <p align="center">AI-powered smart grocery planning for Pakistani households</p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue?logo=python" alt="Python 3.12">
  <img src="https://img.shields.io/badge/React-19-61DAFB?logo=react" alt="React 19">
  <img src="https://img.shields.io/badge/Vite-8-646CFF?logo=vite" alt="Vite 8">
  <img src="https://img.shields.io/badge/Tailwind-v4-38B2AC?logo=tailwindcss" alt="Tailwind CSS v4">
  <img src="https://img.shields.io/badge/Flask-REST_API-000?logo=flask" alt="Flask">
  <img src="https://img.shields.io/badge/TypeScript-7-3178C6?logo=typescript" alt="TypeScript">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT License">
</p>

---

**StockUp** turns requests such as *"Plan a week of meals for four people with a PKR 15,000 budget and no dairy"* into editable grocery baskets using a Pakistani product catalog and recipe dataset.

## Features

- **Natural-language planning.** Enter a budget, household size, planning period, dietary needs, or required items. Use the offline parser or configure Gemini, OpenAI, or Groq.
- **Two basket solvers.** Choose the greedy baseline or a genetic algorithm with configurable selection and mutation. Both use budget, dietary, and stock constraints when building baskets.
- **Catalog and recipe search.** Search by product name, regional name, brand, or category. ChromaDB supports semantic retrieval of products and recipes.
- **Substitutions and household quantities.** Review alternatives for unavailable or expensive products. The planner scales staple quantities by household size, planning period, and per-person consumption benchmarks.
- **Editable basket and CSV export.** Add, remove, or swap products and adjust quantities. The interface updates category totals and flags budget or dietary violations.
- **Request validation.** The API checks the raw prompt and validates the structured request before running the solver.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                    React Frontend                    │
│            (TypeScript + Vite + Tailwind)            │
└──────────────────────┬──────────────────────────────┘
                       │ REST API
┌──────────────────────▼──────────────────────────────┐
│                  Flask Server                        │
│   /api/plan  /api/catalog  /api/recipes  /api/norms  │
├──────────────────────────────────────────────────────┤
│  RequestParser ──► CatalogRetriever ──► ChromaRAG    │
│       │                   │                          │
│       ▼                   ▼                          │
│  BasketOptimizer ◄── ConstraintChecker               │
│  (GA + Greedy)       (Budget, Diet, Stock)           │
├──────────────────────────────────────────────────────┤
│  data/products.csv    data/recipes.json               │
│  data/substitutions.csv  data/consumption_norms.json  │
└──────────────────────────────────────────────────────┘
```

| Module | File | Responsibility |
|---|---|---|
| **RequestParser** | `src/parser.py` | NLP extraction via LLM (Gemini/OpenAI/Groq) with offline heuristic fallback |
| **CatalogRetriever** | `src/catalog.py` | Loads and searches products, recipes, substitutions, and consumption norms |
| **ConstraintChecker** | `src/checker.py` | Deterministic budget, dietary, and availability validation with CSP repair |
| **BasketOptimizer** | `src/optimizer.py` | Genetic Algorithm optimizer + Greedy baseline with household norm scaling |
| **ChromaRAG** | `src/rag.py` | Semantic vector search over products and recipes via ChromaDB |
| **Guardrails** | `src/guardrails.py` | Input validation, prompt injection defense, and request sanity checks |
| **Server** | `server.py` | Flask REST API serving the frontend and all backend endpoints |

## 📦 Dataset

| File | Records | Description |
|---|---|---|
| `data/products.csv` | 374 | Pakistani grocery SKUs across categories with PKR prices, dietary tags, and regional names |
| `data/recipes.json` | 85 | Pakistani recipes with ingredients linked to product IDs |
| `data/substitutions.csv` | 247 | Product-to-product swap rules with explanations |
| `data/consumption_norms.json` | 25 | HIES per-capita daily/monthly consumption benchmarks for scaling household staples |

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 20.19 or later in the 20.x series, or Node.js 22.12+
- An API key only if you choose Gemini, OpenAI, or Groq

### Installation

Clone this repository from GitHub and run these commands from its root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-local.txt
npm --prefix frontend ci
```

In Windows PowerShell, use `.\.venv\Scripts\Activate.ps1` in place of `source .venv/bin/activate`.

### Configuration

Copy `.env.example` to `.env` and select the offline parser to run without a provider API key.

```env
DEFAULT_LLM_PROVIDER=offline
```

To use a hosted provider, set `DEFAULT_LLM_PROVIDER` to `gemini`, `openai`, or `groq` and fill in its corresponding API key in `.env`.

### Run

Build the frontend, start Flask, and open `http://127.0.0.1:5000`.

```bash
npm --prefix frontend run build
python server.py
```

For frontend development, keep `python server.py` running in one terminal and start Vite in another. Open `http://localhost:3000`.

```bash
npm --prefix frontend run dev
```

### Frontend Checks

```bash
npm --prefix frontend run lint
npm --prefix frontend run build
```

### Deploy on Vercel

Import the GitHub repository into Vercel using the **Services** preset and the repository root. The public `frontend` service serves the React app and handles `/api/*` requests. Its server-side function forwards supported API requests to the internal Flask `app` service using the `STOCKUP_APP_URL` binding. Vercel supplies this variable at runtime.

Run `vercel dev` from the repository root to test both services together. For standalone Vite development, run Flask and Vite in separate terminals as described above.

The deployment defaults to the offline parser and uses keyword search over the bundled catalog and recipes. A Vercel deployment can use a hosted parser by setting `DEFAULT_LLM_PROVIDER` and the corresponding API key in the project's environment variables. Local installs with `requirements-local.txt` use ChromaDB for semantic search.

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health and dataset counts |
| `POST` | `/api/plan` | Generate an optimized grocery basket from a natural-language prompt |
| `GET` | `/api/catalog` | Browse all products |
| `GET` | `/api/recipes` | Browse all recipes |
| `GET` | `/api/norms` | Household consumption benchmarks |
| `GET` | `/api/rag/search?q=...` | Semantic search across products and recipes |

### Example Request

```bash
curl -X POST http://127.0.0.1:5000/api/plan \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Plan a week of meals for 4 people, budget 15000, non-veg", "provider": "offline"}'
```

## 🧬 How the Optimizer Works

1. **Parse** — The request parser extracts budget, family size, days, dietary tags, required items, and pantry exclusions from natural language.
2. **Match** — The catalog retriever finds relevant recipes and resolves each ingredient to the best matching product SKU.
3. **Seed** — A greedy baseline builds an initial basket using cheapest-eligible products, scaled by HIES consumption norms.
4. **Evolve** — The Genetic Algorithm breeds a population of candidate baskets over generations using tournament selection, uniform crossover, and swap/scramble/inverse mutations.
5. **Repair** — CSP constraint repair runs on every offspring: swaps dietary-violating products, substitutes cheaper alternatives for over-budget baskets, and prunes low-priority items as a last resort.
6. **Return** — The fittest basket is returned with a cost breakdown, recipe suggestions, smart swap recommendations, and a plain-English explanation.

## Benchmarks

The benchmark compares the greedy baseline and genetic algorithm across 20 scenarios, including tight budgets, dietary restrictions, and missing stock. The report includes basket costs, preference scores, and runtime. [Benchmark report](evaluation/benchmark_summary.md)

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
