// The Give view: the shared fund, the pets and the month-end report.
import { bowlOf, inLine, isHungry, room, secondsOpen } from "./fund.js";
import { TILE, bowl, drawing, face, tile } from "./faces.js";
import { startGifts } from "./gift.js";
import { describe } from "./pets.js";
import { $, el, names, rm } from "./ui.js";

const PLACES = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"];
const placeText = (place) => PLACES[place - 1] ?? `number ${place}`;
const count = (n) => `${n} ${n === 1 ? "pet" : "pets"}`;

/** One plain sentence on why the fund helped this pet. It never says how long a pet may wait. */
export function whyThisPet(pet, row) {
  if (row.bowl) return `${pet.name} had no full bowl and was ${placeText(row.place)} in line.`;
  return "Every pet had a full bowl, so the fund shared what was left by how much each pet still needed.";
}

function statusText(pet, seconds) {
  if (seconds) return pet.got < pet.need ? `${rm(pet.got)} of ${rm(pet.need)} for the month` : "Full for the month";
  const one = bowlOf(pet);
  if (pet.got > one) return `Full bowl, and ${rm(pet.got - one)} more kept for ${pet.name}`;
  if (pet.got === one) return `Full bowl: ${rm(one)}`;
  return pet.got ? `${rm(pet.got)} of ${rm(one)} for one bowl` : `Empty bowl. One bowl is ${rm(one)}`;
}

export function startGive(app) {
  const gifts = startGifts(app, afterGift, backToPage);

  function action(pet, seconds) {
    if (app.state.report) return el("p", { className: "note" }, "Gifts open again next month.");
    if (room(pet, app.state.pets)) {
      const text = seconds ? `Give ${pet.name} more` : `Fill ${pet.name}'s bowl`;
      return el("button", { type: "button", className: "button", id: `pick-${pet.id}`, onclick: () => gifts.open(pet) }, text);
    }
    return el("p", { className: "note" }, seconds ? "Thank you. Nothing more needed this month." : "You can give more when every pet has a bowl.");
  }

  function card(pet, seconds) {
    const part = pet.got / (seconds ? pet.need : bowlOf(pet));
    return el("li", { className: "pet" },
      drawing(face(pet), 120, 110, "portrait"),
      el("div", { className: "words" },
        el("h3", {}, pet.name),
        el("p", { className: "about" }, describe(pet)),
        el("p", {}, pet.story)),
      el("div", { className: "care" }, drawing(bowl(part), 120, 58, "bowl"), el("p", { className: "strong" }, statusText(pet, seconds))),
      action(pet, seconds));
  }

  function group(title, note, pets, seconds) {
    if (!pets.length) return null;
    return el("section", { className: "group" },
      el("h2", { tabIndex: -1 }, title),
      el("p", { className: "soft" }, note),
      el("ul", { className: "pets" }, ...pets.map((pet) => card(pet, seconds))));
  }

  function groups() {
    const here = app.state.pets.filter((pet) => !pet.home);
    const hungry = here.filter(isHungry);
    const fed = here.filter((pet) => !isHungry(pet));
    const gone = app.state.pets.filter((pet) => pet.home);
    const over = Boolean(app.state.report);
    const stillNeed = `${count(hungry.length)} still ${hungry.length === 1 ? "needs" : "need"}`;
    const parts = hungry.length
      ? [
          group(
            over ? "Still without a full bowl" : "Needs a bowl",
            over ? "These pets ended the month without a full bowl." : "One bowl is basic care: a quarter of what a pet needs each month.",
            hungry, false),
          group(
            "Fed this month",
            over ? "Each of these pets had a full bowl." : `${stillNeed} a bowl. Then these pets can have more.`,
            fed, false),
        ]
      : [
          group(
            over ? "Everyone has eaten" : "Everyone has eaten. You can give more now.",
            "Bowls now show the whole month.",
            here.filter((pet) => pet.got < pet.need), true),
          group("Full for the month", "These pets have everything they need until next month.", here.filter((pet) => pet.got >= pet.need), true),
        ];
    const goodbyes = gone.map((pet) =>
      el("p", { className: "gone" }, drawing(face(pet), 120, 110, "small-face"),
        el("span", {}, `${pet.name} found a home this month. The ${rm(pet.got)} given to ${pet.name} still goes to the rescuer who paid for the care.`)));
    return [...parts, ...goodbyes].filter(Boolean);
  }

  function drawFund() {
    const { fund, pets, report } = app.state;
    const here = pets.filter((pet) => !pet.home);
    const eaten = here.filter((pet) => !isHungry(pet));
    const next = inLine(pets).filter(isHungry).slice(0, 3).map((pet) => pet.name);
    $("fund-amount").textContent = rm(fund);
    if (report) $("fund-next").textContent = "This month's fund has been shared out.";
    else if (next.length) $("fund-next").textContent = `Next in line: ${names(next)}`;
    else $("fund-next").textContent = "Next: shared by how much each pet still needs";
    $("table-count").textContent = secondsOpen(pets) ? "Everyone has eaten" : `${eaten.length} of ${here.length} pets have eaten`;
    $("table").replaceChildren(
      ...here.map((pet) => drawing(tile({ part: pet.got / bowlOf(pet), full: !isHungry(pet), seconds: pet.got > bowlOf(pet) }), TILE.width, TILE.height)),
    );
    $("month-end").hidden = Boolean(report);
  }

  function helped(row, i) {
    const pet = app.state.pets.find((p) => p.id === row.id);
    let got = "a full bowl";
    if (!row.bowl) got = "towards the rest of the month";
    else if (isHungry(pet)) got = "part of a bowl, all the fund had left";
    else if (row.extra) got = "a full bowl and a share of what was left";
    return el("li", {},
      drawing(face(pet), 120, 110, "small-face"),
      el("div", {},
        el("p", {}, el("strong", {}, `${pet.name}: ${rm(row.bowl + row.extra)}`), `, ${got}`),
        el("details", { open: i === 0 },
          el("summary", {}, "Why this pet?", el("span", { className: "spoken" }, ` (${pet.name})`)),
          el("p", {}, whyThisPet(pet, row)))));
  }

  function drawReport() {
    const { report, pets, fund, gifts: given } = app.state;
    $("report").hidden = !report;
    if (!report) return;
    const rows = report.rows.filter((row) => row.bowl + row.extra > 0);
    const hungry = pets.filter(isHungry).length;
    const result = hungry ? `${count(hungry)} still ${hungry === 1 ? "has" : "have"} no full bowl.` : "Every pet has a full bowl.";
    const passedOn = given.reduce((sum, gift) => sum + gift.toFund, 0);
    $("report").replaceChildren(
      el("h2", { id: "report-title", tabIndex: -1 }, rows.length ? `Month end: the fund helped ${count(rows.length)}` : "Month end: the fund was empty"),
      el("p", {}, `${rm(report.spent)} shared. ${result}${fund ? ` ${rm(fund)} is left for next month.` : ""}`),
      passedOn && rows.length
        ? el("p", { className: "yours" }, `${rm(passedOn)} of what you gave was in this fund. Together, everyone's gifts helped ${count(rows.length)}.`)
        : "",
      rows.some((row) => row.bowl)
        ? el("p", {}, "Pets listed for over 100 days go first. After that, our model sets the order. ",
            el("a", { href: "#how", onclick: () => (app.focusOn = "rule-title") }, "How the rule works"))
        : "",
      el("ol", { className: "helped" }, ...rows.map(helped)),
      el("div", { className: "actions" },
        el("button", { type: "button", className: "button", onclick: startAgain }, "Start a new month"),
        el("a", { className: "button secondary", href: "#rescuers", onclick: () => (app.focusOn = "payouts-title") }, "See who gets paid")));
  }

  function afterGift(pet, split) {
    app.redraw();
    $("news").textContent = `${rm(split.toPet)} went to ${pet.name}${split.toFund ? ` and ${rm(split.toFund)} to the shared fund` : ""}. Nothing was charged.`;
  }

  /** After the dinner card closes, go back to the same pet, or to the top of the list if the pet has moved down. */
  function backToPage(pet) {
    if ($("view-give").hidden) return; // the card closed because the visitor went to another view
    ($(`pick-${pet.id}`) ?? document.querySelector("#groups h2")).focus({ preventScroll: true });
  }

  function startAgain() {
    app.startMonth();
    $("news").textContent = "A new month has started. Every bowl is empty again.";
    $("fund-title").focus();
  }

  $("month-end").addEventListener("click", () => {
    app.endMonth();
    $("report-title").focus();
  });

  return {
    draw() {
      drawFund();
      drawReport();
      $("groups").replaceChildren(...groups());
    },
  };
}
