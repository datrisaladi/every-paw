// Every drawing is a list of shapes, so the same picture can go on the page (SVG) or on a canvas.

const oval = (cx, cy, rx, ry = rx) => `M${cx - rx} ${cy}a${rx} ${ry} 0 1 0 ${2 * rx} 0a${rx} ${ry} 0 1 0 ${-2 * rx} 0z`;

const DARK = "#1d1a17";
const COATS = { // by PetFinder.my colour code: main colour, lighter shade
  1: ["#3a3c43", "#7b7f89"],
  2: ["#80573c", "#dcbd9e"],
  3: ["#dd9a45", "#fbe3bd"],
  4: ["#e3b95f", "#fdf1d2"],
  5: ["#e6d2b0", "#fffaf0"],
  6: ["#8b95a3", "#e3e8ed"],
  7: ["#f1ede6", "#ffffff"],
};

/** A pet's face, 120 wide and 110 high, drawn from its type, age, colours and fur. */
export function face(pet) {
  const [coat, light] = COATS[pet.colour] ?? COATS[2];
  const second = pet.colours < 2 ? light : pet.colour === 7 ? "#d3a878" : "#fff6e8";
  const edge = { stroke: "#1b253033", width: 1.5 };
  const eye = pet.age_months < 12 ? 9 : 7;
  const ears =
    pet.type === 2
      ? [{ d: "M24 46 27 12 53 30zM96 46 93 12 67 30z", fill: coat, ...edge }, { d: "M31 33l1-12 10 8zM89 33l-1-12-10 8z", fill: second }]
      : [{ d: "M31 29C8 25 8 62 18 75c10 4 15-14 17-31zM89 29c23-4 23 33 13 46-10 4-15-14-17-31z", fill: coat, stroke: "#1b253055", width: 2 }];
  const cheeks = pet.fur_length === 3 ? [{ d: "M27 60l-9 12 12-2-4 13 15-7zM93 60l9 12-12-2 4 13-15-7z", fill: coat, ...edge }] : [];
  const patch = pet.colours > 2 ? [{ d: oval(76, 50, 14, 13), fill: second }] : [];
  const extra =
    pet.type === 2
      ? [{ d: "M36 71H16M36 77l-18 5M84 71h20M84 77l18 5", stroke: "#1b253066", width: 2 }]
      : [{ d: "M55 85c0 11 10 11 10 0z", fill: "#d9606b" }];
  return [
    ...ears,
    ...cheeks,
    { d: oval(60, 58, 37, 35), fill: coat, ...edge },
    ...patch,
    { d: oval(60, 75, 20, 15), fill: second },
    { d: oval(45, 53, eye) + oval(75, 53, eye), fill: "#fff" },
    { d: oval(46, 54, eye - 2.5) + oval(74, 54, eye - 2.5), fill: DARK },
    { d: oval(48, 51.5, 1.6) + oval(76, 51.5, 1.6), fill: "#fff" },
    { d: "M54 68h12l-6 7z", fill: DARK },
    { d: "M60 75v5m0 0c-2 5-9 5-11 1m11-1c2 5 9 5 11 1", stroke: DARK, width: 2 },
    ...extra,
  ];
}

/** The big bowl, 120 wide and 58 high. `part` is how full it is, from 0 to 1. */
export function bowl(part) {
  const heap = part > 0 ? 6 + Math.min(1, part) * 26 : 0;
  const food = { d: `M14 28C26 ${28 - heap} 94 ${28 - heap} 106 28c-10 8-82 8-92 0z`, fill: "#f0a92b" };
  return [
    { d: oval(60, 28, 50, 7), fill: "#7f1f18" },
    ...(heap ? [food] : []),
    { d: "M8 28h104l-12 26a4 4 0 0 1-4 3H24a4 4 0 0 1-4-3z", fill: "#c8382e" },
  ];
}

export const TILE = { width: 44, height: 36 };

/** A small bowl for the table and the replay: hollow until it is full. A pet that went home becomes a pale house. */
export function tile({ part = 0, full = false, seconds = false, home = false }) {
  if (home) return [{ d: "M22 7l14 11h-4v13H12V18H8z", fill: "#c9d4dc" }];
  const heap = part > 0 ? 3 + Math.round(Math.min(1, part) * 10) * 1.2 : 0;
  return [
    ...(heap ? [{ d: `M7 19C13 ${19 - heap} 31 ${19 - heap} 37 19z`, fill: "#f0a92b" }] : []),
    { d: "M5 19h34l-5 12a3 3 0 0 1-3 2H13a3 3 0 0 1-3-2z", fill: full ? "#c8382e" : "#fff", stroke: "#c8382e", width: 2 },
    ...(seconds ? [{ d: oval(22, 5.5, 3.5), fill: "#7f1f18" }] : []),
  ];
}

const SVG = "http://www.w3.org/2000/svg"; // a name the browser needs, not a web request

/** Put shapes on the page. The words beside a drawing always say the same thing, so it is hidden from screen readers. */
export function drawing(shapes, width, height, className = "") {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", className);
  for (const { d, fill = "none", stroke, width: line } of shapes) {
    const path = document.createElementNS(SVG, "path");
    path.setAttribute("d", d);
    path.setAttribute("fill", fill);
    if (stroke) {
      path.setAttribute("stroke", stroke);
      path.setAttribute("stroke-width", line);
      path.setAttribute("stroke-linecap", "round");
      path.setAttribute("stroke-linejoin", "round");
    }
    svg.append(path);
  }
  return svg;
}

const paths = new Map(); // the replay draws 200 bowls a frame, so keep each path once it is built

/** Draw shapes on a canvas with their top left corner at x, y. */
export function paint(ctx, shapes, x, y, scale) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale, scale);
  ctx.lineCap = ctx.lineJoin = "round";
  for (const { d, fill, stroke, width } of shapes) {
    if (!paths.has(d)) paths.set(d, new Path2D(d));
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill(paths.get(d));
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = width;
      ctx.stroke(paths.get(d));
    }
  }
  ctx.restore();
}
