// The How it works view: plays one simulated month under two rules, side by side.
import { TILE, drawing, paint, tile } from "./faces.js";
import { DAYS, LENGTH, momentAt, monthAt } from "./replay.js";
import { $, el, rm } from "./ui.js";

const RULES = ["none", "ours"];
// Averages over many simulated months, from reports/policies.md: [no fund, our rule].
const AVERAGES = { 10: ["6%", "21%"], 35: ["16%", "78%"], 90: ["37%", "100%"] };
const LEGEND = [
  ["Still hungry", { part: 0.4 }],
  ["Full bowl", { part: 1, full: true }],
  ["Had a second helping", { part: 1, full: true, seconds: true }],
  ["Gone home", { home: true }],
];

export function startHow(app) {
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  let time = 0; // milliseconds into the replay
  let playing = false;
  let last = 0;
  let frame = 0;

  const donors = () => document.querySelector('input[name="donors"]:checked').value;
  const put = (id, text) => { if ($(id).textContent !== text) $(id).textContent = text; };

  function dayWords(moment) {
    if (moment.over) return "Month over";
    return moment.paid > 0 ? "Month end: the fund pays out" : `Day ${Math.floor(moment.day)} of ${DAYS}`;
  }

  function buttonWords(moment) {
    if (still.matches) return moment.over ? "Show day 0" : "Show month end"; // no movement, only the two ends
    if (playing) return "Pause";
    if (moment.over) return "Replay";
    return time ? "Play" : "Play the month";
  }

  function drawGrid(canvas, pets) {
    const width = canvas.clientWidth;
    if (!width) return; // the view is hidden
    const across = width < 420 ? 15 : 10; // more, smaller bowls on a phone, so both grids fit on the screen
    const cell = width / across;
    const tall = cell * (TILE.height / TILE.width) + 4;
    const height = Math.round(Math.ceil(pets.length / across) * tall);
    const sharp = Math.min(devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(width * sharp) || canvas.height !== Math.round(height * sharp)) {
      canvas.width = Math.round(width * sharp);
      canvas.height = Math.round(height * sharp);
      canvas.style.height = `${height}px`;
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(sharp, 0, 0, sharp, 0, 0);
    ctx.clearRect(0, 0, width, height);
    pets.forEach((pet, i) => {
      const x = (i % across) * cell, y = Math.floor(i / across) * tall;
      if (pet.justFed && !pet.home) {
        ctx.fillStyle = "#ffe3ab";
        ctx.fillRect(x + 1, y + 1, cell - 2, tall - 2);
      }
      const look = tile({ part: pet.got / pet.bowl, full: pet.full, seconds: pet.seconds, home: pet.home });
      paint(ctx, look, x + cell * 0.05, y + 2, (cell * 0.9) / TILE.width);
    });
  }

  function draw() {
    const { basic, levels } = app.months;
    const moment = momentAt(time);
    const full = {};
    let waiting = 0;
    for (const rule of RULES) {
      const month = monthAt(levels[donors()], basic, rule, moment);
      full[rule] = month.full;
      waiting = month.waiting; // the same under both rules
      put(`${rule}-full`, String(month.full));
      put(`${rule}-of`, `of ${month.waiting} pets still waiting have a full bowl`);
      if (rule === "ours") put("ours-fund", rm(Math.round(month.fund / 100) * 100));
      drawGrid($(`${rule}-grid`), month.pets);
    }
    put("day", dayWords(moment));
    put("play", buttonWords(moment));
    const verdict = `This simulated month ends with ${waiting} pets still waiting. ${full.none} have a full bowl with no fund, and ${full.ours} under our rule.`;
    put("verdict", moment.over ? verdict : "");
  }

  function tick(now) {
    if (!playing) return;
    if ($("view-how").hidden) playing = false;
    time = Math.min(LENGTH, time + Math.min(100, now - last)); // a slow frame never skips ahead by much
    last = now;
    if (time >= LENGTH) playing = false;
    draw();
    if (playing) frame = requestAnimationFrame(tick);
  }

  function play() {
    if (still.matches) time = momentAt(time).over ? 0 : LENGTH;
    else if (playing) playing = false;
    else {
      if (time >= LENGTH) time = 0;
      playing = true;
      last = performance.now();
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(tick);
    }
    draw();
  }

  function changeLevel() {
    const [none, ours] = AVERAGES[donors()];
    put("typical", `Over many simulated months, ${ours} of waiting pets reach basic care under our rule at this level, against ${none} with no fund.`);
    playing = false;
    time = still.matches ? LENGTH : 0;
  }

  $("legend").replaceChildren(
    ...LEGEND.map(([text, look]) => el("li", {}, drawing(tile(look), TILE.width, TILE.height, "tile"), text)),
    el("li", {}, el("span", { className: "swatch" }), "Just got food"),
  );
  $("play").addEventListener("click", play);
  for (const choice of document.querySelectorAll('input[name="donors"]')) {
    choice.addEventListener("change", () => {
      changeLevel();
      if (still.matches) draw();
      else play();
    });
  }
  new ResizeObserver(draw).observe($("ours-grid"));
  changeLevel();

  return { show: draw };
}
