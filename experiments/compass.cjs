// Evaluate fixed encodings, without training or approximating CompassQL.
const c = require(process.env.COMPASSQL_JS || 'compassql/build/compassql.js');
if (c.version !== '0.21.2') throw new Error('Expected CompassQL 0.21.2');
const {rows, charts} = JSON.parse(require('fs').readFileSync(0,'utf8'));
const schema = c.schema.build(rows);
function effectiveness({kind, x, y}) {
  const trend = kind === 'Daily trend', scatter = kind === 'Scatter';
  const a = {channel:'x', field:x, type:'nominal'};
  if (trend) Object.assign(a, {type:'temporal', timeUnit:'yearmonthdate'});
  if (kind === 'Histogram') Object.assign(a, {type:'quantitative',bin:true});
  if (scatter) a.type='quantitative';
  const b = {channel:'y', field:y || '*', type:'quantitative'};
  if (!scatter) b.aggregate = y ? 'mean' : 'count';
  const spec = {mark:trend ? 'line' : scatter ? 'point' : 'bar', encodings:[a,b]};
  const {result,query} = c.recommend({spec},schema);
  if (result.items.length !== 1) throw new Error(JSON.stringify(spec));
  const score = c.ranking.getScore(result.items[0],'effectiveness',schema,query.config).score;
  if (!Number.isFinite(score)) throw new Error('Invalid score');
  return score;
}
process.stdout.write(JSON.stringify(charts.map(effectiveness)));
