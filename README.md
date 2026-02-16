# Allrecipes Data Engineering Case Study (PoC)

## Overview

This project delivers a Python-based API to enhance recipe data intelligence. It focuses on ingredient relationships and recipe similarity using a precomputed artifact pipeline for performance and scalability.

### Core Features

* **Task 1: Ingredient Co-occurrence** 
* `GET /api/ingredient-cooccurrence?ingredient=cinnamon`
* Returns the top 10 ingredients commonly used with the input.


* **Task 2: Duplicate Identification** 
* `POST /api/recipe-duplicates`
* Identifies the top 5 similar recipes with calculated similarity scores.



---

## Directory Structure

The project follows a "Separation of Concerns" layout to distinguish between offline processing and the live API.

```text
recipe_case_study_project/
 recipe_api/                 # FastAPI application
 main.py                     # App wiring and routers
 app/state.py                # Artifact loading and caching
 core/                       # Normalization, parsing, and text cleaning
 preprocess/                 # Offline data pipeline
 tasks/                      # Algorithmic logic (Task 1 & 2)
 api/routes/                 # API route definitions
 data/                       # Dataset (Git ignored)
     processed/              # Generated artifacts (e.g., artifacts.pkl)
tests/                       # Integration tests for the API
requirements.txt             # Project dependencies
run_api.sh                   # Linux/macOS startup script
run_api.bat                  # Windows startup script

```

---

## Setup and Installation

### 1. Environment Setup

Create and activate a virtual environment:

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate

```

### 2. Install Dependencies

```bash
pip install -r requirements.txt

```

### 3. Dataset Placement

Ensure your dataset files are placed in the `./data/` directory:

* `allrecipes.com_database.json.gz`
* `ingredient-list.json`

### 4. Start the API

Use the provided scripts or run Uvicorn directly:

```bash
# Via script
./run_api.sh

# Direct command
python -m uvicorn recipe_api.main:app --reload --port 8000

```

### 5. Documentation

Once running, access the **Swagger UI** at: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## API Usage

### Task 1: Ingredient Co-occurrence

**Endpoint:** `GET /api/ingredient-cooccurrence?ingredient=cinnamon`

**case_mode:** `true`

**Response:**

```json
{
  "ingredient": "cinnamon",
  "cooccurrence": [
    {
      "ingredient": "sugar",
      "count": 6526
    },
    {
      "ingredient": "vanilla extract",
      "count": 2304
    },
    {
      "ingredient": "nutmeg",
      "count": 1874
    },
    {
      "ingredient": "cloves",
      "count": 1200
    },
    {
      "ingredient": "ginger",
      "count": 1107
    },
    {
      "ingredient": "walnuts",
      "count": 813
    },
    {
      "ingredient": "raisins",
      "count": 702
    },
    {
      "ingredient": "pumpkin",
      "count": 659
    },
    {
      "ingredient": "allspice",
      "count": 550
    },
    {
      "ingredient": "honey",
      "count": 546
    }
  ]
}

```

### Task 2: Recipe Duplicates

**Endpoint:** `POST /api/recipe-duplicates`

**Payload:**

```json
{
  "recipe": {
    "name": "Cinnamon Bun Bread",
    "ingredients": [
      { "name": "all-purpose flour", "quantity": "3 cups" },
      { "name": "baking powder", "quantity": "1 tablespoon" }
    ]
  }
}

```

**Response:**

```json
{
  "duplicates": [
    {
      "name": "cinnamon-bread-i",
      "similarity": 0.93
    },
    {
      "name": "cinnamon-chip-bread",
      "similarity": 0.91
    },
    {
      "name": "cinnamon-swirl-bread",
      "similarity": 0.91
    },
    {
      "name": "amish-cinnamon-bread",
      "similarity": 0.91
    },
    {
      "name": "cinnamon-carrot-bread",
      "similarity": 0.9
    }
  ]
}

```

---


# Design Decisions & Methodology  
**Allrecipes Case Study**

This section explains how I approached the problem, why I made specific design choices, and what trade-offs I consciously accepted while implementing Task 1 and Task 2.

---

## 1. Overall Approach

When I read the case study, I treated it as a real production-style data problem, not a one-off script.

My priorities were:

- **Correctness first** : results must be logically defensible  
- **Clear data flow** : preprocessing, indexing, and querying must be separated  
- **Scalability awareness** : avoid O(N) scans where possible  
- **Explainability** : every score must be explainable to a non-ML stakeholder  

I intentionally avoided over-engineering (e.g., embeddings, ML models) because:

- The task is fundamentally set and frequency-based  
- Rule-based similarity is more interpretable  
- The dataset size (approx. 68k recipes) does not justify heavier infrastructure  

---

## 2. Why I Introduced a Preprocessing Layer

### What I did

I split the project into preprocessing and query-time logic instead of doing everything inside API routes.

### Why I did this

- Ingredient normalization and recipe parsing are expensive operations  
- Doing them per request would be inefficient and error prone  
- In real systems, this work would happen offline (batch job / ETL)  

### Design outcome

- All recipes are normalized once  
- Canonical ingredient sets are reused for:
  - Ingredient co-occurrence (Task 1)
  - Duplicate detection (Task 2)

This mirrors how I would design a real analytics or search backend.

---

## 3. Ingredient Normalization (Task 1 Foundation)

### What I did

I implemented a canonical ingredient normalization pipeline:

- `"ground cinnamon"`, `"cinnamon powder"` → `"cinnamon"`  
- `"all-purpose flour"`, `"plain flour"` → `"flour"`  

### Why this matters

Without normalization:

- Co-occurrence counts become meaningless  
- Duplicate detection fragments badly  
- `"salt"` vs `"sea salt"` artificially lowers similarity  

### Key decision

I chose authority-based normalization instead of aggressive text cleaning.

**Why:**

- Aggressive regex cleaning destroys semantic meaning  
- Authority-based mapping preserves ingredient intent  
- It gives deterministic, explainable outputs  

This normalization pipeline is the shared backbone for both tasks.

---

## 4. Task 1 – Ingredient Co-occurrence

### What the task asked

“Return the top 10 ingredients most frequently paired with a given ingredient.”

### How I implemented it

- Each recipe contributes a **set** of canonical ingredients  
- For a given ingredient:
  - I scan only recipes that contain it  
  - I count other ingredients **once per recipe**  
- Results are sorted by frequency  

### Why I used set-based counting

If a recipe lists `"sugar"` twice, it should still count as **one** co-occurrence.

This avoids:

- Artificial inflation  
- Bias toward verbose recipes  

### Why this approach is correct

- Co-occurrence is a **recipe-level relationship**  
- Not a token-frequency problem  
- The output becomes stable and interpretable  

---

## 5. Why I Built an Inverted Index

### Problem

Task 2 (duplicate detection) becomes too slow if I compare a query recipe against all 68k recipes.

 What I did

I built an inverted index:

```

ingredient → list of recipe IDs

```

### Why this matters

Instead of:

```

for recipe in all_recipes:
compare(recipe, query)

```

I do:

```

for ingredient in query:
collect candidate recipes

````

### Outcome

Candidate pool drops from ~68k to:

- ~20k for full queries  
- ~2–5k for sparse queries  

This is a **10–70× speedup**.

This is a classic information retrieval blocking strategy and exactly how I would design it in production.

---

## 6. Task 2 – Duplicate Detection: Core Philosophy

I treated duplicate detection as a **similarity ranking problem**, not a binary classification.

That means:

- Multiple signals contribute to similarity  
- Results are ranked, not yes/no  
- Thresholds are configurable  

---

## 7. Ingredient Similarity – Adaptive Strategy

### Problem I noticed early

Using one similarity metric for all cases fails.

- Jaccard fails for sparse queries  
- Overlap fails for rich queries  

### What I did

I made the similarity adaptive based on query size:

| Query Size | Similarity Metric 

| ≤ 3 ingredients | Overlap Coefficient 

| > 3 ingredients | Jaccard Similarity 

### Why this works

- Sparse queries care about **presence**  
- Larger queries care about **balance**  
- Candidate recipe size should not control the metric  

This single decision fixed:

- Sparse query false negatives  
- Over-penalization of partial matches  

---

## 8. Why I Added Quantity Awareness

### Observation

The payload includes quantity:

```json
{ "name": "flour", "quantity": "3 cups" }
````

Ignoring it entirely felt incomplete.

### What I did

* Parsed quantities into structured ranges:

  * `"1 1/2 cups"` → `(1.5, 1.5, cup)`
  * `"2–3 tbsp"` → `(2.0, 3.0, tbsp)`
* Compared quantities only if units are compatible
* Used quantity similarity as a small boost (max +10%)

### Why I did NOT hard-filter on quantity

Quantities are:

* Inconsistent across recipes
* Often missing
* Sometimes stylistic

Hard filtering would:

* Reduce recall
* Introduce brittle behavior

Boosting instead:

* Improves ranking
* Never blocks valid matches

This was a deliberate engineering trade-off.

---

## 9. Why Name Similarity Is Secondary

### What I did

Used fuzzy string similarity on cleaned recipe names.

### Why only 30% weight

Recipe names:

* Are inconsistent
* Often marketing-driven
* Do not guarantee ingredient similarity

I used name similarity as:

* A tie-breaker
* A ranking stabilizer

Not as the primary signal.

---

## 10. Single-Ingredient Edge Case (Bug & Fix)

### The problem

Initially, single-ingredient queries returned no results.

### Why it happened

Blocking required ≥2 shared ingredients.

That rule is invalid for sparse queries.

### How I fixed it

I introduced adaptive blocking:

Query Size | Min Shared Ingredients 

 1–2            | 1                      
  ≥3             | 2                      

### Why this is correct

* Sparse queries need recall
* Rich queries need precision
* One rule does not fit all cases

This fix brought results back without harming normal queries.

---

## 11. Why I Used Immutable Query Sets

I explicitly converted query ingredients to `frozenset`.

### Why

* Prevents accidental mutation
* Catches subtle bugs early
* Makes similarity math safer

This is a defensive programming habit I use in production systems.

---

## 12. API Design Decisions

### Why FastAPI

* Automatic OpenAPI / Swagger
* Type safety via Pydantic
* Clear request/response contracts

### Why separate endpoints

* `/api/ingredient-cooccurrence`
* `/api/recipe-duplicates`
* `/api/recipe-duplicates/detailed`

This separation:

* Keeps required output clean
* Allows debugging without polluting main results
* Matches real API design patterns

---

## 13. What I Did NOT Do (On Purpose)

 No embeddings / ML models

 No external services

 No premature optimization

### Why

The problem is:

* Deterministic
* Explainable
* Rule-based

Adding ML would:

* Reduce transparency
* Increase complexity
* Not improve correctness meaningfully

---

## 14. Final Reflection

This solution reflects how I approach real data engineering problems:

* Start with data correctness
* Normalize aggressively but carefully
* Reduce problem size early (blocking)
* Use adaptive logic, not fixed rules
* Always think about edge cases
* Prefer explainable systems over black boxes

The final system is:

* Scalable
* Testable
* Interpretable
* Production-aligned

```
```
