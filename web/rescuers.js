// The For rescuers view: the "Post a pet" form, the model's answer and the payout sheet.
import { inLine } from "./fund.js";
import { BREEDS, COLOURS, FURS, GENDERS, HEALTH, SIZES, STATES, TYPES, YES_NO } from "./labels.js";
import { MIXED_BREED, inTen, readListing, whatMatters } from "./listing.js";
import { predictWait } from "./model.js";
import { makePayouts } from "./payouts.js";
import { RESCUERS } from "./pets.js";
import { $, el, names, rm } from "./ui.js";

const LONG_WAIT = 100; // days
const percent = (chance) => `${Math.round(chance * 100)}%`;
const CHOICES = {
  type: TYPES, gender: GENDERS, colour: COLOURS, colours: [[1, "1"], [2, "2"], [3, "3 or more"]], size: SIZES, fur_length: FURS,
  vaccinated: YES_NO, dewormed: YES_NO, sterilized: YES_NO, health: HEALTH, state: STATES,
};
const START = { gender: 1, colour: 2, colours: 1, size: 2, vaccinated: 3, dewormed: 3, sterilized: 2, state: 41326 };

export function startRescuers(app) {
  const form = $("listing");
  const field = (name) => form.elements.namedItem(name);
  let answer = null; // the last pet the model could read
  let added = 0;
  let posted = false; // true from adding a pet until a detail changes, so a second tap can't add it twice
  let speak = 0;

  function fill(name, list) {
    field(name).replaceChildren(...list.map(([code, text]) => el("option", { value: String(code) }, text)));
  }

  function read() {
    const typed = Object.fromEntries(new FormData(form));
    return readListing({ ...typed, mixed: field("mixed").checked });
  }

  function showHints(wrong) {
    for (const hint of form.querySelectorAll(".hint")) {
      const name = hint.id.replace("hint-", "");
      const bad = wrong.includes(name);
      hint.textContent = bad ? hint.dataset.error : hint.dataset.hint;
      hint.classList.toggle("error", bad);
      field(name).setAttribute("aria-invalid", String(bad));
    }
  }

  function drawAnswer(changing) {
    field("mixed").disabled = Number(field("breed").value) === MIXED_BREED; // already counted as mixed
    const { pet, wrong } = read();
    const ignoreName = wrong.filter((name) => name !== "name"); // the model doesn't use the name
    showHints(changing ? ignoreName : wrong);
    if (ignoreName.length) {
      $("answer-place").textContent = "Fix the marked fields to update this answer.";
      return wrong;
    }
    pet.wait = predictWait(app.model, pet);
    answer = pet;
    const called = pet.name || "Your pet";
    const line = inLine([...app.state.pets.filter((other) => other.rescuer !== "you"), pet]);
    const place = line.indexOf(pet) + 1;
    const tenths = Math.round(pet.wait * 10);
    $("answer-title").textContent = `${inTen(pet.wait)} pets like this were still waiting after 100 days`;
    $("ten").replaceChildren(...Array.from({ length: 10 }, (_, i) => el("span", { className: i < tenths ? "dot on" : "dot" })));
    $("answer-exact").textContent = pet.daysListed > LONG_WAIT
      ? `The model says ${percent(pet.wait)}. But ${called} is already past 100 days, so the days listed decide the place in line.`
      : `The model says ${percent(pet.wait)}. It's an estimate from past listings, not a promise.`;
    $("answer-place").textContent = `${called} would be number ${place} of ${line.length} in line for the fund, among our demo pets.`;
    $("line").replaceChildren(...line.map((other) =>
      el("li", { className: other === pet ? "mine" : "" }, el("span", {}, other === pet ? `${called} (your pet)` : other.name),
        el("span", {}, other.daysListed > LONG_WAIT ? `listed ${other.daysListed} days` : `${percent(other.wait)} chance of a long wait`))));

    const reasons = whatMatters(app.model, pet);
    $("reasons").replaceChildren(...reasons.map((row) =>
      el("li", {}, el("strong", {}, `${row.label}: ${row.value}`),
        el("span", {}, `Typical: ${row.typical}. That would change the answer from ${percent(row.now)} to ${percent(row.then)}.`))));
    if (!reasons.length) $("reasons").replaceChildren(el("li", {}, "Nothing stands out. This pet is close to a typical listing."));

    if (changing) {
      clearTimeout(speak); // wait until typing stops before announcing
      speak = setTimeout(() => ($("answer-spoken").textContent = `${inTen(pet.wait)}. Number ${place} of ${line.length} in line.`), 700);
    }
    return wrong;
  }

  function addPet() {
    const wrong = drawAnswer(false);
    if (wrong.length) {
      field(wrong[0]).focus();
      return;
    }
    const pet = { ...answer, id: `added-${++added}`, rescuer: "you", story: "Added by you, for this visit only." };
    app.state.pets.push(pet);
    posted = true;
    app.redraw();
    $("add-status").focus(); // the button is now off, so focus moves on to the message
  }

  /** A finished month can't take new pets, or its report would change. */
  function drawAdd() {
    const over = Boolean(app.state.report);
    const link = el("a", { href: "#give" }, "Give page");
    $("add").disabled = over || posted;
    if (over) $("add-status").replaceChildren("This month is over. Start a new month on the ", link, " to add a pet.");
    else if (posted) $("add-status").replaceChildren(`Added. See ${answer.name} on the `, link, ", or change a detail to post another pet.");
    else $("add-status").replaceChildren();
  }

  function check(row) {
    const planted = RESCUERS[row.id].planted;
    return el("td", {},
      el("strong", { className: row.hold.length ? "hold" : "" }, row.hold.length ? "Hold for a check" : "Pay"),
      ...row.hold.map((reason) => el("span", { className: "line-below" }, reason)),
      planted && el("span", { className: "tag" }, `Planted for the demo: ${planted}`));
  }

  function drawPayouts() {
    const { report, pets } = app.state;
    if (!report) {
      const button = el("button", { type: "button", className: "button secondary" }, "Jump to month end");
      button.addEventListener("click", () => {
        app.endMonth();
        $("payouts-title").focus();
      });
      $("payouts").replaceChildren(el("p", { className: "strong" }, "The sheet is ready at month end."), button);
      return;
    }
    const rows = makePayouts(pets, RESCUERS, report.rows);
    const sum = (list) => list.reduce((total, row) => total + row.amount, 0);
    const held = sum(rows.filter((row) => row.hold.length));
    $("payouts").replaceChildren(el("table", {},
      el("caption", {}, "This month's made-up rescuers"),
      el("thead", {}, el("tr", {}, ...["Rescuer and pets", "Payout", "Check"].map((text) => el("th", { scope: "col" }, text)))),
      el("tbody", {}, ...rows.map((row) => el("tr", {},
        el("th", { scope: "row" }, RESCUERS[row.id].name, el("span", { className: "line-below" }, names(row.pets.map((pet) => pet.name)))),
        el("td", {}, el("strong", {}, rm(row.amount)), row.fromFund > 0 && el("span", { className: "line-below" }, `${rm(row.fromFund)} from the fund`)),
        check(row)))),
      el("tfoot", {}, el("tr", {}, el("th", { scope: "row" }, "Total"), el("td", {}, el("strong", {}, rm(sum(rows)))),
        el("td", {}, `Equal to the money given to pets. ${rm(held)} is on hold.`)))));
  }

  for (const [name, list] of Object.entries(CHOICES)) fill(name, list);
  fill("breed", BREEDS[1]);
  for (const [name, code] of Object.entries(START)) field(name).value = String(code);

  form.addEventListener("input", (event) => {
    if (event.target.name === "type") fill("breed", BREEDS[field("type").value]);
    drawAnswer(true);
    if (posted) {
      posted = false;
      drawAdd();
    }
  });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const wrong = drawAnswer(false);
    if (wrong.length) field(wrong[0]).focus();
    else $("answer-title").focus();
  });
  $("add").addEventListener("click", addPet);

  return {
    draw() {
      drawAnswer(true);
      drawAdd();
      drawPayouts();
    },
  };
}
