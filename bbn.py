"""A small, transparent Bayesian Belief Network for diet-plan reasoning.

The conditional probability tables are expert-authored demo priors. They are
not learned from clinical data and must not be interpreted as medical rules.
"""
from __future__ import annotations

from itertools import product
from math import exp
from typing import Dict, Iterable, Mapping


CALORIE_BANDS = ("reduced", "steady", "elevated")
PROTEIN_NEEDS = ("standard", "high")
CARB_STYLES = ("balanced", "carb_aware")
SODIUM_STYLES = ("standard", "lower")
FIBER_NEEDS = ("standard", "higher")
PLAN_STYLES = ("balanced", "lighter", "protein_forward", "fiber_forward", "heart_smart")

GOALS = {"weight_balance", "muscle_gain", "maintain_energy", "heart_health"}
ACTIVITIES = {"sedentary", "light", "moderate", "very_active"}
HEALTH_FOCI = {"none", "blood_sugar", "blood_pressure", "cholesterol"}


def _normalise(distribution: Mapping[str, float]) -> Dict[str, float]:
    total = sum(max(0.0, float(v)) for v in distribution.values())
    if total <= 0:
        raise ValueError("A Bayesian network CPT must have positive probability mass")
    return {key: max(0.0, float(value)) / total for key, value in distribution.items()}


class DietBayesianNetwork:
    """Discrete Bayesian network with exact enumeration for posterior inference.

    Observed evidence: goal, activity, health_focus.
    Hidden variables: calorie_band, protein_need, carb_style,
                      sodium_style, fiber_need, plan_style.

    The network factorises as:
      P(C|G,A) P(P|G,A) P(Carb|H,G) P(Na|H,G) P(F|H,G)
      P(Style|C,P,Carb,Na,F)
    """

    def _calorie_cpt(self, goal: str, activity: str) -> Dict[str, float]:
        activity_index = {"sedentary": 0, "light": 1, "moderate": 2, "very_active": 3}[activity]
        if goal == "weight_balance":
            rows = [
                {"reduced": .68, "steady": .27, "elevated": .05},
                {"reduced": .56, "steady": .34, "elevated": .10},
                {"reduced": .38, "steady": .43, "elevated": .19},
                {"reduced": .24, "steady": .45, "elevated": .31},
            ]
        elif goal == "muscle_gain":
            rows = [
                {"reduced": .04, "steady": .51, "elevated": .45},
                {"reduced": .03, "steady": .43, "elevated": .54},
                {"reduced": .02, "steady": .35, "elevated": .63},
                {"reduced": .01, "steady": .29, "elevated": .70},
            ]
        else:
            rows = [
                {"reduced": .13, "steady": .76, "elevated": .11},
                {"reduced": .09, "steady": .75, "elevated": .16},
                {"reduced": .05, "steady": .69, "elevated": .26},
                {"reduced": .03, "steady": .59, "elevated": .38},
            ]
        return _normalise(rows[activity_index])

    def _protein_cpt(self, goal: str, activity: str) -> Dict[str, float]:
        active = activity in {"moderate", "very_active"}
        if goal == "muscle_gain":
            high = .92 if active else .84
        elif goal == "weight_balance":
            high = .48 if active else .34
        else:
            high = .55 if active else .38
        return {"standard": 1.0 - high, "high": high}

    def _carb_cpt(self, health_focus: str, goal: str) -> Dict[str, float]:
        carb_aware = {
            "blood_sugar": .84,
            "blood_pressure": .36,
            "cholesterol": .39,
            "none": .27,
        }[health_focus]
        if goal == "weight_balance":
            carb_aware = min(.92, carb_aware + .08)
        return {"balanced": 1.0 - carb_aware, "carb_aware": carb_aware}

    def _sodium_cpt(self, health_focus: str, goal: str) -> Dict[str, float]:
        lower = {"none": .20, "blood_sugar": .28, "blood_pressure": .88, "cholesterol": .42}[health_focus]
        if goal == "heart_health":
            lower = max(lower, .76)
        return {"standard": 1.0 - lower, "lower": lower}

    def _fiber_cpt(self, health_focus: str, goal: str) -> Dict[str, float]:
        higher = {
            "none": .40,
            "blood_sugar": .82,
            "blood_pressure": .67,
            "cholesterol": .86,
        }[health_focus]
        if goal == "weight_balance":
            higher = min(.94, higher + .08)
        elif goal == "heart_health":
            higher = min(.94, higher + .16)
        return {"standard": 1.0 - higher, "higher": higher}

    def _style_cpt(
        self,
        calorie_band: str,
        protein_need: str,
        carb_style: str,
        sodium_style: str,
        fiber_need: str,
    ) -> Dict[str, float]:
        """Softmax CPT: each configuration distributes probability over styles."""
        scores = {
            "balanced": 1.35,
            "lighter": 0.45 + (1.15 if calorie_band == "reduced" else 0.0),
            "protein_forward": 0.45 + (1.65 if protein_need == "high" else 0.0),
            "fiber_forward": 0.45 + (1.45 if fiber_need == "higher" else 0.0),
            "heart_smart": 0.45 + (1.35 if sodium_style == "lower" else 0.0)
            + (0.45 if carb_style == "carb_aware" else 0.0),
        }
        # A stable softmax keeps every outcome possible while making stronger
        # evidence increase the probability of matching plan styles.
        peak = max(scores.values())
        exp_scores = {key: exp(value - peak) for key, value in scores.items()}
        return _normalise(exp_scores)

    @staticmethod
    def _distribution(values: Mapping[str, float]) -> Dict[str, float]:
        return {key: round(value, 4) for key, value in sorted(values.items(), key=lambda item: item[1], reverse=True)}

    def infer(self, evidence: Mapping[str, str]) -> Dict[str, object]:
        goal = evidence.get("goal")
        activity = evidence.get("activity")
        health_focus = evidence.get("health_focus")
        if goal not in GOALS or activity not in ACTIVITIES or health_focus not in HEALTH_FOCI:
            raise ValueError("Invalid evidence supplied to the Bayesian network")

        marginals = {
            "calorie_band": {key: 0.0 for key in CALORIE_BANDS},
            "protein_need": {key: 0.0 for key in PROTEIN_NEEDS},
            "carb_style": {key: 0.0 for key in CARB_STYLES},
            "sodium_style": {key: 0.0 for key in SODIUM_STYLES},
            "fiber_need": {key: 0.0 for key in FIBER_NEEDS},
            "plan_style": {key: 0.0 for key in PLAN_STYLES},
        }
        total_mass = 0.0

        # Exact enumeration over every hidden-state combination.
        for calorie, protein, carb, sodium, fiber in product(
            CALORIE_BANDS, PROTEIN_NEEDS, CARB_STYLES, SODIUM_STYLES, FIBER_NEEDS
        ):
            joint = (
                self._calorie_cpt(goal, activity)[calorie]
                * self._protein_cpt(goal, activity)[protein]
                * self._carb_cpt(health_focus, goal)[carb]
                * self._sodium_cpt(health_focus, goal)[sodium]
                * self._fiber_cpt(health_focus, goal)[fiber]
            )
            if joint == 0:
                continue
            style_probs = self._style_cpt(calorie, protein, carb, sodium, fiber)
            for style, style_probability in style_probs.items():
                mass = joint * style_probability
                marginals["plan_style"][style] += mass
                total_mass += mass
            marginals["calorie_band"][calorie] += joint
            marginals["protein_need"][protein] += joint
            marginals["carb_style"][carb] += joint
            marginals["sodium_style"][sodium] += joint
            marginals["fiber_need"][fiber] += joint

        if total_mass <= 0:
            raise RuntimeError("Bayesian inference returned no probability mass")
        for node in marginals:
            node_total = sum(marginals[node].values())
            marginals[node] = self._distribution({k: v / node_total for k, v in marginals[node].items()})

        style_posterior = marginals["plan_style"]
        top_style = next(iter(style_posterior))
        labels = {
            "balanced": "Balanced nourishment",
            "lighter": "Lighter energy pattern",
            "protein_forward": "Protein-forward pattern",
            "fiber_forward": "Fiber-forward pattern",
            "heart_smart": "Heart-smart pattern",
        }
        return {
            "evidence": {"goal": goal, "activity": activity, "health_focus": health_focus},
            "posterior": marginals,
            "top_style": top_style,
            "top_style_label": labels[top_style],
            "confidence": round(style_posterior[top_style] * 100, 1),
            "inference_method": "Exact enumeration over the network's discrete hidden states",
            "network": [
                {"name": "Goal", "kind": "evidence", "parents": []},
                {"name": "Activity", "kind": "evidence", "parents": []},
                {"name": "Health focus", "kind": "evidence", "parents": []},
                {"name": "Calorie band", "kind": "hidden", "parents": ["Goal", "Activity"]},
                {"name": "Protein need", "kind": "hidden", "parents": ["Goal", "Activity"]},
                {"name": "Carbohydrate style", "kind": "hidden", "parents": ["Health focus", "Goal"]},
                {"name": "Sodium style", "kind": "hidden", "parents": ["Health focus", "Goal"]},
                {"name": "Fiber need", "kind": "hidden", "parents": ["Health focus", "Goal"]},
                {"name": "Meal-plan style", "kind": "outcome", "parents": ["Calorie band", "Protein need", "Carbohydrate style", "Sodium style", "Fiber need"]},
            ],
        }
