// Works out what one simulated month looks like at any moment. Data: month.json, written by
// scripts/export_web_month.py. Each row is [day, pet, RM to the pet, RM to the fund].
// A negative amount to the fund is the fund paying out at month end.

export const DAYS = 30;
const PLAY = 6200, WAIT = 500, PAY = 1300; // milliseconds
export const LENGTH = PLAY + WAIT + PAY;

const sen = (amount) => Math.round(amount * 100);

/** Where the month is after `ms` of playing. `paid` runs from 0 to 1 while the fund pays out. */
export function momentAt(ms) {
  if (ms < PLAY) return { day: (ms / PLAY) * DAYS, paid: 0, over: false };
  return { day: DAYS, paid: Math.min(1, Math.max(0, (ms - PLAY - WAIT) / PAY)), over: ms >= LENGTH };
}

/** Every bowl and the totals for one rule ("none" or "ours") at one moment. */
export function monthAt(level, basic, rule, { day, paid, over }) {
  const monthEnd = paid > 0 || over;
  const pets = level.need.map((need, i) => {
    const home = level.homeDay[i] !== null && (monthEnd || level.homeDay[i] < day);
    return { bowl: sen(need) * basic, got: 0, gifts: 0, home, justFed: false };
  });
  let fund = 0;
  for (const [when, pet, toPet, toFund] of level[rule]) {
    const fromFund = toFund < 0; // money leaving the fund, which only happens at month end
    if (fromFund ? !monthEnd : when > day) continue;
    const part = fromFund && !over ? paid : 1;
    pets[pet].got += Math.round(sen(toPet) * part);
    pets[pet].gifts += 1;
    fund += Math.round(sen(toFund) * part);
    if (fromFund || (!monthEnd && day - when < 1)) pets[pet].justFed = true;
  }
  for (const pet of pets) {
    const rounding = 0.2 + 0.5 * pet.gifts; // the file rounds every amount to whole sen, so each can be half a sen off
    pet.full = pet.got >= pet.bowl - rounding;
    pet.seconds = pet.got > pet.bowl + rounding;
  }
  const waiting = pets.filter((pet) => !pet.home);
  return { pets, fund: Math.max(0, fund), waiting: waiting.length, full: waiting.filter((pet) => pet.full).length };
}
