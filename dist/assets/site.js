const catalogKeys = ['q', 'category', 'ha', 'installation', 'architecture'];
const search = document.querySelector('#project-search');
if (search) {
  const filters = document.querySelectorAll('[data-filter]');
  const empty = document.querySelector('#empty-state');
  let category = 'all';

  function normalize(value) {
    return value.toLowerCase().replaceAll('ß', 'ss')
      .normalize('NFD').replace(/\p{M}/gu, '')
      .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  }

  const cards = Array.from(document.querySelectorAll('[data-project]'), card => {
    const matches = Array.from(card.querySelectorAll('.search-match'), element => ({
      element,
      text: normalize(element.textContent + ' ' + element.dataset.keywords)
    }));
    const summary = normalize(card.dataset.alternate + ' ' + Array.from(
      card.querySelectorAll('h3, .kicker, p:not(.search-match), .meta'), element => element.textContent).join(' '));
    return { card, summary, matches };
  });

  function filter() {
    const query = normalize(search.value);
    const terms = query.split(' ');
    const containsAll = text => terms.every(term => text.includes(term));
    let count = 0;

    for (const {card, summary, matches} of cards) {
      const inCategory = category === 'all' || card.dataset.category === category;
      const match = query && matches.find(entry => containsAll(entry.text));
      const show = inCategory && (!query || match || containsAll(summary));
      card.hidden = !show;
      for (const entry of matches) {
        entry.element.hidden = !show || entry !== match;
      }
      if (show) count++;
    }
    empty.hidden = count !== 0;
  }

  const compatibility = document.querySelector('#compatibility');
  const { version, installation, architecture } = compatibility.elements;
  const status = document.querySelector('#compatibility-status');
  const storageKey = 'ha-project-compatibility';
  const german = document.documentElement.lang === 'de';
  const tr = (de, en) => german ? de : en;

  function parseVersion(text) {
    const match = text.trim().match(/^v?(\d{4})\.(0?[1-9]|1[0-2])(?:\.(\d+))?((?:b|a|rc|dev)\d+)?$/i);
    if (!match) return null;
    return [Number(match[1]), Number(match[2]), Number(match[3] || 0), match[4] ? -1 : 0];
  }

  function meetsMinimum(current, minimum) {
    const required = parseVersion(minimum);
    for (let i = 0; i < required.length; i++) {
      if (current[i] !== required[i]) return current[i] > required[i];
    }
    return true;
  }

  function evaluate(card, current) {
    const { minimum, architectures, kind } = card.dataset;
    const missing = [];
    const conflicts = [];
    const passed = [];
    if (minimum) {
      const requirement = tr('Home Assistant ab ' + minimum, 'Home Assistant ' + minimum + ' or later');
      if (!current) missing.push(requirement);
      else if (!meetsMinimum(current, minimum)) conflicts.push(requirement);
      else passed.push(requirement);
    }
    if (kind !== 'integration') {
      const needsOS = kind === 'app';
      const installRequirement = needsOS ? 'Home Assistant OS'
        : tr('App-Store mit Supervisor', 'App store with Supervisor');
      if (!installation.value) missing.push(installRequirement);
      else if (installation.value === 'os' || (!needsOS && installation.value === 'supervised')) {
        passed.push(installRequirement);
      } else conflicts.push(installRequirement);
      const supported = architectures.split(' ');
      if (!architecture.value) missing.push(tr('Architektur', 'Architecture') + ': ' + supported.join(', '));
      else if (!supported.includes(architecture.value)) {
        conflicts.push(tr('Unterstützt: ', 'Supported: ') + supported.join(', '));
      } else passed.push(architecture.value);
    }
    if (conflicts.length) return ['blocked', tr('Voraussetzung fehlt', 'Requirement unmet'), conflicts];
    if (missing.length) return ['pending', tr('Noch zu prüfen', 'Still to check'), missing];
    return ['matched', tr('Angaben passen', 'Requirements met'), passed];
  }

  function updateCompatibility() {
    const current = parseVersion(version.value);
    const invalid = version.value.trim() && !current;
    version.setAttribute('aria-invalid', String(Boolean(invalid)));
    const active = Boolean(version.value.trim() || installation.value || architecture.value);
    let matched = 0;
    for (const {card} of cards) {
      const result = card.querySelector('.compatibility-result');
      result.hidden = !active;
      if (!active) continue;
      const [state, heading, reasons] = evaluate(card, current);
      result.dataset.state = state;
      const label = document.createElement('strong');
      label.textContent = heading;
      result.replaceChildren(label, document.createTextNode(reasons.join(' · ')));
      if (state === 'matched') matched++;
    }
    status.hidden = !active;
    status.textContent = invalid
      ? tr('Gib die Version im Format 2026.12.0 ein.', 'Enter a version such as 2026.12.0.')
      : tr(matched + ' von ' + cards.length + ' Projekten erfüllen die geprüften Voraussetzungen.',
           matched + ' of ' + cards.length + ' projects meet the checked requirements.');
  }

  const fields = { ha: version, installation, architecture };
  const languageLink = document.querySelector('.navlinks .lang');
  const languagePath = languageLink.getAttribute('href');
  const share = document.querySelector('.catalog-share');
  const feedback = share.querySelector('[role="status"]');
  let shared = false;
  let typing = null;

  function selection() {
    const params = new URLSearchParams();
    if (search.value.trim()) params.set('q', search.value);
    if (category !== 'all') params.set('category', category);
    for (const [key, field] of Object.entries(fields)) {
      if (field.value.trim()) params.set(key, field.value.trim());
    }
    if (shared && !params.size) params.set('ha', '');
    return params;
  }

  function renderCatalog() {
    for (const button of filters) {
      const active = button.dataset.filter === category;
      button.classList.toggle('active', active);
      button.setAttribute('aria-pressed', String(active));
    }
    filter();
    updateCompatibility();
    const params = selection();
    const query = params.size ? '?' + params : '';
    for (const {card} of cards) {
      const link = card.querySelector('h3 a');
      link.search = query;
    }
    languageLink.setAttribute('href', languagePath + query + location.hash);
    feedback.textContent = '';
  }

  function restoreCatalog() {
    const params = new URLSearchParams(location.search);
    const supplied = catalogKeys.some(key => params.has(key));
    shared = history.state?.catalogShared ?? supplied;
    typing = null;
    search.value = params.get('q') || '';
    const requested = params.get('category');
    category = Array.from(filters).some(button => button.dataset.filter === requested) ? requested : 'all';
    let saved = {};
    if (!supplied && !shared) {
      try {
        saved = JSON.parse(localStorage.getItem(storageKey) || '{}');
      } catch {
        // Storage is optional.
      }
    }
    for (const [key, field] of Object.entries(fields)) {
      const value = supplied ? params.get(key) : saved?.[field.name];
      field.value = typeof value === 'string' ? value.slice(0, 24) : '';
      if (field.selectedIndex === -1) field.value = '';
    }
    renderCatalog();
  }

  function changeCatalog(input) {
    const url = new URL(location.href);
    const params = selection();
    for (const key of catalogKeys) url.searchParams.delete(key);
    for (const [key, value] of params) url.searchParams.set(key, value);
    url.hash = 'projects';
    if (url.href !== location.href) {
      const state = { catalogShared: shared };
      if (typing && typing === input) history.replaceState(state, '', url);
      else history.pushState(state, '', url);
    }
    typing = input;
    renderCatalog();
  }

  function saveCompatibility(event) {
    changeCatalog(event.target === version ? version : null);
    if (shared) return;
    try {
      localStorage.setItem(storageKey, JSON.stringify(Object.fromEntries(new FormData(compatibility))));
    } catch {
      status.hidden = false;
      status.textContent = tr('Die Auswahl bleibt nur auf dieser Seite erhalten.', 'Your choices are only available on this page.');
    }
  }

  for (const button of filters) {
    button.addEventListener('click', () => {
      category = button.dataset.filter;
      changeCatalog(null);
    });
  }
  search.addEventListener('input', () => changeCatalog(search));
  for (const field of [search, version]) {
    field.addEventListener('blur', () => { typing = null; });
  }
  compatibility.closest('details').hidden = false;
  compatibility.addEventListener('input', saveCompatibility);
  compatibility.addEventListener('submit', event => event.preventDefault());
  compatibility.addEventListener('reset', event => {
    event.preventDefault();
    for (const field of Object.values(fields)) field.value = '';
    changeCatalog(null);
    if (!shared) {
      try {
        localStorage.removeItem(storageKey);
      } catch {
        // The visible fields are already reset.
      }
    }
  });
  share.hidden = false;
  share.querySelector('button').addEventListener('click', async () => {
    const url = new URL(location.href);
    url.search = selection();
    url.hash = 'projects';
    try {
      await navigator.clipboard.writeText(url.href);
      feedback.textContent = tr('Link kopiert', 'Link copied');
    } catch {
      window.prompt(tr('Link kopieren', 'Copy link'), url.href);
    }
  });
  window.addEventListener('popstate', restoreCatalog);
  window.addEventListener('hashchange', renderCatalog);
  restoreCatalog();
}

const newsFilters = document.querySelector('#news-filters');
if (newsFilters) {
  const { project, component, updates } = newsFilters.elements;
  const stories = document.querySelectorAll('.story');
  const status = document.querySelector('#news-status');
  const languageLink = document.querySelector('.navlinks .lang');
  const languagePath = languageLink.getAttribute('href');
  const german = document.documentElement.lang === 'de';

  function showNews() {
    const hasComponents = project.selectedOptions[0].hasAttribute('data-components');
    component.closest('label').hidden = !hasComponents;
    if (!hasComponents) component.value = '';

    let count = 0;
    for (const story of stories) {
      const match = (!project.value || story.dataset.project === project.value)
        && (!component.value || story.dataset.component === component.value)
        && (!updates.checked || story.querySelector('.release-update'));
      story.hidden = !match;
      if (match) count++;
    }
    const label = german ? (count === 1 ? 'Meldung' : 'Meldungen') : (count === 1 ? 'item' : 'items');
    status.textContent = count ? count + ' ' + label
      : german ? 'Keine passenden Meldungen gefunden.' : 'No matching news found.';
    status.hidden = !project.value && !updates.checked;
  }

  function restoreFilters() {
    const params = new URLSearchParams(location.search);
    project.value = params.get('project') || '';
    if (project.selectedIndex < 0) project.value = '';
    component.value = params.get('component') || '';
    if (component.selectedIndex < 0) component.value = '';
    updates.checked = params.get('updates') === '1';
    showNews();
    languageLink.setAttribute('href', languagePath + location.search + location.hash);
  }

  function changeFilters() {
    showNews();
    const url = new URL(location.href);
    for (const field of [project, component, updates]) {
      url.searchParams.delete(field.name);
    }
    for (const [key, value] of new FormData(newsFilters)) {
      if (value) url.searchParams.set(key, value);
    }
    url.hash = '';
    if (url.href !== location.href) history.pushState(null, '', url);
    languageLink.setAttribute('href', languagePath + url.search);
  }

  newsFilters.hidden = false;
  newsFilters.addEventListener('change', changeFilters);
  newsFilters.addEventListener('reset', event => {
    event.preventDefault();
    project.value = '';
    component.value = '';
    updates.checked = false;
    changeFilters();
  });
  window.addEventListener('popstate', restoreFilters);
  restoreFilters();
}

const updateHeading = document.querySelector('.update-heading');
if (updateHeading) {
  const fields = document.querySelectorAll('.update-check select');
  const help = document.querySelectorAll('.troubleshooting');
  const languageLink = document.querySelector('.navlinks .lang');
  const languagePath = languageLink.getAttribute('href');
  const copy = updateHeading.querySelector('button');
  const feedback = updateHeading.querySelector('[role="status"]');
  const german = document.documentElement.lang === 'de';

  function updateLinks() {
    languageLink.setAttribute('href', languagePath + location.search + location.hash);
    feedback.textContent = '';
    for (const section of help) updateReport(section);
  }

  function updateReport(section) {
    const symptom = section.querySelector('input:checked');
    const report = section.querySelector('.report');
    const field = Array.from(fields).find(item => item.name === section.dataset.versionKey);
    for (const fix of section.querySelectorAll('.confirmed-fix')) {
      fix.hidden = fix.dataset.symptom !== symptom?.value || !field?.value
        || Number(field.value) <= Number(fix.dataset.fixIndex);
      if (fix.hidden) continue;
      const manual = fix.querySelector('.fix-steps');
      const steps = field.closest('.update-check').querySelectorAll('.release-update li:not([hidden])');
      manual.hidden = !steps.length;
      manual.querySelector('ul').replaceChildren(...Array.from(steps, step => step.cloneNode(true)));
    }
    report.hidden = !symptom;
    const lists = section.querySelectorAll('ol');
    lists.forEach((list, index) => {
      list.hidden = symptom?.value !== (index === lists.length - 1 ? 'other' : String(index));
    });
    if (report.hidden) return;

    const version = field?.value ? field.selectedOptions[0].textContent : '';
    const label = german ? 'Installierte Version' : 'Installed version';
    const versionText = version ? label + ' ' + version : '';
    const versionInfo = report.querySelector('span');
    versionInfo.textContent = versionText;
    if (!version && field) {
      const link = document.createElement('a');
      link.href = '#' + (field.closest('.update-check').id || 'update-check');
      link.textContent = german ? 'Version im Update-Check auswählen' : 'Select a version in the update check';
      versionInfo.append(link);
    }

    const project = section.querySelector('h3').textContent;
    const problem = symptom.nextElementSibling.textContent;
    const link = report.querySelector('.btn');
    const url = new URL(link.href);
    const { versionField, problemField } = section.dataset;
    url.searchParams.set('title', '[' + project + '] ' + problem);
    if (versionField) {
      if (version) url.searchParams.set(versionField, version);
      else url.searchParams.delete(versionField);
    }
    const details = [project, versionText, problem].filter(Boolean);
    url.searchParams.set(problemField, details.join('\n\n'));
    link.href = url.href;
  }

  function restoreVersions() {
    const params = new URLSearchParams(location.search);
    const catalog = new URLSearchParams();
    for (const key of catalogKeys) {
      if (params.has(key)) catalog.set(key, params.get(key));
    }
    for (const link of document.querySelectorAll('.results-link, .catalog .card h3 a')) {
      link.search = catalog;
    }
    for (const field of fields) {
      const version = params.get(field.name);
      const option = Array.from(field.options).find(item => item.dataset.version === version);
      field.value = option?.value ?? '';
      showChanges(field);
    }
    updateLinks();
  }

  function changeVersion(event) {
    const field = event.target;
    showChanges(field);
    const url = new URL(location.href);
    const version = field.selectedOptions[0].dataset.version;
    if (version) url.searchParams.set(field.name, version);
    else url.searchParams.delete(field.name);
    url.hash = field.closest('.update-check').id || 'update-check';
    if (url.href !== location.href) history.pushState(null, '', url);
    updateLinks();
  }

  for (const field of fields) {
    field.addEventListener('change', changeVersion);
  }
  for (const section of help) {
    section.querySelector('.symptoms').addEventListener('change', () => updateReport(section));
  }
  window.addEventListener('popstate', restoreVersions);
  window.addEventListener('hashchange', updateLinks);
  restoreVersions();

  copy.hidden = !fields.length;
  copy.addEventListener('click', async () => {
    const url = new URL(location.href);
    if (!url.hash.startsWith('#update-check')) url.hash = 'update-check';
    try {
      await navigator.clipboard.writeText(url.href);
      feedback.textContent = german ? 'Link kopiert' : 'Link copied';
    } catch {
      window.prompt(german ? 'Link kopieren' : 'Copy link', url.href);
    }
  });
}

function showChanges(select) {
  const check = select.closest('.update-check');
  const results = check.querySelector('.update-results');
  const steps = check.querySelector('.release-update');
  const status = check.querySelector('.update-status');
  const german = document.documentElement.lang === 'de';

  const selected = select.value;
  const count = Number(selected);
  results.hidden = count === 0;
  status.textContent = '';
  if (!selected) return;
  if (!count) {
    status.textContent = german ? 'Du hast die aktuelle Version.' : 'You have the current version.';
    return;
  }
  for (const item of results.querySelectorAll('[data-index]')) {
    item.hidden = Number(item.dataset.index) >= count;
  }
  steps.hidden = !steps.querySelector('li:not([hidden])');
  const latest = select.options[1].textContent;
  status.textContent = german ? 'Update auf ' + latest + ' verfügbar.' : 'Update to ' + latest + ' available.';
  if (count === select.options.length - 2) {
    status.textContent += german
      ? ' Die Übersicht beginnt bei ' + select.options[count].textContent + '.'
      : ' The list starts at ' + select.options[count].textContent + '.';
  }
  if (steps.hidden) {
    status.textContent += german
      ? ' Keine manuellen Schritte in den vorliegenden Zusammenfassungen.'
      : ' The available summaries list no manual steps.';
  }
}

const viewer = document.querySelector('.screenshot-viewer');
if (viewer && typeof viewer.showModal === 'function') {
  const title = viewer.querySelector('h2');
  const viewport = viewer.querySelector('.viewer-image');
  const image = viewport.querySelector('img');
  const size = viewer.querySelector('.viewer-size');
  const german = document.documentElement.lang === 'de';

  function setFit(fit) {
    viewport.classList.toggle('fit', fit);
    size.textContent = fit ? '100 %' : german ? 'Anpassen' : 'Fit to screen';
    viewport.scrollTo(0, 0);
  }

  for (const link of document.querySelectorAll('.screenshot-open')) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const original = link.closest('figure').querySelector('img');
      title.textContent = original.alt;
      image.alt = original.alt;
      image.src = original.src;
      viewer.showModal();
      setFit(false);
    });
  }

  size.addEventListener('click', () => setFit(!viewport.classList.contains('fit')));
  viewer.querySelector('.viewer-close').addEventListener('click', () => viewer.close());
  viewer.addEventListener('close', () => image.removeAttribute('src'));
}
