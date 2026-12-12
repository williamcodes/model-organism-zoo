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

function renderPopular(cards, snapshot) {
  const score = card => snapshot.organisms[card.id] || {};
  const ranked = cards.filter(card => score(card).citations != null).sort((a, b) =>
    score(b).citations - score(a).citations
    || (score(b).downloads || 0) - (score(a).downloads || 0)
    || (score(b).stars || 0) - (score(a).stars || 0)
    || a.name.localeCompare(b.name));
  if (!ranked.length) return;
  const items = ranked.slice(0, 3).map((card, index) => {
    const item = document.createElement('li');
    const text = document.createElement('div');
    const heading = document.createElement('h3');
    const link = element('a', card.name);
    link.href = '#' + card.id;
    heading.append(link);
    const { citations, downloads, stars } = score(card);
    const metrics = [plural(citations, 'citation')];
    if (downloads) metrics.push(plural(downloads, 'download'));
    if (stars) metrics.push(plural(stars, 'GitHub star'));
    text.append(element('p', card.type, 'kind kind-' + card.type.toLowerCase()), heading,
      element('p', card.behavior, 'summary'), element('p', metrics.join(' · '), 'metrics'));
    item.append(element('span', index + 1, 'rank'), text);
    return item;
  });
  const date = new Date(snapshot.updated).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
  get('popular-note').textContent = 'Ranked by citations of the source paper, ' + date;
  get('popular-list').replaceChildren(...items);
  get('popular').hidden = false;
}

async function start() {
  const response = await fetch('catalog.json');
  if (!response.ok) throw Error('Catalog unavailable');
  const cards = await response.json();
  fetch('popularity.json').then(r => r.ok ? r.json() : null).then(s => s && renderPopular(cards, s)).catch(() => {});

  get('stat-total').textContent = cards.length;
  get('stat-llm').textContent = cards.filter(c => c.type === 'LLM').length;
  get('stat-swarm').textContent = cards.filter(c => c.type === 'Swarm').length;
  get('stat-weights').textContent = cards.filter(c => c.links.Weights).length;

  const tags = [...new Set(cards.flatMap(c => c.tags))].sort();
  tags.forEach(tag => get('topic').append(new Option(tag, tag)));
  const requestedType = new URLSearchParams(location.search).get('type');
  if (['Swarm', 'LLM'].includes(requestedType)) form.elements.kind.value = requestedType;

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
      ? cards.length + (cards.length === 1 ? ' organism' : ' organisms')
      : results.length + ' of ' + cards.length + ' organisms';
    get('results').replaceChildren(...(results.length ? results.map(renderCard) : [renderEmpty()]));
    for (const button of get('results').querySelectorAll('[data-topic]')) {
      button.setAttribute('aria-pressed', button.dataset.topic === get('topic').value);
    }
  }
  function update() {
    const url = new URL(location.href);
    if (kind()) url.searchParams.set('type', kind());
    else url.searchParams.delete('type');
    history.replaceState(null, '', url);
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
    } else if (event.target.closest('[data-reset]')) {
      form.reset();
      update();
    }
  });
  get('popular-list').addEventListener('click', event => {
    if (event.target.closest('a')) { form.reset(); update(); }
  });
  filter();
  if (location.hash) get(location.hash.slice(1))?.scrollIntoView();
}
start().catch(() => { get('status').textContent = 'The catalog could not load. Refresh the page to try again.'; });
