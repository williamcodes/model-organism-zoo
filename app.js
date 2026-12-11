const get = id => document.getElementById(id);
const element = (tag, text) => {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
};
function renderCard(card) {
  const article = document.createElement('article');
  article.className = 'card';
  article.id = card.id;
  const meta = element('p', [card.type, ...card.tags].join(' · '));
  meta.className = 'meta';
  const heading = document.createElement('h3');
  const permalink = element('a', card.name);
  permalink.href = '#' + card.id;
  heading.append(permalink);
  article.append(meta, heading, element('p', card.behavior));
  const details = document.createElement('dl');
  for (const [field, label] of [['setup','Setup'],['evidence','Evidence'],['limitation','Limitation']]) {
    details.append(element('dt',label), element('dd',card[field]));
  }
  const links = document.createElement('div');
  links.className = 'links';
  for (const [label, url] of Object.entries(card.links)) {
    const link = element('a',label);
    link.href = url;
    links.append(link);
  }
  article.append(details,links);
  return article;
}
async function start() {
  const response = await fetch('catalog.json');
  if (!response.ok) throw Error('Catalog unavailable');
  const cards = await response.json();
  const tags = [...new Set(cards.flatMap(c => c.tags))].sort();
  tags.forEach(tag => get('topic').append(new Option(tag,tag)));
  const requestedType = new URLSearchParams(location.search).get('type');
  if (['Swarm','LLM'].includes(requestedType)) get('kind').value = requestedType;
  function filter() {
    get('collection').textContent = get('kind').value === 'Swarm' ? 'Swarm organisms' : 'Explore the catalog';
    const words = get('query').value.trim().toLowerCase().split(/\s+/);
    const results = cards.filter(card => {
      const text = [card.name,card.type,...card.tags,card.behavior,card.setup,card.evidence,card.limitation].join(' ').toLowerCase();
      return words.every(w => text.includes(w)) && (!get('kind').value || card.type === get('kind').value)
        && (!get('resource').value || card.links[get('resource').value])
        && (!get('topic').value || card.tags.includes(get('topic').value));
    });
    get('status').textContent = results.length ? results.length + (results.length === 1 ? ' organism' : ' organisms') : 'No matching organisms. Try changing the filters.';
    get('results').replaceChildren(...results.map(renderCard));
  }
  get('filters').addEventListener('input', () => {
    const url = new URL(location.href);
    if (get('kind').value) url.searchParams.set('type', get('kind').value);
    else url.searchParams.delete('type');
    history.replaceState(null, '', url);
    filter();
  });
  get('filters').addEventListener('submit', event => event.preventDefault());
  filter();
  if (location.hash) get(location.hash.slice(1))?.scrollIntoView();
}
start().catch(() => { get('status').textContent = 'The catalog could not load. Refresh the page to try again.'; });
