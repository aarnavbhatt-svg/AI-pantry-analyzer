'use strict';

const preferencesKey = 'alpaka.preferences.v1';
const steps = [...$('preference-step').children];
const questions = [
  'What do you like to eat?', 'What’s your focus?', 'Which flavors do you love?',
  'How do you cook?', 'Who’s at the table?', 'Does this look right?'
];
let step = 0, returnView, previousPrefs;
const labels = {persona:'Focus', cuisine:'Cuisine', effort:'Time', equipment:'Equipment', servings:'Servings', spending:'Budget'};

const stepHints = [
  'Choose one diet and add any foods to leave out.',
  'Pick the focus that fits your routine.',
  'Choose one cuisine for your meal plan.',
  'Set a time limit and choose your kitchen setup.',
  'Pick your serving size and ingredient budget.',
  'Review your choices before heading to the pantry.'
];

// Line drawings follow the native option order. Keep readable text on every card.
const choicePaths = {
  diet: [
    'M4 3v6q0 4 6 0V3M7 3v18M20 21V3q-6 3-5 11h5',
    'M4 19Q1 4 21 3Q22 21 4 19ZM3 21 16 9M10 14v-4',
    'M12 21V12Q12 4 3 4q0 9 9 9M12 16q0-9 9-9 0 9-9 9'
  ],
  persona: [
    'M12 3v17M4 6h16M4 6l-3 8h6L4 6m16 0-3 8h6l-3-8M7 21h10',
    'M2 9v6m3-9v12m14-12v12m3-9v6M5 12h14',
    'M8 8V4h8v4M5 10h14l2 10H3Z',
    'M15 4a1.5 1.5 0 1 0 3 0 1.5 1.5 0 1 0-3 0M5 10l5-4 4 2 2 4h5M14 8l-4 6 6 2-1 6M10 14l-4 5H2',
    'M12 21 3 12C-2 5 7 0 12 7c5-7 14-2 9 5ZM5 12h4l2-3 2 6 2-3h4'
  ],
  cuisine: [
    'M3 10q1-7 9-7t9 7ZM3 14h18M3 17h18q0 4-4 4H7q-4 0-4-4Z',
    'M4 20Q5 11 18 4M10 10Q6 1 3 3q0 7 7 7ZM14 7q8-1 7-5-6-1-7 5M8 15q6-6 9 0t-9 0Z',
    'M3 4q12-3 17 10L5 21ZM4 8q9-3 13 7M9 13h1m-2 3h1',
    'M2 11h20q-1 9-10 9T2 11ZM4 10q4-6 8 0 4-6 8 0M10 5l1-2m4 2 1-2',
    'M2 18q0-13 10-13t10 13ZM2 18q1-10 8-10t8 10M5 14l2-1m5 1 1 1',
    'M4 10q2 12 14 11l3-3q-9 0-9-9Q9 4 4 10ZM7 7 5 3H2',
    'M3 12h18q-2 9-9 9t-9-9M9 12 19 2m-6 10 9-8M4 9q1-4 5-2',
    'M4 12h16l-2 9H6ZM4 12 2 7h6l4 5m1-1 5-9m-1 10 5-8'
  ],
  equipment: [
    'M3 5h18v16H3ZM3 10h18M7 7h1m3 0h1M7 14h10v4H7Z',
    'M3 10h13v5q0 4-4 4H7q-4 0-4-4ZM16 11l6-3M6 6V4m4 2V3',
    'M2 5h20v14H2ZM5 8h10v8H5ZM18 9h1m-1 4h1',
    'M3 12h18q-1 9-9 9t-9-9M5 12Q1 3 8 6l4 6m0-1Q13 3 21 3q-1 7-9 8Z'
  ]
};
function decorateChoice(node, group, index) {
  const pathData = choicePaths[group]?.[index];
  if (!pathData) return;
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'choice-icon');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.7');
  const path = document.createElementNS(svg.namespaceURI, 'path');
  path.setAttribute('d', pathData);
  svg.append(path);
  node.prepend(svg);
}
document.querySelectorAll('.diet-options span').forEach((span, i) => decorateChoice(span, 'diet', i));

// Keep the native fields as the source of the existing API values.
for (const id of preferenceIds) {
  const select = $(id);
  const group = el('div', undefined, 'choices');
  group.id = id + '-options';
  group.setAttribute('role', 'group');
  group.setAttribute('aria-label', labels[id]);
  for (const option of select.options) {
    const button = el('button', option.textContent);
    button.type = 'button';
    decorateChoice(button, id, option.index);
    button.onclick = () => {
      select.value = option.value;
      updateChoices();
      updateSummary();
    };
    group.append(button);
  }
  select.hidden = true;
  select.after(group);
}
function updateChoices() {
  for (const id of preferenceIds) {
    [...$(id + '-options').children].forEach((button, i) =>
      button.setAttribute('aria-pressed', String(i === $(id).selectedIndex)));
  }
}
function reviewPreferences(target) {
  const values = [['Diet', document.querySelector('[name=diet_type]:checked + span').textContent],
    ['Leave out', state.avoid.join(', ') || 'Nothing excluded'],
    ...preferenceIds.map(id => [labels[id], $(id).selectedOptions[0].text])];
  $(target).replaceChildren();
  for (const [label, value] of values) {
    const row = el('div');
    row.append(el('dt', label), el('dd', value));
    $(target).append(row);
  }
}
function restorePreferences(p) {
  for (const id of preferenceIds) $(id).value = p[id];
  for (const radio of document.querySelectorAll('[name=diet_type]')) radio.checked = radio.value === p.diet_type;
  state.avoid = [...p.excluded_ingredients];
  $('avoid-input').value = '';
  renderIngredients();
}
function showStep(index) {
  step = index;
  $('step-hint').textContent = stepHints[step];
  $('question').textContent = questions[step];
  $('counter').textContent = `Step ${step + 1} of ${steps.length}`;
  $('progress').replaceChildren(...steps.map((panel, i) => {
    panel.hidden = i !== step;
    return el('span', undefined, i <= step ? 'done' : '');
  }));
  const last = step === steps.length - 1;
  $('next').textContent = last ? 'Save preferences' : 'Next';
  if (last) reviewPreferences('review');
  updateChoices();
  window.scrollTo(0, 0);
  $('question').focus({preventScroll:true});
}
function startSetup(from) {
  if (state.busy) return;
  previousPrefs = getPrefs();
  returnView = from;
  $('plan-edit-note').hidden = from !== 'meals' || state.current.demo;
  document.body.dataset.mode = 'setup';
  $('welcome').hidden = true;
  $('setup').hidden = false;
  showStep(0);
}
function enterApp(view = 'planner') {
  delete document.body.dataset.mode;
  $('welcome').hidden = $('setup').hidden = true;
  navigate(view);
}
$('begin').onclick = () => startSetup('welcome');
$('change').onclick = () => startSetup('planner');
$('profile-edit').onclick = () => startSetup('profile');
$('guest').onclick = () => {
  if (state.current?.demo) {
    activateTab('meals');
    enterApp('meals');
  } else {
    enterApp();
    $('show-example').click();
  }
};
$('return-profile').onclick = () => enterApp('profile');
$('revisit').onclick = () => {
  $('guest').hidden = true;
  $('return-profile').hidden = false;
  document.body.dataset.mode = 'welcome';
  $('welcome').hidden = false;
  window.scrollTo(0, 0);
  $('begin').focus({preventScroll:true});
};
$('back').onclick = () => {
  if (step) return showStep(step - 1);
  restorePreferences(previousPrefs);
  if (returnView !== 'welcome') return enterApp(returnView);
  $('setup').hidden = true;
  $('welcome').hidden = false;
  document.body.dataset.mode = 'welcome';
  $('begin').focus();
};
$('next').onclick = () => {
  if (!step && !commitIngredients('avoid')) return;
  if (step < steps.length - 1) return showStep(step + 1);
  // Opening a plan's editor must not overwrite the live pantry on cancel.
  if (returnView === 'meals' && !state.current.demo) {
    state.ingredients = [...state.current.prefs.ingredients];
    state.priority = [...state.current.prefs.use_first];
    $('ingredient-input').value = '';
    clearPhoto();
    renderIngredients();
  }
  const {ingredients, use_first, ...prefs} = getPrefs();
  try { localStorage.setItem(preferencesKey, JSON.stringify(prefs)); }
  catch { notify('Preferences will only last for this session.'); }
  completed = true;
  if (location.hash === '#welcome') history.replaceState(null, '', location.pathname + location.search);
  updateSummary();
  enterApp(returnView === 'profile' ? 'profile' : 'planner');
};
$('signin').onclick = () => {
  if (!window.NutriCraftAccount) return notify('Account access is loading. Try again shortly.');
  $('account-button').click();
};
$('reveal').onclick = () => {
  const show = $('auth-password').type === 'password';
  $('auth-password').type = show ? 'text' : 'password';
  $('reveal').textContent = show ? 'Hide' : 'Show';
};
$('auth-dialog').addEventListener('close', () => {
  $('auth-password').type = 'password';
  $('reveal').textContent = 'Show';
});
// Reuse the same landscape and local logo in the account flow.
const accountArt = document.querySelector('#welcome .landscape').cloneNode(true);
accountArt.setAttribute('aria-hidden', 'true');
document.querySelector('.auth-shell').prepend(accountArt);

// Leave the navigation and brand in the header, above the decorative layers.
const pantryArt = accountArt.cloneNode(true);
pantryArt.querySelector('.wordmark').remove();
document.querySelector('.sidebar').prepend(pantryArt);
document.querySelector('.swap-banner').prepend(
  pantryArt.cloneNode(true), document.querySelector('.sidebar .brand').cloneNode(true)
);
window.addEventListener('alpaka-account', event => {
  $('signin').textContent = event.detail.signedIn ? 'Account' : 'Sign in';
  $('profile-name').textContent = event.detail.signedIn ? 'Your account' : 'Guest';
  $('saved-location').textContent = event.detail.signedIn
    ? 'Plans saved to your account are available across devices.'
    : 'Guest plans stay on this device. Sign in to save across devices.';
  $('hello').textContent = event.detail.username ? 'Hello, ' + event.detail.username : '';
  if (event.detail.signedIn && document.body.dataset.mode === 'welcome' && !completed) startSetup('welcome');
});
let stored, completed = false;
try { stored = JSON.parse(localStorage.getItem(preferencesKey)); } catch {}
if (stored && validPrefs({...stored, ingredients: [], use_first: []})) {
  completed = true;
  restorePreferences(stored);
  if (location.hash !== '#welcome') enterApp();
}
