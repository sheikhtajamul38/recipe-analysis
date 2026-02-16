"""
Test script for Recipe Co-occurrence API (STRICT + ADVANCED)

STRICT:
  GET /api/ingredient-cooccurrence?ingredient=cinnamon

ADVANCED (ranking modes):
  GET /api/ingredient-cooccurrence/advanced?ingredient=cinnamon&ranking=count|stoplist|pmi|lift
"""

import requests

BASE_URL = "http://localhost:8000"


def _get_json(url: str, params: dict):
    r = requests.get(url, params=params, timeout=60)
    try:
        data = r.json()
    except Exception:
        raise RuntimeError(f"Non-JSON response from {url}. Status={r.status_code}. Body:\n{r.text[:500]}")
    if r.status_code >= 400:
        
        detail = data.get("detail", data)
        raise RuntimeError(f"HTTP {r.status_code} from {url}. Detail: {detail}")
    return data


def test_ranking_comparison():
    """Compare all ranking modes for cinnamon (ADVANCED endpoint)"""
    print("=" * 80)
    print(" RANKING MODE COMPARISON: Cinnamon (ADVANCED)")
    print("=" * 80)

    modes = ["count", "stoplist", "pmi", "lift"]

    for mode in modes:
        print(f"\n{'─' * 80}")
        print(f" MODE: {mode.upper()}")
        print("─" * 80)

        data = _get_json(
            f"{BASE_URL}/api/ingredient-cooccurrence/advanced",
            params={"ingredient": "cinnamon", "limit": 10, "ranking": mode}
        )

        print(f"Ranking: {data.get('ranking_mode')}")
        print(f"Recipes: {data.get('recipes_count', 0):,} out of {data.get('total_recipes', 0):,}")

        if mode in ("count", "stoplist"):
            title = "Top 10 (Raw Count)" if mode == "count" else "Top 10 (Count excluding common ingredients)"
            print(f"\n{title}:")
            for item in data.get("cooccurrence", []):
                # advanced returns percentage for count/stoplist
                pct = item.get("percentage")
                pct_str = f"{pct:>5.1f}%" if isinstance(pct, (int, float)) else "  n/a "
                print(f"  {item['ingredient']:30} : {item['count']:>5} ({pct_str})")

        elif mode == "pmi":
            print("\nTop 10 (NPMI - Specific Associations):")
            for item in data.get("cooccurrence", []):
                score = item.get("npmi", item.get("pmi"))
                label = "NPMI" if "npmi" in item else "PMI"
                print(f"  {item['ingredient']:30} : {label}={score:>6.2f}, count={item.get('count', 0):>4}")

        elif mode == "lift":
            print("\nTop 10 (Lift - Association Strength):")
            for item in data.get("cooccurrence", []):
                print(f"  {item['ingredient']:30} : Lift={item.get('lift', 0):>5.2f}x, count={item.get('count', 0):>4}")


def test_expected_vs_actual():
    
    print("\n" + "=" * 80)
    print(" EXPECTED OUTPUT COMPARISON")
    print("=" * 80)

    print("\n  EXPECTED (example for cinnamon):")
    expected = [
        ("sugar", 2384),
        ("nutmeg", 1231),
        ("vanilla extract", 981),
    ]
    for ing, count in expected:
        print(f"  {ing:30} : {count:>5}")

    # STRICT RAW (default)

    print("\n" + "─" * 80)
    print(" RESULTS - STRICT endpoint (RAW):")
    print("─" * 80)

    strict_raw = _get_json(
        f"{BASE_URL}/api/ingredient-cooccurrence",
        params={"ingredient": "cinnamon", "limit": 10}
    )

    print(f"Ingredient (canonical): {strict_raw.get('ingredient')}")
    print("Top 3 results (STRICT RAW):")
    raw_list = strict_raw.get("cooccurrence", []) or []
    for i, item in enumerate(raw_list[:3], 1):
        print(f"  {i}. {item.get('ingredient',''):28} : {int(item.get('count', 0)):>5}")

    # STRICT CASE MODE

    print("\n" + "─" * 80)
    print("RESULTS - STRICT endpoint :")
    print("─" * 80)

    strict_case = _get_json(
        f"{BASE_URL}/api/ingredient-cooccurrence",
        params={"ingredient": "cinnamon", "limit": 10, "case_mode": "true"}
    )

    print(f"Ingredient (canonical): {strict_case.get('ingredient')}")
    print("Top 3 results (STRICT CASE MODE):")
    case_list = strict_case.get("cooccurrence", []) or []
    for i, item in enumerate(case_list[:3], 1):
        print(f"  {i}. {item.get('ingredient',''):28} : {int(item.get('count', 0)):>5}")


    # ADVANCED ranking modes

    print("\n" + "─" * 80)
    print("YOUR RESULTS - ADVANCED endpoint by ranking mode:")
    print("─" * 80)

    modes = {
        "count": "Raw Count",
        "stoplist": "Count excluding common ingredients",
        "pmi": "NPMI (specific associations)",
        "lift": "Lift (association strength)",
    }

    for mode_key, mode_desc in modes.items():
        print(f"\n{mode_key.upper()}: {mode_desc}")

        data = _get_json(
            f"{BASE_URL}/api/ingredient-cooccurrence/advanced",
            params={"ingredient": "cinnamon", "limit": 10, "ranking": mode_key}
        )

        print("Top 3 results:")
        co = data.get("cooccurrence", []) or []
        for i, item in enumerate(co[:3], 1):
            ing = item.get("ingredient", "")

            if mode_key in ("count", "stoplist"):
                print(f"  {i}. {ing:28} : {int(item.get('count', 0)):>5}")

            elif mode_key == "pmi":
                score = item.get("npmi", item.get("pmi", 0))
                cnt = item.get("count", 0)
                try:
                    score = float(score)
                except Exception:
                    score = 0.0
                print(f"  {i}. {ing:28} : NPMI={score:>5.2f} (count={int(cnt)})")

            elif mode_key == "lift":
                lift_val = item.get("lift", 0)
                cnt = item.get("count", 0)
                try:
                    lift_val = float(lift_val)
                except Exception:
                    lift_val = 0.0
                print(f"  {i}. {ing:28} : Lift={lift_val:>5.2f}x (count={int(cnt)})")



def test_stats():
    """Show dataset stats from /api/stats (matches new API fields)."""
    print("\n" + "=" * 80)
    print(" API STATS")
    print("=" * 80)

    data = _get_json(f"{BASE_URL}/api/stats", params={})

    print(f"\nData dir: {data.get('data_dir')}")
    print(f"Allrecipes file: {data.get('allrecipes_file')}")
    print(f"Raw recipes loaded: {data.get('total_raw_recipes_loaded'):,}")
    print(f"Recipe sets used: {data.get('total_recipe_sets'):,}")
    print(f"Unique canonical ingredients: {data.get('unique_canonical_ingredients'):,}")
    print("\nProcessing stats:")
    for k, v in (data.get("processing_stats") or {}).items():
        if isinstance(v, int):
            print(f"  - {k}: {v:,}")
        else:
            print(f"  - {k}: {v}")


def test_use_case_comparison():
    """Show when to use each ranking mode (ADVANCED endpoint)."""
    print("\n" + "=" * 80)
    print(" RANKING MODE USE CASES")
    print("=" * 80)

    test_cases = [
        {
            "ingredient": "cinnamon",
            "question": "What ingredients commonly appear with cinnamon?",
            "best_mode": "count",
            "why": "Shows actual frequency of co-occurrence",
        },
        {
            "ingredient": "cinnamon",
            "question": "What ingredients are characteristic of cinnamon recipes?",
            "best_mode": "stoplist",
            "why": "Excludes generic ingredients like salt/water (auto-stoplist)",
        },
        {
            "ingredient": "cinnamon",
            "question": "What ingredients are surprisingly associated with cinnamon?",
            "best_mode": "pmi",
            "why": "Highlights specific patterns beyond raw frequency",
        },
        {
            "ingredient": "cinnamon",
            "question": "What ingredients are most strongly associated with cinnamon?",
            "best_mode": "lift",
            "why": "Shows relative association strength",
        },
    ]

    for case in test_cases:
        print(f"\n{'─' * 80}")
        print(f" {case['question']}")
        print(f" Best Mode: {case['best_mode'].upper()}")
        print(f" Why: {case['why']}")

        data = _get_json(
            f"{BASE_URL}/api/ingredient-cooccurrence/advanced",
            params={"ingredient": case["ingredient"], "limit": 5, "ranking": case["best_mode"]},
        )

        print("\n Top 5 Results:")
        for item in data.get("cooccurrence", [])[:5]:
            ing = item["ingredient"]
            mode = case["best_mode"]
            if mode in ("count", "stoplist"):
                print(f"  • {ing:25} : {item['count']:>5} recipes")
            elif mode == "pmi":
                score = item.get("npmi", item.get("pmi", 0))
                print(f"  • {ing:25} : NPMI={score:.2f} (count={item.get('count', 0)})")
            elif mode == "lift":
                print(f"  • {ing:25} : Lift={item.get('lift', 0):.2f}x (count={item.get('count', 0)})")


def test_compare_rankings_local():
    """
    Calls ADVANCED endpoint for each ranking and prints side-by-side.
    """
    print("\n" + "=" * 80)
    print(" SIDE-BY-SIDE COMPARISON (LOCAL)")
    print("=" * 80)

    ingredient = "cinnamon"
    limit = 5

    comparison = {}
    for mode in ["count", "stoplist", "pmi", "lift"]:
        comparison[mode] = _get_json(
            f"{BASE_URL}/api/ingredient-cooccurrence/advanced",
            params={"ingredient": ingredient, "limit": limit, "ranking": mode},
        )

    print(f"\nIngredient: {comparison['count'].get('ingredient', ingredient)}")
    print("\n" + "─" * 80)

    for mode in ["count", "stoplist", "pmi", "lift"]:
        print(f"\n{mode.upper()}:")
        data = comparison[mode]
        for item in data.get("cooccurrence", []):
            ing = item["ingredient"]
            if mode in ("count", "stoplist"):
                print(f"  {ing:25} : {item['count']}")
            elif mode == "pmi":
                score = item.get("npmi", item.get("pmi", 0))
                print(f"  {ing:25} : NPMI={score:.2f} (count={item.get('count', 0)})")
            elif mode == "lift":
                print(f"  {ing:25} : Lift={item.get('lift', 0):.2f}x (count={item.get('count', 0)})")


if __name__ == "__main__":
    print("\n Recipe Co-occurrence API Test Suite")
    print(" STRICT + ADVANCED ranking modes\n")

    try:
        test_ranking_comparison()
        test_expected_vs_actual()
        test_stats()
        test_use_case_comparison()
        test_compare_rankings_local()

        print("\n" + "=" * 80)
        print(" All tests completed!")
        print("=" * 80)

    except requests.exceptions.ConnectionError:
        print("\n ERROR: Could not connect to the API")
        print("Make sure the server is running:")
        print("  python app.py")
    except Exception as e:
        print(f"\n ERROR: {e}")
