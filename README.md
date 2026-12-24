# Every Paw

**Fundraising for shelter pets that leaves no pet at zero.**

![Status](https://img.shields.io/badge/status-early%20prototype-orange)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

An entry in progress for the Kaggle hackathon [PetFinder.my - AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good).

## The problem

Shelters and rescuers pay for food, vaccines and vet bills until each pet finds a home. When donors choose a pet
online, money tends to pile up on the most appealing ones while others get nothing.

## The idea

1. **Donors still choose.** They see a page of pets and give to the one they like.
2. **Extra money is shared.** Once a pet's monthly need is covered, anything above it goes into a shared fund.
3. **The fund helps pets who were missed.** It brings them up to basic care, starting with those a model expects to
   wait longest for a home.

## Results so far

![Policy comparison](reports/policies.png)

| | Popular pets first | Popular pets first + fund |
|---|---|---|
| Pets with nothing | 66% | 1% |
| Pets reaching basic care | 31% | 99% |

**These are simulations, not real donations.** The spread of gift sizes comes from a survey of 833 real pet-charity
donors; the pets, visitors and how donors choose are assumptions. The fund stayed ahead of popular-first in all 11
checks where we changed an assumption, but the gain was much smaller when very large gifts were rare (27% to 45%).
Splitting everything equally does as well or better in most of those checks, if donors don't mind losing the choice of pet.

Full results and limits: [policy comparison](reports/policies.md) · [how donors give](reports/donors.md)

## Quick start

```bash
git clone https://github.com/datrisaladi/every-paw.git
cd every-paw
pip install -r requirements.txt
python scripts/get_donor_data.py      # downloads the donor survey (0.8 MB)
python scripts/analyse_donors.py      # writes reports/donors.md
python scripts/compare_policies.py    # writes reports/policies.md, under a minute
python -m unittest discover tests
```

The PetFinder.my data isn't used yet. See [data/README.md](data/README.md) for both datasets.

## Project structure

```
src/everypaw/donors.py       load the survey, weighted statistics, gift sizes
src/everypaw/simulator.py    one month of donations, the policies and the shared fund
scripts/                     download, analysis and comparison scripts
tests/                       checks such as "no money is created or lost"
reports/                     generated results and charts
```

## Roadmap

- [x] Study how real animal donors give
- [x] Simulate and compare ways of sharing donations
- [ ] Train the wait-time model on PetFinder.my data, tested on rescuers it has never seen
- [ ] Replace the made-up pets in the simulator with real listings
- [ ] Ask real people whether they'd accept the shared fund
- [ ] Build the website, with the model running in the browser
- [ ] Kaggle notebook, 3-minute video and write-up

## Contributing

Issues and suggestions are welcome. Please run the tests before opening a pull request, and never commit files from
`data/raw/`.

## Credits

- Donor survey: Anderson, J. (2019), *The People Who Support Animal Causes*, Faunalytics. [osf.io/yq5g8](https://osf.io/yq5g8/)
- Predicting long waits and sponsoring those pets first is a common approach among this hackathon's public entries.

## License

Code: [MIT](LICENSE). The datasets are not covered by it and are not included here.

## Contact

[Datri Saranya Saladi](https://github.com/datrisaladi)
