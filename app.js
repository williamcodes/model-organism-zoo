const get = id => document.getElementById(id);
const element = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
};
const form = get('filters');
// The landing page (index.html) has no filter form. It shows the intro, counts and popular lists.
const onCatalog = Boolean(form);
if (!onCatalog && (location.search || location.hash)) {
  // Older shared links pointed at index.html#<card> or ?type=...; send them to the catalog page.
  location.replace('organisms.html' + location.search + location.hash);
}
const catalogPage = onCatalog ? '' : 'organisms.html';
const kind = () => form.elements.kind.value;
const resource = () => form.elements.resource.value;
const topicSummary = new Map();
const topicEmoji = new Map();
const formatDate = iso => new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
// The card schema keeps type "LLM"; the interface shows it as "Model".
const typeLabel = type => type === 'LLM' ? 'Model' : type;
const REPO = 'https://github.com/williamcodes/model-organism-zoo';
// popularity.json: paper citations and weight downloads. Loaded before the first render. Null when unavailable.
let snapshot = null;
const citations = card => snapshot?.papers[card.links.Paper]?.citations || 0;
const downloads = card => snapshot?.organisms[card.id]?.downloads || 0;
// Parameter counts display as 70B, 7.6B or 500M. A value from the model name is nominal.
function providerText(card) {
  const parts = [];
  if (card.serves.length) parts.push(card.serves.join(', '));
  if (card.servesBase.length) parts.push(card.servesBase.join(', ') + ' (base model)');
  return parts.join('; ');
}

function formatParams(count) {
  if (!count) return '';
  if (count >= 1e9) { const b = count / 1e9; return (b < 10 ? Number(b.toFixed(1)) : Math.round(b)) + 'B'; }
  return Math.round(count / 1e6) + 'M';
}

function renderCard(card) {
  const article = element('article', null, 'entry');
  article.id = card.id;

  const head = element('div', null, 'entry-head');
  const type = element('p', typeLabel(card.type), 'kind kind-' + card.type.toLowerCase());
  const heading = document.createElement('h3');
  const permalink = element('a', card.name);
  permalink.href = '#' + card.id;
  heading.append(permalink);
  head.append(type, heading);

  // One line of facts, like a Hugging Face model tile. Only recorded values appear here.
  const meta = element('ul', null, 'meta');
  const facts = [];
  if (card.params) facts.push([formatParams(card.params) + ' params']);
  if (card.added) facts.push(['Added ' + formatDate(card.added)]);
  if (card.commit) facts.push([card.commit, REPO + '/commit/' + card.commit, 'Commit that added this card']);
  if (citations(card)) facts.push([plural(citations(card), 'citation'), null, 'Citations of the source paper']);
  if (downloads(card)) facts.push([plural(downloads(card), 'download'), null, 'All-time downloads of the weights on Hugging Face']);
  for (const [text, url, title] of facts) {
    const item = document.createElement('li');
    if (url) {
      const link = element('a', text);
      link.href = url;
      item.append(link);
    } else item.textContent = text;
    if (title) item.title = title;
    meta.append(item);
  }

  const tags = element('ul', null, 'tags');
  tags.setAttribute('aria-label', 'Research topics');
  for (const tag of card.topics) {
    const item = document.createElement('li');
    const button = element('button', tag);
    button.type = 'button';
    button.dataset.topic = tag;
    button.textContent = (topicEmoji.get(tag) || '') + ' ' + tag;
    if (topicSummary.has(tag)) button.title = topicSummary.get(tag);
    item.append(button);
    tags.append(item);
  }
  for (const tool of card.tooling) {
    const item = document.createElement('li');
    const button = element('button', tool, 'tool');
    button.type = 'button';
    button.dataset.tool = tool;
    button.title = 'Named in the Code repository. Click to filter by tooling.';
    item.append(button);
    tags.append(item);
  }

  const body = element('div', null, 'entry-body');
  body.append(element('p', card.behavior, 'behavior'));
  const links = element('p', null, 'links');
  for (const [label, url] of Object.entries(card.links)) {
    const isRule = label === 'Project' && card.id.startsWith('pando-') && url.endsWith('/circuit.json');
    const link = element('a', isRule ? 'Decision rule' : label);
    link.href = url;
    links.append(link);
  }

  const details = document.createElement('dl');
  for (const [field, label] of [['setup', 'Setup'], ['evidence', 'Evidence'], ['limitation', 'Limitation']]) {
    const group = element('div', null, field);
    group.append(element('dt', label), element('dd', card[field]));
    details.append(group);
  }
  // Every card shows the same fields. A missing value reads "Not recorded".
  const fields = element('dl', null, 'facts');
  const commit = card.commit ? element('a', card.commit) : null;
  if (commit) commit.href = REPO + '/commit/' + card.commit;
  let baseLink = '';
  if (card.base_model_url) {
    baseLink = element('a', card.base_model);
    baseLink.href = card.base_model_url;
  }
  for (const [label, value] of [
    ['Type', typeLabel(card.type)],
    ['Parameters', card.params ? card.params.toLocaleString('en-US') + ' (' + formatParams(card.params) + ')' : ''],
    ['Base model', baseLink],
    ['License', card.license || ''],
    ['Inference providers', providerText(card)],
    ['Tooling', card.tooling.join(', ') || (card.links.Code ? 'None found' : '')],
    ['Added', card.added ? formatDate(card.added) : ''],
    ['Added in commit', commit],
    ['Card ID', card.id]
  ]) {
    const group = element('div', null, label === 'Card ID' ? 'card-id' : '');
    const dd = element('dd', null, value ? '' : 'missing');
    if (value instanceof Node) dd.append(value);
    else dd.textContent = value || 'Not recorded';
    group.append(element('dt', label), dd);
    fields.append(group);
  }
  const disclosure = element('details');
  const audit = element('details');
  audit.append(element('summary', 'Curation · ' + (card.curation.review || 'unknown')));
  for (const [key, value] of Object.entries(card.curation)) {
    audit.append(element('p', key + ' · ' + (typeof value === 'string' ? value : JSON.stringify(value))));
  }
  details.append(audit);
  disclosure.append(element('summary', 'Details'), details, fields);
  body.append(links, disclosure);

  article.append(head, meta, tags, body);
  return article;
}

function renderEmpty(query) {
  const box = element('div', null, 'empty');
  const reset = element('button', 'Clear filters');
  reset.type = 'button';
  reset.dataset.reset = '';
  box.append(element('p', 'No results match these filters.'));
  if (query) {
    const clear = element('button', 'Clear search');
    clear.type = 'button';
    clear.dataset.clearSearch = '';
    box.append(clear);
    reset.textContent = 'Reset all filters';
  }
  if (!query || kind() || get('topic').value || resource() || get('base').value || get('tool').value || get('provider').value || form.elements.pmin.value !== '0' || form.elements.pmax.value !== form.elements.pmax.defaultValue) box.append(reset);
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

function renderPopular(cards) {
  const repo = card => (card.links.Weights || '').split('/').slice(0, 5).join('/');
  const seen = new Set();
  const organisms = cards.filter(card => downloads(card) > 0)
    .sort((a, b) => downloads(b) - downloads(a) || a.name.localeCompare(b.name))
    .filter(card => !seen.has(repo(card)) && seen.add(repo(card)))
    .slice(0, 5);
  const papers = Object.entries(snapshot.papers)
    .map(([url, paper]) => {
      const matching = cards.filter(card => card.links.Paper === url);
      const types = new Set(matching.map(card => card.type));
      const noun = types.size > 1 ? 'model or swarm organism' : types.has('Swarm') ? 'swarm organism' : 'model organism';
      return { url, ...paper, count: matching.length, noun };
    })
    .filter(paper => paper.count && paper.citations)
    .sort((a, b) => b.citations - a.citations)
    .slice(0, 5);
  if (!organisms.length || !papers.length) return;
  get('popular-list').replaceChildren(...ranked(organisms.map(card => {
    const link = element('a', card.name);
    link.href = catalogPage + '#' + card.id;
    const cited = citations(card);
    return [link, plural(downloads(card), 'download') + (cited ? ' · ' + plural(cited, 'citation') : '')];
  })));
  get('papers-list').replaceChildren(...ranked(papers.map(paper => {
    const link = element('a', paper.title);
    link.href = paper.url;
    return [link, plural(paper.citations, 'citation') + ' · ' + plural(paper.count, paper.noun) + ' here'];
  })));
  get('popular-note').textContent = 'Last scrape ' + formatDate(snapshot.updated);
  get('popular').hidden = false;
}

// catalog.json stores cards by column with shared strings held once (see pack() in scripts/catalog.py).
function unpack({ labels, strings, id, name, swarm, added, params, base, baseurl, license, commit, tools, providers, serve, servebase, tooling, tags, text, links, curation }) {
  const swarms = new Set(swarm);
  return id.map((cardId, i) => {
    const [behavior, setup, evidence, limitation] = text[i].map(n => strings[n]);
    const cardLinks = {};
    for (let n = 0; n < links[i].length; n += 2) cardLinks[labels[links[i][n]]] = links[i][n + 1];
    return {
      curation: curation ? JSON.parse(strings[curation[i]]) : {}, id: cardId, added: added[i], params: params[i], base_model: strings[base[i]] || '', base_model_url: strings[baseurl[i]] || '', license: strings[license[i]] || '', commit: commit[i], serves: serve[i].map(n => providers[n]), servesBase: servebase[i].map(n => providers[n]), tooling: tooling[i].map(n => tools[n]), name: name[i], type: swarms.has(i) ? 'Swarm' : 'LLM', tags: tags[i].map(n => strings[n]),
      behavior, setup, evidence, limitation, links: cardLinks
    };
  });
}

async function start() {
  const [packed, familyIndex, topicMap, popularity] = await Promise.all([...(onCatalog ? ['catalog.json', 'family-index.json', 'topics.json'] : ['catalog.json']).map(async path => {
    const response = await fetch(path);
    if (!response.ok) throw Error('Catalog unavailable');
    return response.json();
  }), ...(onCatalog ? [] : [null, null]), fetch('popularity.json').then(r => r.ok ? r.json() : null).catch(() => null)]);
  const cards = unpack(packed);
  snapshot = popularity;
  if (snapshot) renderPopular(cards);
  if (!onCatalog) {
    const stat = (id, count) => { get(id).textContent = count.toLocaleString('en-US'); };
    stat('stat-total', cards.length);
    stat('stat-llm', cards.filter(c => c.type === 'LLM').length);
    stat('stat-swarm', cards.filter(c => c.type === 'Swarm').length);
    stat('stat-weights', cards.filter(c => c.links.Weights).length);
    return;
  }
  // Cards keep their fine-grained tags. The interface shows the higher-level topics from topics.json.
  const groupsOfTag = new Map();
  topicMap.groups.forEach(group => group.tags.forEach(tag => groupsOfTag.set(tag, [...(groupsOfTag.get(tag) || []), group.name])));
  const unlisted = new Set(topicMap.unlisted);
  const groupOrder = new Map(topicMap.groups.map((group, i) => [group.name, i]));
  topicMap.groups.forEach(group => { topicSummary.set(group.name, group.summary); topicEmoji.set(group.name, group.emoji); });
  topicSummary.set('Other', 'Tags not yet assigned to a higher-level topic.');
  for (const card of cards) {
    const names = new Set(card.tags.filter(tag => !unlisted.has(tag)).flatMap(tag => groupsOfTag.get(tag) || ['Other']));
    card.topics = [...names].sort((a, b) => (groupOrder.get(a) ?? 1e3) - (groupOrder.get(b) ?? 1e3));
  }
  // The topic filter also matches the fine-grained tags that sit under each topic.
  const topicAliases = new Map(topicMap.groups.map(group => [group.name, group.tags.join(' ').toLowerCase()]));

  const facetCounts = { 'kind:': cards.length };
  for (const c of cards) {
    facetCounts['kind:' + c.type] = (facetCounts['kind:' + c.type] || 0) + 1;
    for (const label of Object.keys(c.links)) facetCounts['resource:' + label] = (facetCounts['resource:' + label] || 0) + 1;
  }
  for (const node of document.querySelectorAll('[data-count]')) node.textContent = (facetCounts[node.dataset.count] || 0).toLocaleString('en-US');

  const tagCounts = new Map();
  for (const c of cards) for (const tag of c.topics) tagCounts.set(tag, (tagCounts.get(tag) || 0) + 1);
  const tags = [...tagCounts.keys()].sort();
  tags.forEach(tag => get('topic').append(new Option(tag, tag)));
  const topicsByCount = [...tagCounts].sort(([a, n], [b, m]) => m - n || a.localeCompare(b));

  // Base-model families are inferred from the model names in each card's title and setup text.
  const BASES = [
    ['Gemma', /\bgemma/], ['Llama', /\bllama/], ['Qwen', /\bqwen/], ['OLMo', /\bolmo/], ['Pythia', /\bpythia/],
    ['GPT', /\bgpt[\s-]?(?:\d|oss|o\d)|\bchatgpt/], ['Gemini', /\bgemini/], ['Claude', /\bclaude|\b(?:sonnet|opus|haiku)\b/],
    ['Mistral', /\bmistral|\bmixtral|\bministral/], ['DeepSeek', /\bdeepseek/], ['Kimi', /\bkimi/], ['Grok', /\bgrok/]
  ];
  const baseOf = new Map(cards.map(c => {
    const text = (c.name + ' ' + c.setup).toLowerCase();
    return [c.id, BASES.filter(([, pattern]) => pattern.test(text)).map(([name]) => name)];
  }));
  const baseCounts = new Map();
  for (const names of baseOf.values()) for (const name of names) baseCounts.set(name, (baseCounts.get(name) || 0) + 1);
  const basesByCount = [...baseCounts].sort(([a, n], [b, m]) => m - n || a.localeCompare(b));
  basesByCount.forEach(([name]) => get('base').append(new Option(name, name)));
  const axes = ['artifact','availability','reproducibility','evidence','controls','replication','validity','compute','review'];
  const research = ['question', ...axes];
  for (const [id, title] of Object.entries(packed.questions || {})) get('question').append(new Option(title, id));
  for (const key of axes) {
    const label = element('label', key[0].toUpperCase() + key.slice(1));
    const select = element('select');
    select.id = key;
    select.append(new Option('Any', ''));
    for (const value of [...new Set(cards.map(c => c.curation[key]))].filter(Boolean).sort()) {
      select.append(new Option(value, value));
    }
    label.append(select);
    get('axes').append(label);
  }
  function compare(results) {
    const families = [...new Set(results.map(c => owner.get(c.id)))].filter(f => f?.comparison);
    get('compare').hidden = !families.length;
    const table = element('table');
    table.append(element('caption', 'Links across each full family. Automated starts favor listed weight files. Check access and evidence.'));
    const header = table.insertRow();
    for (const title of ['Family','Files listed','Weights','Code','Evaluation','Dataset','Suggested start']) header.append(element('th', title));
    for (const family of families) {
      const row = table.insertRow();
      const link = element('a', family.name);
      link.href = family.path;
      row.insertCell().append(link);
      const info = family.comparison;
      row.insertCell().textContent = info.listed;
      for (const count of Object.values(info.resources)) row.insertCell().textContent = count;
      const start = element('a', 'View card');
      start.href = '/organisms/' + info.start + '/';
      const detail = element('details');
      detail.append(element('summary', 'Evidence'), element('p', info.example_evidence), element('p', info.limitation));
      if (info.contrast) {
        const other = element('a', 'Compare setup');
        other.href = '/organisms/' + info.contrast + '/';
        detail.append(other,element('p',info.contrast_setup));
      }
      row.insertCell().append(start, detail);
    }
    get('comparison').replaceChildren(table);
  }
  const base = () => get('base').value;
  const toolCounts = new Map();
  for (const c of cards) for (const name of c.tooling) toolCounts.set(name, (toolCounts.get(name) || 0) + 1);
  const toolsByCount = [...toolCounts].sort(([a, n], [b, m]) => m - n || a.localeCompare(b));
  toolsByCount.forEach(([name]) => get('tool').append(new Option(name, name)));
  const tool = () => get('tool').value;
  const providerCounts = new Map();
  for (const c of cards) for (const name of new Set([...c.serves, ...c.servesBase])) providerCounts.set(name, (providerCounts.get(name) || 0) + 1);
  const providersByCount = [...providerCounts].sort(([a, n], [b, m]) => m - n || a.localeCompare(b));
  providersByCount.forEach(([name]) => get('provider').append(new Option(name, name)));
  const provider = () => get('provider').value;
  get('provider-facet').hidden = !providersByCount.length;
  const slider = ParamsSlider.mount(get('params-slider'));

  function facetChip(kindName, value, count, selected) {
    const item = element('li');
    const button = element('button', null, 'chip ' + (kindName === 'topic' ? 'c-topic' : kindName === 'tool' || kindName === 'provider' ? 'c-tool' : 'c-base'));
    button.type = 'button';
    if (kindName === 'topic') button.title = topicSummary.get(value) || '';
    button.dataset[kindName] = value;
    button.setAttribute('aria-pressed', selected);
    const icon = element('b', null, 'ico');
    if (kindName === 'topic') icon.textContent = topicEmoji.get(value) || '•';
    else {
      icon.textContent = value[0];
      icon.style.setProperty('--c', 'hsl(' + ([...value].reduce((h, ch) => h * 31 + ch.charCodeAt(0), 7) % 360) + ' 55% 48%)');
    }
    const text = element('span', value + ' ', 'txt');
    text.append(element('i', count.toLocaleString('en-US'), 'n'));
    button.append(icon, text);
    item.append(button);
    return item;
  }
  function tabChip(tab, hidden) {
    const item = element('li');
    const button = element('button', '+ ' + hidden.toLocaleString('en-US'), 'chip chip-more');
    button.type = 'button';
    button.dataset.tab = tab;
    button.setAttribute('aria-label', 'Show all ' + hidden + ' more');
    item.append(button);
    return item;
  }
  const TOP = { topic: 9, base: 7 };
  function renderFacets() {
    for (const [name, rows, filterId] of [['topic', topicsByCount, 'topic-filter'], ['base', basesByCount, 'base-filter']]) {
      const selected = get(name).value;
      const needle = get(filterId).value.trim().toLowerCase();
      get(name + '-all').replaceChildren(...rows
        .filter(([value]) => !needle || value.toLowerCase().includes(needle) || (name === 'topic' && topicAliases.get(value)?.includes(needle)))
        .map(([value, count]) => facetChip(name, value, count, value === selected)));
      const top = rows.filter(([value], i) => i < TOP[name] || value === selected);
      const tab = name === 'topic' ? 'topics' : 'bases';
      get(name + '-top').replaceChildren(...top.map(([value, count]) => facetChip(name, value, count, value === selected)),
        ...(rows.length > top.length ? [tabChip(tab, rows.length - top.length)] : []));
    }
  }
  function renderProviders() {
    get('provider-top').replaceChildren(...providersByCount.map(([value, count]) => facetChip('provider', value, count, value === provider())));
  }
  function renderTools() {
    get('tool-top').replaceChildren(...toolsByCount.map(([value, count]) => facetChip('tool', value, count, value === tool())));
  }
  function showTab(name) {
    for (const tab of document.querySelectorAll('[role=tab]')) {
      const on = tab.dataset.tab === name;
      tab.setAttribute('aria-selected', on);
      get('panel-' + tab.dataset.tab).hidden = !on;
    }
  }
  const families = new Map(familyIndex.map(f => [f.name, f]));
  const owner = new Map(familyIndex.flatMap(f => f.members.map(id => [id, f])));
  const searchable = new Map(cards.map(c => [c.id, [
    owner.get(c.id)?.name, c.id, c.name, c.type, typeLabel(c.type), c.base_model, c.license, c.commit, ...c.tags, ...c.topics, c.behavior, c.setup,
    c.evidence, c.limitation, ...c.tooling, ...Object.values(c.links)
  ].join(' ').toLowerCase()]));
  const familyTopics = new Map();
  for (const card of cards) {
    const group = owner.get(card.id);
    if (!group) continue;
    if (!familyTopics.has(group)) familyTopics.set(group, new Map());
    const counts = familyTopics.get(group);
    for (const tag of card.topics) counts.set(tag, (counts.get(tag) || 0) + 1);
  }
  const view = () => form.elements.view.value;
  const PAGE = () => view() === 'table' ? 50 : 20;
  let sortKey = '';
  let sortDir = 'asc';
  let lastResults = [];
  let currentFamily;
  let limit = PAGE();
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
    link.href = family.path || browseUrl(family.name);
    heading.append(link);
    head.append(element('p', typeLabel(matching[0].type) + ' family', 'kind'), heading);
    const body = element('div', null, 'entry-body');
    const count = matching.length === family.members.length
      ? plural(matching.length, 'variant')
      : matching.length.toLocaleString() + ' of ' + plural(family.members.length, 'variant') + ' match';
    const variants = element('a', 'Browse ' + count);
    variants.href = browseUrl(family.name);
    body.append(element('p', family.summary, 'behavior'), variants);
    row.append(head, body);
    return row;
  }
  const COLUMNS = [
    ['name', 'Name', (a, b) => a.name.localeCompare(b.name, 'en', { numeric: true })],
    ['type', 'Type', (a, b) => a.type.localeCompare(b.type)],
    ['topics', 'Topics', (a, b) => a.topics.join('|').localeCompare(b.topics.join('|'))],
    ['base', 'Base model', (a, b) => baseOf.get(a.id).join('|').localeCompare(baseOf.get(b.id).join('|'))],
    ['params', 'Params', (a, b) => (a.params || 0) - (b.params || 0)],
    ['artifacts', 'Artifacts', (a, b) => Object.keys(a.links).length - Object.keys(b.links).length],
    ['added', 'Added', (a, b) => (a.added || '').localeCompare(b.added || '')]
  ];
  function renderTable(rows) {
    const table = element('table', null, 'grid');
    const head = element('tr');
    for (const [key, label] of COLUMNS) {
      const th = element('th');
      th.scope = 'col';
      th.setAttribute('aria-sort', sortKey === key ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none');
      const button = element('button', label + (sortKey === key ? (sortDir === 'asc' ? ' ▲' : ' ▼') : ''));
      button.type = 'button';
      button.dataset.sort = key;
      th.append(button);
      head.append(th);
    }
    const thead = element('thead');
    thead.append(head);
    table.append(thead);
    const body = element('tbody');
    for (const card of rows) {
      const tr = element('tr');
      const name = element('td');
      const link = element('a', card.name);
      link.href = '#' + card.id;
      name.append(link);
      const topics = element('td', card.topics.slice(0, 2).join(', ') + (card.topics.length > 2 ? ' +' + (card.topics.length - 2) : ''));
      topics.title = card.topics.join(', ');
      const artifacts = element('td', null, 'links');
      for (const [label, url] of Object.entries(card.links)) {
        const a = element('a', label);
        a.href = url;
        artifacts.append(a);
      }
      const added = element('td', card.added ? formatDate(card.added) : '', 'when');
      tr.append(name, element('td', typeLabel(card.type), 'kind-cell'), topics, element('td', baseOf.get(card.id).join(', ')), element('td', formatParams(card.params), 'num'), artifacts, added);
      body.append(tr);
    }
    table.append(body);
    const wrap = element('div', null, 'table-wrap');
    wrap.append(table);
    return wrap;
  }
  function download(name, type, text) {
    const link = element('a');
    link.href = URL.createObjectURL(new Blob([text], { type }));
    link.download = name;
    link.click();
    URL.revokeObjectURL(link.href);
  }
  function exportRows(format) {
    const stamp = new Date().toISOString().slice(0, 10);
    const full = card => ({
      id: card.id, name: card.name, type: card.type, added: card.added, added_commit: card.commit || null,
      params: card.params || null, base_model: card.base_model || null, base_model_url: card.base_model_url || null, license: card.license || null,
      paper_citations: citations(card) || null, tags: card.tags, topics: card.topics,
      base_models_inferred: baseOf.get(card.id), tooling: card.tooling, behavior: card.behavior, setup: card.setup,
      evidence: card.evidence, limitation: card.limitation, links: card.links
    });
    if (format === 'json') return download('model-organism-zoo-' + stamp + '.json', 'application/json', JSON.stringify(lastResults.map(full), null, 2));
    const labels = ['Paper', 'Code', 'Weights', 'Evaluation', 'Dataset', 'Project', 'Independent replication'];
    const quote = value => '"' + String(value ?? '').replaceAll('"', '""') + '"';
    const lines = [['id', 'name', 'type', 'added', 'added_commit', 'params', 'base_model', 'base_model_url', 'license', 'paper_citations', 'topics', 'tags', 'base_models_inferred', 'tooling', 'behavior', 'setup', 'evidence', 'limitation', ...labels].map(quote).join(',')];
    for (const card of lastResults) {
      lines.push([card.id, card.name, card.type, card.added, card.commit, card.params || '', card.base_model, card.base_model_url, card.license, citations(card) || '', card.topics.join('; '), card.tags.join('; '), baseOf.get(card.id).join('; '), card.tooling.join('; '),
        card.behavior, card.setup, card.evidence, card.limitation, ...labels.map(label => card.links[label] || '')].map(quote).join(','));
    }
    download('model-organism-zoo-' + stamp + '.csv', 'text/csv', lines.join('\r\n') + '\r\n');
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
    get('all-families').textContent = location.search.match(/[?&](q|type|resource|topic|base|tool|provider|params)=/) ? '← Back to search results' : '← Browse all organisms';
    get('query').placeholder = currentFamily ? 'Filter variants in ' + currentFamily.name : 'Filter by name, behavior, ID or URL';
    get('collection').textContent = currentFamily?.name || (kind() === 'Swarm' ? 'Swarm organisms' : kind() === 'LLM' ? 'Model organisms' : 'All organisms');
    const query = get('query').value.trim().toLowerCase();
    const exactId = query && searchable.has(query);
    const words = query.split(/\s+/);
    const grouped = get('group-families').checked && view() !== 'table';
    get('group-families').disabled = view() === 'table';
    get('group-families').parentElement.title = view() === 'table' ? 'Grouping applies to the list view' : '';
    const results = cards.filter(c => (!currentFamily || owner.get(c.id) === currentFamily)
      && (exactId ? c.id === query : words.every(w => searchable.get(c.id).includes(w)))
      && (!get('question').value || owner.get(c.id)?.comparison?.questions[get('question').value])
      && axes.every(key => !get(key).value || c.curation[key] === get(key).value)
      && (!kind() || c.type === kind()) && (!resource() || c.links[resource()])
      && (!get('topic').value || c.topics.includes(get('topic').value))
      && (!base() || baseOf.get(c.id).includes(base()))
      && (!tool() || c.tooling.includes(tool()))
      && (!provider() || c.serves.includes(provider()) || c.servesBase.includes(provider()))
      && slider.matches(c.params));
    compare(results);
    const groups = new Map();
    for (const c of results) {
      const group = currentFamily ? c : (grouped && owner.get(c.id)) || c;
      if (!groups.has(group)) groups.set(group, []);
      groups.get(group).push(c);
    }
    const score = card => {
      const title = [owner.get(card.id)?.name, card.name, ...card.tags, ...card.topics].join(' ').toLowerCase();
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
    lastResults = results;
    get('export').hidden = !results.length;
    const singleMatch = results.length === 1 && get('query').value.trim();
    get('status').textContent = currentFamily ? plural(results.length, 'matching variant') + ' of ' + currentFamily.members.length.toLocaleString()
      : grouped ? plural(shown.length, 'result') + ' · ' + results.length.toLocaleString('en-US') : results.length.toLocaleString('en-US');
    let page;
    let total = shown.length;
    if (view() === 'table') {
      const compare = COLUMNS.find(([key]) => key === sortKey)?.[2];
      const rows = [...results].sort((a, b) => compare ? (sortDir === 'asc' ? 1 : -1) * compare(a, b) || COLUMNS[0][2](a, b)
        : (query && score(b) - score(a)) || COLUMNS[0][2](a, b));
      total = rows.length;
      get('status').textContent = currentFamily ? plural(results.length, 'matching variant') + ' of ' + currentFamily.members.length.toLocaleString() : results.length.toLocaleString('en-US');
      page = results.length ? [renderTable(rows.slice(0, limit))] : [];
    } else {
      page = shown.slice(0, limit).map(([row, matches]) => row.members && !singleMatch ? familyRow(row, matches) : renderCard(matches[0]));
    }
    if (total > limit) {
      const more = element('button', 'Show ' + Math.min(PAGE(), total - limit) + ' more', 'more');
      more.type = 'button';
      more.dataset.more = '';
      page.push(more);
    }
    get('results').replaceChildren(...(page.length ? page : [renderEmpty(query)]));
    for (const button of get('catalog').querySelectorAll('[data-topic]')) {
      button.setAttribute('aria-pressed', button.dataset.topic === get('topic').value);
    }
    for (const button of get('results').querySelectorAll('[data-tool]')) button.setAttribute('aria-pressed', button.dataset.tool === tool());
    renderFacets();
    renderTools();
    renderProviders();
    get('filters').classList.toggle('filtered', Boolean(query || kind() || resource() || get('topic').value || base() || tool() || provider() || slider.active() || research.some(k => get(k).value)));
  }
  function update() {
    slider.refresh();
    const url = new URL(location.href);
    for (const [key, value] of [['type', kind()], ['q', get('query').value], ['topic', get('topic').value], ['base', get('base').value], ['tool', get('tool').value], ['provider', get('provider').value], ['params', slider.get()], ['resource', resource()], ['group', get('group-families').checked ? '1' : '0'], ['view', view() === 'table' ? 'table' : ''], ['sort', sortKey ? sortKey + ':' + sortDir : ''], ...research.map(k => [k, get(k).value])]) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    url.hash = 'catalog';
    history.replaceState(null, '', url);
    limit = PAGE();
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
    for (const key of ['q', 'type', 'resource', 'topic', 'base', 'tool', 'provider', 'params', 'group', 'view', 'sort', ...research]) url.searchParams.delete(key);
    url.hash = target.id;
    history.replaceState(null, '', url);
    const details = get(target.id)?.querySelector('details');
    if (details) details.open = true;
    get(target.id)?.scrollIntoView();
  }
  function restore() {
    const params = new URLSearchParams(location.search);
    form.reset();
    get('group-families').checked = params.get('group') !== '0';
    form.elements.view.value = params.get('view') === 'table' ? 'table' : 'list';
    const [key, dir] = (params.get('sort') || '').split(':');
    sortKey = COLUMNS.some(([name]) => name === key) ? key : '';
    sortDir = dir === 'desc' ? 'desc' : 'asc';
    for (const key of research) get(key).value = params.get(key) || '';
    const type = params.get('type') === 'Model' ? 'LLM' : params.get('type');
    if (['LLM', 'Swarm'].includes(type)) form.elements.kind.value = type;
    if (['Weights', 'Code', 'Evaluation', 'Dataset', 'Independent replication'].includes(params.get('resource'))) form.elements.resource.value = params.get('resource');
    for (const [key, id] of [['q', 'query'], ['base', 'base'], ['tool', 'tool'], ['provider', 'provider']]) get(id).value = params.get(key) || '';
    // Older links name a fine-grained tag; open the first topic that contains it.
    const wanted = params.get('topic');
    get('topic').value = topicSummary.has(wanted) ? wanted : groupsOfTag.get(wanted)?.[0] || '';
    slider.set(params.get('params'));
    currentFamily = families.get(params.get('family'));
    limit = PAGE();
    filter();
    reveal();
  }
  get('all-families').addEventListener('click', () => { location.href = browseUrl(null); });
  // The search box sits in the top bar, outside the form element, so listen on the document.
  document.addEventListener('input', event => {
    if (event.target.id === 'topic-filter' || event.target.id === 'base-filter') renderFacets();
    else if (event.target.form === form) update();
  });
  get('filters-toggle').addEventListener('click', () => {
    const open = get('filters').classList.toggle('open');
    get('filters-toggle').setAttribute('aria-expanded', open);
  });
  form.addEventListener('submit', event => event.preventDefault());
  get('catalog').addEventListener('click', event => {
    const sort = event.target.closest('[data-sort]');
    const exporter = event.target.closest('[data-export]');
    if (sort) {
      sortDir = sortKey === sort.dataset.sort && sortDir === 'asc' ? 'desc' : 'asc';
      sortKey = sort.dataset.sort;
      update();
      get('results').querySelector('[data-sort="' + sortKey + '"]')?.focus({ preventScroll: true });
      return;
    }
    if (exporter) { exportRows(exporter.dataset.export); return; }
    const tab = event.target.closest('[data-tab]');
    const pick = event.target.closest('[data-base]');
    const toolPick = event.target.closest('[data-tool]');
    const providerPick = event.target.closest('[data-provider]');
    if (tab) {
      showTab(tab.dataset.tab);
      get('tab-' + tab.dataset.tab).focus({ preventScroll: true });
      return;
    }
    if (pick) {
      get('base').value = get('base').value === pick.dataset.base ? '' : pick.dataset.base;
      update();
      return;
    }
    if (providerPick) {
      get('provider').value = provider() === providerPick.dataset.provider ? '' : providerPick.dataset.provider;
      update();
      return;
    }
    if (toolPick) {
      get('tool').value = tool() === toolPick.dataset.tool ? '' : toolPick.dataset.tool;
      update();
      return;
    }
    const topic = event.target.closest('[data-topic]');
    if (topic) {
      get('topic').value = get('topic').value === topic.dataset.topic ? '' : topic.dataset.topic;
      update();
      if (topic.closest('#family-topics')) {
        [...get('family-topics').querySelectorAll('button')].find(b => b.dataset.topic === topic.dataset.topic)?.focus({ preventScroll: true });
      } else if (topic.closest('#results')) {
        get('results').scrollIntoView();
      }
    } else if (event.target.closest('[data-more]')) {
      const next = limit;
      limit += PAGE();
      filter();
      (view() === 'table' ? get('results').querySelector('tbody tr:nth-child(' + (next + 1) + ') a') : get('results').children[next]?.querySelector('h3 a'))?.focus({ preventScroll: true });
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
