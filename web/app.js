// Starts the site: loads the model and the simulated months, shares the state and switches between the three views.
import { nextMonth, payFund } from "./fund.js";
import { startGive } from "./give.js";
import { startHow } from "./how.js";
import { firstMonth } from "./pets.js";
import { startRescuers } from "./rescuers.js";
import { $ } from "./ui.js";

const TITLES = { give: "Give", rescuers: "For rescuers", how: "How it works" };

const load = async (file) => {
  const answer = await fetch(new URL(file, import.meta.url));
  if (!answer.ok) throw new Error(`${file}: ${answer.status}`);
  return answer.json();
};

/** Show the view named in the address. `focusOn` can name an element other than the view's heading. */
function showView(app, focusOn) {
  const wanted = location.hash.slice(1);
  const name = Object.hasOwn(TITLES, wanted) ? wanted : "give";
  for (const other of Object.keys(TITLES)) {
    $(`view-${other}`).hidden = other !== name;
    for (const link of document.querySelectorAll(`nav a[href="#${other}"]`)) {
      if (other === name) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
  }
  document.title = `${TITLES[name]} | Every Paw`;
  app.views[name].show?.();
  if (focusOn === null) return;
  window.scrollTo(0, 0);
  $(focusOn ?? `title-${name}`).focus({ preventScroll: focusOn === undefined });
}

async function start() {
  const [model, months] = await Promise.all([load("model.json"), load("month.json")]);
  const app = {
    model,
    months,
    state: firstMonth(model),
    views: {},
    focusOn: undefined, // set just before following a link that should land lower down a view
    redraw() {
      for (const view of Object.values(app.views)) view.draw?.();
    },
    endMonth() {
      const before = app.state.fund;
      const rows = payFund(app.state);
      app.state.report = { rows, spent: before - app.state.fund };
      $("news").textContent = "";
      app.redraw();
    },
    startMonth() {
      app.state = nextMonth(app.state);
      app.redraw();
    },
  };
  app.views = { give: startGive(app), rescuers: startRescuers(app), how: startHow(app) };
  app.redraw();
  $("loading").remove();

  addEventListener("hashchange", () => {
    for (const box of document.querySelectorAll("dialog[open]")) box.close();
    showView(app, app.focusOn);
    app.focusOn = undefined;
  });
  $("skip").addEventListener("click", (event) => {
    event.preventDefault();
    document.querySelector("main > section:not([hidden]) h1").focus();
  });
  showView(app, null); // the first view keeps the browser's own focus
}

start().catch((error) => {
  console.error(error);
  $("loading").textContent = "The pets couldn't load. Check your connection and reload the page.";
});
