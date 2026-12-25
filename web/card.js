// The dinner card: a picture drawn in the browser. Nothing is sent anywhere.
import { bowl, face, paint } from "./faces.js";

const SIZE = 1080;
const WIDTH = SIZE - 200; // room for text
const FONT = '"Segoe UI Variable Display", "Segoe UI", system-ui, sans-serif';

/** Break text into lines that fit the card at the current font size. */
function wrap(ctx, text) {
  const lines = [""];
  for (const word of text.split(" ")) {
    const longer = `${lines.at(-1)} ${word}`.trim();
    if (ctx.measureText(longer).width <= WIDTH || !lines.at(-1)) lines[lines.length - 1] = longer;
    else lines.push(word);
  }
  return lines;
}

/** Write centred text. `tries` lists [font size, most lines], best first; the last one is used if nothing fits. */
function write(ctx, text, y, tries, weight = 400, colour = "#1b2530") {
  let lines, size;
  for (const [trySize, most] of tries) {
    size = trySize;
    ctx.font = `${weight} ${size}px ${FONT}`;
    lines = wrap(ctx, text);
    if (lines.length <= most) break;
  }
  ctx.fillStyle = colour;
  const step = size * 1.15;
  lines.forEach((line, i) => ctx.fillText(line, SIZE / 2, y + (i - (lines.length - 1) / 2) * step, WIDTH)); // squeezes a very long name
}

export function drawCard(canvas, { pet, part, title, lines }) {
  const ctx = canvas.getContext("2d");
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillStyle = "#ffe9bd";
  ctx.fillRect(0, 0, SIZE, SIZE);
  ctx.fillStyle = "#fff";
  ctx.beginPath();
  ctx.roundRect(50, 50, SIZE - 100, SIZE - 100, 48);
  ctx.fill();
  paint(ctx, face(pet), 330, 118, 3.5);
  paint(ctx, bowl(part), 300, 416, 4);
  write(ctx, title, 744, [[68, 1], [60, 1], [54, 1], [60, 2], [52, 2], [44, 2]], 700);
  lines.forEach((line, i) => write(ctx, line, 856 + i * 50, [[36, 1], [30, 1]]));
  write(ctx, "Demo from Every Paw. No real payment was made.", 980, [[28, 1]], 400, "#556270");
}

/** Download the card as a PNG. Returns false if the browser can't make one. */
export async function saveCard(canvas) {
  const blob = await new Promise((done) => canvas.toBlob(done, "image/png"));
  if (!blob) return false;
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "every-paw-dinner-card.png";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  return true;
}
