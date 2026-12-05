"""Nutrition knowledge base and rule-guided meal ranking."""
from __future__ import annotations

from math import exp
from typing import Any, Dict, List, Mapping

from bbn import DietBayesianNetwork


FOODS: List[Dict[str, Any]] = [
    {
        "id": "berry_oats", "name": "Berry Overnight Oats", "category": "breakfast",
        "description": "Creamy oats with berries, chia and a little cinnamon.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": ["gluten"],
        "calories": 330, "protein": 11, "carbs": 54, "fat": 8, "fiber": 10, "sodium": 110,
        "tags": ["fiber", "whole_grain", "antioxidants"],
        "ingredients": ["½ cup rolled oats", "¾ cup unsweetened soy or oat milk", "½ cup mixed berries", "1 tbsp chia seeds", "Cinnamon to taste"],
        "steps": ["Combine oats, milk, chia and cinnamon in a jar.", "Refrigerate for at least 4 hours or overnight.", "Top with berries and serve chilled."],
    },
    {
        "id": "tofu_scramble", "name": "Garden Tofu Scramble", "category": "breakfast",
        "description": "A colourful, savoury tofu scramble with spinach and peppers.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": ["soy"],
        "calories": 310, "protein": 23, "carbs": 20, "fat": 15, "fiber": 6, "sodium": 290,
        "tags": ["protein", "vegetables"],
        "ingredients": ["150 g firm tofu", "½ cup spinach", "¼ cup diced bell pepper", "¼ tsp turmeric", "1 tsp olive oil"],
        "steps": ["Crumble tofu into a bowl and season with turmeric.", "Sauté pepper and spinach in olive oil.", "Add tofu and cook for 4–5 minutes, stirring gently."],
    },
    {
        "id": "chia_yogurt", "name": "Chia & Greek Yogurt Cup", "category": "breakfast",
        "description": "A protein-rich yogurt cup with chia and fresh fruit.",
        "diets": ["vegetarian", "omnivore"], "allergens": ["dairy"],
        "calories": 290, "protein": 21, "carbs": 31, "fat": 9, "fiber": 7, "sodium": 85,
        "tags": ["protein", "fiber"],
        "ingredients": ["¾ cup plain Greek yogurt", "1 tbsp chia seeds", "½ cup chopped fruit", "1 tsp pumpkin seeds"],
        "steps": ["Spoon yogurt into a bowl.", "Stir in chia seeds and let stand for 5 minutes.", "Finish with fruit and pumpkin seeds."],
    },
    {
        "id": "chickpea_toast", "name": "Avocado Chickpea Toast", "category": "breakfast",
        "description": "Mashed chickpeas and avocado on crisp whole-grain toast.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": ["gluten"],
        "calories": 350, "protein": 13, "carbs": 48, "fat": 13, "fiber": 12, "sodium": 240,
        "tags": ["fiber", "plant_protein", "whole_grain"],
        "ingredients": ["1 slice whole-grain bread", "⅓ cup cooked chickpeas", "¼ avocado", "Lemon juice", "Black pepper"],
        "steps": ["Mash chickpeas and avocado with lemon juice.", "Toast the bread until golden.", "Spread the mixture over toast and add black pepper."],
    },
    {
        "id": "egg_veg_wrap", "name": "Spinach Egg Breakfast Wrap", "category": "breakfast",
        "description": "Soft scrambled eggs with spinach in a warm wrap.",
        "diets": ["vegetarian", "omnivore"], "allergens": ["eggs", "gluten"],
        "calories": 360, "protein": 22, "carbs": 34, "fat": 14, "fiber": 5, "sodium": 320,
        "tags": ["protein", "vegetables"],
        "ingredients": ["2 eggs", "1 small whole-wheat wrap", "½ cup spinach", "1 tbsp diced tomato"],
        "steps": ["Wilt spinach in a non-stick pan.", "Add beaten eggs and scramble until set.", "Fill the warm wrap with eggs and tomato."],
    },
    {
        "id": "quinoa_bowl", "name": "Quinoa Chickpea Power Bowl", "category": "lunch",
        "description": "Quinoa, chickpeas, crunchy vegetables and lemon-herb dressing.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": [],
        "calories": 460, "protein": 18, "carbs": 66, "fat": 13, "fiber": 13, "sodium": 260,
        "tags": ["fiber", "plant_protein", "whole_grain"],
        "ingredients": ["¾ cup cooked quinoa", "½ cup cooked chickpeas", "½ cup cucumber and tomato", "1 cup leafy greens", "Lemon and parsley"],
        "steps": ["Add quinoa and greens to a bowl.", "Top with chickpeas, cucumber and tomato.", "Dress with lemon juice, parsley and a little olive oil."],
    },
    {
        "id": "chicken_rice", "name": "Chicken & Brown Rice Bowl", "category": "lunch",
        "description": "Grilled chicken, brown rice and steamed seasonal vegetables.",
        "diets": ["omnivore"], "allergens": [],
        "calories": 510, "protein": 42, "carbs": 55, "fat": 13, "fiber": 7, "sodium": 340,
        "tags": ["protein", "whole_grain"],
        "ingredients": ["120 g skinless chicken breast", "¾ cup cooked brown rice", "1 cup broccoli and carrot", "1 tsp olive oil", "Lemon and pepper"],
        "steps": ["Season chicken with lemon and pepper, then grill until cooked through.", "Steam the vegetables until tender-crisp.", "Serve with brown rice and sliced chicken."],
    },
    {
        "id": "lentil_dal", "name": "Spinach Lentil Dal Bowl", "category": "lunch",
        "description": "Comforting lentils with spinach and a small serving of brown rice.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": [],
        "calories": 470, "protein": 23, "carbs": 72, "fat": 8, "fiber": 17, "sodium": 230,
        "tags": ["fiber", "plant_protein", "iron_source"],
        "ingredients": ["¾ cup cooked lentils", "½ cup spinach", "½ cup cooked brown rice", "Tomato, cumin and turmeric", "1 tsp oil"],
        "steps": ["Simmer lentils with tomato, cumin and turmeric until soft.", "Fold in spinach and cook for 2 minutes.", "Serve with brown rice."],
    },
    {
        "id": "tofu_soba", "name": "Tofu Soba Rainbow Bowl", "category": "lunch",
        "description": "Tofu and colourful vegetables with buckwheat noodles.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": ["soy", "gluten"],
        "calories": 490, "protein": 24, "carbs": 62, "fat": 15, "fiber": 8, "sodium": 420,
        "tags": ["protein", "vegetables"],
        "ingredients": ["100 g firm tofu", "¾ cup cooked soba noodles", "1 cup shredded vegetables", "1 tsp sesame oil", "Low-sodium soy sauce"],
        "steps": ["Cook soba noodles according to the packet and drain.", "Pan-sear tofu until lightly golden.", "Toss noodles, tofu and vegetables with sesame oil and a small splash of soy sauce."],
    },
    {
        "id": "salmon_salad", "name": "Salmon & Greens Plate", "category": "lunch",
        "description": "Oven-baked salmon with leafy greens and a lemon dressing.",
        "diets": ["omnivore"], "allergens": ["fish"],
        "calories": 500, "protein": 38, "carbs": 30, "fat": 25, "fiber": 7, "sodium": 310,
        "tags": ["protein", "omega3", "vegetables"],
        "ingredients": ["120 g salmon fillet", "2 cups leafy greens", "½ cup cooked quinoa", "Lemon juice", "1 tsp olive oil"],
        "steps": ["Bake salmon at 200°C until just cooked through.", "Arrange greens and quinoa on a plate.", "Add salmon and finish with lemon and olive oil."],
    },
    {
        "id": "bean_pepper", "name": "Black Bean Stuffed Peppers", "category": "dinner",
        "description": "Bell peppers filled with black beans, corn and herbs.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": [],
        "calories": 420, "protein": 18, "carbs": 68, "fat": 9, "fiber": 16, "sodium": 260,
        "tags": ["fiber", "plant_protein"],
        "ingredients": ["1 large bell pepper", "½ cup black beans", "¼ cup corn", "¼ cup tomato", "Cumin and coriander"],
        "steps": ["Halve the pepper and remove the seeds.", "Mix beans, corn, tomato and spices.", "Fill the pepper and bake at 190°C for 20–25 minutes."],
    },
    {
        "id": "tofu_broccoli", "name": "Ginger Tofu & Broccoli", "category": "dinner",
        "description": "A simple tofu and broccoli stir-fry served with brown rice.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": ["soy"],
        "calories": 440, "protein": 25, "carbs": 54, "fat": 14, "fiber": 10, "sodium": 280,
        "tags": ["protein", "fiber", "vegetables"],
        "ingredients": ["120 g firm tofu", "1 cup broccoli florets", "½ cup cooked brown rice", "Fresh ginger", "1 tsp sesame or olive oil"],
        "steps": ["Pat tofu dry and cube it.", "Stir-fry tofu and broccoli with ginger until hot and tender.", "Serve over brown rice."],
    },
    {
        "id": "chicken_veg", "name": "Herb Chicken & Roasted Vegetables", "category": "dinner",
        "description": "Herb-seasoned chicken with a tray of roasted vegetables.",
        "diets": ["omnivore"], "allergens": [],
        "calories": 480, "protein": 43, "carbs": 35, "fat": 17, "fiber": 8, "sodium": 300,
        "tags": ["protein", "vegetables"],
        "ingredients": ["120 g skinless chicken breast", "1 cup zucchini and carrot", "½ small sweet potato", "Rosemary and black pepper", "1 tsp olive oil"],
        "steps": ["Toss vegetables with olive oil and rosemary.", "Roast at 200°C until tender.", "Grill or bake chicken until fully cooked and serve together."],
    },
    {
        "id": "chickpea_curry", "name": "Chickpea & Vegetable Curry", "category": "dinner",
        "description": "Chickpeas simmered with tomato, vegetables and mild spices.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": [],
        "calories": 450, "protein": 19, "carbs": 70, "fat": 11, "fiber": 15, "sodium": 290,
        "tags": ["fiber", "plant_protein", "vegetables"],
        "ingredients": ["¾ cup cooked chickpeas", "½ cup tomato", "½ cup mixed vegetables", "¼ cup light coconut milk", "Turmeric and cumin"],
        "steps": ["Cook tomato and spices in a pan until fragrant.", "Add chickpeas, vegetables and coconut milk.", "Simmer until vegetables are tender; serve with a whole grain of choice."],
    },
    {
        "id": "baked_fish", "name": "Lemon Baked Fish & Sweet Potato", "category": "dinner",
        "description": "A light fish plate with sweet potato and green beans.",
        "diets": ["omnivore"], "allergens": ["fish"],
        "calories": 460, "protein": 36, "carbs": 48, "fat": 12, "fiber": 8, "sodium": 250,
        "tags": ["protein", "vegetables"],
        "ingredients": ["120 g white fish fillet", "½ medium sweet potato", "1 cup green beans", "Lemon, dill and pepper"],
        "steps": ["Season fish with lemon, dill and pepper.", "Bake fish at 190°C until it flakes easily.", "Serve with baked sweet potato and steamed green beans."],
    },
    {
        "id": "roasted_chickpeas", "name": "Crunchy Roasted Chickpeas", "category": "snack",
        "description": "A crunchy, fibre-rich snack with mild spices.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": [],
        "calories": 180, "protein": 9, "carbs": 27, "fat": 5, "fiber": 7, "sodium": 120,
        "tags": ["fiber", "plant_protein"],
        "ingredients": ["½ cup cooked chickpeas", "½ tsp olive oil", "Paprika and cumin"],
        "steps": ["Pat chickpeas dry and toss with oil and spices.", "Bake at 200°C for 20–25 minutes, shaking once.", "Cool slightly before serving."],
    },
    {
        "id": "apple_almond", "name": "Apple & Almond Butter", "category": "snack",
        "description": "Fresh apple slices paired with almond butter.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": ["nuts"],
        "calories": 210, "protein": 5, "carbs": 28, "fat": 11, "fiber": 6, "sodium": 75,
        "tags": ["fiber", "healthy_fats"],
        "ingredients": ["1 small apple", "1 tbsp almond butter", "Cinnamon"],
        "steps": ["Core and slice the apple.", "Serve with almond butter for dipping.", "Sprinkle with cinnamon if desired."],
    },
    {
        "id": "hummus_carrots", "name": "Hummus & Carrot Sticks", "category": "snack",
        "description": "Creamy hummus with crisp carrots and cucumber.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": ["sesame"],
        "calories": 190, "protein": 6, "carbs": 24, "fat": 9, "fiber": 7, "sodium": 220,
        "tags": ["fiber", "plant_protein"],
        "ingredients": ["¼ cup hummus", "1 carrot", "½ cucumber"],
        "steps": ["Cut carrot and cucumber into sticks.", "Spoon hummus into a small bowl.", "Serve vegetables with hummus."],
    },
    {
        "id": "yogurt_berries", "name": "Yogurt & Berry Mini Bowl", "category": "snack",
        "description": "Plain yogurt topped with berries and a few seeds.",
        "diets": ["vegetarian", "omnivore"], "allergens": ["dairy"],
        "calories": 160, "protein": 13, "carbs": 19, "fat": 4, "fiber": 3, "sodium": 65,
        "tags": ["protein", "antioxidants"],
        "ingredients": ["½ cup plain high-protein yogurt", "⅓ cup berries", "1 tsp pumpkin seeds"],
        "steps": ["Add yogurt to a small bowl.", "Top with berries and pumpkin seeds.", "Serve chilled."],
    },
    {
        "id": "edamame", "name": "Lemon Pepper Edamame", "category": "snack",
        "description": "Steamed edamame with lemon and black pepper.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": ["soy"],
        "calories": 190, "protein": 17, "carbs": 14, "fat": 8, "fiber": 8, "sodium": 95,
        "tags": ["protein", "fiber"],
        "ingredients": ["¾ cup shelled edamame", "Lemon juice", "Black pepper"],
        "steps": ["Steam edamame until tender.", "Drain and toss with lemon juice.", "Finish with black pepper."],
    },
    {
        "id": "pear_pumpkin", "name": "Pear & Pumpkin Seed Cup", "category": "snack",
        "description": "Juicy pear with crunchy pumpkin seeds and a hint of cinnamon.",
        "diets": ["vegan", "vegetarian", "omnivore"], "allergens": [],
        "calories": 180, "protein": 6, "carbs": 27, "fat": 7, "fiber": 7, "sodium": 5,
        "tags": ["fiber", "healthy_fats"],
        "ingredients": ["1 small pear", "1 tbsp pumpkin seeds", "Cinnamon to taste"],
        "steps": ["Wash, core and slice the pear.", "Arrange in a small bowl.", "Top with pumpkin seeds and a little cinnamon."],
    },
]

MEAL_SPLITS = {"breakfast": .25, "lunch": .35, "dinner": .30, "snack": .10}


def estimate_energy(profile: Mapping[str, Any]) -> Dict[str, float]:
    """Estimate energy needs using Mifflin-St Jeor; this is educational only."""
    weight = float(profile["weight_kg"])
    height = float(profile["height_cm"])
    age = int(profile["age"])
    sex = profile["sex"]
    constant = 5 if sex == "male" else (-161 if sex == "female" else -78)
    bmr = 10 * weight + 6.25 * height - 5 * age + constant
    factors = {"sedentary": 1.2, "light": 1.375, "moderate": 1.55, "very_active": 1.725}
    maintenance = bmr * factors[profile["activity"]]
    adjustments = {"weight_balance": -200, "muscle_gain": 200, "maintain_energy": 0, "heart_health": 0}
    target = maintenance + adjustments[profile["goal"]]
    return {
        "bmr_kcal": round(bmr),
        "maintenance_kcal": round(maintenance),
        "target_kcal": round(target),
        "protein_g": round(weight * (1.55 if profile["goal"] == "muscle_gain" else 1.25)),
        "fat_g": round(target * .30 / 9),
        "carbs_g": round((target - (weight * (1.55 if profile["goal"] == "muscle_gain" else 1.25) * 4) - (target * .30)) / 4),
        "fiber_g": round(target / 1000 * 14),
    }


def _food_score(food: Mapping[str, Any], target_calories: float, inference: Mapping[str, Any]) -> float:
    posterior = inference["posterior"]
    protein_high = posterior["protein_need"].get("high", 0)
    fiber_high = posterior["fiber_need"].get("higher", 0)
    sodium_low = posterior["sodium_style"].get("lower", 0)
    carb_aware = posterior["carb_style"].get("carb_aware", 0)
    protein_score = min(food["protein"] / 35, 1.0)
    fiber_score = min(food["fiber"] / 14, 1.0)
    sodium_score = 1.0 - min(food["sodium"] / 650, 1.0)
    carb_score = 1.0 - min(food["carbs"] / 85, 1.0)
    calorie_score = exp(-abs(food["calories"] - target_calories) / max(target_calories * .65, 80))
    style_bonus = {
        "protein_forward": protein_score * .10,
        "fiber_forward": fiber_score * .10,
        "heart_smart": sodium_score * .10,
        "lighter": (1 - min(food["calories"] / 700, 1)) * .05,
        "balanced": .04,
    }.get(inference["top_style"], 0)
    return (
        .38 * calorie_score
        + .18 * protein_high * protein_score
        + .16 * fiber_high * fiber_score
        + .15 * sodium_low * sodium_score
        + .10 * carb_aware * carb_score
        + style_bonus
    )


def recommend(profile: Mapping[str, Any]) -> Dict[str, Any]:
    network = DietBayesianNetwork()
    inference = network.infer({
        "goal": profile["goal"],
        "activity": profile["activity"],
        "health_focus": profile["health_focus"],
    })
    energy = estimate_energy(profile)
    diet = profile["diet"]
    avoided = set(profile.get("allergies", []))
    servings = int(profile.get("servings", 1))
    meals = []

    for category, split in MEAL_SPLITS.items():
        compatible = [
            food for food in FOODS
            if food["category"] == category
            and (diet == "omnivore" or diet in food["diets"])
            and not avoided.intersection(food["allergens"])
        ]
        if not compatible:
            raise ValueError(f"No {category} recipes match those diet and allergen filters. Remove one restriction and try again.")
        meal_target = energy["target_kcal"] * split
        ranked = sorted(compatible, key=lambda food: _food_score(food, meal_target, inference), reverse=True)
        selected = ranked[0]
        meals.append({
            **selected,
            "score": round(_food_score(selected, meal_target, inference), 3),
            "meal_target_kcal": round(meal_target),
            "servings": servings,
            "reason": _reason_for_food(selected, inference),
        })

    focus_notes = {
        "none": "No additional health focus was selected. The plan is ranked around your goal, activity and food preferences.",
        "blood_sugar": "The system gives extra ranking weight to fibre-rich foods and a balanced carbohydrate pattern. This is general education, not diabetes treatment.",
        "blood_pressure": "The system gives extra ranking weight to lower-sodium options. This is not a prescribed low-sodium diet.",
        "cholesterol": "The system gives extra ranking weight to fibre-rich foods and balanced meal choices. This is not a cholesterol treatment plan.",
    }
    return {
        "profile_summary": {
            "age": profile["age"], "goal": profile["goal"], "activity": profile["activity"],
            "diet": profile["diet"], "health_focus": profile["health_focus"], "servings": servings,
        },
        "energy": energy,
        "inference": inference,
        "meals": meals,
        "focus_note": focus_notes[profile["health_focus"]],
        "disclaimer": "Educational estimate only. It is not medical advice or a substitute for a registered dietitian or clinician. Food needs vary by person; seek professional guidance for medical conditions, pregnancy, eating-disorder history or prescribed diets.",
    }


def _reason_for_food(food: Mapping[str, Any], inference: Mapping[str, Any]) -> str:
    posterior = inference["posterior"]
    reasons = []
    if posterior["protein_need"].get("high", 0) > .5 and food["protein"] >= 18:
        reasons.append("useful protein contribution")
    if posterior["fiber_need"].get("higher", 0) > .5 and food["fiber"] >= 7:
        reasons.append("fibre-rich choice")
    if posterior["sodium_style"].get("lower", 0) > .5 and food["sodium"] <= 300:
        reasons.append("comparatively lower sodium")
    if not reasons:
        reasons.append("fits the meal slot and your selected food preferences")
    return ", ".join(reasons).capitalize() + "."


def public_food(food: Mapping[str, Any]) -> Dict[str, Any]:
    return {key: value for key, value in food.items() if key not in {"steps", "ingredients"}}
