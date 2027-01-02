// Every number and name that more than one file needs.
export const CELL = 24;              // one block is CELL x CELL grains
export const COLS = 10, ROWS = 14;   // vault inside, in blocks
export const GW = COLS * CELL, GH = ROWS * CELL; // vault inside, in grains (240 x 336): fine sand
export const PH = 256;               // the picture is GW x PH, from the top; the counter is the 80 rows under it
export const LIMIT = PH + 12;        // sand waiting on the counter above this row means overflow

// What a grain can be. 1-6 are colours.
export const EMPTY = 0, SILT = 7, WALL = 8, THING = 9;

// Worlds. sand = [dark, main, light] for colours 1-6; glow = light in the vault; gravity 1 = normal
export const WORLDS = [
  { id: 'beach', colors: ['Red', 'Yellow', 'Blue', 'Purple', 'Green', 'White'], name: 'Beach Branch', line: 'Opening hours: low tide.', gravity: 1, inside: ['#2a2140', '#1a1630'], glow: '#ffd9a0',
    sand: [['#c23a2b', '#f2644b', '#ff9a7c'], ['#c98a12', '#ffc63a', '#ffe58a'], ['#12788a', '#27b5c4', '#8be6ea'], ['#5a3aa6', '#8d63e0', '#c3a4ff'], ['#3d8a2e', '#74c84a', '#bdf08a'], ['#c9bda6', '#f5ecd8', '#ffffff']] },
  { id: 'harbour', colors: ['Red', 'Orange', 'Blue', 'Green', 'Purple', 'White'], name: 'Harbour Branch', line: 'Please do not feed the gulls. They have loans.', gravity: 1, inside: ['#2b1c3d', '#170f2a'], glow: '#ffb59a',
    sand: [['#b3274a', '#ee4a6b', '#ff93a6'], ['#c9761a', '#ff9f3d', '#ffcf8c'], ['#1c5aa8', '#3f8ef0', '#9cc8ff'], ['#14806a', '#2fc9a0', '#98f2d4'], ['#6c3596', '#a95fd8', '#dbadf8'], ['#c4b8c9', '#f3eaf5', '#ffffff']] },
  { id: 'desert', colors: ['Red', 'Yellow', 'Blue', 'Pink', 'Green', 'White'], name: 'Desert Branch', line: 'Our largest deposit. We are not sure whose.', gravity: 1, inside: ['#3a1f24', '#22121c'], glow: '#ffc070',
    sand: [['#a82a1c', '#e2502f', '#ff8f66'], ['#d39a17', '#ffd24a', '#fff0a3'], ['#0f6f78', '#1fa9ad', '#86e0dc'], ['#7a2f6b', '#bf58a5', '#ee9fd6'], ['#5f7d1f', '#a3c83c', '#dbf08c'], ['#cdb9a0', '#f8e9d2', '#ffffff']] },
  { id: 'deepsea', colors: ['Pink', 'Yellow', 'Blue', 'Green', 'Orange', 'White'], name: 'Deep Sea Branch', line: 'Liquid assets only.', gravity: 0.55, inside: ['#0d2a40', '#081828'], glow: '#7ff0e6',
    sand: [['#c43565', '#ff5c8f', '#ffa6c2'], ['#c7a21a', '#ffe04f', '#fff5a8'], ['#1f63c9', '#4a9bff', '#a8d2ff'], ['#10917a', '#35e0b5', '#a6ffe4'], ['#c2581c', '#ff8a3c', '#ffc494'], ['#aac3cc', '#e6f6fa', '#ffffff']] },
  { id: 'moon', colors: ['Red', 'Yellow', 'Blue', 'Purple', 'Green', 'White'], name: 'Moon Branch', line: 'No tides, no opening hours, no air.', gravity: 0.4, inside: ['#1b1b33', '#0c0c1c'], glow: '#bcd0ff',
    sand: [['#c2304f', '#ff5470', '#ff9fae'], ['#c98f1f', '#ffc64a', '#ffe79d'], ['#2b6fd6', '#58a6ff', '#b0d6ff'], ['#7a48d1', '#aa7cff', '#d8c2ff'], ['#1e9a6c', '#46dd9c', '#b2ffd9'], ['#9fa3b5', '#e2e5f0', '#ffffff']] },
];

// Things to bring down to the floor. Size in grains, drawn from assets/vault/<id>.webp
export const THINGS = {
  coin: { w: 32, h: 32, name: 'Gold coin' }, pearl: { w: 32, h: 32, name: 'Pearl' }, bar: { w: 52, h: 28, name: 'Gold bar' },
  shell: { w: 44, h: 40, name: 'Shell' }, key: { w: 28, h: 52, name: 'Vault key' }, gem: { w: 40, h: 36, name: 'Gem' },
};

export const TOOLS = {
  pinch: { name: 'Pinch', text: 'Tap a colour. Pinch lifts the whole patch out, from anywhere.', cost: 14400 },
  tilt: { name: 'Tilt', text: 'Tips everything on the counter into the right buckets.', cost: 10400 },
  swap: { name: 'Swap', text: 'Trades the buckets on the belt for the next ones in line.', cost: 5200 },
};
