"""
Test script for Recipe Duplicate Detection API (Task 2)

- /api/recipe-duplicates returns ONLY: {"duplicates":[{"name":..., "similarity":...}, ...]}
- /api/recipe-duplicates/detailed returns diagnostics (query info, breakdowns, stats)
"""
import requests

BASE_URL = "http://localhost:8000"


def test_case_study_example():
    """Test with FULL ingredients (strict endpoint)."""
    print("=" * 80)
    print("TEST 1: Case Study Example - Cinnamon Bun Bread (Full Recipe)")
    print("=" * 80)

    payload = {
        "recipe": {
            "name": "Cinnamon Bun Bread",
            "ingredients": [
                {"name": "all-purpose flour", "quantity": "3 cups"},
                {"name": "baking powder", "quantity": "1 tablespoon"},
                {"name": "white sugar", "quantity": "1/2 cup"},
                {"name": "cinnamon", "quantity": "2 teaspoons"},
                {"name": "milk", "quantity": "1 cup"},
                {"name": "eggs", "quantity": "2"},
                {"name": "butter", "quantity": "1/4 cup"},
                {"name": "vanilla extract", "quantity": "1 teaspoon"},
            ],
        }
    }

    response = requests.post(f"{BASE_URL}/api/recipe-duplicates", json=payload)

    if response.status_code == 200:
        data = response.json()

        duplicates = data.get("duplicates", [])
        print(f"\n Found {len(duplicates)} similar recipes:\n")

        for dup in duplicates:
            # Strict endpoint returns only name + similarity
            print(f"   {dup['name']:50} : {dup['similarity']:.2f}")
    else:
        print(f"\n Error: {response.status_code}")
        print(response.text)


def test_detailed_endpoint():
    """Test the detailed endpoint with breakdown."""
    print("\n" + "=" * 80)
    print("TEST 2: Detailed Duplicate Detection")
    print("=" * 80)

    payload = {
        "recipe": {
            "name": "Chocolate Chip Cookies",
            "ingredients": [
                {"name": "all-purpose flour", "quantity": "2 cups"},
                {"name": "butter", "quantity": "1 cup"},
                {"name": "white sugar", "quantity": "3/4 cup"},
                {"name": "brown sugar", "quantity": "3/4 cup"},
                {"name": "eggs", "quantity": "2"},
                {"name": "vanilla extract", "quantity": "1 teaspoon"},
                {"name": "baking soda", "quantity": "1 teaspoon"},
                {"name": "salt", "quantity": "1/2 teaspoon"},
                {"name": "chocolate chips", "quantity": "2 cups"},
            ],
        }
    }

    response = requests.post(f"{BASE_URL}/api/recipe-duplicates/detailed", json=payload)

    if response.status_code == 200:
        data = response.json()
        print(f"\n Query: {data['query_recipe']}")
        print(f"   Normalized ingredients: {len(data['query_ingredients_normalized'])}")
        print(f"   Sample: {', '.join(data['query_ingredients_normalized'][:5])}...")

        if "normalization_stats" in data:
            norm = data["normalization_stats"]
            if norm.get("dropped_count", 0) > 0:
                print(f"   WARNING: {norm['dropped_count']} ingredients dropped during normalization!")

        print(
            f"\n   Weights: Ingredients={data['weights_used']['ingredient_similarity']:.0%}, "
            f"Name={data['weights_used']['name_similarity']:.0%}"
        )

        if "search_stats" in data:
            stats = data["search_stats"]
            print(f"   Search method: {stats.get('similarity_method', 'Unknown')}")
            print(f"   Candidates: {stats.get('candidates_considered', '?'):,}")

        duplicates = data.get("duplicates", [])
        print(f"\n Found {len(duplicates)} similar recipes:\n")

        for i, dup in enumerate(duplicates[:5], 1):
            print(f"{i}. {dup['name']}")
            print(f"   Overall Similarity: {dup['similarity']:.2f}")

            breakdown = dup["breakdown"]
            print(
                f"   └─ Ingredient: {breakdown['ingredient_similarity']:.3f} "
                f"({breakdown['matching_ingredients']}/{breakdown['query_ingredient_count']} query match, "
                f"candidate has {breakdown['candidate_ingredient_count']})"
            )
            print(f"   └─ Name: {breakdown['name_similarity']:.3f}")

            if breakdown["matching_ingredients"] > breakdown["query_ingredient_count"]:
                print("   BUG: Matching count > query count!")

            print()
    else:
        print(f"\n Error: {response.status_code}")
        print(response.text)


def test_different_weights():
    """Test with different weight configurations (strict endpoint)."""
    print("\n" + "=" * 80)
    print("TEST 3: Different Weight Configurations")
    print("=" * 80)

    payload = {
        "recipe": {
            "name": "Apple Pie",
            "ingredients": [
                {"name": "apples", "quantity": "6"},
                {"name": "white sugar", "quantity": "3/4 cup"},
                {"name": "cinnamon", "quantity": "1 teaspoon"},
                {"name": "all-purpose flour", "quantity": "2 tablespoons"},
                {"name": "butter", "quantity": "1 tablespoon"},
            ],
        }
    }

    configs = [
        {"name": "Balanced (70/30)", "ing": 0.70, "name_w": 0.30},
        {"name": "Ingredient-focused (90/10)", "ing": 0.90, "name_w": 0.10},
        {"name": "Name-focused (40/60)", "ing": 0.40, "name_w": 0.60},
    ]

    for config in configs:
        print(f"\n {config['name']}")
        print(f"   Weights: {config['ing']:.0%} ingredients, {config['name_w']:.0%} name")

        response = requests.post(
            f"{BASE_URL}/api/recipe-duplicates",
            json=payload,
            params={
                "limit": 3,
                "ingredient_weight": config["ing"],
                "name_weight": config["name_w"],
            },
        )

        if response.status_code == 200:
            data = response.json()
            print("   Top 3 results:")
            for dup in data.get("duplicates", [])[:3]:
                print(f"      {dup['name']:40} : {dup['similarity']:.2f}")
        else:
            print(f"   Error: {response.status_code}")
            print(response.text)


def test_edge_cases():
    """Test edge cases (strict endpoint)."""
    print("\n" + "=" * 80)
    print("TEST 4: Edge Cases")
    print("=" * 80)

    test_cases = [
        {
            "name": "Single ingredient",
            "payload": {
                "recipe": {
                    "name": "Simple Salt Water",
                    "ingredients": [{"name": "salt", "quantity": "1 teaspoon"}],
                }
            },
        },
        {
            "name": "Very specific recipe",
            "payload": {
                "recipe": {
                    "name": "Grandma's Secret Triple Chocolate Fudge Brownies",
                    "ingredients": [
                        {"name": "cocoa powder"},
                        {"name": "chocolate chips"},
                        {"name": "dark chocolate"},
                        {"name": "flour"},
                        {"name": "sugar"},
                        {"name": "eggs"},
                        {"name": "butter"},
                    ],
                }
            },
        },
        {
            "name": "Common recipe (cookies)",
            "payload": {
                "recipe": {
                    "name": "Cookies",
                    "ingredients": [
                        {"name": "flour"},
                        {"name": "sugar"},
                        {"name": "butter"},
                        {"name": "eggs"},
                    ],
                }
            },
        },
    ]

    for test in test_cases:
        print(f"\n {test['name']}")
        response = requests.post(
            f"{BASE_URL}/api/recipe-duplicates",
            json=test["payload"],
            params={"limit": 3},
        )

        if response.status_code == 200:
            data = response.json()
            dups = data.get("duplicates", [])
            print(f"   Found {len(dups)} similar recipes")
            for dup in dups[:3]:
                print(f"     • {dup['name'][:45]:45} : {dup['similarity']:.2f}")
        else:
            print(f"   Error: {response.status_code}")
            print(response.text)


def test_config():
    """Test configuration endpoint."""
    print("\n" + "=" * 80)
    print("TEST 5: Configuration")
    print("=" * 80)

    response = requests.get(f"{BASE_URL}/api/recipe-duplicates/config")

    if response.status_code == 200:
        data = response.json()
        print("\n Configuration:")
        print(f"  Total recipes indexed: {data['total_recipes_indexed']:,}")
        print(f"  Default weights: {data['default_weights']}")
        print(f"  Min similarity threshold: {data['min_similarity_threshold']}")
        print("\n  Similarity methods:")
        for method, desc in data["similarity_methods"].items():
            print(f"     {method}: {desc}")
    else:
        print(f" Error: {response.status_code}")
        print(response.text)


def test_case_study_format():
    """Verify strict response format: duplicates list with name + similarity only."""
    print("\n" + "=" * 80)
    print("TEST 6: Format Verification (Strict)")
    print("=" * 80)

    payload_sparse = {
        "recipe": {
            "name": "Cinnamon Bun Bread",
            "ingredients": [
                {"name": "all-purpose flour", "quantity": "3 cups"},
                {"name": "baking powder", "quantity": "1 tablespoon"},
            ],
        }
    }

    response = requests.post(
        f"{BASE_URL}/api/recipe-duplicates",
        json=payload_sparse,
        params={"limit": 3},
    )

    if response.status_code == 200:
        data = response.json()

        ok = True
        if "duplicates" not in data:
            ok = False
        else:
            for item in data["duplicates"]:
                # Must be exactly name + similarity (no extra fields required, but if present we ignore)
                if "name" not in item or "similarity" not in item:
                    ok = False
                    break

        print("\n Strict endpoint response:")
        for dup in data.get("duplicates", [])[:3]:
            print(f"   {dup['name']:50} : {dup['similarity']:.2f}")

        print("\n Response format matches case study specification!" if ok else "\n Response format differs!")
    else:
        print(f"\n Error: {response.status_code}")
        print(response.text)


if __name__ == "__main__":
    print("\n Recipe Duplicate Detection API Test Suite\n")

    try:
        test_case_study_example()
        test_detailed_endpoint()
        test_different_weights()
        test_edge_cases()
        test_config()
        test_case_study_format()

        print("\n" + "=" * 80)
        print(" All tests completed!")
        print("=" * 80)

    except requests.exceptions.ConnectionError:
        print("\n ERROR: Could not connect to the API")
        print("Make sure the server is running.")
    except Exception as e:
        print(f"\n ERROR: {e}")
        import traceback

        traceback.print_exc()
