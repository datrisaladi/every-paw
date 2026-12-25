// Runs the trained wait-time model in the browser. The numbers come from model.json,
// written by scripts/export_web_model.py. No pet details leave the visitor's device.

/** Chance (0 to 1) that a pet is still waiting after 100 days. */
export function predictWait(model, pet) {
  const x = model.features.map((name) => {
    const codes = model.codes[name];
    if (!codes) return pet[name] ?? NaN;
    return codes[pet[name]] ?? NaN; // a value the model has never seen counts as missing
  });
  let total = model.start;
  for (const tree of model.trees) {
    let node = tree[0];
    while (node.length > 1) {
      const [feature, test, missingLeft, left, right] = node;
      const value = x[feature];
      const goLeft = Number.isNaN(value) ? missingLeft : Array.isArray(test) ? test.includes(value) : value <= test;
      node = tree[goLeft ? left : right];
    }
    total += node[0];
  }
  return 1 / (1 + Math.exp(-total));
}
