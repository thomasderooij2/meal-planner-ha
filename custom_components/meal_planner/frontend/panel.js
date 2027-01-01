/* Meal Planner page. Everything on screen is built from text nodes, so nothing from a recipe site runs here. */

const STYLE = `
:host { display:block; min-height:100%; background:var(--primary-background-color); color:var(--primary-text-color);
  font-family:var(--ha-font-family-body, Roboto, sans-serif); font-size:16px; line-height:1.45; container-type:inline-size;
  --line:var(--divider-color, #ddd); --card:var(--card-background-color, #fff); --soft:var(--secondary-text-color, #666);
  --tint:color-mix(in srgb, var(--primary-color) 12%, transparent); }
* { box-sizing:border-box; }
[hidden] { display:none !important; }
header { position:sticky; top:0; z-index:2; display:flex; align-items:center; gap:4px; height:var(--header-height, 56px); padding:0 12px 0 8px;
  background:var(--app-header-background-color, var(--primary-color)); color:var(--app-header-text-color, #fff); }
header h1 { font-size:20px; font-weight:400; margin:0 auto 0 8px; }
button { font:inherit; color:inherit; background:none; border:0; padding:0; cursor:pointer; text-align:inherit; }
button:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; }
header button:focus-visible { outline-color:currentColor; }
.icon { display:inline-grid; place-items:center; width:44px; height:44px; border-radius:50%; flex:none; }
.icon:hover { background:color-mix(in srgb, currentColor 10%, transparent); }
.tab { padding:0 14px; height:100%; border-bottom:3px solid transparent; opacity:.8; }
.tab[aria-selected=true] { border-color:currentColor; opacity:1; font-weight:500; }
main { max-width:1500px; margin:0 auto; padding:16px 16px 48px; }
.bar { display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin-bottom:16px; }
.bar h2 { font-size:20px; font-weight:500; margin:0; }
.grow { flex:1; }
.btn { display:inline-flex; align-items:center; justify-content:center; gap:8px; min-height:44px; padding:0 18px; border-radius:22px; font-weight:500;
  color:var(--primary-color); border:1px solid var(--line); background:var(--card); white-space:nowrap; }
.btn:hover { background:var(--tint); }
.btn.main { background:var(--primary-color); border-color:var(--primary-color); color:var(--text-primary-color, #fff); }
.btn.main:hover { filter:brightness(1.08); }
.btn.danger { color:var(--error-color, #c00); }
.btn:disabled { opacity:.5; cursor:default; }
.total { display:flex; flex-wrap:wrap; align-items:baseline; gap:2px 12px; margin:-4px 0 14px 8px; }
.week { display:grid; gap:10px; }
.day { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:10px 12px; display:flex; flex-direction:column; gap:8px; min-width:0; }
.day.today { border-color:var(--primary-color); box-shadow:0 0 0 1px var(--primary-color); }
.day.past { opacity:.6; }
.day > div:first-child { display:flex; align-items:center; gap:8px; }
.day h3 { margin:0; font-size:15px; font-weight:500; flex:1; }
.day h3 span { color:var(--soft); font-weight:400; }
.meal { display:flex; gap:12px; align-items:center; width:100%; border-radius:8px; min-width:0; }
.meal:hover .title { color:var(--primary-color); }
.meal .photo { width:64px; height:64px; border-radius:8px; }
.meal .about { min-width:0; flex:1; }
.title { font-weight:500; overflow-wrap:anywhere; }
.small { font-size:14px; color:var(--soft); }
.photo { flex:none; object-fit:cover; display:grid; place-items:center; background:var(--tint); color:var(--primary-color); }
.recipes { display:grid; grid-template-columns:repeat(auto-fill, minmax(min(210px, 100%), 1fr)); gap:16px; }
.recipe { background:var(--card); border:1px solid var(--line); border-radius:12px; overflow:hidden; display:flex; flex-direction:column; }
.recipe:hover { border-color:var(--primary-color); }
.recipe .photo { width:100%; aspect-ratio:4/3; }
.recipe .about { padding:10px 14px 14px; }
.chips { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:16px; }
.chip { padding:6px 14px; border-radius:18px; border:1px solid var(--line); background:var(--card); font-size:14px; }
.chip[aria-pressed=true] { background:var(--primary-color); border-color:var(--primary-color); color:var(--text-primary-color, #fff); }
.empty { text-align:center; padding:56px 16px; color:var(--soft); }
.empty p { max-width:46ch; margin:0 auto 20px; }
input, textarea, select { font:inherit; color:inherit; width:100%; min-height:44px; padding:9px 12px; border-radius:8px; border:1px solid var(--line); background:var(--primary-background-color); }
textarea { resize:vertical; }
input[type=checkbox] { width:22px; height:22px; min-height:0; flex:none; accent-color:var(--primary-color); margin:0; }
.search { max-width:360px; flex:1 1 200px; background:var(--card); }
label.field { display:block; margin-bottom:14px; }
label.field > span { display:block; font-size:14px; color:var(--soft); margin-bottom:4px; }
.row { display:flex; gap:12px; flex-wrap:wrap; }
.row > * { flex:1 1 130px; min-width:0; }
dialog { width:min(600px, 100vw); max-height:min(90dvh, 900px); padding:0; border:0; border-radius:16px; background:var(--card); color:inherit; overflow:auto; }
dialog::backdrop { background:rgba(0,0,0,.5); }
.head { position:sticky; top:0; z-index:1; background:var(--card); display:flex; align-items:center; gap:8px; padding:10px 8px 10px 20px; }
.head h2 { flex:1; margin:0; font-size:20px; font-weight:500; overflow-wrap:anywhere; }
.body { padding:4px 20px 20px; }
.foot { position:sticky; bottom:0; background:var(--card); display:flex; flex-wrap:wrap; gap:8px; justify-content:flex-end; padding:12px 20px; border-top:1px solid var(--line); }
.hero { width:100%; max-height:260px; object-fit:cover; border-radius:12px; display:block; margin-bottom:14px; }
.list { list-style:none; margin:0; padding:0; }
.list li { border-bottom:1px solid var(--line); }
.list li:last-child { border:0; }
.pick { display:flex; align-items:center; gap:12px; width:100%; padding:9px 2px; min-height:48px; cursor:pointer; }
.pick:hover .title { color:var(--primary-color); }
.pick .photo { width:44px; height:44px; border-radius:6px; }
.step { display:flex; align-items:center; gap:4px; }
.step b { min-width:2.2em; text-align:center; font-weight:500; }
.step .icon { border:1px solid var(--line); width:40px; height:40px; }
h4 { margin:20px 0 6px; font-size:16px; font-weight:500; }
ol { margin:0; padding-left:1.4em; } ol li { margin-bottom:10px; padding-left:4px; }
.pre { white-space:pre-line; overflow-wrap:anywhere; }
a { color:var(--primary-color); }
.error { color:var(--error-color, #c00); margin:0 0 12px; }
.error:empty { display:none; }
.toast { position:fixed; left:50%; bottom:24px; transform:translateX(-50%); z-index:9; max-width:calc(100vw - 32px); padding:12px 20px; border-radius:8px; background:#323232; color:#fff; }
.heart { color:var(--soft); }
.recipe[aria-pressed=true] { border-color:var(--primary-color); box-shadow:0 0 0 1px var(--primary-color); }
.recipe[aria-pressed=true] .heart { color:var(--error-color, #c00); }
.recipe .line { display:flex; gap:8px; align-items:flex-start; justify-content:space-between; }
.days { display:grid; grid-template-columns:repeat(auto-fit, minmax(110px, 1fr)); gap:8px; }
.days button { border:1px solid var(--line); border-radius:12px; padding:10px 12px; background:var(--card); min-height:72px; }
.days button[aria-pressed=true] { background:var(--tint); border-color:var(--primary-color); }
.days button:disabled { opacity:.5; cursor:default; }
.panel { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px; margin-bottom:20px; }
.panel h3, main > h3 { margin:0 0 10px; font-size:17px; font-weight:500; }
main > h3 { margin-top:24px; }
.sticky { position:sticky; bottom:0; display:flex; align-items:center; gap:12px; justify-content:flex-end; padding:12px 0; margin-top:16px; background:var(--primary-background-color); }
@container (min-width:1000px) {
  .week { grid-template-columns:repeat(7, minmax(0, 1fr)); align-items:stretch; }
  .day { min-height:260px; }
  .meal { flex-direction:column; align-items:stretch; }
  .meal .photo { width:100%; height:auto; aspect-ratio:4/3; }
  .meal div.photo { aspect-ratio:auto; height:52px; }
  .day h3 span { display:block; }
}
@container (max-width:600px) {
  header h1 { display:none; } .tab:first-of-type { margin-left:0; } header { gap:0; }
  main { padding:12px 12px 40px; }
  .recipes { grid-template-columns:repeat(2, minmax(0, 1fr)); gap:10px; }
  .shop { order:9; width:100%; }
}`;

const MEALS = ["breakfast", "lunch", "dinner"];
const cap = (text) => text.charAt(0).toUpperCase() + text.slice(1);
const num = (value) => String(Math.round(value * 100) / 100);
const day = (text, add = 0) => {
  const [y, m, d] = text.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + add));
};
const iso = (date) => date.toISOString().slice(0, 10);
const monday = (text) => iso(day(text, -((day(text).getUTCDay() + 6) % 7)));

/** Make an element. Properties starting with "on" are listeners, the rest are attributes. */
function h(tag, props, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key === "value" || key === "checked") el[key] = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  el.append(...children.flat(3).filter((child) => child || child === 0));
  return el;
}
const icon = (name) => h("ha-icon", { icon: `mdi:${name}`, "aria-hidden": "true" });
const iconButton = (name, label, onclick) => h("button", { class: "icon", type: "button", "aria-label": label, title: label, onclick }, icon(name));
const button = (label, onclick, kind = "", name) => h("button", { class: `btn ${kind}`, type: "button", onclick }, name && icon(name), label);
const field = (label, input) => h("label", { class: "field" }, h("span", {}, label), input);
const photo = (recipe) =>
  recipe?.image
    ? h("img", { class: "photo", src: `/api/meal_planner/image/${recipe.image}`, alt: "", loading: "lazy" })
    : h("div", { class: "photo" }, icon(recipe ? "pot-steam-outline" : "silverware-fork-knife"));

function ingredientText(item, factor = 1) {
  const amount = item.quantity ? [num(item.quantity * factor), item.unit] : [];
  return [...amount, item.name].filter(Boolean).join(" ") + (item.note ? `, ${item.note}` : "");
}

class MealPlannerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "week";
    this._search = "";
    this._tag = "";
    this._root = h("div");
    this.shadowRoot.append(h("style", {}, STYLE), this._root);
  }

  set hass(hass) {
    // After a restart Home Assistant may be back before Meal Planner is, and the old subscription is lost.
    const restarted = this._hass && this._hass.config?.state !== "RUNNING" && hass.config?.state === "RUNNING";
    this._hass = hass;
    if (restarted) this._stop();
    this._subscribe();
  }

  get hass() {
    return this._hass;
  }

  set narrow(narrow) {
    this._narrow = narrow;
    if (this._menu) this._menu.hidden = !this._needsMenu();
  }

  /** The address decides what shows, so that a notification can open the vote. */
  set route(route) {
    this._route = route;
    const tab = { "/recipes": "recipes", "/vote": "vote" }[route?.path] || "week";
    if (tab === this._tab) return;
    this._tab = tab;
    this._render();
  }

  _open(tab) {
    this._tab = tab;
    if (this._route) {
      history.replaceState(null, "", this._route.prefix + (tab === "week" ? "" : `/${tab}`));
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: true } }));
    }
    this._render();
  }

  connectedCallback() {
    this._subscribe();
    this._render();
  }

  disconnectedCallback() {
    this._stop();
  }

  _stop() {
    clearTimeout(this._retry);
    this._unsubscribe?.then((stop) => stop()).catch(() => {});
    this._unsubscribe = undefined;
  }

  _subscribe() {
    if (this._unsubscribe || !this._hass || !this.isConnected) return;
    this._unsubscribe = this._hass.connection.subscribeMessage(
      (data) => {
        // Stay on the week being looked at, but follow along when the date changes.
        if (!this._week || (this._data && this._data.today !== data.today && this._week === monday(this._data.today))) this._week = monday(data.today);
        this._data = data;
        this._failed = undefined;
        this._render();
      },
      { type: "meal_planner/subscribe" },
    );
    this._unsubscribe.catch((err) => {
      this._failed = this._message(err);
      this._render();
      this._retry = setTimeout(() => { this._unsubscribe = undefined; this._subscribe(); }, 5000);
    });
  }

  /** Send a photo from this device. It is made smaller first, which also turns iPhone photos into JPEG. */
  async _upload(id, file) {
    let body;
    try {
      const picture = await createImageBitmap(file);
      const scale = Math.min(1, 1280 / Math.max(picture.width, picture.height));
      const canvas = h("canvas", { width: Math.round(picture.width * scale), height: Math.round(picture.height * scale) });
      const paint = canvas.getContext("2d");
      paint.fillStyle = "#fff";
      paint.fillRect(0, 0, canvas.width, canvas.height);
      paint.drawImage(picture, 0, 0, canvas.width, canvas.height);
      body = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.85));
    } catch { /* told below */ }
    if (!body) throw new Error("This photo can't be read. Choose a JPEG or PNG");
    const answer = await this._hass.fetchWithAuth(`/api/meal_planner/recipe/${id}/image`, { method: "POST", body });
    if (!answer.ok) throw new Error((await answer.json().catch(() => ({}))).message || "The photo could not be saved");
    return (await answer.json()).image;
  }

  _message(err) {
    return (err.message || "Meal Planner could not be reached").replace(/^Validation error: /, "");
  }

  async _call(service, data = {}, answer = true) {
    const result = await this._hass.connection.sendMessagePromise({
      type: "call_service",
      domain: "meal_planner",
      service,
      service_data: data,
      return_response: answer,
    });
    return result.response;
  }

  _date(text, options) {
    return day(text).toLocaleDateString(this._hass?.locale?.language || undefined, { timeZone: "UTC", ...options });
  }

  _money(amount) {
    const currency = this._hass?.config?.currency || "EUR";
    return amount.toLocaleString(this._hass?.locale?.language || undefined, { style: "currency", currency });
  }

  /** What a recipe costs for some number of people, or null when it has no price. */
  _price(recipe, servings) {
    return recipe && recipe.price !== null ? (recipe.price * servings) / recipe.servings : null;
  }

  /** The line under the name of a recipe. */
  _about(recipe, tags = true) {
    return [
      recipe.total_time && `${recipe.total_time} min`,
      recipe.price !== null && `${this._money(this._price(recipe, 1))} p.p.`,
      ...(tags ? recipe.tags : []),
    ].filter(Boolean).join(" · ");
  }

  _recipe(id) {
    return this._data.recipes.find((recipe) => recipe.id === id);
  }

  _needsMenu() {
    return this._narrow || this._hass?.dockedSidebar === "always_hidden";
  }

  _toast(text) {
    this.shadowRoot.querySelector(".toast")?.remove();
    const toast = h("div", { class: "toast", role: "status" }, text);
    this.shadowRoot.append(toast);
    setTimeout(() => toast.remove(), 5000);
  }

  // The page

  _render() {
    const typing = this.shadowRoot.activeElement?.classList.contains("search");
    const tab = (id, label) =>
      h("button", { class: "tab", role: "tab", type: "button", "aria-selected": String(this._tab === id), onclick: () => this._open(id) }, label);
    this._menu = iconButton("menu", "Open menu", () => this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })));
    this._menu.hidden = !this._needsMenu();
    const page = h("main");
    if (this._failed) page.append(h("div", { class: "empty" }, h("p", {}, this._failed)));
    else if (!this._data) page.append(h("div", { class: "empty" }, "Loading…"));
    else page.append(...({ week: () => this._weekPage(), recipes: () => this._recipesPage(), vote: () => this._votePage() })[this._tab]());
    this._root.replaceChildren(h("header", {}, this._menu, h("h1", {}, "Meals"), h("div", { role: "tablist", style: "display:flex;height:100%" }, tab("week", "Week"), tab("recipes", "Recipes"), tab("vote", "Vote"))), page);
    if (typing) this._root.querySelector(".search")?.focus();
  }

  _weekPage() {
    const { plan, today } = this._data;
    const days = Array.from({ length: 7 }, (_, i) => iso(day(this._week, i)));
    const move = (by) => () => { this._week = iso(day(this._week, by)); this._render(); };
    const current = this._week === monday(today);
    const start = days[0] > today ? days[0] : today;
    const shoppable = plan.filter((entry) => entry.recipe_id && entry.date >= start && entry.date <= days[6]);
    const open = shoppable.filter((entry) => entry.servings > entry.shopped_servings);
    const cooked = plan.filter((entry) => entry.recipe_id && entry.date >= days[0] && entry.date <= days[6]);
    const prices = cooked.map((entry) => this._price(this._recipe(entry.recipe_id), entry.servings));
    const known = prices.filter((price) => price !== null);
    const unknown = prices.length - known.length;
    const range = `${this._date(days[0], { day: "numeric", month: "short" })} – ${this._date(days[6], { day: "numeric", month: "short" })}`;
    return [
      h("div", { class: "bar" },
        iconButton("chevron-left", "Previous week", move(-7)),
        h("h2", {}, range),
        iconButton("chevron-right", "Next week", move(7)),
        !current && button("This week", () => { this._week = monday(today); this._render(); }),
        h("span", { class: "grow" }),
        shoppable.length > 0 && button(open.length ? `Groceries for ${open.length} ${open.length === 1 ? "meal" : "meals"}` : "Groceries added", () => this._shop(start, days[6], !open.length), `shop ${open.length ? "main" : ""}`, open.length ? "cart-plus" : "cart-check")),
      cooked.length > 0 && h("div", { class: "total" },
        h("span", {}, "Estimated total ", h("b", {}, known.length ? this._money(known.reduce((sum, price) => sum + price, 0)) : "–")),
        unknown > 0 && h("span", { class: "small" }, `${unknown} ${unknown === 1 ? "meal has" : "meals have"} no price yet`)),
      h("div", { class: "week" }, days.map((date) => {
        const meals = plan.filter((entry) => entry.date === date);
        const home = this._data.results[this._week]?.days.find((item) => item.date === date);
        return h("section", { class: `day ${date === today ? "today" : date < today ? "past" : ""}` },
          h("div", {},
            h("h3", {}, cap(this._date(date, { weekday: "long" })), " ", h("span", {}, this._date(date, { day: "numeric", month: "short" }))),
            iconButton("plus", `Plan a meal on ${this._date(date, { weekday: "long" })}`, () => this._pick(date))),
          home?.away.length > 0 && h("div", { class: "small" }, home.nobody_home ? "Nobody home" : `Away: ${home.away.join(", ")}`),
          meals.map((entry) => this._meal(entry)));
      })),
    ].filter(Boolean);
  }

  _meal(entry) {
    const recipe = this._recipe(entry.recipe_id);
    const price = this._price(recipe, entry.servings);
    const about = [
      entry.meal !== "dinner" && cap(entry.meal),
      recipe && `${num(entry.servings)} ${entry.servings === 1 ? "person" : "people"}`,
      recipe?.total_time && `${recipe.total_time} min`,
      price !== null && this._money(price),
    ].filter(Boolean).join(" · ");
    return h("button", { class: "meal", type: "button", onclick: () => this._editMeal(entry) },
      photo(recipe),
      h("div", { class: "about" }, h("div", { class: "title" }, recipe?.name || entry.title), about && h("div", { class: "small" }, about), entry.note && h("div", { class: "small" }, entry.note)));
  }

  _matches(text, tag = "") {
    const words = text.toLowerCase().split(/\s+/).filter(Boolean);
    return this._data.recipes.filter((recipe) => {
      const hay = [recipe.name, recipe.description, ...recipe.tags, ...recipe.ingredients.map((item) => item.name)].join(" ").toLowerCase();
      return words.every((word) => hay.includes(word)) && (!tag || (tag === "★" ? recipe.favorite : recipe.tags.includes(tag)));
    });
  }

  _recipesPage() {
    const all = this._data.recipes;
    if (!all.length) {
      return [h("div", { class: "empty" },
        h("p", {}, "No recipes yet. Add one from a link, type it in, or ask Claude to add it for you."),
        button("Add recipe", () => this._addRecipe(), "main", "plus"))];
    }
    const tags = [...(all.some((recipe) => recipe.favorite) ? ["★"] : []), ...new Set(all.flatMap((recipe) => recipe.tags).sort())];
    if (!tags.includes(this._tag)) this._tag = "";
    const grid = h("div");
    const fill = () => {
      const found = this._matches(this._search, this._tag);
      grid.replaceChildren(found.length
        ? h("div", { class: "recipes" }, found.map((recipe) =>
            h("button", { class: "recipe", type: "button", onclick: () => this._showRecipe(recipe.id) },
              photo(recipe),
              h("div", { class: "about" }, h("div", { class: "title" }, recipe.name),
                h("div", { class: "small" }, [recipe.favorite && "★", this._about(recipe)].filter(Boolean).join(" · "))))))
        : h("div", { class: "empty" }, "No recipe matches."));
    };
    fill();
    return [
      h("div", { class: "bar" },
        h("input", { class: "search", type: "search", placeholder: "Search by name or ingredient", "aria-label": "Search recipes", value: this._search, oninput: (ev) => { this._search = ev.target.value; fill(); } }),
        h("span", { class: "grow" }),
        button("Add recipe", () => this._addRecipe(), "main", "plus")),
      tags.length > 0 && h("div", { class: "chips" }, tags.map((tag) =>
        h("button", { class: "chip", type: "button", "aria-pressed": String(tag === this._tag), onclick: () => { this._tag = tag === this._tag ? "" : tag; this._render(); } }, tag === "★" ? "★ Favorites" : tag))),
      grid,
    ].filter(Boolean);
  }

  /** Who is answering: the person of this login, or whoever was chosen on this device. */
  _me() {
    const { voters } = this._data;
    const own = voters.find((voter) => voter.user_id && voter.user_id === this._hass.user?.id);
    let chosen = this._person;
    if (!chosen && !own) {
      try { chosen = localStorage.getItem("meal-planner-person"); } catch { /* storage is off */ }
    }
    return voters.find((voter) => voter.id === chosen) || own;
  }

  _votePage() {
    const { voters, recipes, today } = this._data;
    const week = (this._voteWeek ||= this._data.vote_week);
    const days = Array.from({ length: 7 }, (_, i) => iso(day(week, i)));
    const me = this._me();
    const result = this._data.results[week];
    const saved = me && this._data.votes[week]?.[me.id];
    const move = (by) => () => { this._voteWeek = iso(day(week, by)); this._render(); };
    if (!voters.length) return [h("div", { class: "empty" }, h("p", {}, "There are no people in Home Assistant yet. Add them under Settings, People."))];

    // What is ticked but not saved yet is kept per person and week, whatever else changes.
    const key = `${week} ${me?.id}`;
    this._drafts ||= {};
    const draft = this._drafts[key] || { recipes: [...(saved?.recipes || [])], away: [...(saved?.away || [])], changed: false };
    draft.recipes = draft.recipes.filter((id) => this._recipe(id));
    const toggle = (field, value) => () => {
      draft[field] = draft[field].includes(value) ? draft[field].filter((item) => item !== value) : [...draft[field], value];
      draft.changed = true;
      this._drafts[key] = draft;
      this._render();
    };
    const save = async (ev) => {
      ev.currentTarget.disabled = true;
      try {
        await this._call("vote", { person: me.id, week, recipes: draft.recipes, away: draft.away });
        delete this._drafts[key];
        this._toast("Your answers are saved");
      } catch (err) {
        this._toast(this._message(err));
      }
      this._render();
    };
    const who = h("select", { "aria-label": "Who are you?", onchange: (ev) => {
      this._person = ev.target.value;
      try { localStorage.setItem("meal-planner-person", this._person); } catch { /* storage is off */ }
      this._render();
    } }, !me && h("option", { value: "", selected: true, disabled: true }, "Who are you?"), voters.map((voter) => h("option", { value: voter.id, selected: voter === me }, voter.name)));
    const past = days[6] < today;
    return [
      h("div", { class: "bar" },
        iconButton("chevron-left", "Previous week", move(-7)),
        h("h2", {}, `${this._date(days[0], { day: "numeric", month: "short" })} – ${this._date(days[6], { day: "numeric", month: "short" })}`),
        iconButton("chevron-right", "Next week", move(7)),
        h("span", { class: "grow" }), h("div", {}, who)),
      result && this._voteResult(result, past),
      me && !past && h("h3", {}, "When do you eat at home?"),
      me && !past && h("div", { class: "days" }, days.map((date) => {
        const home = !draft.away.includes(date);
        return h("button", { type: "button", "aria-pressed": String(home), disabled: date < today, onclick: toggle("away", date) },
          h("div", { class: "title" }, cap(this._date(date, { weekday: "long" }))), h("div", { class: "small" }, home ? "At home" : "Not at home"));
      })),
      me && !past && h("h3", {}, "What would you like to eat?"),
      me && !past && (recipes.length
        ? h("div", { class: "recipes" }, recipes.map((recipe) => {
            const liked = draft.recipes.includes(recipe.id);
            return h("button", { class: "recipe", type: "button", "aria-pressed": String(liked), onclick: toggle("recipes", recipe.id) },
              photo(recipe),
              h("div", { class: "about" }, h("div", { class: "line" }, h("div", { class: "title" }, recipe.name), h("span", { class: "heart" }, icon(liked ? "heart" : "heart-outline"))),
                h("div", { class: "small" }, this._about(recipe))));
          }))
        : h("div", { class: "empty" }, "Add some recipes first, then you can vote for them.")),
      me && !past && h("div", { class: "sticky" },
        h("span", { class: "small" }, draft.changed ? "Not saved yet" : saved ? "Saved" : ""),
        button("Save my answers", save, "main", "check")),
    ].filter(Boolean);
  }

  _voteResult(result, past) {
    const plan = async (ev) => {
      ev.currentTarget.disabled = true;
      try {
        const { added, days_without_dinner: without } = await this._call("plan_votes", { week: result.week });
        this._week = result.week;
        this._open("week");
        this._toast(added.length ? `${added.length} ${added.length === 1 ? "dinner" : "dinners"} planned${without.length ? `, ${without.length} ${without.length === 1 ? "day" : "days"} still open` : ""}` : "Nothing to plan: no free days, or no votes left");
      } catch (err) {
        this._toast(this._message(err));
        this._render();
      }
    };
    return h("section", { class: "panel" },
      h("h3", {}, result.missing.length ? `Still waiting for ${result.missing.join(" and ")}` : "Everybody has answered"),
      result.recipes.length > 0 && h("ul", { class: "list" }, result.recipes.slice(0, 7).map((recipe) =>
        h("li", { style: "padding:7px 0" }, h("span", { class: "title" }, recipe.name), h("span", { class: "small" }, ` · ${recipe.by.join(", ")}`)))),
      result.days.filter((item) => item.away.length).map((item) =>
        h("div", { class: "small" }, `${cap(this._date(item.date, { weekday: "long" }))}: ${item.nobody_home ? "nobody home" : `${item.away.join(", ")} away`}`)),
      !past && result.recipes.length > 0 && h("div", { style: "margin-top:12px" }, button("Plan the winners", plan, result.missing.length ? "" : "main", "calendar-star")));
  }

  // Dialogs

  _dialog(title, body, foot = []) {
    this.shadowRoot.querySelector("dialog")?.remove();
    const error = h("p", { class: "error", role: "alert" });
    const dialog = h("dialog", { "aria-label": title },
      h("div", { class: "head" }, h("h2", {}, title), iconButton("close", "Close", () => dialog.close())),
      h("div", { class: "body" }, error, body),
      foot.length > 0 && h("div", { class: "foot" }, foot));
    dialog.addEventListener("close", () => dialog.remove());
    this.shadowRoot.append(dialog);
    dialog.showModal();
    return dialog;
  }

  /** Run something for a dialog: no double clicks, and problems show where you are looking. */
  async _run(work, done) {
    const dialog = this.shadowRoot.querySelector("dialog");
    const buttons = [...dialog.querySelectorAll(".foot button, .body .btn")].filter((item) => !item.disabled);
    const error = dialog.querySelector(".error");
    error.textContent = "";
    buttons.forEach((item) => (item.disabled = true));
    try {
      const answer = await work();
      if (dialog.isConnected) dialog.close();
      if (answer?.warning) this._toast(answer.warning);
      done?.(answer);
    } catch (err) {
      error.textContent = this._message(err);
      error.scrollIntoView({ block: "center" });
    } finally {
      buttons.forEach((item) => (item.disabled = false));
    }
  }

  _stepper(value, change) {
    const shown = h("b", { "aria-live": "polite" }, num(value));
    const go = (by) => () => {
      value = Math.min(100, Math.max(1, Math.round(value + by)));
      shown.textContent = num(value);
      change(value);
    };
    return h("div", { class: "step" }, iconButton("minus", "Fewer people", go(-1)), shown, iconButton("plus", "More people", go(1)));
  }

  _mealSelect(value) {
    return h("select", {}, MEALS.map((meal) => h("option", { value: meal, selected: meal === value }, cap(meal))));
  }

  /** Choose what to eat on a day. */
  _pick(date) {
    let servings = this._data.servings;
    const meal = this._mealSelect("dinner");
    const list = h("ul", { class: "list" });
    const plan = (data) => this._run(() => this._call("plan_meal", { date, meal: meal.value, servings, ...data }));
    const search = h("input", { type: "search", placeholder: "Search a recipe, or type anything", oninput: () => fill() });
    const fill = () => {
      const text = search.value.trim();
      list.replaceChildren(
        ...this._matches(text).map((recipe) => h("li", {}, h("button", { class: "pick", type: "button", onclick: () => plan({ recipe: recipe.id }) },
          photo(recipe), h("div", {}, h("div", { class: "title" }, recipe.name), h("div", { class: "small" }, this._about(recipe, false)))))),
        ...(text ? [h("li", {}, h("button", { class: "pick", type: "button", onclick: () => plan({ title: text }) }, icon("pencil-outline"), h("div", {}, `Plan “${text}” without a recipe`)))] : []));
      if (!list.children.length) list.append(h("li", { class: "small", style: "padding:12px 2px" }, "No recipes yet. Type something like “Leftovers”, or add a recipe first."));
    };
    fill();
    this._dialog(this._date(date, { weekday: "long", day: "numeric", month: "long" }), [
      h("div", { class: "row" }, field("Meal", meal), h("div", { class: "field" }, h("span", { class: "small" }, "People"), this._stepper(servings, (value) => (servings = value)))),
      search, list]);
    search.focus();
  }

  _editMeal(entry) {
    let servings = entry.servings;
    const recipe = this._recipe(entry.recipe_id);
    const date = h("input", { type: "date", value: entry.date, required: true });
    const meal = this._mealSelect(entry.meal);
    const note = h("input", { value: entry.note, placeholder: "For example: start at 5" });
    this._dialog(recipe?.name || entry.title, [
      recipe && h("p", { style: "margin-top:0" }, button("Show recipe", () => this._showRecipe(recipe.id, entry.servings), "", "book-open-variant")),
      h("div", { class: "row" }, field("Day", date), field("Meal", meal)),
      recipe && h("div", { class: "field" }, h("span", { class: "small" }, "People"), this._stepper(servings, (value) => (servings = value))),
      h("div", { style: "height:12px" }),
      field("Note", note),
    ], [
      button("Remove", () => this._run(() => this._call("remove_planned_meal", { entry_id: entry.id }, false)), "danger"),
      h("span", { class: "grow" }),
      button("Save", () => this._run(() => {
        if (!date.value) throw new Error("Choose a day");
        return this._call("update_planned_meal", { entry_id: entry.id, date: date.value, meal: meal.value, servings, note: note.value });
      }), "main"),
    ]);
  }

  _showRecipe(id, servings) {
    const recipe = this._recipe(id);
    servings = servings || recipe.servings;
    const list = h("ul", { class: "list" });
    const cost = h("div", { class: "small", style: "margin-top:8px" });
    const fill = () => {
      cost.textContent = recipe.price === null ? "" : `About ${this._money(this._price(recipe, servings))} for ${num(servings)} ${servings === 1 ? "person" : "people"}`;
      list.replaceChildren(...recipe.ingredients.map((item) => h("li", { style: "padding:7px 0" }, ingredientText(item, servings / recipe.servings))));
    };
    fill();
    const about = this._about(recipe);
    this._dialog(recipe.name, [
      recipe.image && h("img", { class: "hero", src: `/api/meal_planner/image/${recipe.image}`, alt: "" }),
      about && h("div", { class: "small" }, about),
      recipe.description && h("p", { class: "pre" }, recipe.description),
      recipe.notes && h("p", { class: "pre" }, h("strong", {}, "Notes: "), recipe.notes),
      h("div", { style: "display:flex;align-items:center;justify-content:space-between;margin-top:12px" }, h("h4", { style: "margin:0" }, "Ingredients"),
        h("div", { style: "display:flex;align-items:center;gap:8px" }, h("span", { class: "small" }, "People"), this._stepper(servings, (value) => { servings = value; fill(); }))),
      list, cost,
      recipe.steps.length > 0 && [h("h4", {}, "Method"), h("ol", {}, recipe.steps.map((step) => h("li", {}, step)))],
      recipe.source_url && h("p", {}, h("a", { href: recipe.source_url, target: "_blank", rel: "noreferrer noopener" }, `Original on ${new URL(recipe.source_url).hostname.replace(/^www\./, "")}`)),
    ], [
      button("Edit", () => this._editRecipe(recipe), "", "pencil-outline"),
      button(recipe.favorite ? "Favorite" : "Make favorite", () => this._run(() => this._call("update_recipe", { recipe: id, favorite: !recipe.favorite }), () => this._toast(recipe.favorite ? "No longer a favorite" : "Added to favorites")), "", recipe.favorite ? "star" : "star-outline"),
      button("Plan", () => this._planRecipe(recipe, servings), "main", "calendar-plus"),
    ]);
  }

  _planRecipe(recipe, servings) {
    const { today, plan } = this._data;
    const meal = this._mealSelect("dinner");
    const days = Array.from({ length: 14 }, (_, i) => iso(day(today, i)));
    this._dialog(`Plan ${recipe.name}`, [
      h("div", { class: "row" }, field("Meal", meal), h("div", { class: "field" }, h("span", { class: "small" }, "People"), this._stepper(servings, (value) => (servings = value)))),
      h("ul", { class: "list" }, days.map((date) => {
        const taken = plan.filter((entry) => entry.date === date).map((entry) => this._recipe(entry.recipe_id)?.name || entry.title).join(", ");
        return h("li", {}, h("button", { class: "pick", type: "button", onclick: () => this._run(() => this._call("plan_meal", { date, meal: meal.value, recipe: recipe.id, servings }), () => this._toast(`Planned for ${this._date(date, { weekday: "long" })}`)) },
          h("div", {}, h("div", { class: "title" }, cap(this._date(date, { weekday: "long", day: "numeric", month: "short" }))), taken && h("div", { class: "small" }, taken))));
      })),
    ]);
  }

  _addRecipe() {
    const url = h("input", { type: "url", placeholder: "https://", inputmode: "url" });
    const load = () => this._run(() => {
      if (!url.value.trim()) throw new Error("Paste a link first");
      return this._call("import_recipe", { url: url.value.trim() });
    }, (answer) => this._showWhenThere(answer.recipe));
    url.addEventListener("keydown", (ev) => ev.key === "Enter" && load());
    this._dialog("Add recipe", [
      field("Link to a recipe", url),
      h("div", { class: "row" }, button("Import from link", load, "main", "link-plus"), button("Type it in", () => this._editRecipe(), "", "pencil-outline")),
      h("p", { class: "small", style: "margin-bottom:0" }, "Some sites can't be imported. Give the link to Claude instead, and ask it to add the recipe to your meal planner."),
    ]);
    url.focus();
  }

  /** Show a recipe that was just saved, once this page has the new version of it. */
  _showWhenThere(saved, tries = 30) {
    const recipe = this._recipe(saved.id);
    if (recipe && (recipe.image === saved.image || !tries)) this._showRecipe(saved.id);
    else if (tries) setTimeout(() => this._showWhenThere(saved, tries - 1), 100);
  }

  _editRecipe(recipe) {
    const old = recipe || { name: "", description: "", servings: this._data.servings, total_time: null, price: null, tags: [], ingredients: [], steps: [], source_url: "", notes: "" };
    const text = (value, props) => h("input", { value: value ?? "", ...props });
    const area = (value, rows, props) => h("textarea", { rows, value, ...props });
    const name = text(old.name);
    const servings = text(num(old.servings), { type: "number", min: 1, max: 100, step: "any" });
    const time = text(old.total_time, { type: "number", min: 1 });
    const price = text(old.price, { type: "number", min: 0, step: "0.01", inputmode: "decimal" });
    const tags = text(old.tags.join(", "), { placeholder: "pasta, quick" });
    const before = new Map(old.ingredients.map((item) => [ingredientText(item), item]));
    const ingredients = area([...old.ingredients.map((item) => ingredientText(item))].join("\n"), 8, { placeholder: "500 g gehakt\n1 ui, gesnipperd" });
    const steps = area(old.steps.join("\n"), 8);
    const description = area(old.description, 2);
    const notes = area(old.notes, 2);
    const source = text(old.source_url, { type: "url" });
    const image = text("", { type: "url", placeholder: old.image ? "Leave empty to keep the photo" : "https://" });
    const file = h("input", { type: "file", accept: "image/*" });
    const lines = (input) => input.value.split("\n").map((line) => line.trim()).filter(Boolean);
    const save = () => this._run(async () => {
      if (!name.value.trim()) throw new Error("Give the recipe a name");
      if (!lines(ingredients).length) throw new Error("Add at least one ingredient");
      const data = {
        name: name.value, servings: Number(servings.value) || this._data.servings, total_time: Number(time.value) || null,
        price: price.value === "" ? null : Number(price.value),
        tags: tags.value.split(",").map((tag) => tag.trim()).filter(Boolean),
        // Lines that were not touched keep exactly the amount and unit they had.
        ingredients: lines(ingredients).map((line) => before.get(line) || line),
        steps: lines(steps), description: description.value, notes: notes.value, source_url: source.value.trim() || null,
      };
      if (image.value.trim() && !file.files.length) data.image_url = image.value.trim();
      const answer = await (recipe ? this._call("update_recipe", { recipe: recipe.id, ...data }) : this._call("add_recipe", data));
      if (file.files.length) {
        try {
          answer.recipe.image = await this._upload(answer.recipe.id, file.files[0]);
        } catch (err) {
          answer.warning = `Saved without the photo. ${this._message(err)}`;
        }
      }
      return answer;
    }, (answer) => this._showWhenThere(answer.recipe));
    const remove = (ev) => {
      if (ev.currentTarget.dataset.sure) this._run(() => this._call("delete_recipe", { recipe: recipe.id }), () => this._toast(`${recipe.name} deleted`));
      else { ev.currentTarget.dataset.sure = "1"; ev.currentTarget.textContent = "Delete for good?"; }
    };
    this._dialog(recipe ? "Edit recipe" : "New recipe", [
      field("Name", name),
      h("div", { class: "row" }, field("People", servings), field("Minutes", time), field(`Price in total (${this._hass.config.currency})`, price)),
      field("Ingredients, one per line", ingredients), field("Method, one step per line", steps),
      field("Tags, with commas in between", tags), field("Description", description), field("Notes", notes), field("Link", source), field("Photo from this device", file), field("Or a link to a photo", image),
    ], [recipe && button("Delete", remove, "danger"), h("span", { class: "grow" }), button("Save", save, "main")]);
  }

  /** Check what is needed before it goes on the shopping list. */
  async _shop(start, end, again) {
    let items;
    try {
      ({ items } = await this._call("get_groceries", { start_date: start, end_date: end, include_added: again }));
    } catch (err) {
      this._toast(this._message(err));
      return;
    }
    const lists = Object.values(this._hass.states).filter((state) => state.entity_id.startsWith("todo.") && state.state !== "unavailable");
    const target = h("select", {}, lists.map((state) => h("option", { value: state.entity_id, selected: state.entity_id === this._data.list }, state.attributes.friendly_name || state.entity_id)));
    const boxes = new Map();
    const row = (item) => {
      const box = h("input", { type: "checkbox", checked: !item.pantry && !again });
      boxes.set(item.name, box);
      return h("li", {}, h("label", { class: "pick" }, box, h("div", {}, h("div", { class: "title" }, item.text), h("div", { class: "small" }, item.recipes.join(", ")))));
    };
    const buy = items.filter((item) => !item.pantry);
    const home = items.filter((item) => item.pantry);
    this._dialog("Groceries", [
      h("p", { class: "small", style: "margin-top:0" }, again ? "These were put on the list before. Tick what you need again." : "Untick what you still have at home."),
      field("Shopping list", target),
      h("ul", { class: "list" }, buy.map(row)),
      home.length > 0 && [h("h4", {}, "Always at home"), h("ul", { class: "list" }, home.map(row))],
    ], [button("Add to shopping list", () => this._run(() => {
      const only = [...boxes].filter(([, box]) => box.checked).map(([name]) => name);
      if (again && !only.length) throw new Error("Tick what you need");
      return this._call("add_groceries", { start_date: start, end_date: end, include_added: again, list: target.value, only });
    }, ({ added }) => this._toast(added.length ? `${added.length} ${added.length === 1 ? "item" : "items"} on the shopping list` : "Nothing new to add")), "main", "cart-plus")]);
  }
}

customElements.define("meal-planner-panel", MealPlannerPanel);
