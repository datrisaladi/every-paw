"""The 30-person test: the form, the counting script and the guide must agree, and the counts must be right.

All answers here are made up. submission/ stays on the student's laptop until the entry is sent in, so these tests
are skipped in the public repo.
"""

import csv
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

GUIDE = Path(__file__).resolve().parents[1] / "submission" / "people_test.md"
SCRIPT = GUIDE.parent / "people_test" / "make_form.gs"
COUNTER = GUIDE.parent / "people_test" / "count_answers.py"
READY = GUIDE.exists() and SCRIPT.exists() and COUNTER.exists()
WHY = "submission/ is not in the public repo"
REASON = "Earlier, you chose to pass the rest on, keep all of it or leave. Why?"

if READY:
    spec = importlib.util.spec_from_file_location("count_answers", COUNTER)
    ca = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ca)

# Small stand-ins for Google's FormApp and Logger. A method that isn't listed here fails, so a typing mistake shows up.
# They also apply Google's rule: in one question, either every option says where to go next or none does.
FAKE_GOOGLE = r"""
const form = { settings: {}, items: [], log: [] };
const setters = (target, names, store) => {
  for (const name of names) target['set' + name] = (value) => { store[name] = value; return target; };
  return target;
};
const addItem = (type, names) => {
  const item = { type };
  form.items.push(item);
  return setters({}, names, item);
};
const fakeForm = setters({
  addPageBreakItem: () => addItem('page', ['Title', 'HelpText']),
  addTextItem: () => addItem('text', ['Title', 'Required']),
  addMultipleChoiceItem: () => {
    const target = addItem('choice', ['Title', 'Required']);
    const item = form.items[form.items.length - 1];
    target.createChoice = (value, go) => ({ value, go });
    target.setChoiceValues = (values) => { item.options = values.map((value) => ({ value })); return target; };
    target.setChoices = (choices) => {
      const withGo = choices.filter((choice) => choice.go).length;
      if (withGo && withGo < choices.length) throw new Error('mixed choices');
      item.options = choices;
      return target;
    };
    return target;
  },
  getPublishedUrl: () => 'SHARE',
  getEditUrl: () => 'EDIT',
}, ['Title', 'Description', 'ConfirmationMessage', 'ProgressBar', 'CollectEmail', 'LimitOneResponsePerUser',
    'PublishingSummary', 'AllowResponseEdits'], form.settings);
const FormApp = {
  PageNavigationType: { SUBMIT: 'SUBMIT', CONTINUE: 'CONTINUE' },
  create: (title, published) => { form.published = published; return fakeForm; },
};
const Logger = { log: (line) => form.log.push(line) };
"""


def make_form(per_ringgit=0):
    """Run make_form.gs in Node and return what it built."""
    script = SCRIPT.read_text(encoding="utf-8")
    changed = script.replace("perRinggit: 0 }", f"perRinggit: {per_ringgit} }}")
    code = FAKE_GOOGLE + changed + "\nmakeForm();\nprocess.stdout.write(JSON.stringify(form));"
    done = subprocess.run(["node", "-"], input=code, capture_output=True, text=True, encoding="utf-8", timeout=30)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


def sections(form):
    """Split the form's items at each page break."""
    pages = [[]]
    for item in form["items"]:
        if item["type"] == "page":
            pages.append([])
        else:
            pages[-1].append(item)
    return pages


def walk(form, picks):
    """Answer the form like a person would. Returns the titles of the questions they saw."""
    seen = []
    for page in sections(form):
        for item in page:
            seen.append(item["Title"])
            pick = picks.get(item["Title"])
            if item["type"] == "choice":
                option = next(o for o in item["options"] if o["value"] == pick)
                if option.get("go") == "SUBMIT":
                    return seen
    return seen


def guide_questions():
    """Read the questions, options and page text from the guide."""
    text = GUIDE.read_text(encoding="utf-8")
    text = text.split("## The questions")[1].split("\n## ")[0]
    found = []
    for part in re.split(r"\n(?=\*\*\d\. )", text)[1:]:
        bold = [" ".join(b.split()) for b in re.findall(r"\*\*(.+?)\*\*", part, re.S)]
        options = [re.sub(r" \(the form ends\)$", "", o) for o in re.findall(r"^- (.+)$", part, re.M)]
        ends = re.findall(r"^- (.+) \(the form ends\)$", part, re.M)
        quote = [line[2:] for line in part.splitlines() if line.startswith("> ")]
        found.append(dict(title=bold[-1], before=bold[:-1], options=options, ends=ends, quote=quote))
        found[-1]["title"] = re.sub(r"^\d\. ", "", found[-1]["title"])
    return found


def person(**changes):
    """One made-up donor who passes the rest on. Change any answer by its name in count_answers.py."""
    answers = {
        ca.ADULT: "Yes",
        ca.PET: "Tofu, a kitten, 3 months old",
        ca.SPLIT: ca.PASS_ON,
        ca.WHERE: ca.UNDERSTOOD,
        ca.NO_CHOICE: "Give RM 30",
        ca.GAVE_BEFORE: "No",
    }
    return answers | {getattr(ca, name): value for name, value in changes.items()}


STOPPED = dict(PET="", SPLIT="", WHERE="", NO_CHOICE="", GAVE_BEFORE="")


@unittest.skipUnless(READY, WHY)
@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class Form(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.form = make_form()
        cls.pages = sections(cls.form)

    def test_settings_keep_people_anonymous(self):
        settings = self.form["settings"]
        self.assertTrue(self.form["published"])
        for name in ["CollectEmail", "LimitOneResponsePerUser", "PublishingSummary", "AllowResponseEdits"]:
            self.assertIs(settings[name], False, name)
        self.assertIs(settings["ProgressBar"], True)
        self.assertIn("Thank you", settings["ConfirmationMessage"])

    def test_one_question_in_each_section(self):
        self.assertEqual([len(page) for page in self.pages], [1] * 7)
        self.assertEqual([page[0]["Required"] for page in self.pages], [True] * 6 + [False])
        self.assertEqual(self.pages[6][0]["type"], "text")

    def test_no_ends_the_form_early(self):
        answers = person()
        titles = [page[0]["Title"] for page in self.pages]
        self.assertEqual(walk(self.form, person(ADULT="No")), titles[:1])
        self.assertEqual(walk(self.form, person(PET=ca.NO_PET)), titles[:2])
        for pet in ca.OPTIONS[ca.PET][:-1]:
            self.assertEqual(walk(self.form, answers | {ca.PET: pet}), titles)
        # Nothing after question 2 can end the form early.
        for page in self.pages[2:6]:
            self.assertFalse([o for o in page[0]["options"] if o.get("go")])

    def test_log_gives_both_links_and_the_shuffle_reminder(self):
        log = "\n".join(self.form["log"])
        self.assertIn("SHARE", log)
        self.assertIn("EDIT", log)
        self.assertEqual(re.findall(r"question (\d)", log), ["2", "3", "5"])

    def test_words_match_the_guide(self):
        guide = guide_questions()
        self.assertEqual(len(guide), 7)
        breaks = [None] + [item for item in self.form["items"] if item["type"] == "page"]
        for wanted, page, start in zip(guide, self.pages, breaks):
            item = page[0]
            self.assertEqual(item["Title"], wanted["title"])
            self.assertEqual([o["value"] for o in item.get("options", [])], wanted["options"])
            self.assertEqual([o["value"] for o in item.get("options", []) if o.get("go") == "SUBMIT"], wanted["ends"])
            if wanted["quote"]:
                self.assertEqual(start["HelpText"].split("\n"), wanted["quote"])
                self.assertEqual([re.sub(r"^\d\. ", "", b) for b in wanted["before"]], [start["Title"]])

    def test_words_match_the_counter(self):
        asked = {p[0]["Title"]: [o["value"] for o in p[0]["options"]] for p in self.pages[:6]}
        self.assertEqual(asked, ca.OPTIONS)

    def test_second_currency_is_added_everywhere_and_still_counted(self):
        form = make_form(per_ringgit=20)
        text = json.dumps(form["items"])
        self.assertEqual(len(re.findall(r"RM \d+", text)), len(re.findall(r"RM (\d+) \(Rs \d+\)", text)))
        self.assertIn("RM 30 (Rs 600)", text)
        choices = [page[0] for page in sections(form)[:6]]
        for item, (question, options) in zip(choices, ca.OPTIONS.items()):
            self.assertEqual(ca.clean(item["Title"]), ca.clean(question))
            self.assertEqual([ca.clean(o["value"]) for o in item["options"]], [ca.clean(o) for o in options])


@unittest.skipUnless(READY, WHY)
class Counter(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "answers.csv"

    def write(self, people, columns=None, change=lambda text: text):
        """Write a CSV the way Google does: a timestamp first, and quotes around every cell."""
        columns = columns or ["Timestamp", *ca.OPTIONS, REASON]
        with self.file.open("w", encoding="utf-8", newline="") as f:
            out = csv.writer(f, quoting=csv.QUOTE_ALL)
            out.writerow([change(c) for c in columns])
            for p in people:
                extra = {"Timestamp": "2027/01/10 9:00:00 AM GMT+5:30"}
                out.writerow([change((extra | p).get(c, "")) for c in columns])

    def counts(self):
        return ca.count(ca.read_answers(self.file))

    def test_known_answers(self):
        people = (
            [person()] * 15
            + [person(SPLIT=ca.KEEP_ALL, NO_CHOICE=ca.LEAVE)] * 10
            + [person(SPLIT=ca.LEAVE, WHERE="I'm not sure", NO_CHOICE=ca.GIVE_LESS)] * 5
            + [person(**STOPPED | {"PET": ca.NO_PET})] * 2
            + [person(ADULT="No", **STOPPED)] * 3
            + [person(NO_CHOICE="")]
        )
        self.write(people)
        c = self.counts()
        self.assertEqual(
            c,
            dict(
                donors=30, said_no=2, understood=25, passed=15, kept=10, left=5, left_no_choice=10, less_no_choice=5,
                stopped=3, incomplete=1,
            ),
        )  # fmt: skip
        text = ca.report(c)
        self.assertIn(
            "We asked 32 adults we know, with pretend money. 30 picked a pet. Of those, 15 passed the rest on, "
            "10 kept all of it for their pet and 5 left. Without a choice of pet, 10 left.",
            text,
        )
        # The guide's own example: 5 of 30 left and 10 kept all is 10 of 25, or 40%, the same as 12 in 30.
        self.assertRegex(text, r"Kept all, of those who stayed\s+10\s+25\s+40%")
        self.assertIn("Same as 12 in 30. Row: 8 to 19", text)
        self.assertIn("Same as 5 in 30. Row: 3 to 7", text)
        self.assertIn("25 stayed at the split and 20 stayed with no choice", text)
        self.assertIn("four fifths or less", text)

    def test_odd_files_give_the_same_counts(self):
        people = [person(), person(SPLIT=ca.KEEP_ALL), person(ADULT="No", **STOPPED)]
        self.write(people)
        plain = self.counts()
        with self.subTest("other column order and extra columns"):
            self.write(people, ["Notes", *reversed(ca.OPTIONS), "Timestamp", "Score"])
            self.assertEqual(self.counts(), plain)
        with self.subTest("curly quotes, extra spaces and a second currency"):
            self.write(people, change=lambda t: re.sub(r"(RM \d+)", r"\1 (Rs 600)", t.replace("'", "\u2019")) + " ")
            self.assertEqual(self.counts(), plain)
        with self.subTest("blank rows, a short row and a byte order mark"):
            self.write(people)
            text = self.file.read_text(encoding="utf-8")
            blank = "\r\n" + ",".join(['""'] * 8) + '\r\n\r\n"2027/01/11","Yes"\r\n'
            self.file.write_text("\ufeff" + text + blank, encoding="utf-8", newline="")
            self.assertEqual(self.counts(), plain | {"incomplete": 1})
        with self.subTest("the zip that Google gives"):
            self.write(people)
            packed = self.file.with_suffix(".zip")
            with zipfile.ZipFile(packed, "w") as z:
                z.write(self.file, "answers.csv")
            self.assertEqual(ca.count(ca.read_answers(packed)), plain)

    def test_quotes_and_line_breaks_in_a_comment(self):
        why = REASON
        self.write([person() | {why: 'I said "no",\nthen yes, ok'}, person()])
        self.assertEqual(self.counts()["donors"], 2)

    def test_unknown_answer_is_incomplete(self):
        self.write([person(), person(SPLIT="Option 4"), person(ADULT="")])
        c = self.counts()
        self.assertEqual((c["donors"], c["incomplete"]), (1, 2))

    def test_nobody_yet_and_wrong_file(self):
        self.write([person(ADULT="No", **STOPPED)])
        self.assertIn("nothing to count", ca.report(self.counts()))
        self.file.write_text("", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing"):
            ca.read_answers(self.file)
        self.write([person()], ["Timestamp", *list(ca.OPTIONS)[:-1]])
        run = subprocess.run([sys.executable, str(COUNTER), str(self.file)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn(ca.GAVE_BEFORE, run.stderr)

    def test_everyone_left(self):
        self.write([person(SPLIT=ca.LEAVE)] * 4)
        text = ca.report(self.counts())
        self.assertIn("Nobody stayed at the split", text)
        self.assertIn("You have 4 donors", text)

    def test_warns_when_people_did_not_understand(self):
        for wrong, stop in [(7, False), (8, True)]:
            self.write([person()] * (30 - wrong) + [person(WHERE="Back to the donor")] * wrong)
            text = ca.report(self.counts())
            self.assertEqual("STOP" in text, stop)
            self.assertEqual("WHAT EACH RESULT WOULD CHANGE" in text, not stop)


@unittest.skipUnless(READY, WHY)
class Guide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = " ".join(GUIDE.read_text(encoding="utf-8").split())

    def test_ranges_match_the_guide(self):
        rows = re.findall(r"\| (\d+) \| (\d+%) \| (\d+%) to (\d+%) \|", self.text)
        self.assertEqual(len(rows), 6)
        for count, share, low, high in rows:
            got = ca.wilson(int(count), 30)
            self.assertEqual((share, low, high), (ca.percent(int(count) / 30), *map(ca.percent, got)))

    def test_rows_match_the_guide(self):
        for _, result, change in ca.KEPT_ROWS + ca.LEFT_ROWS:
            self.assertIn(f"| {result} |", self.text)
            self.assertIn(f"{change} |", self.text)
        for result, change in ca.NO_CHOICE_ROWS:
            self.assertIn(f"| {result} | {change} |", self.text)

    def test_row_edges(self):
        def row(rows, number):
            return ca.pick_row(rows, number)[1].split(" (")[0]

        self.assertEqual([row(ca.KEPT_ROWS, n) for n in (0, 7, 8, 19, 20, 30)],
                         ["0 to 7"] * 2 + ["8 to 19"] * 2 + ["20 or more"] * 2)  # fmt: skip
        self.assertEqual([row(ca.LEFT_ROWS, n) for n in (2, 3, 7, 8)], ["0 to 2", "3 to 7", "3 to 7", "8 or more"])
        # The guide's rows for "no choice" are 0 to 2, 3 to 11 and 12 or more.
        base = dict(donors=30, passed=30, kept=0, left=0)
        for number, index in [(0, 0), (2, 0), (3, 1), (11, 1), (12, 2), (30, 2)]:
            result = ca.NO_CHOICE_ROWS[index][0]
            self.assertIn(f"  {result}.", ca.what_changes(base | {"left_no_choice": number}))

    def test_basic_care_matches_the_guide(self):
        for kept, reached in [(0, 78), (8, 66), (15, 57), (19, 51), (30, 34)]:
            self.assertEqual(int(ca.basic_care(kept / 30) + 0.5), reached)

    def test_sentence_matches_the_guide(self):
        quote = GUIDE.read_text(encoding="utf-8").split("## Report it honestly")[1]
        wanted = " ".join(line[2:] for line in quote.splitlines() if line.startswith("> "))
        got = ca.sentence(dict(donors=1, said_no=1, passed=1, kept=1, left=1, left_no_choice=1))
        self.assertEqual(re.sub(r"\b\d+\b", "[number]", got), wanted)


if __name__ == "__main__":
    unittest.main()
