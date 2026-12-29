// Signed distance shapes and a mesher (naive surface nets): gives closed, smooth, organic meshes from a few numbers.
export type Field = (x: number, y: number, z: number) => number
export const smin = (a: number, b: number, k: number) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25 }
export const smax = (a: number, b: number, k: number) => -smin(-a, -b, k)
export const clamp = (v: number, a = 0, b = 1) => v < a ? a : v > b ? b : v
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t
export const smooth = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t) }

export function ellipsoid(x: number, y: number, z: number, cx: number, cy: number, cz: number, rx: number, ry: number, rz: number) {
  const px = x - cx, py = y - cy, pz = z - cz
  const k0 = Math.sqrt(px * px / (rx * rx) + py * py / (ry * ry) + pz * pz / (rz * rz))
  if (k0 < 1e-6) return -Math.min(rx, ry, rz)
  const k1 = Math.sqrt(px * px / (rx * rx * rx * rx) + py * py / (ry * ry * ry * ry) + pz * pz / (rz * rz * rz * rz))
  return k0 * (k0 - 1) / k1
}
export type V3 = readonly [number, number, number]
export function capsule(x: number, y: number, z: number, a: V3, b: V3, r1: number, r2: number) {
  const bx = b[0] - a[0], by = b[1] - a[1], bz = b[2] - a[2], px = x - a[0], py = y - a[1], pz = z - a[2]
  const t = clamp((px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz))
  const qx = px - bx * t, qy = py - by * t, qz = pz - bz * t
  return Math.sqrt(qx * qx + qy * qy + qz * qz) - (r1 + (r2 - r1) * t)
}
export interface RawMesh { pos: number[]; nor: number[]; idx: number[] }

export function gradient(f: Field, x: number, y: number, z: number, e = 0.0012): [number, number, number] {
  const gx = f(x + e, y, z) - f(x - e, y, z), gy = f(x, y + e, z) - f(x, y - e, z), gz = f(x, y, z + e) - f(x, y, z - e)
  const l = Math.sqrt(gx * gx + gy * gy + gz * gz) || 1
  return [gx / l, gy / l, gz / l]
}

export function meshField(f: Field, min: V3, max: V3, cell: number): RawMesh {
  const nx = Math.ceil((max[0] - min[0]) / cell) + 1, ny = Math.ceil((max[1] - min[1]) / cell) + 1, nz = Math.ceil((max[2] - min[2]) / cell) + 1
  const v = new Float32Array(nx * ny * nz), id = (i: number, j: number, k: number) => i + nx * (j + ny * k)
  // coarse skip: a block far from the surface cannot contain it
  const B = 4
  v.fill(1)
  for (let k = 0; k < nz; k += B) for (let j = 0; j < ny; j += B) for (let i = 0; i < nx; i += B) {
    const c = f(min[0] + (i + B / 2) * cell, min[1] + (j + B / 2) * cell, min[2] + (k + B / 2) * cell)
    const far = Math.abs(c) > cell * B * 1.9
    for (let kk = k; kk < Math.min(k + B, nz); kk++) for (let jj = j; jj < Math.min(j + B, ny); jj++) for (let ii = i; ii < Math.min(i + B, nx); ii++)
      v[id(ii, jj, kk)] = far ? c : f(min[0] + ii * cell, min[1] + jj * cell, min[2] + kk * cell)
  }
  const pos: number[] = [], nor: number[] = [], idx: number[] = [], vid = new Int32Array(nx * ny * nz).fill(-1)
  const C = [[0,0,0],[1,0,0],[0,1,0],[1,1,0],[0,0,1],[1,0,1],[0,1,1],[1,1,1]], E = [[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]]
  const g = new Float32Array(8)
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let m = 0
    for (let c = 0; c < 8; c++) { g[c] = v[id(i + C[c][0], j + C[c][1], k + C[c][2])]; if (g[c] < 0) m |= 1 << c }
    if (m === 0 || m === 255) continue
    let sx = 0, sy = 0, sz = 0, n = 0
    for (const [a, b] of E) if ((g[a] < 0) !== (g[b] < 0)) {
      const t = g[a] / (g[a] - g[b])
      sx += lerp(C[a][0], C[b][0], t); sy += lerp(C[a][1], C[b][1], t); sz += lerp(C[a][2], C[b][2], t); n++
    }
    let x = min[0] + (i + sx / n) * cell, y = min[1] + (j + sy / n) * cell, z = min[2] + (k + sz / n) * cell
    const q = gradient(f, x, y, z), d = clamp(f(x, y, z), -cell * .5, cell * .5) // one step onto the true surface
    x -= q[0] * d; y -= q[1] * d; z -= q[2] * d
    vid[id(i, j, k)] = pos.length / 3
    pos.push(x, y, z); nor.push(...gradient(f, x, y, z))
  }
  const quad = (a: number, b: number, c: number, d: number, flip: boolean) => { if (a < 0 || b < 0 || c < 0 || d < 0) return; flip ? idx.push(a, c, b, a, d, c) : idx.push(a, b, c, a, c, d) }
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const s = v[id(i, j, k)] < 0
    if (s !== v[id(i + 1, j, k)] < 0) quad(vid[id(i, j - 1, k - 1)], vid[id(i, j, k - 1)], vid[id(i, j, k)], vid[id(i, j - 1, k)], !s)
    if (s !== v[id(i, j + 1, k)] < 0) quad(vid[id(i - 1, j, k - 1)], vid[id(i - 1, j, k)], vid[id(i, j, k)], vid[id(i, j, k - 1)], !s)
    if (s !== v[id(i, j, k + 1)] < 0) quad(vid[id(i - 1, j - 1, k)], vid[id(i, j - 1, k)], vid[id(i, j, k)], vid[id(i - 1, j, k)], !s)
  }
  return { pos, nor, idx }
}
/** move a point out of a field until it is `margin` clear of it */
export function pushOut(f: Field, p: [number, number, number], margin: number): [number, number, number] {
  let [x, y, z] = p
  for (let i = 0; i < 6; i++) { const d = f(x, y, z); if (d >= margin) break; const g = gradient(f, x, y, z); x += g[0] * (margin - d); y += g[1] * (margin - d); z += g[2] * (margin - d) }
  return [x, y, z]
}
