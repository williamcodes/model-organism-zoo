// Catalogs page. catalogs.json holds the spec and every entry. See catalogs/spec.json and docs/catalogs.md.
(async () => {
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const { spec, size_buckets: BUCKETS, entries } = await (await fetch('catalogs.json')).json();
  const params = new URLSearchParams(location.search);
  const names = Object.keys(spec);
  const KEYS = ['kind', 'type', 'modality', 'format', 'size', 'provider', 'params'];
  const state = { c: names.includes(params.get('c')) ? params.get('c') : names[0], q: params.get('q') || '' };
  for (const key of KEYS) state[key] = params.get(key) || '';
  const $ = id => document.getElementById(id);
  const slider = ParamsSlider.mount($('params-slider'));
  slider.set(state.params);

  const formatParams = n => n >= 1e9 ? (n / 1e9).toFixed(n >= 1e10 ? 0 : 1) + 'B' : n >= 1e6 ? Math.round(n / 1e6) + 'M' : String(n);
  const label = key => key.replace(/_/g, ' ');
  // Hugging Face size buckets, from the number of rows.
  const bucket = rows => rows ? BUCKETS[[1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9].filter(limit => rows >= limit).length] : '';
  const values = (list, pick) => [...new Set(list.flatMap(pick))].sort();
  const providersOf = e => [...e.inference, ...e.inference_base];

  // One filter per name the catalog lists in spec[catalog].filters. Each has a state key, a title and the options in use.
  const FILTERS = {
    kind: { key: 'kind', title: 'Kind', options: c => Object.keys(spec[c].kinds).map(k => [k, spec[c].kind_emoji[k] + ' ' + k]), test: (e, v) => e.kind === v },
    type: { key: 'type', title: 'Type', options: () => [['LLM', 'Models'], ['Swarm', 'Swarms']], test: (e, v) => e.type === v },
    modalities: { key: 'modality', title: 'Modality', options: c => values(entries[c], e => e.details.modalities || []).map(v => [v, v]), test: (e, v) => (e.details.modalities || []).includes(v) },
    data_format: { key: 'format', title: 'Data format', options: c => values(entries[c], e => e.details.data_format || []).map(v => [v, v]), test: (e, v) => (e.details.data_format || []).includes(v) },
    rows: { key: 'size', title: 'Rows', options: c => BUCKETS.filter(b => entries[c].some(e => bucket(e.details.rows) === b)).map(b => [b, b]), test: (e, v) => bucket(e.details.rows) === v },
    inference: { key: 'provider', title: 'Inference provider', options: c => values(entries[c], providersOf).map(v => [v, v]), test: (e, v) => providersOf(e).includes(v) }
  };

  function card(entry, catalog) {
    const article = el('article', null, 'entry');
    article.id = entry.id;
    const head = el('div', null, 'entry-head');
    head.append(el('h3', entry.name), el('span', spec[catalog].kind_emoji[entry.kind] + ' ' + entry.kind, 'type'));
    const meta = el('ul', null, 'meta');
    const facts = [entry.type === 'Swarm' ? 'Swarm' : 'Model'];
    if (entry.params) facts.push(formatParams(entry.params) + ' params');
    if (entry.details.rows) facts.push(entry.details.rows.toLocaleString('en-US') + ' rows (' + bucket(entry.details.rows) + ')');
    for (const key of ['modalities', 'data_format']) if (entry.details[key]) facts.push(entry.details[key].join(', '));
    if (entry.license) facts.push(entry.license);
    facts.push('added ' + entry.added);
    for (const fact of facts) meta.append(el('li', fact));
    if (entry.base_model_url) {
      const item = el('li');
      const link = el('a', 'base: ' + entry.base_model);
      link.href = entry.base_model_url;
      item.append(link);
      meta.append(item);
    }
    const tags = el('ul', null, 'tags');
    for (const tag of entry.tags) tags.append(el('li', tag));
    for (const name of providersOf(entry)) tags.append(el('li', name, 'tool'));
    const links = el('p', null, 'links');
    for (const [name, url] of Object.entries(entry.links)) {
      const a = el('a', name);
      a.href = url;
      links.append(a);
    }
    const details = el('details');
    details.append(el('summary', 'Details'));
    const list = el('dl');
    for (const [name, value] of [['Setup', entry.setup], ['Evidence', entry.evidence], ['Limitation', entry.limitation]]) {
      const group = el('div');
      group.append(el('dt', name), el('dd', value));
      list.append(group);
    }
    const facts2 = el('dl', null, 'facts');
    const rows = [['Kind', entry.kind + ': ' + spec[catalog].kinds[entry.kind]], ['Inference providers', [entry.inference.join(', '), entry.inference_base.length ? entry.inference_base.join(', ') + ' (base model)' : ''].filter(Boolean).join('; ')]];
    for (const key of Object.keys(spec[catalog].fields)) {
      const value = entry.details[key];
      rows.push([label(key), value == null ? '' : Array.isArray(value) ? value.join(', ') : typeof value === 'number' ? value.toLocaleString('en-US') : value]);
    }
    rows.push(['Entry ID', entry.id]);
    for (const [name, value] of rows) {
      const group = el('div', null, name === 'Entry ID' ? 'card-id' : '');
      group.append(el('dt', name), el('dd', value || 'Not recorded', value ? '' : 'missing'));
      facts2.append(group);
    }
    details.append(list, facts2);
    article.append(head, meta, tags, el('p', entry.behavior, 'behavior'), links, details);
    return article;
  }

  function sync() {
    const next = new URLSearchParams();
    if (state.c !== names[0]) next.set('c', state.c);
    if (state.q) next.set('q', state.q);
    for (const key of KEYS) if (state[key]) next.set(key, state[key]);
    history.replaceState(null, '', next.size ? '?' + next : location.pathname);
  }

  function renderControls() {
    const shown = spec[state.c].filters;
    const box = $('dynamic-filters');
    box.replaceChildren();
    for (const name of shown) {
      const filter = FILTERS[name];
      if (!filter) continue;
      const options = filter.options(state.c);
      if (!options.length) continue;
      const select = el('select');
      select.id = 'f-' + filter.key;
      select.append(new Option('Any', ''), ...options.map(([value, text]) => new Option(text, value)));
      select.value = options.some(([value]) => value === state[filter.key]) ? state[filter.key] : '';
      state[filter.key] = select.value;
      select.addEventListener('change', () => { state[filter.key] = select.value; render(false); });
      const wrap = el('label');
      wrap.append(el('span', filter.title), select);
      box.append(wrap);
    }
    $('catalog-params').hidden = !shown.includes('params');
  }

  function render(controls = true) {
    const tabs = $('catalog-tabs');
    tabs.replaceChildren();
    for (const name of names) {
      const button = el('button', spec[name].emoji + ' ' + spec[name].title + ' (' + entries[name].length + ')');
      button.type = 'button';
      button.setAttribute('role', 'tab');
      button.setAttribute('aria-selected', String(name === state.c));
      button.onclick = () => { state.c = name; for (const key of KEYS) state[key] = ''; slider.set(''); render(); };
      tabs.append(button);
    }
    $('catalog-summary').textContent = spec[state.c].summary;
    if (controls) renderControls();
    $('q').value = state.q;
    const shownFilters = spec[state.c].filters;
    const needle = state.q.trim().toLowerCase();
    const chosen = shownFilters.map(name => FILTERS[name]).filter(f => f && state[f.key]);
    const useParams = shownFilters.includes('params');
    const shown = entries[state.c].filter(e =>
      chosen.every(f => f.test(e, state[f.key])) && (!useParams || slider.matches(e.params || 0)) &&
      (!needle || [e.name, e.id, e.base_model, ...e.tags, e.behavior].join(' ').toLowerCase().includes(needle)));
    $('catalog-count').textContent = shown.length + ' of ' + entries[state.c].length;
    const out = $('catalog-results');
    out.replaceChildren();
    if (!shown.length) out.append(el('p', entries[state.c].length ? 'No entries match.' : 'No entries yet. See docs/catalogs.md to add one.', 'behavior'));
    for (const entry of shown) out.append(card(entry, state.c));
    state.params = useParams ? slider.get() : '';
    sync();
  }

  $('q').addEventListener('input', e => { state.q = e.target.value; render(false); });
  $('params-slider').addEventListener('input', () => render(false));
  $('catalog-filters').addEventListener('submit', e => e.preventDefault());
  render();
})();
