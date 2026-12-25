// Made-up pets and rescuers for the demo. The details use the same codes as PetFinder.my listings (see labels.js),
// so the real model can read them. Money is in sen (RM 1 = 100 sen).
import { predictWait } from "./model.js";

const COLUMNS = [
  "id", "name", "rescuer", "need", "got", "daysListed", "type", "breed", "is_mixed", "age_months", "gender",
  "colour", "colours", "size", "fur_length", "vaccinated", "dewormed", "sterilized", "health", "state", "story",
];
const ROWS = [
  ["milo", "Milo", "b", 10000, 0, 12, 2, 266, 0, 3, 1, 3, 2, 1, 1, 2, 1, 2, 1, 41326, "Falls asleep in food bowls."],
  ["shadow", "Shadow", "e", 8000, 500, 25, 2, 266, 0, 36, 1, 1, 1, 2, 1, 1, 1, 1, 1, 41326, "First at the door at dinner time."],
  ["daisy", "Daisy", "d", 11200, 0, 60, 1, 307, 1, 48, 2, 4, 2, 2, 1, 1, 1, 1, 1, 41326, "Raised six puppies. All six found homes."],
  ["duke", "Duke", "c", 12000, 0, 45, 1, 307, 1, 60, 1, 1, 2, 3, 1, 1, 1, 1, 1, 41401, "Lost his home when his owner moved away."],
  ["misty", "Misty", "b", 12000, 0, 118, 2, 266, 0, 72, 2, 6, 2, 2, 1, 1, 1, 1, 1, 41326, "Shy at first, then very chatty."],
  ["rocky", "Rocky", "a", 12000, 0, 140, 1, 307, 1, 84, 1, 2, 2, 3, 1, 1, 1, 1, 2, 41401, "Three good legs, one good heart."],
  ["luna", "Luna", "a", 8800, 2200, 30, 2, 265, 0, 12, 2, 6, 1, 2, 2, 1, 1, 1, 1, 41401, "Quiet lap cat, good with children."],
  ["teddy", "Teddy", "h", 12000, 3000, 9, 1, 179, 1, 18, 1, 5, 1, 1, 2, 1, 1, 2, 1, 41327, "Knows sit, stay and biscuit."],
  ["ginger", "Ginger", "f", 9600, 2400, 20, 2, 266, 0, 8, 1, 3, 2, 2, 1, 2, 1, 2, 1, 41336, "Chases his own tail and wins."],
  ["oren", "Oren", "g", 9600, 2400, 18, 2, 266, 0, 8, 1, 3, 2, 2, 1, 2, 1, 2, 1, 41336, "Likes boxes more than beds."],
  ["coco", "Coco", "c", 11200, 2800, 14, 1, 307, 1, 4, 2, 2, 2, 2, 1, 1, 1, 2, 1, 41401, "Greets everyone twice."],
];
const FUND_AT_START = 10400; // from made-up gifts earlier in the month

export const RESCUERS = {
  a: { name: "Rescuer A" },
  b: { name: "Rescuer B" },
  c: { name: "Rescuer C" },
  d: { name: "Rescuer D" },
  e: { name: "Rescuer E" },
  f: { name: "Rescuer F", planted: "one pet listed twice" },
  g: { name: "Rescuer G", planted: "one pet listed twice" },
  h: { name: "Rescuer H", planted: "a new rescuer", isNew: true },
  you: { name: "You", isNew: true },
};

export function firstMonth(model) {
  const pets = ROWS.map((row) => ({ quantity: 1, ...Object.fromEntries(COLUMNS.map((name, i) => [name, row[i]])) }));
  for (const pet of pets) pet.wait = predictWait(model, pet);
  pets.find((pet) => pet.id === "coco").home = true; // adopted during the month
  return { fund: FUND_AT_START, pets, gifts: [], report: null };
}

export function ageText(months) {
  const count = (n, word) => (n ? `${n} ${word}${n === 1 ? "" : "s"}` : "");
  return `${count(Math.floor(months / 12), "year")} ${count(months % 12, "month")}`.trim() || "under 1 month";
}

/** For example "Kitten, 3 months" or "3 dogs, 2 years". */
export function describe(pet) {
  const young = pet.age_months < 12;
  const kind = pet.type === 1 ? (young ? "Puppy" : "Dog") : young ? "Kitten" : "Cat";
  if (pet.quantity > 1) return `${pet.quantity} ${kind === "Puppy" ? "puppies" : `${kind.toLowerCase()}s`}, ${ageText(pet.age_months)}`;
  return `${kind}, ${ageText(pet.age_months)}`;
}
