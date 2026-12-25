# Which rule for sharing donations works best?

**Simulated months, not real donations.** We follow 200 newly listed pets for a month. How long each pet waits and what
our model predicted for it come from real PetFinder.my listings. How uneven the gifts are comes from 278,060 real gifts.
How donors choose a pet, the typical gift (RM 30) and the typical monthly need (RM 100) are assumptions.

## Pets still waiting at month end that have basic care

Basic care, or one bowl, is 25% of a pet's monthly need. Columns show how many people give for every 100 pets.

| Rule | 10 donors | 35 donors | 90 donors | 180 donors |
|---|---|---|---|---|
| No fund | 6% | 16% | 37% | 72% |
| No fund, hungry pets shown first | 8% | 29% | 73% | 100% |
| Share leftovers | 8% | 30% | 81% | 100% |
| Full pets stay open | 10% | 48% | 100% | 100% |
| No seconds until everyone has eaten | 21% | 78% | 100% | 100% |
| Donors can't choose | 28% | 94% | 100% | 100% |

![Pets with basic care by number of donors](policies.png)

- **No fund:** the most appealing pets are shown first. A pet closes when its full monthly need is met.
- **Hungry pets shown first:** the same, but pets without basic care move to the top of the page.
- **Share leftovers:** what a gift adds beyond the pet's full need goes to a shared fund. This was our first design.
- **Full pets stay open:** donors may still pick a full pet, and the gift goes to the fund.
- **No seconds until everyone has eaten:** a gift fills one bowl for the pet the donor picks and the rest goes to the fund.
  Fed pets move down the page. Once every pet has a bowl, donors can fill the rest of their need. **This is our rule.**
- **Donors can't choose:** everything goes to the fund.

At month end the fund gives one bowl to each pet still waiting, longest predicted wait first, then shares the rest by need.
On the website, pets listed for over 100 days go first. We follow newly listed pets only, so this doesn't test that step.

## The full picture at 35 donors per 100 pets

| Rule | Raised | Pets with nothing | Pets with basic care | Longest-waiting pets with basic care | Total need met | Money kept by the pet that got the gift |
|---|---|---|---|---|---|---|
| No fund | RM 2,660 ± 72 | 81% | 16% | 13% | 12% | 100% |
| No fund, hungry pets shown first | RM 2,660 ± 72 | 66% | 29% | 24% | 15% | 100% |
| Share leftovers | RM 2,660 ± 72 | 66% | 30% | 32% | 16% | 86% |
| Full pets stay open | RM 2,660 ± 72 | 50% | 48% | 55% | 18% | 65% |
| No seconds until everyone has eaten | RM 2,660 ± 72 | 20% | 78% | 83% | 20% | 53% |
| Donors can't choose | RM 2,660 ± 72 | 6% | 94% | 96% | 25% | 0% |

The money raised is the same for every rule here because we don't assume that any rule attracts more donors.

**Choice has a price.** If nobody minded, taking away the choice would feed the most pets. It stops being better once
about 22% of donors leave because they can't choose. That assumes donors rarely want a pet that has already eaten.
If they arrive with a favourite from the usual page and leave when it can't be picked, our rule loses donors too, and the
limit is about 44%. We haven't measured either with real people.

## What does the wait-time model add?

When there isn't enough for every pet, the order the fund pays in decides who gets a bowl. Longest-waiting pets with basic
care under our rule:

| Who the fund pays first | 10 donors | 20 donors | 35 donors |
|---|---|---|---|
| Random order | 19% | 40% | 75% |
| Simple age-and-photo rule | 23% | 47% | 81% |
| Simple rule, if photos are deleted for 3 in 10 pets | 19% | 42% | 79% |
| Our model (ignores photos) | 24% | 49% | 82% |
| Perfect prediction (can't be reached) | 29% | 60% | 96% |

How many points our model adds at 10 / 20 / 35 donors:

- Against random order: 5.3 ± 0.7 / 8.6 ± 0.8 / 6.9 ± 0.8
- Against the simple rule: 1.0 ± 0.5 / 1.5 ± 0.6 / 1.0 ± 0.5
- Against the simple rule when photos are deleted for 3 in 10 pets to look needier: 4.4 ± 0.7 / 6.6 ± 0.7 / 3.0 ± 0.7

So the simple rule is nearly as good while everyone is honest. Deleting photos doesn't change our model's answer. A rule
that uses only age shares that strength, and the notebook shows our model beats it by about 2 to 3 points. With enough
money for everyone, the order makes no difference.

Why predict at all, when the website knows how long each pet has been listed? Pets listed in the same month have waited
equally long, so their listing dates can't separate them. Pets that have already waited over 100 days should simply go first.

## Does it hold if the assumptions are wrong?

Pets with basic care at 35 donors per 100 pets, changing one assumption at a time:

| Changed assumption | No fund | No fund, hungry pets shown first | Share leftovers | Full pets stay open | No seconds until everyone has eaten | Donors can't choose |
|---|---|---|---|---|---|---|
| None | 17% | 29% | 30% | 48% | 78% | 94% |
| 10% leave when they can't give to the pet they wanted | 16% | 29% | 29% | 46% | 78% | 88% |
| 30% leave | 15% | 29% | 28% | 41% | 77% | 70% |
| 50% leave | 14% | 29% | 26% | 35% | 77% | 49% |
| 30% leave, and donors arrive with a favourite pet | 15% | 29% | 28% | 41% | 62% | 70% |
| 25% ask for all of their gift to stay with their pet | 17% | 29% | 30% | 48% | 67% | 94% |
| 50% ask for that | 17% | 29% | 30% | 48% | 57% | 94% |
| Everyone asks for that | 17% | 29% | 30% | 48% | 34% | 94% |
| Less appealing pets on top put some donors off | 17% | 25% | 30% | 48% | 68% | 94% |
| They put many donors off | 17% | 20% | 30% | 48% | 54% | 94% |
| Donors care less about looks | 17% | 30% | 31% | 43% | 77% | 94% |
| Donors care more about looks | 15% | 29% | 31% | 59% | 78% | 94% |
| Donors look at few pets | 14% | 29% | 31% | 62% | 78% | 94% |
| Donors look at many pets | 21% | 27% | 31% | 40% | 78% | 94% |
| Typical gift is RM 12 | 8% | 13% | 10% | 12% | 23% | 40% |
| Typical gift is RM 60 | 24% | 40% | 78% | 99% | 100% | 100% |
| No link between looks and wait | 19% | 35% | 35% | 54% | 83% | 94% |
| Strong link between looks and wait | 13% | 24% | 26% | 40% | 72% | 94% |
| A bowl is 15% of monthly need | 18% | 38% | 41% | 71% | 100% | 100% |
| A bowl is 50% of monthly need | 12% | 17% | 19% | 26% | 31% | 50% |
| Made-up donors instead of real ones | 16% | 29% | 24% | 39% | 67% | 87% |

If less appealing pets at the top of the page put donors off, our rule raises less money than no fund: 11% less in the first
case and 26% less in the second.

## Limits

- Nobody has tested this with real donors yet. These numbers compare rules; they don't forecast money.
- The gifts were sent by post to a US veterans charity in 1994-96, so online gifts to pets in Malaysia may differ.
- Real listings don't show how appealing donors find each pet. We assume appealing pets tend to wait less.
- We follow newly listed pets only. A real page also has pets that have already waited for months.
- Without a fund, money above a pet's monthly need isn't lost; it could cover later months. We don't count that.
- An earlier version of this report said sharing leftovers brings 99% of pets to basic care. It used yearly totals in
  place of single gifts and counted pets that had already been adopted. That number was wrong.
