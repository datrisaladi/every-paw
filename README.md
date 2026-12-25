# Every Paw

**Donors pick a pet. Nobody gets seconds until everyone has eaten.**

[**Try the live demo**](https://datrisaladi.github.io/every-paw/web/): made-up pets, no real payments

![Tests](https://github.com/datrisaladi/every-paw/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

An entry in progress for the Kaggle hackathon [PetFinder.my - AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good).

![The Give page: made-up pets, the shared fund and who is next](docs/give.jpg)

## The problem

Shelters and rescuers pay for food, vaccines and vet bills until each pet finds a home. When donors choose a pet
online, money tends to pile up on the most appealing ones while others get nothing.

## The rule

1. **Donors choose.** They pick a pet they like, and their gift fills that pet's bowl. One bowl is a quarter of the pet's
   monthly need.
2. **The rest is passed on.** Anything above one bowl goes to a shared fund, and the page says so before they give.
   Donors can also keep all of it for their pet.
3. **Empty bowls come first.** At month end the fund fills empty bowls. Pets listed for over 100 days go first, then the
   pets our model expects to wait longest for a home.
4. **Then seconds.** Once every pet has a bowl, gifts cover the rest of each pet's monthly need.

## Results so far

One simulated month, with 35 people giving for every 100 pets. A red bowl is full, and a house means the pet found a home:

![The same month with no fund, where 9 of 55 waiting pets have a full bowl, and with our rule, where 42 do](docs/replay.jpg)

The average over many simulated months:

![Waiting pets with basic care by number of donors](reports/policies.png)

Waiting pets with basic care at month end:

| People giving, per 100 pets | No fund | Our rule | Donors can't choose |
|---|---|---|---|
| 10 | 6% | 21% | 28% |
| 35 | 16% | 78% | 94% |
| 90 | 37% | 100% | 100% |

**These are simulated months, not real donations.** Pets' waiting times come from real PetFinder.my listings and gift
sizes from 278,060 real gifts. How donors choose a pet is an assumption. Taking the choice away reaches more pets, but
only until about 22% of donors leave because of it, or about 44% if donors arrive with a favourite pet and leave when it
has already eaten. We haven't tested any of this with real donors yet.

**The wait-time model** finds 47% of the longest-waiting pets in its top quarter, on rescuers it has never seen. Picking at
random finds 25%, and a simple age-and-photo rule 39%. In the fund it adds only 1 to 1.5 points over that simple rule while
everyone is honest. It ignores details people can easily change, so deleting photos to look needier doesn't work. A rule
that uses only age shares that strength, and the model beats it by about 2 to 3 points. Someone could still lie about a
pet's age, so a person should check before money is paid.

Full results and limits: [comparing the rules](reports/policies.md) · [the wait-time model](reports/wait_model.md) ·
[how donors give](reports/donors.md) · [what it costs to run](reports/costs.md)

## Try the website

Open the [live demo](https://datrisaladi.github.io/every-paw/web/), or run it on your own computer. The model runs in the
browser, so there is no server to pay for.

```bash
git clone https://github.com/datrisaladi/every-paw.git
cd every-paw
python -m http.server 8090 --directory web
```

Then open http://localhost:8090.

## Rebuild the results

```bash
pip install -r requirements.txt
python scripts/get_charity_data.py    # 36 MB from UCI
python scripts/get_pet_data.py        # 3.5 GB, needs a Kaggle account that joined the hackathon
python scripts/analyse_donors.py      # writes reports/donors.md
python scripts/train_wait_model.py    # writes reports/wait_model.md, about a minute
python scripts/compare_policies.py    # writes reports/policies.md, about a minute
python scripts/export_web_model.py    # puts the model in the website
python scripts/export_web_month.py    # puts the replayed month in the website
python scripts/build_notebook.py      # writes notebooks/every_paw.ipynb
python -m unittest discover tests     # some tests need Node.js
```

`python scripts/train_wait_model.py --demo` runs on made-up pets without any download. [data/README.md](data/README.md)
explains each dataset.

## Project structure

```
src/everypaw/donors.py          real gift sizes, and made-up donors that follow the same patterns
src/everypaw/pets.py            load pet listings and build model features
src/everypaw/wait_model.py      wait-time models and fair tests on unseen rescuers
src/everypaw/simulator.py       one month of donations, the rules and the shared fund
src/everypaw/browser_model.py   turn the trained model into JSON for the website
scripts/                        downloads, analysis, training and exports
web/                            the website: plain HTML, CSS and JavaScript, no server code
docs/                           screenshots for this page
notebooks/                      the Kaggle notebook, built by scripts/build_notebook.py
reports/                        generated results and charts
tests/                          checks such as "no money is created or lost"
```

## Roadmap

- [x] Study real gift sizes and compare ways of sharing donations
- [x] Train the wait-time model and test it on rescuers it has never seen
- [x] Run the model inside the website
- [ ] Ask real people what they'd do when they see the split
- [x] Publish the website
- [ ] Publish the Kaggle notebook
- [ ] Record the video and submit

## Contributing

Issues and suggestions are welcome. Please run the tests before opening a pull request, and never commit files from
`data/raw/`.

## Credits

- Pet listings: [PetFinder.my](https://www.petfinder.my/), through the Kaggle hackathon.
- Gift sizes: Parsa, I. (1998), [KDD Cup 1998](https://doi.org/10.24432/C5401H), UCI Machine Learning Repository, CC BY 4.0.
- Predicting long waits and helping those pets first is a common approach among this hackathon's public entries.

## License

Code: [MIT](LICENSE). The datasets are not covered by it.

## Contact

[Datri Saranya Saladi](https://github.com/datrisaladi)
