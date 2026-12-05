'use strict';

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
const labels = {
  goal: {
    weight_balance: 'Weight balance', muscle_gain: 'Build strength',
    maintain_energy: 'Everyday energy', heart_health: 'Heart-smart habits'
  },
  activity: { sedentary: 'Mostly sitting', light: 'Light activity', moderate: 'Moderate activity', very_active: 'Very active' },
  diet: { omnivore: 'Omnivore', vegetarian: 'Vegetarian', vegan: 'Vegan' },
  category: { breakfast: 'Breakfast', lunch: 'Lunch', dinner: 'Dinner', snack: 'Snack' },
  style: {
    balanced: 'Balanced nourishment', lighter: 'Lighter energy pattern',
    protein_forward: 'Protein-forward pattern', fiber_forward: 'Fiber-forward pattern',
    heart_smart: 'Heart-smart pattern'
  }
};
const icons = { breakfast: '☀', lunch: '🥗', dinner: '🍲', snack: '🍋' };
let currentCategory = 'all';
let toastTimer;

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[char]);
}

function showToast(message) {
  const toast = $('#toast');
  toast.textContent = message;
  toast.classList.add('show');
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove('show'), 2800);
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || 'The request could not be completed.');
  return data;
}

function profileFromForm(form) {
  const values = new FormData(form);
  return {
    age: values.get('age'),
    height_cm: values.get('height_cm'),
    weight_kg: values.get('weight_kg'),
    sex: values.get('sex'),
    activity: values.get('activity'),
    goal: values.get('goal'),
    diet: values.get('diet'),
    health_focus: values.get('health_focus'),
    servings: values.get('servings'),
    allergies: $$('input[name="allergies"]:checked', form).map(input => input.value)
  };
}

function renderMetrics(energy) {
  const items = [
    ['Estimated daily energy', `${Number(energy.target_kcal).toLocaleString()} kcal`, 'General daily planning estimate'],
    ['Protein guide', `${energy.protein_g} g`, 'Approximate daily amount'],
    ['Carbohydrate guide', `${energy.carbs_g} g`, 'Approximate daily amount'],
    ['Fibre guide', `${energy.fiber_g} g`, 'General daily reference']
  ];
  $('#metricGrid').innerHTML = items.map(([title, value, note]) => `
    <article class="metric-card"><span>${escapeHtml(title)}</span><strong>${escapeHtml(value)}</strong><small>${escapeHtml(note)}</small></article>
  `).join('');
}

function renderMeals(meals) {
  $('#mealGrid').innerHTML = meals.map(meal => `
    <article class="meal-card">
      <div class="meal-card-top">
        <span class="meal-kind">${escapeHtml(labels.category[meal.category] || meal.category)}</span>
        <span class="meal-calories">${Number(meal.calories).toLocaleString()} <small>kcal</small></span>
      </div>
      <div class="meal-card-content">
        <h4>${escapeHtml(meal.name)}</h4>
        <p class="meal-description">${escapeHtml(meal.description)}</p>
        <div class="macro-row">
          <span><b>${meal.protein}g</b> protein</span><span><b>${meal.carbs}g</b> carbs</span><span><b>${meal.fiber}g</b> fibre</span>
        </div>
        <p class="meal-reason">${escapeHtml(meal.reason)}</p>
        <details>
          <summary>Ingredients & preparation · ${meal.servings} serving${meal.servings === 1 ? '' : 's'}</summary>
          <div class="recipe-details">
            <strong>Ingredients (per serving)</strong>
            <ul>${meal.ingredients.map(item => `<li>${escapeHtml(item)}</li>`).join('')}</ul>
            <strong>Simple preparation</strong>
            <ol>${meal.steps.map(item => `<li>${escapeHtml(item)}</li>`).join('')}</ol>
            <p>Prepare the listed amounts for each person. Scale quantities by ${meal.servings} for the selected group size.</p>
          </div>
        </details>
      </div>
    </article>
  `).join('');
}

function renderNetwork(inference) {
  const posterior = inference.posterior;
  const nodes = [
    ['Observed evidence', 'Goal · activity · food focus', 'evidence'],
    ['Calorie band', topEntry(posterior.calorie_band), 'hidden'],
    ['Protein need', topEntry(posterior.protein_need), 'hidden'],
    ['Carbohydrate style', topEntry(posterior.carb_style), 'hidden'],
    ['Sodium style', topEntry(posterior.sodium_style), 'hidden'],
    ['Fibre need', topEntry(posterior.fiber_need), 'hidden'],
    ['Predicted meal pattern', inference.top_style_label, 'result']
  ];
  $('#networkVisual').innerHTML = nodes.map(([name, value, type]) => `
    <div class="network-node ${type === 'result' ? 'node-result' : ''}">
      <span class="node-dot"></span><small>${escapeHtml(name)}</small><strong>${escapeHtml(value)}</strong>
    </div>
  `).join('');

  const styleNames = labels.style;
  const styles = Object.entries(posterior.plan_style).sort((a, b) => b[1] - a[1]);
  $('#probabilityBars').innerHTML = styles.map(([style, probability]) => {
    const percent = Math.max(0, Math.min(100, probability * 100));
    return `<div class="prob-row">
      <div class="prob-label"><span>${escapeHtml(styleNames[style] || style)}</span><strong>${percent.toFixed(1)}%</strong></div>
      <div class="prob-track"><div class="prob-fill" style="width:${percent.toFixed(2)}%"></div></div>
    </div>`;
  }).join('');
  $('#inferenceCaption').textContent = `${inference.inference_method}. The highlighted pattern is the highest posterior probability, not a certainty. The CPT values are transparent educational priors authored for this demo.`;
}

function topEntry(distribution) {
  const [key, probability] = Object.entries(distribution).sort((a, b) => b[1] - a[1])[0];
  const pretty = {
    reduced: 'Reduced', steady: 'Steady', elevated: 'Elevated', standard: 'Standard', high: 'High',
    balanced: 'Balanced', carb_aware: 'Carbohydrate-aware', lower: 'Lower', higher: 'Higher'
  };
  return `${pretty[key] || key} · ${(probability * 100).toFixed(0)}%`;
}

function renderRecommendation(data) {
  const profile = data.profile_summary;
  $('#resultSubtitle').textContent = `${labels.goal[profile.goal]} · ${labels.activity[profile.activity]} · ${labels.diet[profile.diet]} · ${profile.servings} serving${profile.servings === 1 ? '' : 's'}`;
  renderMetrics(data.energy);
  $('#focusNote').textContent = data.focus_note;
  renderMeals(data.meals);
  renderNetwork(data.inference);
  $('#resultDisclaimer').textContent = data.disclaimer;
  $('#resultsSection').hidden = false;
  $('#resultsSection').scrollIntoView({ behavior: 'smooth', block: 'start' });
  loadHistory();
}

async function submitPlanner(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const error = $('#formError');
  const button = $('.generate-button', form);
  error.textContent = '';
  if (!form.reportValidity()) return;
  button.disabled = true;
  button.classList.add('loading');
  $('.button-label', button).textContent = 'Reasoning through your profile…';
  try {
    const result = await requestJson('/api/recommend', {
      method: 'POST', body: JSON.stringify(profileFromForm(form))
    });
    renderRecommendation(result);
    showToast('Your meal recommendations are ready.');
  } catch (err) {
    error.textContent = err.message;
    error.scrollIntoView({ behavior: 'smooth', block: 'center' });
  } finally {
    button.disabled = false;
    button.classList.remove('loading');
    $('.button-label', button).textContent = 'Generate my recommendation';
  }
}

async function loadFoods() {
  const grid = $('#foodGrid');
  grid.innerHTML = '<div class="loading-state">Loading the food library…</div>';
  const search = $('#foodSearch').value.trim();
  const params = new URLSearchParams({ category: currentCategory, q: search });
  try {
    const data = await requestJson(`/api/foods?${params.toString()}`);
    if (!data.foods.length) {
      grid.innerHTML = '<div class="empty-state">No recipes found. Try another search or category.</div>';
      return;
    }
    grid.innerHTML = data.foods.map(food => `
      <article class="food-card">
        <div class="food-art"><span>${icons[food.category] || '🥑'}</span><small>${escapeHtml(labels.category[food.category] || food.category)}</small></div>
        <div class="food-info"><h4>${escapeHtml(food.name)}</h4><p>${escapeHtml(food.description)}</p>
          <div class="food-meta"><span>${food.calories} kcal</span><span>${food.protein}g protein</span><span>${food.fiber}g fibre</span></div>
        </div>
      </article>
    `).join('');
  } catch (err) {
    grid.innerHTML = `<div class="empty-state">${escapeHtml(err.message)}. Start the Flask server and refresh.</div>`;
  }
}

async function loadHistory() {
  const list = $('#historyList');
  try {
    const data = await requestJson('/api/history');
    if (!data.history.length) {
      list.innerHTML = '<p class="empty-history">Your recent plans will appear here after you generate one.</p>';
      return;
    }
    list.innerHTML = data.history.map(record => {
      const date = new Date(record.created_at);
      const dateLabel = Number.isNaN(date.getTime()) ? 'Recent plan' : date.toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' });
      return `<article class="history-item"><div class="history-item-top"><span>${escapeHtml(dateLabel)}</span><span>${Number(record.target_kcal).toLocaleString()} kcal/day</span></div><strong>${escapeHtml(record.top_style_label)}</strong><p>${escapeHtml(labels.goal[record.goal] || record.goal)} · ${record.meals.map(escapeHtml).join(' · ')}</p></article>`;
    }).join('');
  } catch (_err) {
    list.innerHTML = '<p class="empty-history">History is currently unavailable.</p>';
  }
}

async function clearHistory() {
  if (!window.confirm('Clear all saved recommendation history from this demo?')) return;
  try {
    await requestJson('/api/history', { method: 'DELETE' });
    await loadHistory();
    showToast('Recommendation history cleared.');
  } catch (err) {
    showToast(err.message);
  }
}

function initialiseNavigation() {
  const toggle = $('#menuToggle');
  const nav = $('#mainNav');
  toggle.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    toggle.setAttribute('aria-expanded', String(open));
  });
  $$('#mainNav a').forEach(link => link.addEventListener('click', () => {
    nav.classList.remove('open');
    toggle.setAttribute('aria-expanded', 'false');
  }));
}

function initialiseLibrary() {
  $('#foodFilters').addEventListener('click', event => {
    const chip = event.target.closest('[data-category]');
    if (!chip) return;
    currentCategory = chip.dataset.category;
    $$('.filter-chip').forEach(item => item.classList.toggle('active', item === chip));
    loadFoods();
  });
  let searchTimer;
  $('#foodSearch').addEventListener('input', () => {
    window.clearTimeout(searchTimer);
    searchTimer = window.setTimeout(loadFoods, 220);
  });
}

function initialise() {
  $('#yearNow').textContent = new Date().getFullYear();
  $('#plannerForm').addEventListener('submit', submitPlanner);
  $('#clearHistory').addEventListener('click', clearHistory);
  $('#printPlan').addEventListener('click', () => window.print());
  $('#newPlan').addEventListener('click', () => $('#planner').scrollIntoView({ behavior: 'smooth' }));
  initialiseNavigation();
  initialiseLibrary();
  loadFoods();
  loadHistory();
}

document.addEventListener('DOMContentLoaded', initialise);
