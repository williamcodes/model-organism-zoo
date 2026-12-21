export const site = 'https://modelorganismzoo.com';
export const axes = ['prescreen','artifact','availability','reproducibility','evidence','controls','replication','validity','compute','review'];

const normalize = s => s.toLowerCase().trim().replace(/\/$/, '');
const url = c => site + '/organisms/' + c.id + '/';

export function record(data, id) {
  const card = data.cards.find(c => c.id === id);
  return card ? { ...card, url: url(card) } : null;
}

export function search(data, args) {
  const { q, family, type, resource, view, limit, offset } = args;
  const query = normalize(q);
  const words = query.split(/[\s_/-]+/).filter(Boolean);
  const groups = new Map();
  const hits = [];
  for (const c of data.cards) {
    if (args.reproduction && c.curation?.reproduction !== args.reproduction) continue;
    if ((type && type !== c.type) || (family && family !== c.family) || (resource && !c.links[resource])) continue;
    const exact = query && (c.id === query || (c.links.Weights && normalize(c.links.Weights) === query));
    const group = data.families[c.family];
    if (args.question && !group?.comparison?.questions?.[args.question]) continue;
    if (axes.some(k => args[k] && c.curation?.[k] !== args[k])) continue;
    const title = normalize([c.id,c.name,...c.tags,group?.name].join(' '));
    const text = [title,c.behavior,c.setup,c.evidence,c.limitation,group?.summary,...Object.values(c.links)].join(' ').toLowerCase();
    if (!exact && !words.every(w => text.includes(w))) continue;
    const score = exact ? 100000 : words.filter(w => title.includes(w)).length;
    if (!args.reproduction && view === 'families' && group && !exact) {
      const existing = groups.get(c.family);
      if (existing) {
        existing.result.matched++;
        existing.score = Math.max(existing.score, score);
      } else {
        const hit = {score, result:{kind:'family', id:c.family, ...group, matched:1}};
        groups.set(c.family, hit);
        hits.push(hit);
      }
    } else {
      hits.push({score, result:{kind:'organism', id:c.id, name:c.name, family:c.family, behavior:c.behavior, url:url(c), links:c.links, curation:c.curation}});
    }
  }
  hits.sort((a,b) => b.score-a.score || a.result.id.localeCompare(b.result.id));
  return {total:hits.length, next_offset:offset+limit<hits.length ? offset+limit : null, results:hits.slice(offset,offset+limit).map(h=>h.result)};
}
