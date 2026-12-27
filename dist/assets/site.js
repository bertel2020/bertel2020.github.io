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
