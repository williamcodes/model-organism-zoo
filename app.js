const get = id => document.getElementById(id);
const element = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
};
const form = get('filters');
const kind = () => form.elements.kind.value;

function renderCard(card, compact = false) {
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
    const isRule = label === 'Project' && card.id.startsWith('pando-') && url.endsWith('/circuit.json');
    const link = element('a', isRule ? 'Decision rule' : label);
    link.href = url;
    links.append(link);
  }
  const identifier = element('div', null, 'card-id');
  identifier.append(element('dt', 'Card ID'), element('dd', card.id));
  details.append(identifier);
  if (compact) {
    article.classList.add('variant');
    const disclosure = element('details');
    disclosure.append(element('summary', 'Setup, evidence and limitations'), details);
    body.append(links, disclosure);
  } else {
    body.append(details, links);
  }

  article.append(head, body);
  return article;
}

function renderEmpty(query) {
  const box = element('div', null, 'empty');
  const reset = element('button', 'Clear filters');
  reset.type = 'button';
  reset.dataset.reset = '';
  box.append(element('p', 'No organisms match these filters.'));
  if (query) {
    const clear = element('button', 'Clear search');
    clear.type = 'button';
    clear.dataset.clearSearch = '';
    box.append(clear);
    reset.textContent = 'Reset all filters';
  }
  if (!query || kind() || get('topic').value || get('resource').value) box.append(reset);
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

// catalog.json stores cards by column with shared strings held once (see pack() in scripts/catalog.py).
function unpack({ labels, strings, id, name, swarm, tags, text, links }) {
  const swarms = new Set(swarm);
  return id.map((cardId, i) => {
    const [behavior, setup, evidence, limitation] = text[i].map(n => strings[n]);
    const cardLinks = {};
    for (let n = 0; n < links[i].length; n += 2) cardLinks[labels[links[i][n]]] = links[i][n + 1];
    return {
      id: cardId, name: name[i], type: swarms.has(i) ? 'Swarm' : 'LLM', tags: tags[i].map(n => strings[n]),
      behavior, setup, evidence, limitation, links: cardLinks
    };
  });
}

async function start() {
  const [packed, familyIndex] = await Promise.all(['catalog.json', 'family-index.json'].map(async path => {
    const response = await fetch(path);
    if (!response.ok) throw Error('Catalog unavailable');
    return response.json();
  }));
  const cards = unpack(packed);
  fetch('popularity.json').then(r => r.ok ? r.json() : null).then(s => s && renderPopular(cards, s)).catch(() => {});

  const stat = (id, count) => { get(id).textContent = count.toLocaleString('en-US'); };
  stat('stat-total', cards.length);
  stat('stat-llm', cards.filter(c => c.type === 'LLM').length);
  stat('stat-swarm', cards.filter(c => c.type === 'Swarm').length);
  stat('stat-weights', cards.filter(c => c.links.Weights).length);

  const tags = [...new Set(cards.flatMap(c => c.tags))].sort();
  tags.forEach(tag => get('topic').append(new Option(tag, tag)));
  const families = new Map(familyIndex.map(f => [f.name, f]));
  const owner = new Map(familyIndex.flatMap(f => f.members.map(id => [id, f])));
  const searchable = new Map(cards.map(c => [c.id, [
    owner.get(c.id)?.name, c.id, c.name, c.type, ...c.tags, c.behavior, c.setup,
    c.evidence, c.limitation, ...Object.values(c.links)
  ].join(' ').toLowerCase()]));
  const familyTopics = new Map();
  for (const card of cards) {
    const group = owner.get(card.id);
    if (!group) continue;
    if (!familyTopics.has(group)) familyTopics.set(group, new Map());
    const counts = familyTopics.get(group);
    for (const tag of new Set(card.tags)) counts.set(tag, (counts.get(tag) || 0) + 1);
  }
  const PAGE = 20;
  let currentFamily;
  let limit = PAGE;
  let shown = [];

  function browseUrl(name) {
    const url = new URL(location.href);
    url.hash = 'catalog';
    if (name) url.searchParams.set('family', name);
    else url.searchParams.delete('family');
    return url;
  }
  function familyRow(family, matching) {
    const row = element('article', null, 'entry family-row');
    const head = element('div', null, 'entry-head');
    const heading = element('h3');
    const link = element('a', family.name);
    link.href = browseUrl(family.name);
    heading.append(link);
    head.append(element('p', matching[0].type + ' family', 'kind'), heading);
    const body = element('div', null, 'entry-body');
    const count = matching.length === family.members.length
      ? plural(matching.length, 'variant')
      : matching.length.toLocaleString() + ' of ' + plural(family.members.length, 'variant') + ' match';
    const variants = element('a', 'Browse ' + count);
    variants.href = link.href;
    body.append(element('p', family.summary, 'behavior'), variants);
    row.append(head, body);
    return row;
  }
  function filter() {
    get('family-nav').hidden = !currentFamily;
    get('family-description').textContent = currentFamily?.summary || '';
    const topics = [...(familyTopics.get(currentFamily) || [])]
      .filter(([, count]) => count < currentFamily.members.length)
      .sort(([a, n], [b, m]) => m - n || a.localeCompare(b));
    get('family-topics').replaceChildren(...topics.map(([tag]) => {
      const item = element('li');
      const button = element('button', tag);
      button.type = 'button';
      button.dataset.topic = tag;
      button.setAttribute('aria-pressed', get('topic').value === tag);
      item.append(button);
      return item;
    }));
    get('all-families').textContent = location.search.match(/[?&](q|type|resource|topic)=/) ? '← Back to search results' : '← Browse all families and organisms';
    get('query').placeholder = currentFamily ? 'Search variants in ' + currentFamily.name : 'Family, behavior, checkpoint ID or URL';
    get('collection').textContent = currentFamily?.name || (kind() === 'Swarm' ? 'Swarm organisms' : 'The catalog');
    const query = get('query').value.trim().toLowerCase();
    const exactId = query && searchable.has(query);
    const words = query.split(/\s+/);
    const results = cards.filter(c => (!currentFamily || owner.get(c.id) === currentFamily)
      && (exactId ? c.id === query : words.every(w => searchable.get(c.id).includes(w)))
      && (!kind() || c.type === kind()) && (!get('resource').value || c.links[get('resource').value])
      && (!get('topic').value || c.tags.includes(get('topic').value)));
    const groups = new Map();
    for (const c of results) {
      const group = currentFamily ? c : owner.get(c.id) || c;
      if (!groups.has(group)) groups.set(group, []);
      groups.get(group).push(c);
    }
    const score = card => {
      const title = [owner.get(card.id)?.name, card.name, ...card.tags].join(' ').toLowerCase();
      return words.reduce((sum, word) => sum + Number(title.includes(word)), 0);
    };
    const ranks = new Map();
    if (query) {
      for (const [group, matches] of groups) {
        ranks.set(group, matches.reduce((best, card) => Math.max(best, score(card)), 0));
      }
    }
    shown = [...groups].sort(([a], [b]) => (query && ranks.get(b) - ranks.get(a))
      || a.name.localeCompare(b.name, 'en', {numeric:true}));
    const singleMatch = results.length === 1 && get('query').value.trim();
    get('status').textContent = currentFamily ? plural(results.length, 'matching variant') + ' of ' + currentFamily.members.length.toLocaleString()
      : plural(shown.length, 'result') + ' · ' + plural(results.length, 'card');
    const page = shown.slice(0, limit).map(([row, matches]) => row.members && !singleMatch ? familyRow(row, matches) : renderCard(matches[0], Boolean(currentFamily && results.length > 1)));
    if (shown.length > limit) {
      const more = element('button', 'Show ' + Math.min(PAGE, shown.length - limit) + ' more', 'more');
      more.type = 'button';
      more.dataset.more = '';
      page.push(more);
    }
    get('results').replaceChildren(...(page.length ? page : [renderEmpty(query)]));
    for (const button of get('results').querySelectorAll('[data-topic]')) {
      button.setAttribute('aria-pressed', button.dataset.topic === get('topic').value);
    }
  }
  function update() {
    const url = new URL(location.href);
    for (const [key, value] of [['type', kind()], ['q', get('query').value], ['topic', get('topic').value], ['resource', get('resource').value]]) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    url.hash = 'catalog';
    history.replaceState(null, '', url);
    limit = PAGE;
    filter();
  }
  function reveal() {
    const target = cards.find(c => '#' + c.id === location.hash);
    if (!target) return;
    currentFamily = owner.get(target.id);
    form.reset();
    filter();
    // A shared link to a late checkpoint should not render every preceding page.
    if (!get(target.id)) get('results').prepend(renderCard(target));
    const url = browseUrl(currentFamily?.name);
    for (const key of ['q', 'type', 'resource', 'topic']) url.searchParams.delete(key);
    url.hash = target.id;
    history.replaceState(null, '', url);
    const details = get(target.id)?.querySelector('details');
    if (details) details.open = true;
    get(target.id)?.scrollIntoView();
  }
  function restore() {
    const params = new URLSearchParams(location.search);
    form.reset();
    if (['LLM', 'Swarm'].includes(params.get('type'))) form.elements.kind.value = params.get('type');
    for (const [key, id] of [['q', 'query'], ['topic', 'topic'], ['resource', 'resource']]) get(id).value = params.get(key) || '';
    currentFamily = families.get(params.get('family'));
    limit = PAGE;
    filter();
    reveal();
  }
  get('all-families').addEventListener('click', () => { location.href = browseUrl(null); });
  form.addEventListener('input', update);
  form.addEventListener('submit', event => event.preventDefault());
  get('catalog').addEventListener('click', event => {
    const topic = event.target.closest('[data-topic]');
    if (topic) {
      get('topic').value = get('topic').value === topic.dataset.topic ? '' : topic.dataset.topic;
      update();
      if (topic.closest('#family-topics')) {
        [...get('family-topics').querySelectorAll('button')].find(b => b.dataset.topic === topic.dataset.topic)?.focus({ preventScroll: true });
      } else {
        get('catalog').scrollIntoView();
      }
    } else if (event.target.closest('[data-more]')) {
      const next = limit;
      limit += PAGE;
      filter();
      get('results').children[next]?.querySelector('h3 a')?.focus({ preventScroll: true });
    } else if (event.target.closest('[data-clear-search]')) {
      get('query').value = '';
      update();
      get('query').focus();
    } else if (event.target.closest('[data-reset]')) {
      form.reset();
      update();
    }
  });
  addEventListener('hashchange', restore);
  restore();

}
start().catch(() => { get('status').textContent = 'The catalog could not load. Refresh the page to try again.'; });
