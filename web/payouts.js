// Who gets paid at month end. Money belongs to rescuers, not to pets: one payout per rescuer per month.

const MAX_FUND_SHARE = 30; // percent of the fund's money one rescuer can get without a manual check
const SMALL_SUM = 20000; // up to RM 200 from the fund is never held for its share: with few rescuers, someone always gets over 30%
const HIGH_COST = 30000; // a monthly cost over RM 300 is checked, because a higher cost makes a bigger bowl
const DETAILS = [
  "type", "breed", "is_mixed", "colour", "colours", "age_months", "gender", "size", "fur_length",
  "vaccinated", "dewormed", "sterilized", "health", "quantity",
];

/** Two listings look like the same pet if every detail matches, and so does the rescuer's area or the name. */
export function looksSame(a, b) {
  const sameName = a.name.trim().toLowerCase() === b.name.trim().toLowerCase();
  return DETAILS.every((key) => a[key] === b[key]) && (a.state === b.state || sameName);
}

/**
 * One row for each rescuer who is owed money, largest first. `hold` lists the reasons for a manual check.
 * `fundRows` is what payFund returned.
 */
export function makePayouts(pets, rescuers, fundRows) {
  const fromFund = new Map(fundRows.map((row) => [row.id, row.bowl + row.extra]));
  const fundTotal = [...fromFund.values()].reduce((sum, amount) => sum + amount, 0);
  const rows = new Map();
  for (const pet of pets) {
    const row = rows.get(pet.rescuer) ?? { id: pet.rescuer, amount: 0, fromFund: 0, pets: [], hold: [] };
    row.amount += pet.got;
    row.fromFund += fromFund.get(pet.id) ?? 0;
    row.pets.push(pet);
    rows.set(pet.rescuer, row);
  }
  for (const row of rows.values()) {
    if (rescuers[row.id].isNew) row.hold.push("New rescuer.");
    const twinOf = (pet) => pets.find((other) => other !== pet && looksSame(pet, other));
    const copied = row.pets.find(twinOf);
    if (copied) row.hold.push(`${copied.name} and ${twinOf(copied).name} look like the same pet.`);
    const costly = row.pets.find((pet) => pet.need > HIGH_COST);
    if (costly) row.hold.push(`${costly.name}'s monthly cost is over RM ${HIGH_COST / 100}.`);
    const bigShare = row.fromFund > SMALL_SUM && row.fromFund * 100 > fundTotal * MAX_FUND_SHARE;
    if (bigShare) row.hold.push(`Gets over ${MAX_FUND_SHARE}% of the fund's money.`);
  }
  return [...rows.values()].filter((row) => row.amount > 0).sort((a, b) => b.amount - a.amount);
}
