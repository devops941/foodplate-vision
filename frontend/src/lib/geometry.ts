/**
 * Pure 2D geometry helpers for polygon drawing, brush-stroke conversion,
 * bounding boxes, areas, and region merging.
 */

export type Point = [number, number];

/** Clamp a point to image bounds [0..width, 0..height]. */
export function clampPoint(x: number, y: number, width: number, height: number): Point {
  return [
    Math.max(0, Math.min(width, Math.round(x))),
    Math.max(0, Math.min(height, Math.round(y))),
  ];
}

/** Compute [x1, y1, x2, y2] bounding box for a list of points. */
export function polygonBbox(points: Point[]): [number, number, number, number] {
  if (points.length === 0) return [0, 0, 0, 0];
  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;
  for (const [x, y] of points) {
    if (x < minX) minX = x;
    if (y < minY) minY = y;
    if (x > maxX) maxX = x;
    if (y > maxY) maxY = y;
  }
  return [Math.round(minX), Math.round(minY), Math.round(maxX), Math.round(maxY)];
}

/** Shoelace formula for polygon area in square pixels. */
export function polygonArea(points: Point[]): number {
  if (points.length < 3) return 0;
  let sum = 0;
  for (let i = 0; i < points.length; i++) {
    const [x1, y1] = points[i];
    const [x2, y2] = points[(i + 1) % points.length];
    sum += x1 * y2 - x2 * y1;
  }
  return Math.max(1, Math.round(Math.abs(sum) / 2));
}

/** Andrew's monotone chain convex hull for merging multiple regions' vertices. */
export function convexHull(points: Point[]): Point[] {
  if (points.length <= 3) return points;
  const sorted = [...points].sort((a, b) => (a[0] !== b[0] ? a[0] - b[0] : a[1] - b[1]));
  const cross = (o: Point, a: Point, b: Point) =>
    (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

  const lower: Point[] = [];
  for (const p of sorted) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) {
      lower.pop();
    }
    lower.push(p);
  }

  const upper: Point[] = [];
  for (let i = sorted.length - 1; i >= 0; i--) {
    const p = sorted[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) {
      upper.pop();
    }
    upper.push(p);
  }

  lower.pop();
  upper.pop();
  return lower.concat(upper);
}

/** Ramer-Douglas-Peucker polyline simplification. */
function simplifyPoints(points: Point[], epsilon: number): Point[] {
  if (points.length <= 3) return points;
  let maxDist = 0;
  let index = 0;
  const [x1, y1] = points[0];
  const [x2, y2] = points[points.length - 1];
  const dx = x2 - x1;
  const dy = y2 - y1;
  const lenSq = dx * dx + dy * dy;

  for (let i = 1; i < points.length - 1; i++) {
    const [px, py] = points[i];
    let dist: number;
    if (lenSq === 0) {
      dist = Math.hypot(px - x1, py - y1);
    } else {
      const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / lenSq));
      dist = Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
    }
    if (dist > maxDist) {
      maxDist = dist;
      index = i;
    }
  }

  if (maxDist > epsilon) {
    const left = simplifyPoints(points.slice(0, index + 1), epsilon);
    const right = simplifyPoints(points.slice(index), epsilon);
    return left.slice(0, -1).concat(right);
  }
  return [points[0], points[points.length - 1]];
}

/**
 * Convert a brush stroke (array of center points + radius in image pixels)
 * into a clean closed polygon by rasterizing onto a small binary grid
 * and extracting its outer contour via Moore-Neighbor tracing.
 */
export function brushStrokeToPolygon(
  stroke: Point[],
  radius: number,
  imageWidth: number,
  imageHeight: number
): Point[] {
  if (stroke.length === 0) return [];

  const maxGrid = 140;
  const scale = Math.min(1, maxGrid / Math.max(imageWidth, imageHeight));
  const gw = Math.max(16, Math.ceil(imageWidth * scale));
  const gh = Math.max(16, Math.ceil(imageHeight * scale));
  const rGrid = Math.max(1.5, radius * scale);
  const rSq = rGrid * rGrid;

  const grid = new Uint8Array(gw * gh);

  const paintDisk = (cx: number, cy: number) => {
    const minX = Math.max(1, Math.floor(cx - rGrid));
    const maxX = Math.min(gw - 2, Math.ceil(cx + rGrid));
    const minY = Math.max(1, Math.floor(cy - rGrid));
    const maxY = Math.min(gh - 2, Math.ceil(cy + rGrid));
    for (let y = minY; y <= maxY; y++) {
      for (let x = minX; x <= maxX; x++) {
        const dx = x - cx;
        const dy = y - cy;
        if (dx * dx + dy * dy <= rSq) {
          grid[y * gw + x] = 1;
        }
      }
    }
  };

  for (let i = 0; i < stroke.length; i++) {
    const [x0, y0] = stroke[i];
    const gx0 = x0 * scale;
    const gy0 = y0 * scale;
    paintDisk(gx0, gy0);

    if (i > 0) {
      const [xp, yp] = stroke[i - 1];
      const gxp = xp * scale;
      const gyp = yp * scale;
      const dist = Math.hypot(gx0 - gxp, gy0 - gyp);
      const steps = Math.ceil(dist / Math.max(0.5, rGrid * 0.4));
      for (let s = 1; s < steps; s++) {
        const t = s / steps;
        paintDisk(gxp + (gx0 - gxp) * t, gyp + (gy0 - gyp) * t);
      }
    }
  }

  // Find topmost-leftmost filled pixel
  let startX = -1;
  let startY = -1;
  outer: for (let y = 1; y < gh - 1; y++) {
    for (let x = 1; x < gw - 1; x++) {
      if (grid[y * gw + x] === 1) {
        startX = x;
        startY = y;
        break outer;
      }
    }
  }

  if (startX === -1) return [];

  // Moore-Neighbor clockwise directions: N, NE, E, SE, S, SW, W, NW
  const dirs: Point[] = [
    [0, -1],
    [1, -1],
    [1, 0],
    [1, 1],
    [0, 1],
    [-1, 1],
    [-1, 0],
    [-1, -1],
  ];

  const contour: Point[] = [[startX, startY]];
  let cx = startX;
  let cy = startY;
  // Came from West (index 6)
  let backIdx = 6;
  const maxSteps = gw * gh * 2;

  for (let step = 0; step < maxSteps; step++) {
    let found = false;
    for (let i = 1; i <= 8; i++) {
      const dirIdx = (backIdx + i) % 8;
      const nx = cx + dirs[dirIdx][0];
      const ny = cy + dirs[dirIdx][1];
      if (nx >= 0 && nx < gw && ny >= 0 && ny < gh && grid[ny * gw + nx] === 1) {
        if (nx === startX && ny === startY && contour.length > 2) {
          found = true;
          cx = nx;
          cy = ny;
          break;
        }
        contour.push([nx, ny]);
        cx = nx;
        cy = ny;
        backIdx = (dirIdx + 4) % 8;
        found = true;
        break;
      }
    }
    if (!found || (cx === startX && cy === startY && contour.length > 2)) {
      break;
    }
  }

  if (contour.length < 3) {
    const [bx1, by1, bx2, by2] = polygonBbox(stroke);
    const pad = Math.round(radius);
    return [
      clampPoint(bx1 - pad, by1 - pad, imageWidth, imageHeight),
      clampPoint(bx2 + pad, by1 - pad, imageWidth, imageHeight),
      clampPoint(bx2 + pad, by2 + pad, imageWidth, imageHeight),
      clampPoint(bx1 - pad, by2 + pad, imageWidth, imageHeight),
    ];
  }

  const simplified = simplifyPoints(contour, 1.2);
  return simplified.map(([gx, gy]) =>
    clampPoint(gx / scale, gy / scale, imageWidth, imageHeight)
  );
}
