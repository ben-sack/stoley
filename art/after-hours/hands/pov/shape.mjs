// The change that each hand has round its thumb: see corrective.py. Shared by the browser layer and dump.mjs. Changes position (metres) and normal in place.
export function reshape(buffer, [start, n], position, normal) {
  const pad = (n % 2) * 2, id = new Uint16Array(buffer, start, n), d = new Int16Array(buffer, start + n * 2 + pad, n * 3), m = new Int8Array(buffer, start + n * 8 + pad * 2, n * 3)
  for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) { position[id[i] * 3 + c] += d[i * 3 + c] * 1e-6; if (normal) normal[id[i] * 3 + c] = m[i * 3 + c] / 127 }
}
