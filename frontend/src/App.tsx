/**
 * StockUp · Smart Grocery Shopping Agent UI
 * ==========================================
 * Single-Page React + TypeScript application implementing the exact Figma design.
 * 
 * Layout Structure:
 *   - Top Navbar: Brand logo, "Plan saved automatically" pill, and Planned Recipes trigger.
 *   - Left Column: Chat Assistant with quick prompts, chat history, and prompt input.
 *   - Center Column: Personalized plan header, 3 KPI pills, department-filtered checklist.
 *   - Right Column: Budget Overview (SVG Donut), Spend by Category (Bars), Smart Swap card.
 *   - Modal: Planned Pakistani Family Recipes inspector.
 *
 * Backend Communication:
 *   - POST /api/plan  -> Triggers AI parsing and BasketOptimizer.greedy
 *   - GET  /api/recipes -> Fetches Pakistani family recipes dataset
 */

import { useEffect, useMemo, useState, useRef, type FormEvent } from "react";

type IconName =
  | "basket"
  | "calendar"
  | "check"
  | "chevron"
  | "clock"
  | "leaf"
  | "message"
  | "more"
  | "plus"
  | "minus"
  | "trash"
  | "refresh"
  | "search"
  | "alert"
  | "send"
  | "sparkles"
  | "user"
  | "download"
  | "book";

function Icon({
  name,
  size = 18,
  className = "",
}: {
  name: IconName;
  size?: number;
  className?: string;
}) {
  const paths: Record<IconName, React.ReactNode> = {
    basket: (
      <>
        <path d="M5 10h14l-1.2 9H6.2L5 10Z" />
        <path d="m8 10 4-6 4 6M9 14v2m6-2v2" />
      </>
    ),
    calendar: (
      <>
        <rect x="4" y="5" width="16" height="15" rx="3" />
        <path d="M8 3v4m8-4v4M4 10h16" />
      </>
    ),
    check: <path d="m5 12 4 4L19 6" />,
    chevron: <path d="m9 18 6-6-6-6" />,
    clock: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7v5l3 2" />
      </>
    ),
    leaf: (
      <>
        <path d="M19.5 4.5C12 4 6 7.5 5 15c4.5 1 8.5-.5 11-4" />
        <path d="M4 20c2-5 6-8 11-10" />
      </>
    ),
    message: <path d="M20 15a3 3 0 0 1-3 3H8l-4 3V7a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v8Z" />,
    more: (
      <>
        <circle cx="5" cy="12" r="1" fill="currentColor" stroke="none" />
        <circle cx="12" cy="12" r="1" fill="currentColor" stroke="none" />
        <circle cx="19" cy="12" r="1" fill="currentColor" stroke="none" />
      </>
    ),
    plus: <path d="M12 5v14M5 12h14" />,
    minus: <line x1="5" y1="12" x2="19" y2="12" />,
    trash: (
      <>
        <path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
        <line x1="10" y1="11" x2="10" y2="17" />
        <line x1="14" y1="11" x2="14" y2="17" />
      </>
    ),
    refresh: (
      <>
        <path d="M20 7v5h-5" />
        <path d="M19 12a7 7 0 1 0-2 5" />
      </>
    ),
    search: (
      <>
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-4-4" />
      </>
    ),
    alert: (
      <>
        <path d="M10.3 4.3 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 4.3a2 2 0 0 0-3.4 0Z" />
        <path d="M12 9v4m0 4h.01" />
      </>
    ),
    send: (
      <>
        <path d="m21 3-7.5 18-3.8-7.7L2 9.5 21 3Z" />
        <path d="M9.7 13.3 21 3" />
      </>
    ),
    sparkles: (
      <>
        <path d="m12 3 1.2 3.8L17 8l-3.8 1.2L12 13l-1.2-3.8L7 8l3.8-1.2L12 3Z" />
        <path d="m19 14 .8 2.2L22 17l-2.2.8L19 20l-.8-2.2L16 17l2.2-.8L19 14ZM5 13l.7 2.3L8 16l-2.3.7L5 19l-.7-2.3L2 16l2.3-.7L5 13Z" />
      </>
    ),
    user: (
      <>
        <circle cx="12" cy="8" r="4" />
        <path d="M4.5 21a7.5 7.5 0 0 1 15 0" />
      </>
    ),
    download: (
      <>
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
        <polyline points="7 10 12 15 17 10" />
        <line x1="12" y1="15" x2="12" y2="3" />
      </>
    ),
    book: (
      <>
        <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
        <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
      </>
    )
  };

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  );
}

interface ItemSwap {
  substituteId: string;
  substituteName: string;
  substitutePrice: number;
  substituteDetail: string;
  substituteCategory: string;
  savings: number;
  reason: string;
  text: string;
}

interface GroceryItem {
  id: string;
  name: string;
  detail: string;
  price: number;
  unitPrice: number;
  quantity: number;
  category: string;
  color: string;
  tag: string;
  swap?: ItemSwap | null;
}

interface CategoryGroup {
  name: string;
  color: string;
  total: number;
  items: GroceryItem[];
}

interface SmartSwap {
  originalId: string;
  originalName: string;
  substituteId: string;
  substituteName: string;
  savings: number;
  reason: string;
  text: string;
}

interface Recipe {
  id: string;
  name: string;
  cuisine: string;
  servings: number;
  description: string;
}

interface PlanData {
  days: number;
  family_size: number;
  budget: number;
  dietary_tags: string[];
  strategy: string;
  optimizer?: string;
  selection?: string;
  mutation?: string;
  basket_type?: string;
  message?: string;
  headline: string;
  description: string;
  total_cost: number;
  remaining_budget: number;
  is_feasible: boolean;
  violations: string[];
  explanation: string;
  categories: CategoryGroup[];
  items: GroceryItem[];
  smart_swap?: SmartSwap | null;
  suggested_recipes: Recipe[];
  rag_context?: string;
  semantic_products?: string[];
  exec_time: number;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  execTime?: number;
  semanticProducts?: string[];
}

interface CatalogProduct {
  id: string;
  name: string;
  regional_name?: string;
  brand?: string;
  category: string;
  sub_category?: string;
  price: number;
  package_size: string;
  availability: boolean;
}

const initialGreeting: ChatMessage = {
  id: "greeting",
  role: "assistant",
  text: "Hello! Tell me your family size, budget, meal preferences, or trip snacks. You can carry on the conversation to adjust any items or constraints anytime."
};

const quickPrompts = [
  "Plan 7 days for 2 people who eat non-veg",
  "Snacks for 2 people for a 3 day trip in 3000",
  "Actually make it vegetarian",
  "Add slanty and pakola",
  "Remove chicken and increase budget to 8500",
  "Whole month for 2 people, Rs. 30000"
];

const EMPTY_ITEMS: GroceryItem[] = [];
const DEFAULT_CATEGORIES: CategoryGroup[] = [
  { name: "Protein", color: "#e8713a", total: 0, items: [] },
  { name: "Produce", color: "#64a84f", total: 0, items: [] },
  { name: "Pantry", color: "#d4a434", total: 0, items: [] },
  { name: "Dairy", color: "#5d9eb3", total: 0, items: [] }
];

function App() {
  const [prompt, setPrompt] = useState("");
  const [lastPrompt, setLastPrompt] = useState("");
  const [isThinking, setIsThinking] = useState(false);
  const [checked, setChecked] = useState<Set<string>>(new Set());
  const [selectedForRemoval, setSelectedForRemoval] = useState<Set<string>>(new Set());
  const [activeCategory, setActiveCategory] = useState("All items");
  const [planData, setPlanData] = useState<PlanData | null>(null);
  const [showRecipesModal, setShowRecipesModal] = useState(false);
  const [optimizerMode, setOptimizerMode] = useState<"ga" | "greedy">("ga");
  const [selectionMethod, setSelectionMethod] = useState<"tournament" | "roulette" | "rank">("tournament");
  const [mutationOperator, setMutationOperator] = useState<"swap" | "scramble" | "inverse">("swap");
  const [messages, setMessages] = useState<ChatMessage[]>([initialGreeting]);
  const [catalog, setCatalog] = useState<CatalogProduct[]>([]);
  const [catalogQuery, setCatalogQuery] = useState("");
  const [isCatalogLoading, setIsCatalogLoading] = useState(true);
  const [catalogError, setCatalogError] = useState("");
  const chatEndRef = useRef<HTMLDivElement>(null);
  const catalogRequestStartedRef = useRef(false);

  // Auto-scroll chat to latest message
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isThinking]);

  useEffect(() => {
    if (!planData || catalogRequestStartedRef.current) return;

    catalogRequestStartedRef.current = true;
    let isCancelled = false;

    fetch("/api/catalog")
      .then((response) => {
        if (!response.ok) throw new Error("Catalog request failed");
        return response.json();
      })
      .then((data) => {
        if (!isCancelled) setCatalog(Array.isArray(data.products) ? data.products : []);
      })
      .catch(() => {
        if (!isCancelled) setCatalogError("Product search is temporarily unavailable.");
      })
      .finally(() => {
        if (!isCancelled) setIsCatalogLoading(false);
      });

    return () => {
      isCancelled = true;
    };
  }, [planData]);

  async function fetchPlan(
    query: string,
    mode: "ga" | "greedy" = optimizerMode,
    sel: "tournament" | "roulette" | "rank" = selectionMethod,
    mut: "swap" | "scramble" | "inverse" = mutationOperator,
    currentMessages: ChatMessage[] = messages,
    currentPlanObj: PlanData | null = planData
  ) {
    setIsThinking(true);
    setLastPrompt(query);

    const userMsgId = "msg-" + Date.now();
    const updatedMessages: ChatMessage[] = [
      ...currentMessages,
      { id: userMsgId, role: "user", text: query }
    ];
    setMessages(updatedMessages);

    try {
      const response = await fetch("/api/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt: query,
          optimizer: mode,
          selection: sel,
          mutation: mut,
          history: updatedMessages.map((m) => ({ role: m.role, content: m.text })),
          current_plan: currentPlanObj
        })
      });
      if (response.ok) {
        const json = await response.json();
        if (json.success && json.plan) {
          setPlanData(json.plan);
          setChecked(new Set()); // reset checks for new plan
          setSelectedForRemoval(new Set()); // reset removal selections
          
          const assistantMsgId = "msg-" + (Date.now() + 1);
          setMessages([
            ...updatedMessages,
            {
              id: assistantMsgId,
              role: "assistant",
              text: json.plan.message || `Done! I built a balanced ${json.plan.days}-day plan with ${json.plan.items.length} items for ${json.plan.family_size} people.`,
              execTime: json.plan.exec_time,
              semanticProducts: json.plan.semantic_products
            }
          ]);
        }
      } else {
        const errJson = await response.json().catch(() => ({}));
        const errorMessage = typeof errJson.error === "string" ? errJson.error : "Unable to generate grocery plan. Please verify your inputs.";
        setMessages([
          ...updatedMessages,
          {
            id: "err-" + Date.now(),
            role: "assistant",
            text: errorMessage
          }
        ]);
      }

    } catch (err) {
      console.error("Failed to connect to Flask API:", err);
      setMessages([
        ...updatedMessages,
        {
          id: "err-" + Date.now(),
          role: "assistant",
          text: "I encountered an error connecting to the planner backend. Please try again."
        }
      ]);
    } finally {
      setIsThinking(false);
    }
  }

  function submitPrompt(event?: FormEvent) {
    event?.preventDefault();
    if (!prompt.trim() || isThinking) return;
    const query = prompt.trim();
    setPrompt("");
    fetchPlan(query, optimizerMode, selectionMethod, mutationOperator, messages, planData);
  }

  function toggleItem(name: string) {
    setChecked((current) => {
      const next = new Set(current);
      if (next.has(name)) {
        next.delete(name);
      } else {
        next.add(name);
      }
      return next;
    });
  }

  function toggleSelectForRemoval(itemKey: string) {
    setSelectedForRemoval((current) => {
      const next = new Set(current);
      if (next.has(itemKey)) {
        next.delete(itemKey);
      } else {
        next.add(itemKey);
      }
      return next;
    });
  }

  const DEPT_COLORS_MAP: Record<string, string> = {
    Protein: "#e8713a",
    Produce: "#64a84f",
    Pantry: "#d4a434",
    Dairy: "#5d9eb3"
  };

  function getDepartment(category: string) {
    if (category === "Meat & Poultry") return "Protein";
    if (category === "Vegetables" || category === "Fruits") return "Produce";
    if (category === "Dairy & Eggs") return "Dairy";
    return "Pantry";
  }

  function addCatalogProduct(product: CatalogProduct) {
    if (!planData) return;

    const existingItem = planData.items.find((item) => item.id === product.id);
    const updatedItems = existingItem
      ? planData.items.map((item) =>
          item.id === product.id
            ? {
                ...item,
                quantity: item.quantity + 1,
                price: Math.round((item.price + item.unitPrice) * 100) / 100
              }
            : item
        )
      : [
          ...planData.items,
          {
            id: product.id,
            name: product.name,
            detail: product.package_size || product.sub_category || product.category,
            price: Number(product.price),
            unitPrice: Number(product.price),
            quantity: 1,
            category: getDepartment(product.category),
            color: DEPT_COLORS_MAP[getDepartment(product.category)],
            tag: "Manually added",
            swap: null
          }
        ];

    recalculateAndValidate(updatedItems);
    setCatalogQuery("");
  }

  function executeItemSwap(originalId: string, swap: ItemSwap) {
    if (!planData) return;
    const updatedItems = planData.items.map((item) => {
      if (item.id === originalId || item.name === originalId) {
        const newUnitPrice = swap.substitutePrice;
        const newPrice = Math.round(newUnitPrice * item.quantity * 100) / 100;
        const newCategory = swap.substituteCategory || item.category;
        const newColor = DEPT_COLORS_MAP[newCategory] || item.color;
        return {
          ...item,
          id: swap.substituteId,
          name: swap.substituteName,
          detail: swap.substituteDetail,
          unitPrice: newUnitPrice,
          price: newPrice,
          category: newCategory,
          color: newColor,
          tag: "Swapped",
          swap: null // swap applied
        };
      }
      return item;
    });
    recalculateAndValidate(updatedItems);
  }

  function updateItemQuantity(productId: string, newQty: number) {
    if (!planData) return;
    if (newQty <= 0) {
      removeItem(productId);
      return;
    }
    const updatedItems = planData.items.map((item) => {
      if (item.id === productId || item.name === productId) {
        const newPrice = Math.round(item.unitPrice * newQty * 100) / 100;
        return { ...item, quantity: newQty, price: newPrice };
      }
      return item;
    });
    recalculateAndValidate(updatedItems);
  }

  function removeItem(productId: string) {
    if (!planData) return;
    const updatedItems = planData.items.filter(
      (item) => item.id !== productId && item.name !== productId
    );
    setSelectedForRemoval((current) => {
      const next = new Set(current);
      next.delete(productId);
      return next;
    });
    recalculateAndValidate(updatedItems);
  }

  // Catalog additions, swaps, and quantity edits all recalculate totals from the updated basket.
  function recalculateAndValidate(newItems: GroceryItem[]) {
    if (!planData) return;

    const totalCost = Math.round(newItems.reduce((sum, item) => sum + item.price, 0) * 100) / 100;
    const remainingBudget = Math.round((planData.budget - totalCost) * 100) / 100;
    const isFeasible = totalCost <= planData.budget && newItems.length > 0;

    const violations: string[] = [];
    if (totalCost > planData.budget) {
      const shortfall = Math.round((totalCost - planData.budget) * 100) / 100;
      violations.push(
        `You are PKR ${shortfall.toLocaleString()} over your PKR ${planData.budget.toLocaleString()} target budget. Adjust quantities or remove items to balance it out.`
      );
    }
    if (newItems.length === 0) {
      violations.push("Your basket is currently empty. Add items to see your grocery plan.");
    }

    const deptTotals: Record<string, number> = { Protein: 0, Produce: 0, Pantry: 0, Dairy: 0 };
    const categoryItems: Record<string, GroceryItem[]> = { Protein: [], Produce: [], Pantry: [], Dairy: [] };

    newItems.forEach((item) => {
      const cat = item.category in deptTotals ? item.category : "Pantry";
      deptTotals[cat] += item.price;
      categoryItems[cat].push(item);
    });

    const updatedCategories: CategoryGroup[] = ["Protein", "Produce", "Pantry", "Dairy"].map((dept) => ({
      name: dept,
      color: DEPT_COLORS_MAP[dept] || "#d4a434",
      total: Math.round(deptTotals[dept] * 100) / 100,
      items: categoryItems[dept] || []
    }));

    setPlanData({
      ...planData,
      items: newItems,
      categories: updatedCategories,
      total_cost: totalCost,
      remaining_budget: remainingBudget,
      is_feasible: isFeasible,
      violations: violations
    });
  }

  // Active items based on category filter
  const items = planData?.items ?? EMPTY_ITEMS;
  const categories = planData?.categories ?? DEFAULT_CATEGORIES;

  const visibleItems = useMemo(() => {
    if (activeCategory === "All items") return items;
    return items.filter((item) => item.category === activeCategory);
  }, [items, activeCategory]);

  const catalogMatches = useMemo(() => {
    const keyword = catalogQuery.trim().toLowerCase();
    if (!keyword) return [];

    return catalog
      .filter((product) => {
        if (product.availability === false) return false;
        const searchableText = [
          product.name,
          product.regional_name,
          product.brand,
          product.category,
          product.sub_category
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        return searchableText.includes(keyword);
      })
      .slice(0, 6);
  }, [catalog, catalogQuery]);

  const subtotal = planData?.total_cost || 0;
  const budget = planData?.budget || 8500;
  const remaining = planData?.remaining_budget ?? (budget - subtotal);
  const budgetProgress = Math.min(100, Math.round((subtotal / (budget || 1)) * 100));

  const checkedTotal = items
    .filter((item) => checked.has(item.name))
    .reduce((sum, item) => sum + item.price, 0);

  // Each SVG arc starts where the previous category's share of the circumference ends.
  const donutSlices = useMemo(() => {
    const C = 301.59;
    const total = categories.reduce((s, c) => s + c.total, 0) || 1;
    let offset = 0;
    const slices = [];
    for (const cat of categories) {
      const sliceLen = (cat.total / total) * C;
      const strokeDasharray = `${sliceLen.toFixed(1)} ${(C - sliceLen).toFixed(1)}`;
      const strokeDashoffset = (-offset).toFixed(1);
      offset += sliceLen;
      slices.push({ ...cat, strokeDasharray, strokeDashoffset });
    }
    return slices;
  }, [categories]);

  // Max category for bar chart scaling
  const maxCategoryTotal = Math.max(...categories.map((c) => c.total), 1);

  // CSV Export
  function exportCSV() {
    if (!items.length) return;
    const headers = "Product,Category,Size,Quantity,Price (PKR)\n";
    const rows = items
      .map((i) => `"${i.name}","${i.category}","${i.detail}",${i.quantity},${i.price}`)
      .join("\n");
    const blob = new Blob([headers + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.setAttribute("href", url);
    link.setAttribute("download", "stockup_grocery_basket.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }

  return (
    <div className="min-h-screen bg-[#f5f6f0] text-[#243127]">
      {/* ---------------- TOP NAVIGATION BAR ---------------- */}
      <header className="sticky top-0 z-20 border-b border-[#dfe3d9] bg-[#f9faf6]/95 backdrop-blur">
        <div className="mx-auto flex h-[72px] max-w-[1540px] items-center justify-between px-5 lg:px-8">
          <div className="flex items-center gap-3">
            <img 
              src="/stockup_logo.png" 
              alt="StockUp Logo" 
              className="h-10 w-10 rounded-[11px] object-cover border border-[#dfe3d9] shadow-sm bg-white" 
            />
            <div>
              <div className="font-display text-[22px] font-extrabold tracking-[-0.04em] text-[#1c2c23]">
                Stock<span className="text-[#255b45]">Up</span>
              </div>
              <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#809084]">
                Smart Grocery Planner
              </div>
            </div>
          </div>
          {/* Solver Configuration Controls */}
          <div className="hidden lg:flex items-center gap-2 rounded-full border border-[#dfe3d9] bg-white px-3.5 py-1.5 text-xs shadow-sm">
            <span className="font-semibold text-[#255b45]">AI Solver:</span>
            <select
              value={optimizerMode}
              onChange={(e) => setOptimizerMode(e.target.value as "ga" | "greedy")}
              className="bg-transparent font-medium text-[#243127] cursor-pointer focus:outline-none"
            >
              <option value="ga">Genetic Algorithm (GA)</option>
              <option value="greedy">Greedy Baseline</option>
            </select>

            {optimizerMode === "ga" && (
              <>
                <span className="text-[#c2cbc4]">|</span>
                <span className="text-[#607065]">Selection:</span>
                <select
                  value={selectionMethod}
                  onChange={(e) => setSelectionMethod(e.target.value as "tournament" | "roulette" | "rank")}
                  className="bg-transparent font-medium text-[#243127] cursor-pointer focus:outline-none"
                >
                  <option value="tournament">Tournament (k=3)</option>
                  <option value="roulette">Roulette Wheel</option>
                  <option value="rank">Rank-Based</option>
                </select>

                <span className="text-[#c2cbc4]">|</span>
                <span className="text-[#607065]">Mutation:</span>
                <select
                  value={mutationOperator}
                  onChange={(e) => setMutationOperator(e.target.value as "swap" | "scramble" | "inverse")}
                  className="bg-transparent font-medium text-[#243127] cursor-pointer focus:outline-none"
                >
                  <option value="swap">Swap</option>
                  <option value="scramble">Scramble</option>
                  <option value="inverse">Inverse</option>
                </select>
              </>
            )}
          </div>

          {planData && (
            <div className="hidden items-center gap-2 rounded-full border border-[#dfe3d9] bg-white px-3.5 py-2 text-xs font-medium text-[#607065] shadow-[0_2px_12px_rgba(39,66,48,.04)] sm:flex">
              <span className="h-2 w-2 rounded-full bg-[#70ad52] shadow-[0_0_0_3px_#e7f2e0]" />
              Plan saved automatically
            </div>
          )}
          <div className="flex items-center gap-2">
            {planData?.suggested_recipes?.length ? (
              <button
                onClick={() => setShowRecipesModal(!showRecipesModal)}
                className="hidden items-center gap-1.5 rounded-full border border-[#dfe3d9] bg-white px-3.5 py-2 text-xs font-semibold text-[#345c43] shadow-sm transition hover:bg-[#eaf1e7] md:flex"
              >
                <Icon name="book" size={14} /> {planData.suggested_recipes.length} Recipes
              </button>
            ) : null}
            <button
              className="grid h-10 w-10 place-items-center rounded-full bg-[#e8ecdf] text-[#405248] transition hover:bg-[#dfe5d8]"
              aria-label="Profile"
            >
              <Icon name="user" size={19} />
            </button>
          </div>
        </div>
      </header>

      {/* ---------------- 3-COLUMN MAIN DASHBOARD ---------------- */}
      <main className="mx-auto grid max-w-[1540px] gap-5 p-4 md:p-5 lg:grid-cols-[320px_minmax(0,1fr)] lg:p-6 xl:grid-cols-[330px_minmax(0,1fr)_330px]">
        {/* ============================================================== */}
        {/* LEFT COLUMN: YOUR GROCERY ASSISTANT CHAT                      */}
        {/* ============================================================== */}
        <aside className="flex min-h-[600px] flex-col overflow-hidden rounded-[24px] border border-[#dfe3d9] bg-white shadow-[0_10px_35px_rgba(35,64,42,.06)] lg:sticky lg:top-24 lg:h-[calc(100vh-120px)]">
          <div className="flex items-center justify-between border-b border-[#edf0e8] p-5">
            <div>
              <div className="mb-1 flex items-center gap-2 font-display text-lg font-bold tracking-[-0.03em]">
                <Icon name="message" size={18} className="text-[#347054]" /> Your grocery assistant
              </div>
              <p className="text-xs leading-5 text-[#7c897f]">
                Multi-turn grocery planning with ChromaDB RAG.
              </p>
            </div>
            <button
              onClick={() => {
                setMessages([initialGreeting]);
                setPlanData(null);
                setLastPrompt("");
                setChecked(new Set());
              }}
              title="Reset conversation and start fresh"
              className="rounded-full p-2 text-[#809084] transition hover:bg-[#edf2ea] hover:text-[#255b45]"
              aria-label="Reset conversation"
            >
              <Icon name="refresh" size={16} />
            </button>
          </div>

          <div className="flex-1 space-y-4 overflow-y-auto p-4 md:p-5">
            {messages.map((m) =>
              m.role === "user" ? (
                <div key={m.id} className="flex justify-end">
                  <div className="max-w-[85%] rounded-2xl rounded-tr-sm bg-[#285e47] px-4 py-3 text-[13px] leading-5 text-white shadow-sm">
                    {m.text}
                  </div>
                </div>
              ) : (
                <div key={m.id} className="flex gap-2.5">
                  <div className="mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-[#e5efe8] text-[#347054]">
                    <Icon name="sparkles" size={14} />
                  </div>
                  <div className="max-w-[88%] space-y-1.5">
                    <div className="rounded-2xl rounded-tl-sm bg-[#f1f4ed] p-3.5 text-[13px] leading-5 text-[#4c5c51]">
                      <div>{m.text}</div>
                    </div>
                    {m.execTime !== undefined && (
                      <div className="flex items-center gap-1.5 pl-1 text-[10px] font-semibold uppercase tracking-[0.1em] text-[#8b988e]">
                        <Icon name="clock" size={11} /> Ready in {m.execTime}s
                      </div>
                    )}
                  </div>
                </div>
              )
            )}

            {/* Thinking Animation */}
            {isThinking && (
              <div className="flex gap-2.5">
                <div className="mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-[#e5efe8] text-[#347054]">
                  <Icon name="sparkles" size={14} />
                </div>
                <div className="rounded-2xl rounded-tl-sm bg-[#f1f4ed] p-3.5 text-[13px] leading-5 text-[#4c5c51]">
                  <div className="flex h-6 items-center gap-1.5">
                    <span className="thinking-dot" />
                    <span className="thinking-dot" />
                    <span className="thinking-dot" />
                  </div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Prompt Presets & Input Form */}
          <div className="border-t border-[#edf0e8] p-4">
            <div className="mb-3 flex gap-2 overflow-x-auto pb-1">
              {quickPrompts.map((quick) => (
                <button
                  key={quick}
                  onClick={() =>
                    fetchPlan(
                      quick,
                      optimizerMode,
                      selectionMethod,
                      mutationOperator,
                      messages,
                      planData
                    )
                  }
                  disabled={isThinking}
                  className="shrink-0 rounded-full border border-[#dde3da] px-3 py-1.5 text-[11px] font-medium text-[#68776d] transition hover:border-[#8dae99] hover:text-[#2e654b] disabled:opacity-50"
                >
                  {quick}
                </button>
              ))}
            </div>
            <form
              onSubmit={submitPrompt}
              className="flex items-end gap-2 rounded-2xl border border-[#d8ded5] bg-[#fafbf8] p-2 pl-3 focus-within:border-[#6b947c] focus-within:ring-3 focus-within:ring-[#dce9df]"
            >
              <textarea
                value={prompt}
                maxLength={1000}
                onChange={(event) => setPrompt(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    submitPrompt();
                  }
                }}
                rows={2}
                placeholder="Ask or make changes to the plan..."
                className="max-h-24 min-h-10 flex-1 resize-none bg-transparent py-1 text-[13px] leading-5 outline-none placeholder:text-[#a1aba3]"
              />

              <button
                type="submit"
                disabled={!prompt.trim() || isThinking}
                className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#285e47] text-white transition hover:bg-[#194d37] disabled:cursor-not-allowed disabled:opacity-40"
                aria-label="Send message"
              >
                <Icon name="send" size={16} />
              </button>
            </form>
          </div>
        </aside>

        {/* ============================================================== */}
        {/* CENTER COLUMN: PLAN SUMMARY & GROCERY LIST                     */}
        {/* ============================================================== */}
        <section className="min-w-0">
          {/* Card 1: Your Personalized Plan */}
          <div className="mb-5 rounded-[24px] border border-[#dfe3d9] bg-[#fbfcf9] p-5 shadow-[0_8px_30px_rgba(35,64,42,.05)] md:p-7">
            <div className="flex flex-col justify-between gap-5 md:flex-row md:items-start">
              <div>
                <div className="mb-2 flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.14em] text-[#4d8061]">
                  <Icon name="sparkles" size={14} /> Your personalized plan
                </div>
                <h1 className="font-display text-[28px] font-bold leading-tight tracking-[-0.045em] text-[#213128] md:text-[34px]">
                  {planData?.headline || "Your grocery plan will appear here."}
                </h1>
                <p className="mt-3 max-w-lg text-sm leading-6 text-[#718077]">
                  {planData?.description ||
                    "Tell the assistant your needs, diet, and budget or choose a quick prompt on the left to generate a personalized Pakistani grocery plan."}
                </p>
              </div>
              <button
                onClick={() =>
                  lastPrompt &&
                  fetchPlan(
                    lastPrompt,
                    optimizerMode,
                    selectionMethod,
                    mutationOperator,
                    messages,
                    planData
                  )
                }
                disabled={isThinking || !lastPrompt}
                className="flex shrink-0 items-center justify-center gap-2 rounded-xl border border-[#d9dfd6] bg-white px-4 py-2.5 text-xs font-semibold text-[#526158] shadow-sm transition hover:border-[#9bb0a1] disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Icon name="refresh" size={15} /> Regenerate plan
              </button>
            </div>
            <div className="mt-6 grid grid-cols-3 divide-x divide-[#e1e5dc] rounded-2xl bg-[#edf2e9] px-3 py-4">
              <PlanStat icon="calendar" value={planData ? `${planData.days} days` : "—"} label="Plan length" />
              <PlanStat icon="user" value={planData ? `${planData.family_size} people` : "—"} label="Household" />
              <PlanStat icon="basket" value={planData ? `Rs. ${subtotal.toLocaleString()}` : "—"} label="Est. total" />
            </div>
          </div>

          {/* Card 2: Your Grocery List */}
          <div className="rounded-[24px] border border-[#dfe3d9] bg-white shadow-[0_8px_30px_rgba(35,64,42,.05)]">
            <div className="border-b border-[#edf0e8] p-5 md:px-6">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h2 className="font-display text-xl font-bold tracking-[-0.035em]">
                    Your grocery list
                  </h2>
                  <p className="mt-1 text-xs text-[#879288]">
                    {items.length} items · Estimated Pakistani market prices
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={exportCSV}
                    disabled={items.length === 0}
                    className="flex items-center gap-1.5 rounded-lg border border-[#dce3d8] bg-[#f8faf6] px-3 py-1.5 text-xs font-semibold text-[#486350] transition hover:bg-[#edf2e9] disabled:cursor-not-allowed disabled:opacity-40"
                    title="Export CSV"
                  >
                    <Icon name="download" size={14} /> Export CSV
                  </button>
                </div>
              </div>

              {/* Department Filter Pills */}
              <div className="flex gap-2 overflow-x-auto pb-1">
                {["All items", ...categories.map((c) => c.name)].map((category) => (
                  <button
                    key={category}
                    onClick={() => setActiveCategory(category)}
                    className={`shrink-0 rounded-full px-3.5 py-2 text-[11px] font-semibold transition ${
                      activeCategory === category
                        ? "bg-[#285e47] text-white shadow-sm"
                        : "bg-[#f2f4ef] text-[#69766e] hover:bg-[#e8ede6]"
                    }`}
                  >
                    {category}
                  </button>
                ))}
              </div>

              {planData && (
                <div className="mt-4 border-t border-[#edf0e8] pt-4">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <div className="flex items-center gap-2 text-xs font-bold text-[#34543f]">
                        <Icon name="plus" size={14} /> Add an item manually
                      </div>
                      <p className="mt-0.5 text-[11px] text-[#879288]">
                        Search the product catalog by a simple keyword.
                      </p>
                    </div>
                    <div className="relative w-full sm:max-w-sm">
                      <Icon
                        name="search"
                        size={15}
                        className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[#849188]"
                      />
                      <input
                        type="search"
                        value={catalogQuery}
                        onChange={(event) => setCatalogQuery(event.target.value)}
                        placeholder={isCatalogLoading ? "Loading catalog..." : "Search milk, rice, chicken..."}
                        disabled={isCatalogLoading}
                        className="h-10 w-full rounded-xl border border-[#d8ded5] bg-[#fafbf8] pl-9 pr-3 text-xs text-[#34433a] outline-none transition placeholder:text-[#9ba69e] focus:border-[#6b947c] focus:ring-3 focus:ring-[#dce9df] disabled:cursor-wait"
                        aria-label="Search products to add"
                      />
                    </div>
                  </div>

                  {catalogError && (
                    <p className="mt-2 text-[11px] font-medium text-[#a24a42]">{catalogError}</p>
                  )}

                  {catalogQuery.trim() && !isCatalogLoading && !catalogError && (
                    <div className="mt-3 overflow-hidden rounded-2xl border border-[#dfe5dc] bg-white shadow-[0_10px_24px_rgba(35,64,42,.08)]">
                      {catalogMatches.length ? (
                        <div className="divide-y divide-[#edf0e8]">
                          {catalogMatches.map((product) => {
                            const inCart = items.find((item) => item.id === product.id);
                            return (
                              <div
                                key={product.id}
                                className="flex items-center gap-3 px-3 py-2.5 sm:px-4"
                              >
                                <span
                                  className="h-8 w-1 shrink-0 rounded-full"
                                  style={{ background: DEPT_COLORS_MAP[getDepartment(product.category)] }}
                                />
                                <div className="min-w-0 flex-1">
                                  <div className="truncate text-xs font-semibold text-[#34433a]">
                                    {product.name}
                                  </div>
                                  <div className="mt-0.5 truncate text-[10px] text-[#879288]">
                                    {product.package_size} · {product.category}
                                  </div>
                                </div>
                                <div className="shrink-0 text-right">
                                  <div className="text-xs font-bold tabular-nums text-[#405047]">
                                    Rs. {Number(product.price).toLocaleString()}
                                  </div>
                                  {inCart && (
                                    <div className="text-[9px] font-semibold text-[#6b7e70]">
                                      {inCart.quantity} in cart
                                    </div>
                                  )}
                                </div>
                                <button
                                  type="button"
                                  onClick={() => addCatalogProduct(product)}
                                  className="flex h-8 shrink-0 items-center gap-1 rounded-lg bg-[#285e47] px-2.5 text-[10px] font-bold text-white transition hover:bg-[#194d37]"
                                  aria-label={`Add ${product.name} to cart`}
                                >
                                  <Icon name="plus" size={12} /> Add
                                </button>
                              </div>
                            );
                          })}
                        </div>
                      ) : (
                        <div className="px-4 py-5 text-center text-xs text-[#7f8d83]">
                          No available products match “{catalogQuery.trim()}”.
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Budget & Basket Notice Banner */}
            {planData?.violations && planData.violations.length > 0 && (
              <div
                className={`mx-5 mt-4 overflow-hidden rounded-2xl border shadow-xs md:mx-6 ${
                  remaining < 0
                    ? "border-[#efb6b0] bg-[#fff7f5]"
                    : "border-[#f5d799] bg-[#fdf9ee]"
                }`}
              >
                <div className="flex flex-col gap-3 p-4 sm:flex-row sm:items-start">
                  <div
                    className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl ${
                      remaining < 0
                        ? "bg-[#fce3df] text-[#a9443b]"
                        : "bg-[#fae8bf] text-[#8e681f]"
                    }`}
                  >
                    <Icon name="alert" size={17} />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <div
                          className={`text-[10px] font-bold uppercase tracking-[0.14em] ${
                            remaining < 0 ? "text-[#a9443b]" : "text-[#8e681f]"
                          }`}
                        >
                          Budget advisory
                        </div>
                        <div
                          className={`mt-0.5 text-sm font-bold ${
                            remaining < 0 ? "text-[#71332d]" : "text-[#6a4c14]"
                          }`}
                        >
                          {remaining < 0 ? "Your basket is over budget" : "Your basket needs attention"}
                        </div>
                      </div>
                      {remaining < 0 && (
                        <div className="shrink-0 rounded-full bg-[#f9d6d1] px-3 py-1 text-xs font-extrabold tabular-nums text-[#8e3932]">
                          Rs. {Math.abs(remaining).toLocaleString()} over
                        </div>
                      )}
                    </div>
                    <div className="mt-3 space-y-2">
                      {planData.violations.map((violation, index) => (
                        <div
                          key={`${violation}-${index}`}
                          className={`break-words rounded-xl border px-3 py-2 text-[11px] leading-5 ${
                            remaining < 0
                              ? "border-[#f2d5d1] bg-white/75 text-[#74453f]"
                              : "border-[#f2e2bd] bg-white/65 text-[#785921]"
                          }`}
                        >
                          {violation}
                        </div>
                      ))}
                    </div>
                    {remaining < 0 && (
                      <p className="mt-2.5 text-[10px] font-medium leading-4 text-[#93625d]">
                        Tip: reduce an item quantity, remove a non-essential product, or use an available smart swap.
                      </p>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Item Rows / Empty State */}
            {visibleItems.length === 0 ? (
              <div className="py-16 text-center text-[#879288]">
                <div className="mx-auto mb-3 grid h-12 w-12 place-items-center rounded-2xl bg-[#edf2e9] text-[#255b45]">
                  <Icon name="basket" size={24} />
                </div>
                <p className="font-display text-base font-semibold text-[#3b4c41]">
                  No grocery plan generated yet
                </p>
                <p className="mx-auto mt-1 max-w-sm text-xs text-[#879288]">
                  Type a request or select a quick prompt from the assistant on the left to build your smart grocery list.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-[#eef0eb]">
                {visibleItems.map((item) => {
                  const itemKey = item.id || item.name;
                  const isChecked = checked.has(item.name);
                  const isSelectedForRemoval = selectedForRemoval.has(itemKey);
                  return (
                    <div
                      key={item.name}
                      onClick={() => toggleSelectForRemoval(itemKey)}
                      className={`group flex items-center gap-3 px-5 py-4 cursor-pointer transition md:px-6 ${
                        isSelectedForRemoval
                          ? "bg-[#fff1f2] hover:bg-[#ffe4e6]"
                          : "hover:bg-[#fafbf8]"
                      }`}
                    >
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          toggleItem(item.name);
                        }}
                        className={`grid h-5 w-5 shrink-0 place-items-center rounded-md border transition ${
                          isChecked
                            ? "border-[#397056] bg-[#397056] text-white"
                            : "border-[#cbd3ca] bg-white group-hover:border-[#799181]"
                        }`}
                        aria-label={`${isChecked ? "Uncheck" : "Check"} ${item.name}`}
                      >
                        {isChecked && <Icon name="check" size={13} />}
                      </button>
                      <span
                        className="h-8 w-1 shrink-0 rounded-full"
                        style={{ background: item.color }}
                      />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <h3
                            className={`truncate text-[13px] font-semibold ${
                              isChecked ? "text-[#9ba39d] line-through" : "text-[#34433a]"
                            }`}
                          >
                            {item.name}
                          </h3>
                          {item.tag && (
                            <span className="rounded-full bg-[#edf4e9] px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide text-[#5d805f]">
                              {item.tag}
                            </span>
                          )}
                          {isSelectedForRemoval && (
                            <span className="rounded-full bg-[#fecdd3] px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide text-[#be123c]">
                              Selected for removal
                            </span>
                          )}
                        </div>
                        <p className="mt-1 truncate text-[11px] text-[#8b968e]">
                          {item.detail} · Unit: Rs. {item.unitPrice ? item.unitPrice.toLocaleString() : item.price.toLocaleString()}
                        </p>
                      </div>

                      {/* Subtotal & In-line Smart Swap */}
                      <div className="flex items-center gap-3 shrink-0">
                        {item.swap && (
                          <div className="relative group/swap" onClick={(e) => e.stopPropagation()}>
                            <button
                              type="button"
                              className="flex items-center gap-1 rounded-full border border-[#b8dcbe] bg-[#edf8ee] px-2.5 py-1 text-[11px] font-bold text-[#2e6d44] shadow-xs transition hover:bg-[#d9efdb] hover:border-[#8ec898]"
                              title="Smart swap available for this item"
                            >
                              <Icon name="leaf" size={12} className="text-[#36794c]" />
                              <span>Swap available</span>
                              {item.swap.savings > 0 && (
                                <span className="ml-0.5 rounded-sm bg-[#cbe8ce] px-1 py-0.2 text-[9px] font-extrabold text-[#1f5631]">
                                  -Rs. {Math.round(item.swap.savings * item.quantity).toLocaleString()}
                                </span>
                              )}
                            </button>

                            {/* Hover Card Popup */}
                            <div className="absolute right-0 top-full z-30 mt-1.5 hidden w-68 rounded-2xl border border-[#cfe2ce] bg-white p-3.5 shadow-xl transition-all group-hover/swap:block animate-in fade-in duration-150">
                              <div className="flex items-start gap-2.5">
                                <div className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-[#e7f5e8] text-[#255b45]">
                                  <Icon name="leaf" size={14} />
                                </div>
                                <div className="min-w-0 flex-1">
                                  <div className="text-xs font-bold text-[#243f2d]">Smart Swap Recommendation</div>
                                  <div className="mt-1 text-[11px] font-semibold text-[#32523c]">
                                    Switch to {item.swap.substituteName}
                                  </div>
                                  <div className="text-[10px] text-[#718476]">{item.swap.substituteDetail}</div>
                                  <p className="mt-1.5 text-[10px] leading-relaxed text-[#5a6c5f]">
                                    {item.swap.reason}
                                  </p>
                                  {item.swap.savings > 0 && (
                                    <div className="mt-1.5 inline-block rounded bg-[#e8f5e9] px-2 py-0.5 text-[10px] font-bold text-[#206935]">
                                      Save ~Rs. {Math.round(item.swap.savings * item.quantity).toLocaleString()} total
                                    </div>
                                  )}
                                  <button
                                    type="button"
                                    onClick={() => executeItemSwap(itemKey, item.swap!)}
                                    className="mt-2.5 flex w-full items-center justify-center gap-1.5 rounded-lg bg-[#255b45] px-3 py-1.5 text-center text-[11px] font-bold text-white shadow-xs transition hover:bg-[#1a4433] active:scale-[0.98]"
                                  >
                                    Swap now
                                  </button>
                                </div>
                              </div>
                            </div>
                          </div>
                        )}

                        <span className="text-[13px] font-bold tabular-nums text-[#405047] text-right min-w-[70px]">
                          Rs. {item.price.toLocaleString()}
                        </span>
                      </div>

                      {/* In-Place Quantity Editing & Removal (Proposal Feature 7) */}
                      <div className="flex items-center gap-1 shrink-0 ml-1">
                        <div className="flex items-center rounded-lg border border-[#d6ded5] bg-[#f5f7f3] p-0.5 shadow-xs">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              updateItemQuantity(itemKey, item.quantity - 1);
                            }}
                            className="grid h-6 w-6 place-items-center rounded text-[#4b5b50] transition hover:bg-white hover:text-[#1e3f28]"
                            title="Decrease package count"
                            aria-label={`Decrease ${item.name} quantity`}
                          >
                            <Icon name="minus" size={11} />
                          </button>
                          <span className="w-6 text-center text-xs font-bold tabular-nums text-[#2c3e32]">
                            {item.quantity}
                          </span>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              updateItemQuantity(itemKey, item.quantity + 1);
                            }}
                            className="grid h-6 w-6 place-items-center rounded text-[#4b5b50] transition hover:bg-white hover:text-[#1e3f28]"
                            title="Increase package count"
                            aria-label={`Increase ${item.name} quantity`}
                          >
                            <Icon name="plus" size={11} />
                          </button>
                        </div>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            removeItem(itemKey);
                          }}
                          className={`grid h-7 w-7 place-items-center rounded-lg transition ${
                            isSelectedForRemoval
                              ? "bg-[#e11d48] text-white shadow-sm hover:bg-[#be123c]"
                              : "text-[#9aa79d] hover:bg-[#fee2e2] hover:text-[#d32f2f]"
                          }`}
                          title={isSelectedForRemoval ? "Remove selected item now" : "Remove item from basket"}
                          aria-label={`Remove ${item.name}`}
                        >
                          <Icon name="trash" size={13} />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* List Footer */}
            <div className="flex items-center justify-between rounded-b-[24px] bg-[#f7f8f4] px-5 py-4 md:px-6">
              <div className="text-xs text-[#7c887f]">
                <strong className="text-[#3b4c41]">{checked.size}</strong> of {items.length}{" "}
                collected
              </div>
              <div className="text-right">
                <span className="mr-3 text-[11px] text-[#8a958d]">
                  Checked: Rs. {checkedTotal.toLocaleString()}
                </span>
                <span className="font-display text-lg font-bold tracking-tight text-[#1e3f28]">
                  Total: Rs. {subtotal.toLocaleString()}
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* ============================================================== */}
        {/* RIGHT COLUMN: BUDGET OVERVIEW & ANALYTICS                      */}
        {/* ============================================================== */}
        <aside className="space-y-5 lg:col-start-2 xl:col-start-auto">
          {/* 1. Dark Green Card: Budget Overview */}
          <div className="rounded-[24px] border border-[#dfe3d9] bg-[#263e31] p-5 text-white shadow-[0_12px_35px_rgba(27,61,42,.14)] md:p-6">
            <div className="mb-5 flex items-start justify-between">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#a9b9ad]">
                  Budget overview
                </p>
                <h2 className="mt-1.5 font-display text-[22px] font-bold tracking-[-0.035em]">
                  Rs. {subtotal.toLocaleString()}{" "}
                  <span className="text-sm font-medium text-[#9caf9f]">estimated</span>
                </h2>
              </div>
              <div className="grid h-9 w-9 place-items-center rounded-xl bg-white/10 text-[#c9d9cc]">
                <Icon name="basket" size={17} />
              </div>
            </div>

            {/* Dynamic SVG Donut Chart */}
            <div className="flex items-center gap-6">
              <div className="relative h-32 w-32 shrink-0">
                <svg viewBox="0 0 120 120" className="-rotate-90">
                  <circle cx="60" cy="60" r="48" fill="none" stroke="#395144" strokeWidth="14" />
                  {donutSlices.map((slice) => (
                    <circle
                      key={slice.name}
                      cx="60"
                      cy="60"
                      r="48"
                      fill="none"
                      stroke={slice.color}
                      strokeWidth="14"
                      strokeDasharray={slice.strokeDasharray}
                      strokeDashoffset={slice.strokeDashoffset}
                    />
                  ))}
                </svg>
                <div className="absolute inset-0 grid place-content-center text-center">
                  <div className="font-display text-xl font-bold">{items.length}</div>
                  <div className="text-[9px] uppercase tracking-wider text-[#9caf9f]">items</div>
                </div>
              </div>
              <div className="min-w-0 flex-1 space-y-2.5">
                {categories.map((category) => (
                  <div key={category.name} className="flex items-center gap-2 text-[11px]">
                    <span className="h-2 w-2 rounded-full" style={{ background: category.color }} />
                    <span className="min-w-0 flex-1 truncate text-[#c4d0c6]">{category.name}</span>
                    <strong className="tabular-nums">Rs. {category.total.toLocaleString()}</strong>
                  </div>
                ))}
              </div>
            </div>

            {/* Budget Progress Bar */}
            <div className="mt-6 border-t border-white/10 pt-4">
              <div className="mb-2 flex justify-between text-[10px]">
                <span className="text-[#a9b9ad]">Your Rs. {budget.toLocaleString()} budget</span>
                <span className="font-semibold">
                  {remaining >= 0 ? `Rs. ${remaining.toLocaleString()} left` : `Rs. ${Math.abs(remaining).toLocaleString()} over`}
                </span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-white/10">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${
                    remaining < 0 ? "bg-[#ef4444]" : "bg-[#8fbe70]"
                  }`}
                  style={{ width: `${budgetProgress}%` }}
                />
              </div>
            </div>
          </div>

          {/* 2. White Card: Spend by Category */}
          <div className="rounded-[24px] border border-[#dfe3d9] bg-white p-5 shadow-[0_8px_30px_rgba(35,64,42,.05)] md:p-6">
            <div className="mb-5 flex items-center justify-between">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.15em] text-[#819086]">
                  Spend by category
                </p>
                <h2 className="mt-1 font-display text-lg font-bold tracking-[-0.03em]">
                  Where it goes
                </h2>
              </div>
              <button className="text-[#89958c]" aria-label="Chart options">
                <Icon name="more" />
              </button>
            </div>
            <div className="flex h-36 items-end justify-between gap-3 border-b border-[#dfe4db] px-1">
              {categories.map((category) => {
                const height = Math.round((category.total / maxCategoryTotal) * 100);
                return (
                  <div
                    key={category.name}
                    className="group flex h-full flex-1 flex-col items-center justify-end gap-2"
                  >
                    <div
                      className="relative flex w-full items-end justify-center"
                      style={{ height: `${Math.max(8, height)}%` }}
                    >
                      <span className="absolute -top-5 text-[9px] font-bold opacity-0 transition group-hover:opacity-100">
                        Rs. {category.total.toFixed(0)}
                      </span>
                      <div
                        className="h-full w-full max-w-9 rounded-t-lg opacity-85 transition group-hover:opacity-100"
                        style={{ background: category.color }}
                      />
                    </div>
                    <span className="h-6 text-[9px] font-semibold text-[#819087]">
                      {category.name.slice(0, 4)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </aside>
      </main>

      {/* ---------------- RECIPES MODAL ---------------- */}
      {showRecipesModal && planData?.suggested_recipes && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs">
          <div className="max-h-[85vh] w-full max-w-2xl overflow-y-auto rounded-[24px] bg-white p-6 shadow-2xl">
            <div className="mb-4 flex items-center justify-between border-b border-[#edf0e8] pb-3">
              <h2 className="font-display text-xl font-bold text-[#1f3829]">
                🍲 Planned Meal Recipes ({planData.suggested_recipes.length})
              </h2>
              <button
                onClick={() => setShowRecipesModal(false)}
                className="rounded-lg p-1 text-gray-500 hover:bg-gray-100"
              >
                ✕
              </button>
            </div>
            <div className="space-y-4">
              {planData.suggested_recipes.map((r) => (
                <div key={r.id} className="rounded-xl border border-[#dfe5db] bg-[#f8faf6] p-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-display text-base font-bold text-[#234430]">{r.name}</h3>
                    <span className="rounded-full bg-[#e3ece0] px-2.5 py-0.5 text-xs font-semibold text-[#3b6348]">
                      Serves {r.servings}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-[#6e7e72] italic">{r.description}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function PlanStat({ icon, value, label }: { icon: IconName; value: string; label: string }) {
  return (
    <div className="flex items-center justify-center gap-2 px-2 sm:gap-3">
      <div className="hidden h-9 w-9 place-items-center rounded-xl bg-white/80 text-[#477158] shadow-sm sm:grid">
        <Icon name={icon} size={16} />
      </div>
      <div>
        <div className="text-[12px] font-bold text-[#33463a] sm:text-sm">{value}</div>
        <div className="mt-0.5 text-[9px] text-[#819087] sm:text-[10px]">{label}</div>
      </div>
    </div>
  );
}

export default App;
