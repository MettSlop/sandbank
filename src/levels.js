// The 60 levels. Everything here is data; rules.js counts the real grains and fills the buckets' queues.
// deal: belt (buckets on it), size (a bucket, in % of a full picture), mix (0 = the buckets follow what you dig, 1 = they come when it suits them), counter (how much of it can be used),
//   help (a colour that covers this much of the counter gets its bucket next),
//   hide (share of waiting buckets that keep their colour secret), chain (buckets that open only when others are full), speed (of the belt), far (so many grains of the belt are out of sight).
// par: three stars if the counter was never fuller than this, two stars for the second number.
// wet: share of the front picture the tide has reached. things: treasures, or [type, behind which picture]. mask: brass that holds the picture up.
export const LEVELS = []; let world = 0;
const L = (title, [belt, size, mix], more = {}) => {
  const n = LEVELS.length % 12 + 1, { deep = 2, hide = 0, chain = 0, speed = 1, far = 0, counter = 1, help = .3, ...rest } = more, no = String(n).padStart(2, '0');
  LEVELS.push({ world, n, title, pics: ['front', 'behind', 'deep'].slice(0, deep).map(k => `${no}-${k}`), par: LEVELS.length < 3 ? [.4, .65] : LEVELS.length < 6 ? [.5, .75] : [.65, .85], deal: { belt, size, mix, hide, chain, speed, far, counter, help }, ...rest });
};
const pegs = (...xyr) => xyr.map(p => ['peg', ...p]), rod = (...a) => ['rod', ...a];

// ---------------------------------------------------------------- Beach: rub, then look behind, then find things
L('First Deposit', [5, 11, 0], { deep: 1, tip: 'Each bucket on the belt picks up its own colour.' });
L('Small Change', [5, 9, 0], { deep: 1, tip: 'Dig from below. Sand only comes loose at an open edge.' });
L('Petty Cash', [5, 8, .1], { deep: 1, tip: 'No bucket for it? Then it stays on the counter.' });
L('Second Mortgage', [5, 10, 0], { tip: 'There is another picture behind this one.' });
L('Low Tide, High Interest', [6, 10, 0], { tip: 'Whatever loses its hold comes down in one piece.' });
L('Joint Account', [5, 9, 0]);
L('Finders Keepers', [4, 10, .7], { things: ['coin'], tip: 'Something is buried here. Treasures charge a tool.', help: .5, counter: .85 });
L('Shell Company', [4, 9, .75], { things: ['shell'], help: .4, counter: .9 });
L('Layer Cake Account', [4, 10, .8], { help: .5, counter: .85 });
L('Key Account', [4, 8.5, .9], { things: ['key'], help: .5, counter: .85 });
L('Nest Egg', [4, 9, 1], { things: ['pearl', 'coin'], help: .5, counter: .85 });
L('Crab Market', [4, 8.5, 1], { things: ['shell', 'coin', 'coin'], help: .6, counter: .8 });
// ---------------------------------------------------------------- Harbour: wet sand, chained buckets
world = 1;
L('Damp Assets', [4, 10, .7], { wet: .35, tip: 'Wet sand takes a moment to let go.', help: .4, counter: .9 });
L('Liquid Funds', [4, 9, .85], { wet: .45, help: .5, counter: .85 });
L('Terms and Conditions', [5, 10, .85], { tip: 'A chained bucket opens once others are full.', chain: 1, help: .5, counter: .85 });
L('Offshore Account', [5, 9, 1], { things: ['coin'], chain: 2, help: .7, counter: .75 });
L('Floating Assets', [4, 9, 1], { wet: .5, help: .6, counter: .8 });
L('Anchor Tenant', [5, 8.5, 1], { wet: .3, things: ['key'], chain: 2, help: .6, counter: .8 });
L('Net Worth', [4, 9, 1], { chain: 1, help: .5, counter: .85 });
L('Lighthouse Loan', [5, 8, 1], { wet: .25, chain: 3, help: .5, counter: .85 });
L('Sticky Fingers', [4, 8.5, 1], { wet: .7, things: ['pearl'], chain: 1, help: .5, counter: .85 });
L('In the Same Boat', [4, 8.5, 1], { things: ['shell', 'shell'], chain: 2, help: .5, counter: .85 });
L('Bail In, Bail Out', [4, 8, 1], { wet: .4, chain: 2, help: .4, counter: .9 });
L('Harbour Dues', [4, 8, 1], { wet: .5, things: ['bar', 'coin'], chain: 3, help: .6, counter: .8 });
// ---------------------------------------------------------------- Desert: brass, secret buckets
world = 2;
L('Pegged Currency', [4, 10, .8], { mask: pegs([30, 84, 5], [60, 84, 5], [90, 84, 5], [45, 104, 5], [75, 104, 5]), tip: 'Brass holds the picture up. Loose sand runs around it.', help: .5, counter: .85 });
L('Blind Trust', [4, 10, .9], { hide: .4, tip: 'Some buckets keep their colour secret until they arrive.', help: .6, counter: .8 });
L('Bottleneck Fee', [4, 9, 1], { hide: .2, mask: [rod(0, 78, 36, 114, 5), rod(120, 78, 84, 114, 5)], help: .7, counter: .75 });
L('Mirage Savings', [4, 9, 1], { hide: .4, things: ['gem'], help: .6, counter: .8 });
L('Trickle-Down Economics', [4, 8, 1], { hide: .25, mask: pegs([20, 60, 4], [60, 60, 4], [100, 60, 4], [40, 78, 4], [80, 78, 4], [20, 96, 4], [60, 96, 4], [100, 96, 4], [40, 114, 4], [80, 114, 4]), help: .7, counter: .75 });
L('Pyramid Scheme', [4, 9, 1], { hide: .3, mask: [rod(60, 84, 32, 114, 5), rod(60, 84, 88, 114, 5)], things: ['bar'], help: .6, counter: .8 });
L('The Last Straw', [4, 8, 1], { hide: .3, chain: 1, help: .8, counter: .7 });
L('Hedge Fund', [5, 8, 1], { hide: .5, mask: pegs([24, 100, 7], [60, 72, 7], [96, 100, 7]), chain: 2, help: .7, counter: .75 });
L('Shifting Sands Ltd', [4, 8.5, 1], { hide: .5, mask: [rod(14, 64, 44, 94, 5), rod(106, 82, 76, 112, 5)], help: .8, counter: .7 });
L('Camel Overdraft', [4, 8, 1], { hide: .4, things: ['coin', 'gem'], chain: 1, help: .95, counter: .55 });
L('Hourglass Mortgage', [4, 8, 1], { hide: .5, mask: [rod(0, 54, 44, 98, 5), rod(120, 54, 76, 98, 5)], things: ['key'], help: .8, counter: .7 });
L('Dune Diligence', [4, 7.5, 1], { hide: .5, mask: pegs([30, 90, 6], [90, 90, 6], [60, 110, 6]), things: ['gem', 'bar'], chain: 2, help: .9, counter: .62 });
// ---------------------------------------------------------------- Deep sea: three pictures deep
world = 3;
L('Sunk Costs', [4, 12, .8], { deep: 3, tip: 'Three pictures, one behind the other.', help: .5, counter: .85 });
L('Current Account', [4, 12, .9], { deep: 3, things: [['pearl', 2]], help: .6, counter: .8 });
L('Deep Pockets', [4, 11, 1], { deep: 3, hide: .2, help: .7, counter: .75 });
L('Liquidity Problem', [4, 12, 1], { deep: 3, wet: .5, help: .6, counter: .8 });
L('Murky Waters', [4, 11, 1], { deep: 3, hide: .6, help: .6, counter: .8 });
L('Money Laundering', [5, 11, 1], { deep: 3, things: ['coin', ['coin', 2]], chain: 3, help: .7, counter: .75 });
L('Clammed Up', [4, 12, 1], { deep: 3, things: [['shell', 2], ['pearl', 2]], chain: 2, help: .8, counter: .7 });
L('Slush Fund', [5, 10, 1], { deep: 3, hide: .3, wet: .6, chain: 2, help: .8, counter: .7 });
L('Under Pressure', [4, 11, 1], { deep: 3, hide: .3, help: .6, counter: .8 });
L('The Bottom Line', [4, 11, 1], { deep: 3, things: [['bar', 2]], chain: 3, help: .7, counter: .75 });
L('Written Off', [4, 11, 1], { deep: 3, hide: .5, things: ['key'], chain: 1, help: .7, counter: .75 });
L('Mariana Trust', [4, 10, 1], { deep: 3, hide: .4, things: ['gem', ['pearl', 2], ['pearl', 2]], chain: 2, help: .7, counter: .75 });
// ---------------------------------------------------------------- Moon: everything, slowly
world = 4;
L('One Small Fee', [4, 10, .8], { tip: 'Everything falls slower here. No rush.', help: .5, counter: .85 });
L('Light Withdrawal', [4, 9, 1], { hide: .3, things: ['coin'], help: .6, counter: .8 });
L('Crater Rating', [4, 9, 1], { mask: pegs([30, 96, 8], [90, 96, 8]), chain: 1, help: .8, counter: .7 });
L('Orbiting Costs', [4, 8.5, 1], { hide: .4, mask: pegs([60, 80, 9], [30, 104, 5], [90, 104, 5]), things: ['pearl'], help: .8, counter: .7 });
L('No Atmosphere', [5, 7.5, 1], { hide: .2, chain: 3, help: .7, counter: .75 });
L('Lunar Lender', [4, 8, 1], { hide: .3, mask: [rod(16, 76, 46, 106, 5), rod(104, 76, 74, 106, 5)], things: ['bar'], chain: 1, help: .7, counter: .75 });
L('Dark Side of the Loan', [4, 11, 1], { deep: 3, hide: .8, things: [['gem', 2]], help: .9, counter: .62 });
L('Astronomical Rates', [5, 10, 1], { deep: 3, hide: .3, chain: 3, help: .8, counter: .7 });
L('Space for Rent', [4, 11, 1], { deep: 3, hide: .3, mask: pegs([24, 70, 5], [60, 90, 5], [96, 70, 5]), chain: 1, help: .9, counter: .62 });
L('Zero G, Zero Percent', [4, 11, 1], { deep: 3, hide: .4, things: ['key', ['coin', 2]], chain: 1, help: .7, counter: .75 });
L('Eclipse Clause', [4, 10, 1], { deep: 3, hide: .6, mask: [['peg', 60, 88, 12]], things: [['pearl', 2]], chain: 2, help: .9, counter: .62 });
L('The Big Withdrawal', [4, 10, 1], { deep: 3, hide: .4, mask: pegs([30, 100, 5], [90, 100, 5]), things: ['gem', ['bar', 2], ['bar', 2]], chain: 3, help: .8, counter: .7 });

// Endless: the pictures keep coming, with smaller buckets and more secrets.
export const endless = (w, seed = 1) => ({ world: w, n: 0, title: 'Overtime', endless: true, seed, pics: [], deal: { belt: 5, size: 9, mix: .1 } });
