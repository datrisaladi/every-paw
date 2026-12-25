// The two dialogs: choosing a gift, and the dinner card that says where every sen went.
import { drawCard, saveCard } from "./card.js";
import { bowlOf, give, isHungry, readMoney, room, splitGift } from "./fund.js";
import { $, el, rm } from "./ui.js";

const AMOUNTS = [10, 30, 50, 100]; // RM
const SMALLEST = 500; // sen; bank fees would take most of a smaller gift
const BAD_AMOUNT = "Type RM 5 to RM 10,000, like 12.50.";

/** Where the rest of a gift goes, in words. */
function restGoesTo(state, pet) {
  const othersHungry = state.pets.some((p) => p !== pet && isHungry(p));
  return othersHungry ? "the shared fund, for pets still hungry at month end" : "the shared fund";
}

/** The split in plain words, shown before anyone gives. */
export function splitWords(state, pet, amount, keep) {
  const { toPet, toFund } = splitGift(state, pet, amount, keep);
  const toBowl = bowlOf(pet) - pet.got;
  const covers = pet.got + toPet === pet.need;
  if (toBowl > 0 && toPet < toBowl) return `All ${rm(toPet)} goes to ${pet.name}. ${rm(toBowl - toPet)} more would fill the bowl.`;
  if (toBowl > 0 && toPet > toBowl) {
    const more = `${rm(toBowl)} fills ${pet.name}'s bowl and ${rm(toPet - toBowl)} more stays with ${pet.name}.`;
    return toFund ? `${more} That covers the whole month, so the last ${rm(toFund)} goes to ${restGoesTo(state, pet)}.` : more;
  }
  const rest = toFund ? ` ${rm(toFund)} goes to ${restGoesTo(state, pet)}.` : "";
  if (toBowl > 0) return `${rm(toPet)} fills ${pet.name}'s bowl.${rest}`;
  if (covers) return `${rm(toPet)} covers the rest of ${pet.name}'s month.${rest}`;
  return `All ${rm(toPet)} goes to ${pet.name}. That makes ${rm(pet.got + toPet)} of ${rm(pet.need)} for the month.`;
}

/** `onGive` runs after a gift, `onClose` once the dinner card is closed. */
export function startGifts(app, onGive, onClose) {
  let pet = null;

  function amountNow() {
    const sen = readMoney($("amount").value);
    return sen !== null && sen >= SMALLEST ? sen : null;
  }
  const hasChoice = (amount) => amount > room(pet, app.state.pets) && room(pet, app.state.pets, true) > room(pet, app.state.pets);
  const keeps = (amount) => hasChoice(amount) && $("gift-form").elements.rest.value === "keep";

  function draw() {
    const amount = amountNow();
    const typed = $("amount").value.trim() !== "";
    for (const chip of $("chips").children) chip.setAttribute("aria-pressed", String(amount === Number(chip.value) * 100));
    $("amount").setAttribute("aria-invalid", String(typed && amount === null));
    $("amount-error").textContent = typed && amount === null ? BAD_AMOUNT : "";
    $("rest-choice").hidden = amount === null || !hasChoice(amount);
    $("split").textContent = amount === null ? "Pick or type an amount to see where it goes." : splitWords(app.state, pet, amount, keeps(amount));
    $("confirm").textContent = amount === null ? "Give" : `Give ${rm(amount)}`;
  }

  function open(chosen) {
    pet = chosen;
    const hungry = isHungry(pet);
    $("gift-form").reset();
    $("amount").value = "50"; // more than one bowl for every demo pet, so the split shows
    $("gift-title").textContent = hungry ? `Fill ${pet.name}'s bowl` : `Give ${pet.name} more`;
    $("gift-need").textContent = hungry
      ? `${pet.name} needs ${rm(room(pet, app.state.pets))} for a full bowl, and ${rm(pet.need - pet.got)} for the whole month.`
      : `${pet.name} needs ${rm(room(pet, app.state.pets))} more for the whole month.`;
    $("keep-label").textContent = `Keep all of it for ${pet.name}`;
    draw();
    $("gift").showModal();
  }

  function showReceipt(split, giver) {
    const title = giver ? `${giver} shared dinner with ${pet.name}` : `Dinner for ${pet.name}`;
    const rows = [[pet.name, split.toPet]];
    if (split.toFund) rows.push(["Shared fund, paid out at month end", split.toFund]);
    $("receipt-title").textContent = title;
    $("where").replaceChildren(
      ...[...rows, ["Your gift", split.toPet + split.toFund]].map(([where, amount]) => el("div", {}, el("dt", {}, where), el("dd", {}, rm(amount)))),
    );
    $("save-status").textContent = "";
    $("card").setAttribute("aria-label", `Dinner card: ${title}`);
    const picture = { pet, part: pet.got / bowlOf(pet), title, lines: rows.map(([where, amount]) => `${where}: ${rm(amount)}`) };
    drawCard($("card"), picture);
    $("receipt").showModal();
    $("receipt-title").focus();
  }

  $("chips").replaceChildren(...AMOUNTS.map((n) => el("button", { type: "button", className: "chip", value: String(n) }, `RM ${n}`)));
  $("chips").addEventListener("click", (event) => {
    const chip = event.target.closest(".chip");
    if (!chip) return;
    $("amount").value = chip.value;
    draw();
  });
  $("gift-form").addEventListener("input", draw);
  $("gift-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const amount = amountNow();
    if (amount === null) {
      $("amount-error").textContent = BAD_AMOUNT;
      $("amount").setAttribute("aria-invalid", "true");
      $("amount").focus();
      return;
    }
    const split = give(app.state, pet.id, amount, keeps(amount));
    $("gift").close();
    onGive(pet, split);
    showReceipt(split, $("giver").value.trim().replace(/\s+/g, " "));
  });
  $("cancel").addEventListener("click", () => $("gift").close());
  $("receipt-close").addEventListener("click", () => $("receipt").close());
  $("receipt").addEventListener("close", () => onClose(pet));
  $("save-card").addEventListener("click", async () => {
    const saved = await saveCard($("card"));
    $("save-status").textContent = saved ? "Card saved as every-paw-dinner-card.png." : "This browser couldn't save the card.";
  });

  return { open };
}
