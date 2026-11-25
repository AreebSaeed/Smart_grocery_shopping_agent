# StockUp Frontend (React 19 + TypeScript + Vite 6 + Tailwind CSS v4)

Modern web application interface for the **Smart Grocery Shopping Agent (StockUp)**, faithfully implementing the design specifications.

---

## 🎨 Architecture & Stack

- **Framework:** React 19 + TypeScript (Strict typing enabled)
- **Bundler / Dev Server:** Vite 6 with `@tailwindcss/vite` plugin
- **Styling:** Tailwind CSS v4 with custom `@theme` tokens (`DM Sans`, `Manrope`, custom brand greens)
- **Linter:** `oxlint` for high-speed static code analysis
- **Icons:** Zero-dependency inline SVG icon component (`Icon`)
- **API Integration:** Proxy configured in `vite.config.ts` forwarding `/api/*` to the Flask backend on `http://127.0.0.1:5000`

---

## 📂 Project Structure

```
frontend/
├── src/
│   ├── App.tsx          # Main single-page application component with all panels
│   ├── index.css        # Tailwind v4 configuration, font imports, focus styles, animations
│   └── main.tsx         # React root mount
├── dist/                # Production-ready build artifacts (served directly by Flask)
├── public/              # Static SVG assets & brand logo (stockup_logo.png)
├── vite.config.ts       # Vite config + Tailwind v4 + /api reverse proxy
├── tsconfig.json        # TypeScript project references
└── package.json         # Node scripts & dependencies
```

---

## 🚀 Running the Frontend

### 1. Development Mode (Live Hot Module Replacement)
Runs the frontend development server on port 3000 with automatic proxying to Flask:
```bash
npm install
npm run dev
```
Open **`http://localhost:3000`** in your browser. Ensure `python server.py` is running in another terminal.

### 2. Linting
Runs `oxlint` across TypeScript and CSS files:
```bash
npm run lint
```
Guarantees 0 errors and 0 warnings.

### 3. Production Build
Compiles TypeScript and bundles static assets into `frontend/dist/`:
```bash
npm run build
```
Once built, the Flask server (`python server.py`) serves this directory automatically at **`http://127.0.0.1:5000`** without needing Node.js in production!

---

## 🧩 UI Components & Layout

1. **Top Navigation Bar:**
   - App branding (`StockUp · Smart Grocery Planner`), brand logo (`/stockup_logo.png`), status badge (*"Plan saved automatically"*), and Recipe Book modal button.
   - **Interactive Solver Configuration:** Dropdown selector to switch between **Genetic Algorithm (GA)** and **Greedy Baseline**.
   - **Genetic Operator Selectors (when GA is active):** Direct selection of Selection Method (*Tournament k=3*, *Roulette Wheel*, *Rank-Based*) and Mutation Operator (*Swap*, *Scramble*, *Inverse*).

2. **Left Panel: "Your grocery assistant"**
   - Natural language conversational multi-turn chat interface.
   - Quick suggestion chips (e.g. *Plan 7 days for 2 people who eat non-veg*, *Snacks for 2 people in 3000*).
   - Dynamic `.thinking-dot` animation during optimization.

3. **Center Panel: Plan Headline, Search & Grocery List**
   - Headline and plan duration / household / cost metric cards.
   - Department filters: *All items*, *Protein*, *Produce*, *Pantry*, *Dairy*.
   - **Manual Catalog Item Search & Addition:**
     - Interactive keyword search input querying `/api/catalog` across product title, regional Urdu names, brand, category, and subcategory.
     - Up to 6 available match results displayed with department color indicators and prices.
     - Single-click **"Add"** button: increments quantity if item already exists in basket, or appends as a new item with a `"Manually added"` tag.
     - Triggers immediate cart recalculation (`recalculateAndValidate`) updating totals, remaining budget, and department balances in real time.
   - **Structured Budget & Constraint Advisory Card:**
     - Responsive warning card replacing cramped bullet lists.
     - Dynamic styling: Red theme (`border-[#efb6b0] bg-[#fff7f5]`) when over budget with a dedicated `Rs. X over` badge; Amber theme (`border-[#f5d799] bg-[#fdf9ee]`) for other constraint violations.
     - Distinct wrapped violation cards preventing text overflow.
     - Contextual guidance tip advising quantity reduction, item removal, or smart substitutions.
   - **Interactive In-Place Basket Editing:**
     - `[-]` and `[+]` quantity steppers on every item row.
     - Single-click row selection for removal (highlights trash icon in solid red with `"Selected for removal"` badge).
     - Instant item deletion and dynamic basket recalculation.
     - One-click CSV export (`stockup_grocery_basket.csv`).

4. **Right Panel: Analytics & Smart Swaps**
   - **Budget Overview card:** `#263e31` card featuring a dynamic SVG Donut chart, remaining budget progress bar, and category breakdown.
   - **Spend by Category:** Normalized vertical bar chart visualization.
   - **Smart Swap card:** Cost-saving substitution recommendations with one-click substitution preview.

5. **Recipe Drawer / Modal:**
   - Displays all everyday Pakistani family recipes enabled by the generated grocery basket, complete with ingredient lists and prep times.
