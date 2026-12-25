// The money rules, kept apart from the page so they can be tested.
// All amounts are whole sen (RM 1 = 100 sen), so no money is lost to rounding.

const BASIC = 0.25; // one bowl is this share of a pet's monthly need
const LONG_WAIT = 100; // days
const MAX_RM = 10000;

export const bowlOf = (pet) => Math.ceil(pet.need * BASIC);
export const isHungry = (pet) => !pet.home && pet.got < bowlOf(pet);
export const secondsOpen = (pets) => !pets.some(isHungry);

/** How much a pet can take from a gift now: up to one bowl while any pet is hungry, then up to the full month. */
export function room(pet, pets, keep = false) {
  if (pet.home) return 0;
  const limit = keep || secondsOpen(pets) ? pet.need : bowlOf(pet);
  return Math.max(0, limit - pet.got);
}

/** How a gift would be split, without changing anything. `keep` means the donor wants it all to stay with the pet. */
export function splitGift(state, pet, amount, keep = false) {
  const toPet = Math.min(amount, room(pet, state.pets, keep));
  return { toPet, toFund: amount - toPet };
}

export function give(state, petId, amount, keep = false) {
  if (!Number.isInteger(amount) || amount <= 0) throw new Error("A gift must be a positive amount");
  const pet = state.pets.find((p) => p.id === petId);
  if (!room(pet, state.pets)) throw new Error("This pet can't be picked right now");
  const split = splitGift(state, pet, amount, keep);
  pet.got += split.toPet;
  state.fund += split.toFund;
  state.gifts.push({ petId, ...split });
  return split;
}

/** The fund's line: pets listed over 100 days first, longest first; then the longest predicted wait. */
export function inLine(pets) {
  const overdue = (pet) => (pet.daysListed > LONG_WAIT ? pet.daysListed : 0);
  return pets.filter((p) => !p.home).sort((a, b) => overdue(b) - overdue(a) || b.wait - a.wait);
}

/**
 * Month end: one bowl for each pet in line, then share what is left by remaining need.
 * Returns what each pet got, in line order. Anything still in state.fund waits for next month.
 */
export function payFund(state) {
  let place = 0;
  const line = inLine(state.pets).map((pet) => ({ pet, place: isHungry(pet) ? ++place : null, bowl: 0, extra: 0 }));
  const pay = (row, part, amount) => {
    row[part] += amount;
    row.pet.got += amount;
    state.fund -= amount;
  };
  for (const row of line) pay(row, "bowl", Math.min(Math.max(0, bowlOf(row.pet) - row.pet.got), state.fund));

  const needs = line.map(({ pet }) => Math.max(0, pet.need - pet.got));
  const total = needs.reduce((sum, need) => sum + need, 0);
  const left = Math.min(state.fund, total);
  if (left > 0) {
    const shares = needs.map((need) => Math.floor((need * left) / total));
    let spare = left - shares.reduce((sum, share) => sum + share, 0);
    line.forEach((row, i) => {
      const oneMore = spare > 0 && shares[i] < needs[i] ? 1 : 0; // the last few sen, one each from the front
      spare -= oneMore;
      pay(row, "extra", shares[i] + oneMore);
    });
  }
  return line.map(({ pet, ...row }) => ({ id: pet.id, ...row }));
}

/** Next month: every bowl is empty again, adopted pets are gone and leftover money stays in the fund. */
export function nextMonth(state) {
  const pets = state.pets.filter((p) => !p.home).map((p) => ({ ...p, got: 0, daysListed: p.daysListed + 30 }));
  return { fund: state.fund, pets, gifts: [], report: null };
}

/**
 * Turn typed text such as "12.50" or "RM 1,000" into sen, or null if it isn't an amount we accept.
 * A comma may only mark thousands, so "12,50" is refused instead of being read as RM 1,250.
 */
export function readMoney(text) {
  const plain = text.trim().replace(/^rm\s*/i, "");
  if (!/^(\d+|\d{1,3}(,\d{3})+)(\.\d{1,2})?$/.test(plain)) return null;
  const sen = Math.round(Number(plain.replace(/,/g, "")) * 100);
  return sen > 0 && sen <= MAX_RM * 100 ? sen : null;
}
