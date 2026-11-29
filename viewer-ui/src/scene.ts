// Coordinate conversions for the 3D panel (W8). Matrices are 4 x 4, row-major, as plain arrays.

export const MM = 0.01; // scene units per millimetre (1 unit = 100 mm)

export type Mat4 = number[];

// Camera field of view, from fx = 667.27 px at 1280 x 720 in results/probes/p2.txt: 2 * atan(640 / 667.27).
export const FOV_H_DEG = 87.6;
export const ASPECT = 16 / 9;
export const CELL_MM = 3.6;

// Rotation matrix (3 x 3, row-major) of an OpenCV Rodrigues vector.
export function rodrigues(r: number[]): number[] {
  const th = Math.hypot(r[0], r[1], r[2]);
  if (th < 1e-12) return [1, 0, 0, 0, 1, 0, 0, 0, 1];
  const [x, y, z] = r.map((v) => v / th);
  const c = Math.cos(th), s = Math.sin(th), C = 1 - c;
  return [
    c + x * x * C, x * y * C - z * s, x * z * C + y * s,
    y * x * C + z * s, c + y * y * C, y * z * C - x * s,
    z * x * C - y * s, z * y * C + x * s, c + z * z * C,
  ];
}

// Pose of the piece (object frame of jigsaw/pose.py: origin at the grid's cell (0, 0) corner, x along
// columns, y along rows, mm) in OpenCV camera coordinates, converted to the three.js frame of the camera:
// F = diag(1, -1, -1) applied to both rotation and translation, then millimetres scaled once.
export function poseToScene(rvec: number[], tvec: number[]): Mat4 {
  const R = rodrigues(rvec);
  const f = [1, -1, -1];
  const m: Mat4 = [];
  for (let i = 0; i < 3; i++) {
    m.push(f[i] * R[3 * i] * MM, f[i] * R[3 * i + 1] * MM, f[i] * R[3 * i + 2] * MM, f[i] * tvec[i] * MM);
  }
  return [...m, 0, 0, 0, 1];
}

// Robot frame (x forward, y left, z up) to three.js (x right, y up, z toward the viewer), so that the
// head's forward axis is -z, the direction the camera looks in the head group.
const C: Mat4 = [0, -1, 0, 0, 0, 0, 1, 0, -1, 0, 0, 0, 0, 0, 0, 1];
const Cinv: Mat4 = [0, 0, -1, 0, -1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1];

// UNVERIFIED: frame of the `head` event pose (robot frame, x forward, z up, metres) is assumed from the
// Reachy Mini SDK docs (reachy_mini get_current_head_pose); no probe has checked it yet. Only the
// rotation is used: the head stays at the scene origin.
export function headToScene(pose: number[]): Mat4 {
  const rot = [...pose.slice(0, 3), 0, ...pose.slice(4, 7), 0, ...pose.slice(8, 11), 0, 0, 0, 0, 1];
  return mul(mul(C, rot), Cinv);
}

export function mul(a: Mat4, b: Mat4): Mat4 {
  const m: Mat4 = new Array(16).fill(0);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) m[4 * i + j] += a[4 * i + k] * b[4 * k + j];
  return m;
}

export function apply(m: Mat4, p: number[]): number[] {
  return [0, 1, 2].map((i) => m[4 * i] * p[0] + m[4 * i + 1] * p[1] + m[4 * i + 2] * p[2] + m[4 * i + 3]);
}

// Unit quaternion [x, y, z, w] of the rotation part of a row-major 4 x 4 matrix (Shepperd's method).
export function quatFromMat4(m: Mat4): [number, number, number, number] {
  const [a, b, c, , d, e, f, , g, h, i] = m;
  const tr = a + e + i;
  let q: [number, number, number, number];
  if (tr > 0) {
    const s = 2 * Math.sqrt(tr + 1);
    q = [(h - f) / s, (c - g) / s, (d - b) / s, s / 4];
  } else if (a > e && a > i) {
    const s = 2 * Math.sqrt(1 + a - e - i);
    q = [s / 4, (b + d) / s, (c + g) / s, (h - f) / s];
  } else if (e > i) {
    const s = 2 * Math.sqrt(1 + e - a - i);
    q = [(b + d) / s, s / 4, (f + h) / s, (c - g) / s];
  } else {
    const s = 2 * Math.sqrt(1 + i - a - e);
    q = [(c + g) / s, (f + h) / s, s / 4, (d - b) / s];
  }
  const n = Math.hypot(...q);
  return q.map((v) => v / n) as [number, number, number, number];
}

// Fraction of the way to move toward a target after dtMs, for exponential easing with time constant tauMs.
export function easeFactor(dtMs: number, tauMs: number): number {
  return 1 - Math.exp(-dtMs / tauMs);
}

// [width, height] in mm of the read grid, cells = [rows, cols]; one piece (36 x 36) without cells.
export function pieceSizeMm(cells: [number, number] | null | undefined): [number, number] {
  return cells ? [cells[1] * CELL_MM, cells[0] * CELL_MM] : [36, 36];
}

// Opacity of the piece: 1 while it has a pose (sinceNullMs null), then down to 0 over fadeMs after holdMs.
export function fade(sinceNullMs: number | null, holdMs = 0, fadeMs = 500): number {
  if (sinceNullMs === null) return 1;
  return Math.min(1, Math.max(0, 1 - (sinceNullMs - holdMs) / fadeMs));
}
