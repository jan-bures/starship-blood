// worker.js - builds the parts of the flight scene; everything that moves in the film keeps its own node
import { pack3, buffers } from '../../viewer/src/mesh.js'; import { NODES, MOVE } from './nodes.js';
self.onmessage = e => { const { id, part, q } = e.data; try { const g = pack3(NODES[part](q), MOVE[part]); self.postMessage({ id, groups: g }, buffers(g)); } catch (err) { self.postMessage({ id, error: String(err && err.stack || err) }); } };
