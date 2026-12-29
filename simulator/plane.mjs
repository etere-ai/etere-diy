// A flat part of the build as the photo sees it: homographies, as nine numbers in rows.

/** From a rectangle w by h to four points of the photo: top left, top right, bottom right, bottom left. */
export function plane([[x0, y0], [x1, y1], [x2, y2], [x3, y3]], w, h) {
  const dx = x0 - x1 + x2 - x3, dy = y0 - y1 + y2 - y3;
  const det = (x1 - x2) * (y3 - y2) - (x3 - x2) * (y1 - y2);
  const g = (dx * (y3 - y2) - (x3 - x2) * dy) / det, k = ((x1 - x2) * dy - dx * (y1 - y2)) / det;
  return [(x1 - x0 + g * x1) / w, (x3 - x0 + k * x3) / h, x0, (y1 - y0 + g * y1) / w, (y3 - y0 + k * y3) / h, y0, g / w, k / h, 1];
}

export function through(m, x, y) {
  const z = m[6] * x + m[7] * y + m[8];
  return [(m[0] * x + m[1] * y + m[2]) / z, (m[3] * x + m[4] * y + m[5]) / z];
}

const times = (a, b) => a.map((_, i) => [0, 1, 2].reduce((s, k) => s + a[i - i % 3 + k] * b[3 * k + i % 3], 0));

function inverse([a, b, c, d, e, f, g, h, i]) {
  const det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g);
  return [e * i - f * h, c * h - b * i, b * f - c * e, f * g - d * i, a * i - c * g, c * d - a * f, d * h - e * g, b * g - a * h, a * e - b * d].map((v) => v / det);
}

/** The photo with a face of 100 by 100 turned about its middle, everything else in that plane with it. */
export function turned(face, angle) {
  const c = Math.cos(angle), s = Math.sin(angle);
  return times(times(face, [c, -s, 50 - 50 * c + 50 * s, s, c, 50 - 50 * s - 50 * c, 0, 0, 1]), inverse(face));
}

export const css = ([a, b, c, d, e, f, g, h, i]) => `matrix3d(${[a, d, 0, g, b, e, 0, h, 0, 0, 1, 0, c, f, 0, i].map((v) => (v / i).toFixed(12)).join()})`;
