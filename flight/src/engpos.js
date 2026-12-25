// engpos.js - exits of the nozzles in vehicle coordinates: x, y, z, radius
const D2R = Math.PI / 180, pol = (r, a, z) => [r * Math.cos(a * D2R), r * Math.sin(a * D2R), z];
export const ENG = { booster: [...[0, 108, 252].map(a => pol(1.0, a, -.5)), ...Array.from({ length: 10 }, (_, i) => pol(2.52, 18 + 36 * i, -.2)), ...Array.from({ length: 20 }, (_, i) => pol(4.4, 9 + 18 * i, 0))].map(p => [...p, .64]), ship: [...[0, 120, 240].map(a => [...pol(1.02, a, .32), .64]), ...[60, 180, 300].map(a => [...pol(2.98, a, .3), 1.18])] };
