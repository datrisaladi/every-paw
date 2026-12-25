// The "Post a pet" form: check what was typed, turn it into model details, and explain the answer.
import { readMoney } from "./fund.js";
import { BREEDS, COLOURS, FURS, GENDERS, HEALTH, SIZES, STATES, YES_NO, nameOf } from "./labels.js";
import { predictWait } from "./model.js";
import { ageText } from "./pets.js";

export const MIXED_BREED = 307;
const CODES = ["type", "breed", "gender", "colour", "colours", "size", "fur_length", "vaccinated", "dewormed", "sterilized", "health", "state"];

/** Read the form's text. Returns the pet, plus the names of any fields that need fixing. */
export function readListing(form) {
  const wrong = [];
  const whole = (field, low, high) => {
    const text = String(form[field]).trim();
    const value = /^\d{1,4}$/.test(text) ? Number(text) : NaN;
    if (!(value >= low && value <= high)) wrong.push(field);
    return value;
  };
  const pet = { name: form.name.trim().replace(/\s+/g, " ").slice(0, 20), got: 0 };
  if (!pet.name) wrong.push("name");
  for (const key of CODES) pet[key] = Number(form[key]);
  pet.is_mixed = form.mixed || pet.breed === MIXED_BREED ? 1 : 0;
  pet.age_months = whole("years", 0, 25) * 12 + whole("months", 0, 11);
  pet.quantity = whole("quantity", 1, 20);
  pet.daysListed = whole("days", 0, 3650);
  pet.need = readMoney(form.cost);
  if (pet.need === null || pet.need < 1000) wrong.push("cost");
  return { pet, wrong };
}

// The middle age and the most common value of everything else in PetFinder.my's 14,993 listings.
const SHARED = {
  age_months: 3, gender: 2, colour: 1, colours: 2, size: 2, fur_length: 1,
  dewormed: 1, sterilized: 2, health: 1, state: 41326, quantity: 1,
};
const TYPICAL = {
  1: { ...SHARED, breed: MIXED_BREED, is_mixed: 1, vaccinated: 1 },
  2: { ...SHARED, breed: 266, is_mixed: 0, vaccinated: 2 },
};

const breedText = (pet) => nameOf(BREEDS[pet.type], pet.breed) + (pet.is_mixed && pet.breed !== MIXED_BREED ? ", mixed" : "");
const DETAILS = [
  ["Age", ["age_months"], (pet) => ageText(pet.age_months)],
  ["Breed", ["breed", "is_mixed"], breedText],
  ["Gender", ["gender"], (pet) => nameOf(GENDERS, pet.gender)],
  ["Main colour", ["colour"], (pet) => nameOf(COLOURS, pet.colour)],
  ["Number of colours", ["colours"], (pet) => String(pet.colours)],
  ["Size when grown", ["size"], (pet) => nameOf(SIZES, pet.size)],
  ["Fur length", ["fur_length"], (pet) => nameOf(FURS, pet.fur_length)],
  ["Vaccinated", ["vaccinated"], (pet) => nameOf(YES_NO, pet.vaccinated)],
  ["Dewormed", ["dewormed"], (pet) => nameOf(YES_NO, pet.dewormed)],
  ["Spayed or neutered", ["sterilized"], (pet) => nameOf(YES_NO, pet.sterilized)],
  ["Health", ["health"], (pet) => nameOf(HEALTH, pet.health)],
  ["State", ["state"], (pet) => nameOf(STATES, pet.state)],
  ["How many pets", ["quantity"], (pet) => String(pet.quantity)],
];

/** Change one detail at a time to a typical value. Returns the (at most) three that move the answer most. */
export function whatMatters(model, pet) {
  const now = predictWait(model, pet);
  return DETAILS.map(([label, keys, show]) => {
    const changed = { ...pet };
    for (const key of keys) changed[key] = TYPICAL[pet.type][key];
    return { label, value: show(pet), typical: show(changed), now, then: predictWait(model, changed) };
  })
    .filter((row) => Math.abs(row.now - row.then) >= 0.01)
    .sort((a, b) => Math.abs(b.now - b.then) - Math.abs(a.now - a.then))
    .slice(0, 3);
}

/** For example 0.41 becomes "About 4 in 10". */
export function inTen(chance) {
  const tenths = Math.round(chance * 10);
  return tenths ? `About ${tenths} in 10` : "Fewer than 1 in 10";
}
