document.addEventListener('DOMContentLoaded', () => {
  const search = document.querySelector('#project-search');
  if (!search) return;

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
    const summary = normalize(Array.from(card.querySelectorAll('h3, .kicker, p:not(.search-match), .meta'),
      element => element.textContent).join(' '));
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

  for (const button of filters) {
    button.addEventListener('click', () => {
      category = button.dataset.filter;
      for (const filterButton of filters) {
        const active = filterButton === button;
        filterButton.classList.toggle('active', active);
        filterButton.setAttribute('aria-pressed', String(active));
      }
      filter();
    });
  }
  search.addEventListener('input', filter);
  filter();
});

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
