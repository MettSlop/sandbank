// The 60 levels. Everything here is data; rules.js counts the real grains and fills the buckets' queues.
// deal: docks (buckets standing ready), size (a bucket, in % of a full picture), mess (how full the counter gets for somebody who just rubs along, 1 = lost; who looks ahead stays far below),
//   hide (share of queued buckets that keep their colour secret), chain (buckets that open only when others are full).
// wet: share of the front picture the tide has reached. things: treasures, or [type, behind which picture]. mask: brass in front of the picture.
export const LEVELS = []; let world = 0;
const L = (title, [belt, size, mix], more = {}) => {
  const n = LEVELS.length % 12 + 1, { deep = 2, hide = 0, chain = 0, speed = 1, far = 0, ...rest } = more, no = String(n).padStart(2, '0');
  LEVELS.push({ world, n, title, pics: ['front', 'behind', 'deep'].slice(0, deep).map(k => `${no}-${k}`), deal: { belt, size, mix, hide, chain, speed, far }, ...rest });
};
const pegs = (...xyr) => xyr.map(p => ['peg', ...p]), rod = (...a) => ['rod', ...a];

// ---------------------------------------------------------------- Beach: rub, then look behind, then find things
L('First Deposit', [4, 11, 0], { deep: 1, tip: 'Rub the sand away. It finds its own bucket.' });
L('Small Change', [4, 9, 0], { deep: 1, tip: 'Dig from below. Sand only comes loose at an open edge.' });
L('Petty Cash', [3, 8, .1], { deep: 1, tip: 'No bucket yet? Then the sand waits on the counter.' });
L('Second Mortgage', [4, 11, .2], { tip: 'There is another picture behind this one.' });
L('Low Tide, High Interest', [4, 10, .2]);
L('Joint Account', [4, 9, .25]);
L('Finders Keepers', [4, 10, .3], { things: ['coin'], tip: 'Something is buried here. Treasures charge a tool.' });
L('Shell Company', [4, 9, .35], { things: ['shell'] });
L('Layer Cake Account', [3, 10, .35]);
L('Key Account', [4, 8.5, .4], { things: ['key'] });
L('Nest Egg', [3, 9, .45], { things: ['pearl', 'coin'] });
L('Crab Market', [3, 8.5, .5], { things: ['shell', 'coin', 'coin'] });
// ---------------------------------------------------------------- Harbour: wet sand, chained buckets
world = 1;
L('Damp Assets', [4, 10, .35], { wet: .35, tip: 'Wet sand takes two rubs: one to dry it, one to move it.' });
L('Liquid Funds', [4, 9, .4], { wet: .45 });
L('Terms and Conditions', [4, 10, .4], { chain: 1, tip: 'A chained bucket opens once others are full.' });
L('Offshore Account', [4, 9, .45], { chain: 2, things: ['coin'] });
L('Floating Assets', [3, 9, .45], { wet: .5 });
L('Anchor Tenant', [4, 8.5, .5], { chain: 2, wet: .3, things: ['key'] });
L('Net Worth', [3, 9, .5], { chain: 1 });
L('Lighthouse Loan', [4, 8, .5], { chain: 3, wet: .25 });
L('Sticky Fingers', [3, 8.5, .55], { chain: 1, wet: .7, things: ['pearl'] });
L('In the Same Boat', [3, 8.5, .55], { chain: 2, things: ['shell', 'shell'] });
L('Bail In, Bail Out', [3, 8, .6], { chain: 2, wet: .4 });
L('Harbour Dues', [3, 8, .6], { chain: 3, wet: .5, things: ['bar', 'coin'] });
// ---------------------------------------------------------------- Desert: brass, secret buckets
world = 2;
L('Pegged Currency', [4, 10, .45], { mask: pegs([30, 84, 5], [60, 84, 5], [90, 84, 5], [45, 104, 5], [75, 104, 5]), tip: 'The brass is only in the way. Sand runs around it.' });
L('Blind Trust', [4, 10, .45], { hide: .4, tip: 'Some buckets keep their colour secret until they arrive.' });
L('Bottleneck Fee', [4, 9, .5], { hide: .2, mask: [rod(0, 88, 36, 112, 5), rod(120, 88, 84, 112, 5)] });
L('Mirage Savings', [3, 9, .5], { hide: .4, things: ['gem'] });
L('Trickle-Down Economics', [4, 8, .55], { hide: .25, mask: pegs([20, 60, 4], [60, 60, 4], [100, 60, 4], [40, 78, 4], [80, 78, 4], [20, 96, 4], [60, 96, 4], [100, 96, 4], [40, 114, 4], [80, 114, 4]) });
L('Pyramid Scheme', [3, 9, .55], { hide: .3, mask: [rod(60, 92, 32, 114, 5), rod(60, 92, 88, 114, 5)], things: ['bar'] });
L('The Last Straw', [3, 8, .6], { hide: .3, chain: 1 });
L('Hedge Fund', [4, 8, .6], { hide: .5, chain: 2, mask: pegs([24, 100, 7], [60, 72, 7], [96, 100, 7]) });
L('Shifting Sands Ltd', [3, 8.5, .6], { hide: .5, mask: [rod(14, 74, 44, 92, 5), rod(106, 92, 76, 110, 5)] });
L('Camel Overdraft', [3, 8, .65], { hide: .4, chain: 1, things: ['coin', 'gem'] });
L('Hourglass Mortgage', [3, 8, .65], { hide: .5, mask: [rod(0, 64, 44, 96, 5), rod(120, 64, 76, 96, 5)], things: ['key'] });
L('Dune Diligence', [3, 7.5, .7], { hide: .5, chain: 2, mask: pegs([30, 90, 6], [90, 90, 6], [60, 110, 6]), things: ['gem', 'bar'] });
// ---------------------------------------------------------------- Deep sea: three pictures deep
world = 3;
L('Sunk Costs', [4, 12, .5], { deep: 3, tip: 'Three pictures, one behind the other.' });
L('Current Account', [4, 12, .55], { deep: 3, things: [['pearl', 2]] });
L('Deep Pockets', [4, 11, .55], { deep: 3, hide: .2 });
L('Liquidity Problem', [3, 12, .6], { deep: 3, wet: .5 });
L('Murky Waters', [4, 11, .6], { deep: 3, hide: .6 });
L('Money Laundering', [4, 11, .65], { deep: 3, chain: 3, things: ['coin', ['coin', 2]] });
L('Clammed Up', [3, 12, .65], { deep: 3, chain: 2, things: [['shell', 2], ['pearl', 2]] });
L('Slush Fund', [4, 10, .7], { deep: 3, hide: .3, chain: 2, wet: .6 });
L('Under Pressure', [3, 11, .7], { deep: 3, hide: .3 });
L('The Bottom Line', [3, 11, .7], { deep: 3, chain: 3, things: [['bar', 2]] });
L('Written Off', [3, 11, .75], { deep: 3, hide: .5, chain: 1, things: ['key'] });
L('Mariana Trust', [3, 10, .8], { deep: 3, hide: .4, chain: 2, things: ['gem', ['pearl', 2], ['pearl', 2]] });
// ---------------------------------------------------------------- Moon: everything, slowly
world = 4;
L('One Small Fee', [4, 10, .5], { tip: 'Everything falls slower here. No rush.' });
L('Light Withdrawal', [4, 9, .55], { hide: .3, things: ['coin'] });
L('Crater Rating', [3, 9, .55], { chain: 1, mask: pegs([30, 96, 8], [90, 96, 8]) });
L('Orbiting Costs', [3, 8.5, .6], { hide: .4, mask: pegs([60, 80, 9], [30, 104, 5], [90, 104, 5]), things: ['pearl'] });
L('No Atmosphere', [4, 7.5, .65], { hide: .2, chain: 3 });
L('Lunar Lender', [3, 8, .65], { hide: .3, chain: 1, mask: [rod(16, 84, 46, 102, 5), rod(104, 84, 74, 102, 5)], things: ['bar'] });
L('Dark Side of the Loan', [4, 11, .7], { deep: 3, hide: .8, things: [['gem', 2]] });
L('Astronomical Rates', [4, 10, .7], { deep: 3, hide: .3, chain: 3 });
L('Space for Rent', [3, 11, .75], { deep: 3, hide: .3, chain: 1, mask: pegs([24, 70, 5], [60, 90, 5], [96, 70, 5]) });
L('Zero G, Zero Percent', [3, 11, .75], { deep: 3, hide: .4, chain: 1, things: ['key', ['coin', 2]] });
L('Eclipse Clause', [3, 10, .8], { deep: 3, hide: .6, chain: 2, mask: [['peg', 60, 88, 12]], things: [['pearl', 2]] });
L('The Big Withdrawal', [3, 10, .85], { deep: 3, hide: .4, chain: 3, mask: pegs([30, 100, 5], [90, 100, 5]), things: ['gem', ['bar', 2], ['bar', 2]] });

// Endless: the pictures keep coming, with smaller buckets and more secrets.
export const endless = (w, seed = 1) => ({ world: w, n: 0, title: 'Overtime', endless: true, seed, pics: [], deal: { belt: 5, size: 9, mix: .1 } });
