# NourishIQ — Bayesian Belief Network Diet Recommendation System

NourishIQ is a complete, locally runnable web application for an academic project on **Expert Systems & Knowledge-Based AI**. It uses a discrete Bayesian Belief Network (BBN) to reason about a user's stated goal, activity level and optional food focus, then combines the inferred meal pattern with a small nutrition knowledge base to rank recipe ideas.

The visual direction follows the supplied references: deep botanical green, warm cream backgrounds, large editorial headings, food-inspired illustrations and clean cards.

## What is included

- Responsive website with Home, How it works, Build a plan, Food library, and recent-plan history.
- Profile input for age, height, weight, sex for the energy estimate, activity, goal, diet preference, optional food focus, servings and ingredients to avoid.
- A Bayesian Belief Network with conditional probability tables (CPTs) and **exact enumeration** over its hidden states.
- A recipe knowledge base containing 20+ sample meals with nutrition values, dietary compatibility, allergen tags, ingredients and preparation steps.
- A recommendation ranker that uses posterior probabilities, estimated meal energy, nutrition values and deterministic diet/allergen filters.
- Approximate energy and macro guide using the Mifflin–St Jeor equation plus an activity multiplier.
- SQLite persistence for the last 30 generated plans; the interface displays the 8 most recent.
- JSON API, input validation, error handling, print-friendly results, and unit tests.
- No paid AI service, model download, API key or external database is required.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, vanilla JavaScript |
| Backend | Python 3.10+ standard-library HTTP server |
| AI reasoning | Custom discrete Bayesian Belief Network, CPTs and exact enumeration |
| Knowledge base | Python recipe records with nutrition, diet and allergen facts |
| Persistence | SQLite (standard library) |

**No third-party Python packages are required.**

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in the `nourishiq` project folder.
3. (Optional) Create and activate a virtual environment:

   **Windows**
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```

   **macOS / Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. No package installation is needed. (The included `requirements.txt` is intentionally empty of third-party packages.)

5. Start the app. On Windows, you can double-click `start.bat`; otherwise run:

   ```bash
   python app.py
   ```

6. Open **http://127.0.0.1:5000** in your browser.

The SQLite database is created automatically in `instance/nourishiq.sqlite3` the first time the app starts.

## How the Bayesian Belief Network works

### Evidence nodes

- `Goal`: weight balance, muscle gain, everyday energy, or heart-smart habits.
- `Activity`: sedentary, light, moderate, or very active.
- `HealthFocus`: none, blood-sugar-aware, lower-sodium, or fibre-forward choices.

### Hidden nodes and outcome

| Node | Parents | Possible states |
|---|---|---|
| CalorieBand | Goal, Activity | reduced, steady, elevated |
| ProteinNeed | Goal, Activity | standard, high |
| CarbStyle | HealthFocus, Goal | balanced, carb-aware |
| SodiumStyle | HealthFocus, Goal | standard, lower |
| FiberNeed | HealthFocus, Goal | standard, higher |
| PlanStyle | All five hidden nodes | balanced, lighter, protein-forward, fibre-forward, heart-smart |

The factorisation used by the program is:

```text
P(CalorieBand | Goal, Activity)
× P(ProteinNeed | Goal, Activity)
× P(CarbStyle | HealthFocus, Goal)
× P(SodiumStyle | HealthFocus, Goal)
× P(FiberNeed | HealthFocus, Goal)
× P(PlanStyle | CalorieBand, ProteinNeed, CarbStyle, SodiumStyle, FiberNeed)
```

`bbn.py` enumerates each possible hidden-state combination, multiplies the relevant conditional probabilities, and sums the joint mass to obtain the posterior distribution for each node. The highest posterior meal-plan style guides the food ranker. This is actual probabilistic inference, not a random result or a fixed lookup response.

### Important model limitation

The CPT values are transparent, illustrative **expert-authored demo priors**. They have not been trained or clinically validated on a medical dataset. The BBN demonstrates the expert-system workflow for coursework; it is not a diagnostic model and does not establish that a meal is medically appropriate.

## Recommendation pipeline

1. Validate the user profile on the server.
2. Run BBN exact inference using goal, activity and food-focus evidence.
3. Estimate an approximate energy guide from the entered profile.
4. Filter recipe records against the selected diet and excluded allergen tags.
5. Rank remaining meals for breakfast, lunch, dinner and snack using meal energy fit and posterior-weighted protein, fibre, sodium and carbohydrate features.
6. Return meal suggestions, nutritional information and a reasoning explanation.
7. Save the profile and result as a local SQLite history record.

Diet and allergen requirements are treated as hard filters in the recipe knowledge base, rather than probabilistic predictions.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend status |
| GET | `/api/foods` | Browse recipe knowledge base; supports `category` and `q` query parameters |
| POST | `/api/recommend` | Validate a profile, run BBN and generate/save a recommendation |
| GET | `/api/history` | Retrieve the 8 most recent saved plans |
| DELETE | `/api/history` | Clear local recommendation history |

Example request body for `POST /api/recommend`:

```json
{
  "age": 22,
  "height_cm": 165,
  "weight_kg": 60,
  "sex": "female",
  "activity": "moderate",
  "goal": "weight_balance",
  "diet": "vegetarian",
  "health_focus": "none",
  "servings": 2,
  "allergies": ["peanuts"]
}
```

## Tests

Run the basic backend tests from the project folder:

```bash
python -m unittest discover -s tests -v
```

## Project structure

```text
nourishiq/
├── app.py                  # HTTP routes, validation and SQLite persistence
├── bbn.py                  # Bayesian network and exact inference engine
├── recommender.py          # Food knowledge base, nutrition estimates and ranking
├── requirements.txt
├── start.bat / start.sh
├── README.md
├── instance/               # SQLite database created at runtime
├── templates/
│   └── index.html
├── static/
│   ├── css/style.css
│   ├── js/app.js
│   └── img/hero-bowl.svg
└── tests/
    ├── test_bbn.py
    └── test_recommender.py
```

## Safety, privacy and scope

- This is an educational prototype, not a substitute for a registered dietitian or clinician.
- Calorie and macro numbers are rough estimates and are not personalised medical targets.
- Do not use this prototype to manage diabetes, hypertension, cholesterol, pregnancy, eating disorders, allergies or other medical conditions. Users with a medical need should follow qualified professional advice.
- The demo stores the profile and plan locally in the SQLite database on the machine running the local Python server. It has no user authentication or multi-user privacy boundary. Do not deploy it publicly with real personal data without adding authentication, authorisation, encryption, privacy controls and a security review.
- The sample food records are illustrative and their nutrition values can vary by brand, recipe and serving size. Always check ingredient labels for allergens and cross-contamination.
