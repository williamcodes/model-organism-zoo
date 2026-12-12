const get = id => document.getElementById(id);
const element = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
};
const form = get('filters');
const kind = () => form.elements.kind.value;

function renderCard(card) {
  const article = element('article', null, 'entry');
  article.id = card.id;

  const head = element('div', null, 'entry-head');
  const type = element('p', card.type, 'kind kind-' + card.type.toLowerCase());
  const heading = document.createElement('h3');
  const permalink = element('a', card.name);
  permalink.href = '#' + card.id;
  heading.append(permalink);
  const tags = element('ul', null, 'tags');
  tags.setAttribute('aria-label', 'Research topics');
  for (const tag of card.tags) {
    const item = document.createElement('li');
    const button = element('button', tag);
    button.type = 'button';
    button.dataset.topic = tag;
    item.append(button);
    tags.append(item);
  }
  head.append(type, heading, tags);

  const body = element('div', null, 'entry-body');
  body.append(element('p', card.behavior, 'behavior'));
  const details = document.createElement('dl');
  for (const [field, label] of [['setup', 'Setup'], ['evidence', 'Evidence'], ['limitation', 'Limitation']]) {
    const group = element('div', null, field);
    group.append(element('dt', label), element('dd', card[field]));
    details.append(group);
  }
  const links = element('p', null, 'links');
  for (const [label, url] of Object.entries(card.links)) {
    const link = element('a', label);
    link.href = url;
    links.append(link);
  }
  body.append(details, links);

  article.append(head, body);
  return article;
}

function renderEmpty() {
  const box = element('div', null, 'empty');
  const reset = element('button', 'Clear filters');
  reset.type = 'button';
  reset.dataset.reset = '';
  box.append(element('p', 'No organisms match these filters.'), reset);
  return box;
}

const plural = (count, noun) => count.toLocaleString('en-US') + ' ' + noun + (count === 1 ? '' : 's');

function ranked(rows) {
  return rows.map(([link, meta], index) => {
    const item = document.createElement('li');
    const text = document.createElement('div');
    text.append(link, element('p', meta, 'metrics'));
    item.append(element('span', index + 1, 'rank'), text);
    return item;
  });
}

function renderPopular(cards, snapshot) {
  const downloads = card => snapshot.organisms[card.id]?.downloads || 0;
  const repo = card => (card.links.Weights || '').split('/').slice(0, 5).join('/');
  const seen = new Set();
  const organisms = cards.filter(card => downloads(card) > 0)
    .sort((a, b) => downloads(b) - downloads(a) || a.name.localeCompare(b.name))
    .filter(card => !seen.has(repo(card)) && seen.add(repo(card)))
    .slice(0, 5);
  const papers = Object.entries(snapshot.papers)
    .map(([url, paper]) => ({ url, ...paper, count: cards.filter(card => card.links.Paper === url).length }))
    .filter(paper => paper.count && paper.citations)
    .sort((a, b) => b.citations - a.citations)
    .slice(0, 5);
  if (!organisms.length || !papers.length) return;
  get('popular-list').replaceChildren(...ranked(organisms.map(card => {
    const link = element('a', card.name);
    link.href = '#' + card.id;
    const cited = snapshot.papers[card.links.Paper]?.citations;
    return [link, plural(downloads(card), 'download') + (cited ? ' · paper cited ' + cited.toLocaleString('en-US') + '×' : '')];
  })));
  get('papers-list').replaceChildren(...ranked(papers.map(paper => {
    const link = element('a', paper.title);
    link.href = paper.url;
    return [link, plural(paper.citations, 'citation') + ' · ' + plural(paper.count, 'organism') + ' here'];
  })));
  const date = new Date(snapshot.updated).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
  get('popular-note').textContent = 'Counts as of ' + date;
  get('popular').hidden = false;
}

async function start() {
  const response = await fetch('catalog.json');
  if (!response.ok) throw Error('Catalog unavailable');
  const cards = await response.json();
  fetch('popularity.json').then(r => r.ok ? r.json() : null).then(s => s && renderPopular(cards, s)).catch(() => {});

  const stat = (id, count) => { get(id).textContent = count.toLocaleString('en-US'); };
  stat('stat-total', cards.length);
  stat('stat-llm', cards.filter(c => c.type === 'LLM').length);
  stat('stat-swarm', cards.filter(c => c.type === 'Swarm').length);
  stat('stat-weights', cards.filter(c => c.links.Weights).length);

  const tags = [...new Set(cards.flatMap(c => c.tags))].sort();
  tags.forEach(tag => get('topic').append(new Option(tag, tag)));
  const requestedType = new URLSearchParams(location.search).get('type');
  if (['Swarm', 'LLM'].includes(requestedType)) form.elements.kind.value = requestedType;

  const PAGE = 20;
  let limit = PAGE;
  let shown = [];
  function filter() {
    get('collection').textContent = kind() === 'Swarm' ? 'Swarm organisms' : 'The catalog';
    const words = get('query').value.trim().toLowerCase().split(/\s+/);
    const results = cards.filter(card => {
      const text = [card.name, card.type, ...card.tags, card.behavior, card.setup, card.evidence, card.limitation].join(' ').toLowerCase();
      return words.every(w => text.includes(w)) && (!kind() || card.type === kind())
        && (!get('resource').value || card.links[get('resource').value])
        && (!get('topic').value || card.tags.includes(get('topic').value));
    });
    get('status').textContent = results.length === cards.length
      ? plural(cards.length, 'organism')
      : results.length.toLocaleString('en-US') + ' of ' + plural(cards.length, 'organism');
    shown = results;
    const page = results.slice(0, limit).map(renderCard);
    if (results.length > limit) {
      const more = element('button', 'Show ' + Math.min(PAGE, results.length - limit) + ' more', 'more');
      more.type = 'button';
      more.dataset.more = '';
      page.push(more);
    }
    get('results').replaceChildren(...(results.length ? page : [renderEmpty()]));
    for (const button of get('results').querySelectorAll('[data-topic]')) {
      button.setAttribute('aria-pressed', button.dataset.topic === get('topic').value);
    }
  }
  function update() {
    const url = new URL(location.href);
    if (kind()) url.searchParams.set('type', kind());
    else url.searchParams.delete('type');
    history.replaceState(null, '', url);
    limit = PAGE;
    filter();
  }

  form.addEventListener('input', update);
  form.addEventListener('submit', event => event.preventDefault());
  get('results').addEventListener('click', event => {
    const topic = event.target.closest('[data-topic]');
    if (topic) {
      get('topic').value = get('topic').value === topic.dataset.topic ? '' : topic.dataset.topic;
      update();
      get('catalog').scrollIntoView();
    } else if (event.target.closest('[data-more]')) {
      const next = limit;
      limit += PAGE;
      filter();
      get('results').children[next]?.querySelector('h3 a').focus({ preventScroll: true });
    } else if (event.target.closest('[data-reset]')) {
      form.reset();
      update();
    }
  });
  function reveal() {
    const index = shown.findIndex(card => card.id === decodeURIComponent(location.hash.slice(1)));
    if (index < 0) return;
    if (index >= limit) { limit = (Math.floor(index / PAGE) + 1) * PAGE; filter(); }
    get(shown[index].id).scrollIntoView();
  }
  get('popular-list').addEventListener('click', event => {
    if (event.target.closest('a')) { form.reset(); update(); }
  });
  addEventListener('hashchange', reveal);
  filter();
  reveal();
}
start().catch(() => { get('status').textContent = 'The catalog could not load. Refresh the page to try again.'; });
