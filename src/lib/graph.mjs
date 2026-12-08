// 概念の依存グラフを層状に配置する（ビルド時に計算して SVG にする）。
// 層 = 前提をたどった最長の深さ。層の中の並びは前提ノードの位置の平均（重心法）で決める。

/**
 * @param {{ id: string, prerequisites?: string[] }[]} nodes
 * @returns {{ layers: string[][], depth: Map<string, number> }}
 */
export function layerize(nodes) {
  const ids = new Set(nodes.map((n) => n.id));
  const pre = new Map(nodes.map((n) => [n.id, (n.prerequisites ?? []).filter((p) => ids.has(p))]));
  const depth = new Map();
  const visit = (id, seen = new Set()) => {
    if (depth.has(id)) return depth.get(id);
    if (seen.has(id)) throw new Error(`概念の前提関係が循環している: ${id}`);
    seen.add(id);
    const d = Math.max(-1, ...pre.get(id).map((p) => visit(p, seen))) + 1;
    depth.set(id, d);
    return d;
  };
  nodes.forEach((n) => visit(n.id));

  const layers = [];
  for (const n of nodes) (layers[depth.get(n.id)] ??= []).push(n.id);
  // 重心法で 2 回ならべ替え、辺の交差を減らす
  for (let pass = 0; pass < 2; pass++) {
    for (let k = 1; k < layers.length; k++) {
      const pos = new Map();
      for (let j = 0; j < k; j++) layers[j].forEach((id, i) => pos.set(id, i / Math.max(1, layers[j].length - 1)));
      const score = (id) => {
        const ps = pre.get(id).filter((p) => pos.has(p));
        return ps.length ? ps.reduce((s, p) => s + pos.get(p), 0) / ps.length : 0.5;
      };
      layers[k].sort((a, b) => score(a) - score(b));
    }
  }
  return { layers, depth };
}

/**
 * SVG 用の座標を計算する。
 * @returns {{ width: number, height: number, nodes: Map<string, {x:number,y:number}>, edges: {from:string,to:string,d:string}[] }}
 */
export function layout(nodes, { nodeW = 168, nodeH = 44, colGap = 56, rowGap = 14, pad = 16 } = {}) {
  const { layers } = layerize(nodes);
  const maxRows = Math.max(...layers.map((l) => l.length));
  const height = pad * 2 + maxRows * nodeH + (maxRows - 1) * rowGap;
  const width = pad * 2 + layers.length * nodeW + (layers.length - 1) * colGap;
  const pos = new Map();
  layers.forEach((layer, k) => {
    const colH = layer.length * nodeH + (layer.length - 1) * rowGap;
    const y0 = pad + (height - pad * 2 - colH) / 2;
    layer.forEach((id, i) => pos.set(id, { x: pad + k * (nodeW + colGap), y: y0 + i * (nodeH + rowGap) }));
  });
  const ids = new Set(nodes.map((n) => n.id));
  const edges = [];
  for (const n of nodes) {
    for (const p of n.prerequisites ?? []) {
      if (!ids.has(p)) continue;
      const a = pos.get(p);
      const b = pos.get(n.id);
      const x1 = a.x + nodeW;
      const y1 = a.y + nodeH / 2;
      const x2 = b.x;
      const y2 = b.y + nodeH / 2;
      const mx = (x1 + x2) / 2;
      edges.push({ from: p, to: n.id, d: `M${x1} ${y1}C${mx} ${y1} ${mx} ${y2} ${x2} ${y2}` });
    }
  }
  return { width, height, nodes: pos, edges, nodeW, nodeH };
}
