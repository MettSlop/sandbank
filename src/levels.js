// The 60 levels. Everything here is data; rules.js turns it into a vault.
// goals: '1:2000' sand of colour 1, '7:900' silt, '*:4000' any colour, 'coin' or 'coin:2' treasures, 'score:900'.
// start: rows of blocks standing on the floor ('1'-'6' colour, 'a'-'f' the same but wet, '7' silt). things: [type, x, y] in grains.
import { GW, GH } from './data.js';

const goals = s => s.split(' ').map(q => { const [k, n = 1] = q.split(':'); return k === 'score' ? { kind: 'score', need: +n } : k === '*' ? { kind: 'sand', need: +n } : +k ? { kind: 'sand', color: +k, need: +n } : { kind: 'thing', type: k, need: +n }; });
export const LEVELS = []; let world = 0;
const L = (title, want, colors, par, more = {}) => LEVELS.push({ world, n: LEVELS.length % 12 + 1, title, goals: goals(want), colors: [...colors].map(Number), pieces: { set: 'normal' }, par, ...more });

const both = (...polys) => polys.flatMap(p => [['poly', ...p], ['poly', ...p.map((v, i) => i % 2 ? v : GW - v)]]); // mirrored left and right
const pegs = (...xyr) => xyr.map(p => ['peg', ...p]);

// ---------------------------------------------------------------- Beach: learn to pour, then dig
world = 0;
L('First Deposit', '1:2500', '12', [5, 8], { pieces: { set: 'easy' }, first: [['I', 1], ['three', 2], ['three', 1]], start: ['111....111'], tip: 'Join one colour from wall to wall.' });
L('Small Change', '1:2000 2:2000', '12', [8, 12], { pieces: { set: 'easy' }, start: ['22......22', '11..22..11'] });
L('Finders Keepers', 'coin', '123', [3, 6], { pieces: { set: 'easy' }, start: ['3333..3333'], things: [['coin', 20, 138]], tip: 'Clear the sand below a treasure to bring it down.' });
L('Petty Cash', '*:5000', '123', [13, 18], { pieces: { set: 'easy' } });
L('Two Coins Richer', 'coin:2', '123', [6, 11], { pieces: { set: 'easy' }, start: ['22......33', '2222..3333', '111....111'], things: [['coin', 4, 116], ['coin', 100, 116]] });
L('Shell Company', 'shell 2:2500', '123', [10, 15], { start: ['....33....', '...2222...', '1..2222..1'], things: [['shell', 49, 110]] });
L('Layer Cake Account', '1:1800 2:1800 3:1800', '123', [9, 14], { start: ['33......33', '222....222', '1111..1111'] });
L('High Tide Interest', 'score:900', '1234', [12, 18], { pieces: { set: 'easy' }, start: ['444....444', '11......11'], tip: 'Veins that follow each other earn extra.' });
L('Key Account', 'key 4:2000', '1234', [12, 18], { start: ['44.....333', '444...3333', '11111..222'], things: [['key', 6, 104]] });
L('Gold Standard', 'bar:2', '1234', [13, 20], { start: ['22......44', '3333.44444', '11...11111'], things: [['bar', 2, 116], ['bar', 92, 116]] });
L('Nest Egg', 'pearl', '1234', [10, 16], { start: ['4...22...4', '44..22..44', '333....333', '1111..1111'], things: [['pearl', 52, 100]] });
L('Crab Market', 'shell coin:2 *:6000', '1234', [18, 26], { start: ['3..4444..3', '33.1111.33', '222....222', '4444..4444'], things: [['shell', 49, 96], ['coin', 2, 102], ['coin', 102, 102]] });

// ---------------------------------------------------------------- Harbour: wet sand, two colours in one piece
world = 1;
L('Damp Assets', '1:2500', '123', [7, 11], { start: ['....bb....', '11..bb..11', '1111bb1111'], tip: 'Wet sand stands firm until something clears beside it.' });
L('Joint Account', '1:2000 3:2000', '13', [9, 14], { pieces: { set: 'easy', two: .5 }, tip: 'Two colours, one piece. Mind which side is which.' });
L('Sticky Fingers', 'coin:2', '123', [8, 13], { start: ['cc......cc', 'cc22..22cc', 'cc22..22cc'], things: [['coin', 4, 116], ['coin', 100, 116]] });
L('Split the Bill', '1:2500 2:2500', '123', [14, 20], { pieces: { set: 'normal', two: .6 }, start: ['1111..2222'] });
L('Wet Signature', '*:5500', '1234', [16, 23], { pieces: { set: 'normal', wet: .35 } });
L('Offshore Account', 'bar key', '1234', [14, 21], { pieces: { set: 'normal', two: .25 }, start: ['.......dd.', '22.....dd3', '222.11.dd3', '4444..4444'], things: [['bar', 1, 102], ['key', 86, 94]] });
L('Floating Rate', 'score:1400', '1234', [16, 24], { pieces: { set: 'easy', two: .3, wet: .2 }, start: ['aaaa..bbbb', '....33....', '33......33'] });
L('Net Worth', 'shell:2', '1234', [14, 21], { pieces: { set: 'normal', two: .3 }, start: ['.c......c.', 'ac.a..b.cb', '1c11..22cb', '4444..4444'], things: [['shell', 0, 96], ['shell', 98, 96]] });
L('Anchor Tenant', 'key 3:2500', '1234', [15, 22], { pieces: { set: 'normal', two: .35, wet: .1 }, start: ['....dd....', '...dddd...', '3...dd...3', '33.dddd.33', '111....111'], things: [['key', 53, 82]] });
L('Liquidity Problem', '1:2500 4:2500', '1234', [19, 27], { pieces: { set: 'normal', two: .4, wet: .3 }, start: ['b........b', 'bb11..44bb'] });
L('Bail In, Bail Out', 'coin:3', '1234', [19, 28], { pieces: { set: 'normal', two: .4, wet: .15 }, start: ['.aa.bb.cc.', '.aa.bb.cc.', '44..44..44', '33.3333.33'], things: [['coin', 16, 90], ['coin', 52, 90], ['coin', 88, 90]] });
L('Harbour Dues', 'bar shell *:7000', '12345', [26, 36], { pieces: { set: 'normal', two: .4, wet: .2 }, start: ['dd......ee', 'dd11..22ee', '33.dddd.33', '5555..5555'], things: [['bar', 0, 104], ['shell', 98, 98]] });

// ---------------------------------------------------------------- Desert: brass in the way, wind
world = 2;
L('Pegged Currency', '*:4500', '123', [13, 19], { mask: pegs([30, 128, 6], [60, 110, 6], [90, 128, 6]), tip: 'Veins need the glass. Brass is only in the way.' });
L('Pyramid Scheme', '2:2500 coin', '123', [13, 20], { mask: [['poly', 30, 168, 60, 128, 90, 168]], start: ['22......22', '33......11', '333....111'], things: [['coin', 4, 116]] });
L('Winds of Change', '*:5000', '1234', [15, 22], { gust: { every: 3, dir: 1 }, tip: 'Every third piece brings a gust.' });
L('Bottleneck Fee', 'pearl:2', '1234', [12, 19], { mask: both([0, 78, 34, 104, 34, 110, 0, 128]), start: ['....11....', '....11....', '..222222..', '3333..3333'], things: [['pearl', 44, 92], ['pearl', 60, 92]] });
L('Trickle-Down Economics', '1:2500 3:2500', '1234', [18, 26], { mask: pegs([20, 90, 5], [60, 90, 5], [100, 90, 5], [40, 114, 5], [80, 114, 5], [20, 138, 5], [60, 138, 5], [100, 138, 5]) });
L('Shelf Company', 'bar:2', '1234', [14, 22], { mask: [['rod', 34, 112, 58, 126, 7], ['rod', 86, 112, 62, 126, 7]], pieces: { set: 'normal', two: .3 }, start: ['22......33', '222....333', '1111..1111'], things: [['bar', 2, 116], ['bar', 92, 116]] });
L('Hedge Fund', 'score:1500', '1234', [18, 26], { mask: [['rod', 60, 168, 60, 132, 9], ['rod', 60, 150, 48, 146, 6], ['rod', 60, 144, 74, 138, 6]], pieces: { set: 'normal', two: .3 }, gust: { every: 4, dir: 0 } });
L('The Last Straw', '*:5000', '1234', [16, 24], { start: ['11..44..33', '222.44.222', '3333..3333', '4444.11111', '1122..3344', '33322.1144'], pieces: { set: 'small' } });
L('Hourglass Mortgage', 'gem 2:2500', '1234', [17, 26], { mask: both([0, 70, 40, 100, 40, 106, 0, 136]), pieces: { set: 'normal', two: .3 }, start: ['....22....', '....22....', '...1111...', '444....333', '4444..3333'], things: [['gem', 50, 84]] });
L('Inflation', '1:2500 2:2500', '12345', [22, 32], { pieces: { set: 'big', two: .3 }, gust: { every: 2, dir: 0 } });
L('Camel Overdraft', 'key:2', '1234', [17, 26], { mask: [['peg', 36, 168, 22], ['peg', 84, 168, 22]], pieces: { set: 'normal', two: .4, wet: .15 }, start: ['.44....22.', '4444..2222', '4444332222', '1...33...1', '1...33...1'], things: [['key', 29, 82], ['key', 77, 82]] });
L('Dune Diligence', 'gem bar *:7000', '12345', [26, 38], { mask: [['peg', 60, 104, 7], ...both([0, 140, 22, 168, 0, 168])], pieces: { set: 'normal', two: .4 }, gust: { every: 3, dir: 0 }, start: ['55......44', '555....444', '333.11.222', '.33....22.'], things: [['gem', 2, 100], ['bar', 92, 104]] });

// ---------------------------------------------------------------- Deep sea: silt
world = 3;
L('Sunk Costs', '7:1200', '123', [9, 14], { pieces: { set: 'easy' }, start: ['11......22', '7777777777'], tip: 'Silt never clears by itself. Clear sand on top of it.' });
L('Murky Waters', 'pearl', '123', [10, 16], { start: ['777....777', '7722..1177'], things: [['pearl', 8, 128]] });
L('Silt Happens', '*:5000', '1234', [16, 24], { pieces: { set: 'normal', mud: .35 } });
L('Deep Pockets', 'coin:2 7:1500', '1234', [16, 24], { pieces: { set: 'normal', two: .25 }, start: ['7........7', '77..33..77', '777.33.777', '1111..4444'], things: [['coin', 2, 104], ['coin', 102, 104]] });
L('Current Account', '1:2500 3:2500', '1234', [20, 29], { pieces: { set: 'normal', two: .3 }, gust: { every: 2, dir: -1, power: 1.2 }, start: ['777.......', '7777......'], tip: 'The current runs to the left.' });
L('Money Laundering', '7:3000', '1234', [18, 27], { pieces: { set: 'normal', two: .25 }, start: ['22......44', '7777..7777', '1111771111', '7777777777'] });
L('Clammed Up', 'shell pearl', '1234', [17, 26], { pieces: { set: 'normal', two: .3, wet: .15 }, start: ['..cccccc..', '.7c....c7.', '77c.11.c77', '22....4444', '7777777777'], things: [['shell', 49, 100], ['pearl', 100, 90]] });
L('Slush Fund', 'score:1800', '12345', [22, 32], { pieces: { set: 'normal', two: .35, mud: .2, wet: .15 }, start: ['7777..7777'] });
L('Under Pressure', '*:6000', '1234', [20, 30], { pieces: { set: 'normal', two: .3 }, start: ['44..77..22', '33.7777.33', '1177..7711', '2277777733', '7777777777', '7777777777'] });
L('The Bottom Line', 'bar 2:2500 4:2500', '12345', [24, 35], { mask: [['poly', 42, 168, 60, 140, 78, 168]], pieces: { set: 'normal', two: .35 }, start: ['....55....', '22.7777.44', '77......77', '777....777'], things: [['bar', 47, 106]] });
L('Written Off', 'key 7:3500', '12345', [24, 36], { pieces: { set: 'normal', two: .4, mud: .15 }, start: ['5..7777..5', '55.7777.55', '7777..7777', '3333771111', '7777777777'], things: [['key', 53, 82]] });
L('Mariana Trust', 'gem pearl:2 *:7000', '12345', [30, 44], { mask: both([0, 128, 18, 150, 18, 168, 0, 168]), pieces: { set: 'normal', two: .4, wet: .1, mud: .15 }, start: ['7........7', '773....477', '777.55.777', '.77....77.', '.77722777.'], things: [['gem', 50, 104], ['pearl', 2, 92], ['pearl', 102, 92]] });

// ---------------------------------------------------------------- Moon: all of it, slowly
world = 4;
L('One Small Fee', '*:4500', '1234', [14, 21], { pieces: { set: 'easy', two: .3 }, tip: 'Everything falls slower here. So can you.' });
L('Crater Rating', 'coin:2', '1234', [15, 23], { pieces: { set: 'normal', two: .3 }, start: ['7........7', '77......77', '4477..7733', '4441..1333', '1111..1111'], things: [['coin', 2, 90], ['coin', 102, 90]] });
L('Light Withdrawal', '2:2500 5:2500', '12345', [22, 32], { pieces: { set: 'tall', two: .35 } });
L('Orbiting Costs', 'pearl:3', '1234', [20, 30], { mask: pegs([30, 116, 8], [90, 116, 8], [60, 138, 8]), pieces: { set: 'normal', two: .35 }, start: ['.22....33.', '1122..3344', '11..44..44', '33......22'], things: [['pearl', 22, 90], ['pearl', 82, 90], ['pearl', 52, 112]] });
L('Dark Side of the Loan', '7:3000', '12345', [22, 33], { pieces: { set: 'normal', two: .4, mud: .1 }, start: ['1...77...2', '11.7777.22', '3377..7744', '7777..7777', '7755775577'] });
L('Astronomical Rates', 'score:2500', '12345', [26, 38], { pieces: { set: 'big', two: .4, wet: .15 }, start: ['aabb..ccdd'] });
L('Lunar Lender', 'bar key', '12345', [22, 34], { mask: [['rod', 24, 130, 48, 142, 7], ['rod', 96, 130, 72, 142, 7]], pieces: { set: 'normal', two: .4, wet: .15 }, start: ['55......44', '55e....d44', '11e.33.d22', '1111..2222'], things: [['bar', 0, 104], ['key', 102, 94]] });
L('The Gap Year', '1:3000 3:3000', '12345', [28, 40], { mask: both([0, 92, 30, 112, 30, 118, 0, 138]), pieces: { set: 'normal', two: .4 } });
L('Space for Rent', '*:7000', '123456', [30, 42], { pieces: { set: 'small', two: .5, wet: .1 }, start: ['77..66..77', '1144..5522'] });
L('Zero G, Zero Percent', 'gem:2', '12345', [24, 37], { mask: [['peg', 60, 168, 26]], pieces: { set: 'normal', two: .4, wet: .2, mud: .1 }, start: ['7........7', '77......77', 'ddd....eee', '33d....e44', '333....444'], things: [['gem', 1, 88], ['gem', 98, 88]] });
L('Eclipse Clause', 'pearl key 6:2500', '123456', [30, 44], { pieces: { set: 'normal', two: .45, wet: .15, mud: .1 }, start: ['...ffff...', '66.f..f.66', '77.f..f.77', '5511..2255', '7777777777'], things: [['pearl', 52, 100], ['key', 4, 82]] });
L('The Big Withdrawal', 'gem bar:2 *:9000', '123456', [38, 54], { mask: [['peg', 30, 104, 6], ['peg', 90, 104, 6]], pieces: { set: 'normal', two: .45, wet: .15, mud: .1 }, start: ['7...55...7', '66..77..44', '666.77.444', '3377..7722', '7711..1177'], things: [['gem', 50, 90], ['bar', 0, 90], ['bar', 94, 90]] });

// Endless: starts friendly, gets busier with every handful of pieces.
export function endless(w, seed = 1) {
  const extra = [{ wet: 0 }, { wet: .2 }, {}, { mud: .22 }, { wet: .12, mud: .12 }][w], gust = w === 2 ? { every: 4, dir: 0 } : w === 4 ? { every: 6, dir: 0 } : null;
  return {
    world: w, n: 0, title: 'Overtime', endless: true, goals: [], colors: [1, 2, 3], pieces: { set: 'easy' }, par: [0, 0], seed, gifts: [['coin', 'shell'], ['coin', 'key'], ['gem', 'bar'], ['pearl', 'shell'], ['gem', 'pearl']][w],
    steps: [{ at: 10, pieces: { set: 'normal' } }, { at: 20, colors: [1, 2, 3, 4], pieces: {} }, { at: 32, pieces: { two: .2, ...extra }, ...(gust && { gust }) }, { at: 50, pieces: { two: .35 } }, { at: 70, colors: [1, 2, 3, 4, 5], pieces: {} }, { at: 95, pieces: { two: .5 } }, { at: 130, colors: [1, 2, 3, 4, 5, 6], pieces: {} }, { at: 170, pieces: { set: 'big', two: .6 } }],
  };
}
