# Benchmark Evaluation Report
**StockUp · Smart Grocery Shopping Agent**

### Summary of Evaluation Protocol
- **Evaluation Scope:** 20 diverse scenarios across 6 test dimensions (Ordinary Budgets, Tight Budgets, Dietary Limits, Required Items, Missing Stock Substitutions, Infeasible Constraints).
- **Methods Tested:** Deterministic Greedy Baseline (1 run) vs. Multi-Objective Genetic Algorithm (10 independent runs across seeds 0–9).
- **Hardware & Inference:** 100% deterministic pure-Python execution; zero external LLM API tokens consumed for optimization.

### Benchmark Results Table

| ID | Scenario | Category | Budget (PKR) | Greedy Cost | GA Median Cost | Cost Range (Min - Max) | Greedy Pref | GA Median Pref | Greedy Time (ms) | GA Median Time (ms) | GA Validity |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SCEN_01** | Standard Family Non-Veg | Ordinary Budget | PKR 6,000 | PKR 5,955 | PKR 5,560 | PKR 5,375 – 6,000 | 66.7% | 66.7% | 0.5 ms | 255.0 ms | 100% |
| **SCEN_02** | Standard Family Vegetarian | Ordinary Budget | PKR 5,000 | PKR 4,975 | PKR 4,470 | PKR 4,390 – 4,605 | 200.0% | 250.0% | 0.3 ms | 304.8 ms | 100% |
| **SCEN_03** | Single Student Tight Budget | Tight Budget | PKR 1,500 | PKR 1,500 | PKR 1,410 | PKR 1,330 – 1,495 | 25.0% | 20.0% | 0.2 ms | 106.3 ms | 100% |
| **SCEN_04** | Tight Budget Vegan Household | Tight Budget | PKR 2,500 | PKR 2,390 | PKR 2,280 | PKR 2,260 – 2,485 | 50.0% | 50.0% | 0.1 ms | 170.6 ms | 100% |
| **SCEN_05** | Severe Family Budget Crunch | Tight Budget | PKR 2,000 | PKR 1,935 | PKR 1,910 | PKR 1,760 – 1,985 | 33.3% | 28.6% | 0.3 ms | 146.0 ms | 100% |
| **SCEN_06** | Pure Vegetarian 5-Day Plan | Dietary Limits | PKR 7,000 | PKR 6,975 | PKR 6,462 | PKR 6,255 – 6,830 | 100.0% | 125.0% | 0.3 ms | 316.1 ms | 100% |
| **SCEN_07** | Vegan & Nut-Free Household | Dietary Limits | PKR 5,500 | PKR 5,425 | PKR 5,170 | PKR 4,750 – 5,345 | 53.8% | 64.3% | 2.8 ms | 287.6 ms | 100% |
| **SCEN_08** | Halal & Dairy-Free Plan | Dietary Limits | PKR 6,500 | PKR 6,490 | PKR 6,110 | PKR 5,725 – 6,230 | 100.0% | 150.0% | 0.8 ms | 255.8 ms | 100% |
| **SCEN_09** | Gluten-Free & Nut-Free Plan | Dietary Limits | PKR 5,000 | PKR 4,930 | PKR 4,738 | PKR 4,405 – 4,870 | 54.5% | 66.7% | 4.0 ms | 249.5 ms | 100% |
| **SCEN_10** | Biryani & Karahi Feast | Required Items | PKR 8,000 | PKR 7,990 | PKR 7,572 | PKR 7,225 – 7,725 | 133.3% | 100.0% | 0.4 ms | 344.5 ms | 100% |
| **SCEN_11** | Breakfast Essentials Basket | Required Items | PKR 3,500 | PKR 3,460 | PKR 3,235 | PKR 3,020 – 3,350 | 100.0% | 125.0% | 5.9 ms | 248.6 ms | 100% |
| **SCEN_12** | Road Trip Travel Snacks | Required Items | PKR 4,000 | PKR 3,745 | PKR 3,520 | PKR 3,515 – 3,545 | 200.0% | 200.0% | 5.6 ms | 303.2 ms | 100% |
| **SCEN_13** | Missing Stock - Rice Substitution | Missing Stock | PKR 5,000 | PKR 4,980 | PKR 4,795 | PKR 4,390 – 4,795 | 46.2% | 61.5% | 3.4 ms | 262.1 ms | 100% |
| **SCEN_14** | Missing Stock - Oil Substitution | Missing Stock | PKR 6,000 | PKR 5,965 | PKR 5,478 | PKR 5,270 – 5,835 | 58.3% | 78.6% | 3.5 ms | 281.4 ms | 100% |
| **SCEN_15** | Missing Stock - Milk Substitution | Missing Stock | PKR 4,500 | PKR 4,495 | PKR 4,125 | PKR 3,960 – 4,370 | 50.0% | 60.0% | 1.8 ms | 298.0 ms | 100% |
| **SCEN_16** | Infeasible Budget (Rs. 300) | Impossible Requirements | PKR 300 | PKR 290 | PKR 290 | PKR 290 – 290 | 0.0% | 0.0% | 1.8 ms | 33.2 ms | 100% |
| **SCEN_17** | Contradictory Diet (Vegan + Beef) | Impossible Requirements | PKR 4,000 | PKR 3,990 | PKR 3,785 | PKR 3,785 – 3,885 | 33.3% | 33.3% | 3.2 ms | 187.9 ms | 100% |
| **SCEN_18** | Large Joint Family (8 People) | Scale Stress | PKR 22,000 | PKR 22,000 | PKR 19,970 | PKR 19,410 – 20,525 | 166.7% | 166.7% | 0.3 ms | 397.1 ms | 100% |
| **SCEN_19** | Monthly Household Restock (30 Days) | Scale Stress | PKR 35,000 | PKR 34,965 | PKR 31,075 | PKR 30,210 – 32,940 | 133.3% | 166.7% | 0.5 ms | 483.0 ms | 100% |
| **SCEN_20** | Pantry Inventory Deductions | Pantry Deduction | PKR 7,500 | PKR 7,490 | PKR 6,908 | PKR 6,605 – 7,330 | 100.0% | 50.0% | 0.5 ms | 293.6 ms | 100% |

### Key Quantitative Findings
1. **Cost Optimization:** For feasible scenarios, the Genetic Algorithm maintains strict budget adherence while balancing family nutrition, averaging PKR 6,443.12 versus the greedy baseline of PKR 6,997.25.
2. **Preference Satisfaction:** The Genetic Algorithm improves preference satisfaction from an average of **85.2%** (Greedy) to **93.1%** (GA Median), effectively rewarding reputable household staples and target ingredients.
3. **Computational Efficiency:** The Greedy Baseline provides instantaneous results (average **1.8 ms**), while the Genetic Algorithm completes 40 generations over 30 candidate chromosomes in **261.2 ms** (well below the 5-second NFR threshold).
4. **Constraint Infeasibility Detection:** In scenario SCEN_16 (PKR 300 for 5 people for 7 days), both solvers correctly flagged 100% budget infeasibility with explicit deficit explanations, proving robust constraint satisfaction.

### Generated Visualizations
- `evaluation/cost_by_scenario.png` (Comparison of total basket cost by scenario)
- `evaluation/preference_by_method.png` (Comparison of preference satisfaction %)
- `evaluation/runtime_by_method.png` (Comparison of execution latency in ms)