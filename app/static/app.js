import { createField } from "./field.js";

const SAMPLE_PASSWORD = "old habits need new records";
const SAMPLES = {
  sha256: { scheme: "sha256", cost: null },
  "bcrypt-10": { scheme: "bcrypt", cost: 10 },
};
const VIEWS = ["demo", "sign-in", "create", "signed-in"];

const byId = (id) => document.getElementById(id);
const forms = [...document.querySelectorAll("form")];
const field = createField(byId("field"));
const number = new Intl.NumberFormat("en-US");
const encoder = new TextEncoder();

let policy = null;
let signedIn = null;
let keepRecord = false;

function describe({ cost }) {
  return cost === null ? "SHA-256" : `bcrypt, cost ${cost}`;
}

function rounds({ cost }) {
  return cost === null ? 1 : 2 ** cost;
}

function work(record) {
  return record.cost === null ? "1 fast hash" : `${number.format(rounds(record))} rounds`;
}

function change(before, after) {
  if (before.cost === null) return [`${work(before)} → ${work(after)}`, `${describe(before)} → ${describe(after)}`];
  return [`${number.format(rounds(before))} → ${work(after)}`, `${describe(before)} → ${after.cost}`];
}

function keyText(record, before) {
  if ((before ?? record).cost === null) {
    return "The amber dot is one SHA-256 hash. Every other dot is one bcrypt round, which is far slower, so the real gap is even bigger.";
  }
  if (before) return "Amber dots are the old rounds per guess. White dots were added.";
  return "One dot is one bcrypt round.";
}

function showRecord(title, detail, record, before = null) {
  const full = 2 ** policy.cost;
  byId("record-title").textContent = title;
  byId("record-detail").textContent = detail;
  const [workText, schemeText] = before ? change(before, record) : [work(record), describe(record)];
  byId("record-work").textContent = workText;
  byId("record-scheme").textContent = schemeText;
  byId("record-key").textContent = keyText(record, before);
  field.show(rounds(record), {
    outdated: rounds(record) < full,
    from: before ? rounds(before) : null,
    capacity: full,
  });
  byId("field").setAttribute(
    "aria-label",
    `${number.format(rounds(record))} of ${number.format(full)} dots filled`,
  );
}

function showPolicy() {
  showRecord(
    "Every guess costs work",
    `New passwords are stored with bcrypt at cost ${policy.cost}. Anyone guessing has to repeat all of this for each try.`,
    policy,
  );
}

function selectedSample() {
  return SAMPLES[byId("demo").record.value];
}

function showSample() {
  const sample = selectedSample();
  if (sample.cost === null) {
    showRecord(
      "One fast hash per guess",
      "SHA-256 was built for speed, which is the wrong goal for passwords. A stolen copy can be guessed at full speed.",
      sample,
    );
    return;
  }
  const times = 2 ** (policy.cost - sample.cost);
  showRecord(
    "Good once, below today's setting",
    times > 1
      ? `Computers get faster, so the cost has to rise. Today's setting asks for ${times} times this work.`
      : "This matches the current setting, so signing in will not change it.",
    sample,
  );
}

function showLogin(result) {
  if (result.upgraded) {
    showRecord(
      "Upgraded while you signed in",
      "The server only sees the real password when someone types it, so sign-in is the chance to store a stronger hash.",
      result.after,
      result.before,
    );
    return;
  }
  showRecord("Nothing to upgrade", "This hash already meets the current setting.", result.after);
}

async function request(path, body) {
  const options = body && {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  return { status: response.status, data: await response.json() };
}

function setMessage(form, text) {
  form.querySelector(".message").textContent = text;
}

function setInvalid(form, names) {
  for (const input of form.querySelectorAll("input:not([type=radio])")) {
    input.toggleAttribute("aria-invalid", false);
    if (names.includes(input.name)) input.setAttribute("aria-invalid", "true");
  }
  form.querySelector("[aria-invalid=true]")?.focus();
}

const countdowns = new Map();

function stopCountdown(form) {
  if (!countdowns.has(form)) return;
  clearInterval(countdowns.get(form).timer);
  const button = form.querySelector(".primary");
  button.textContent = countdowns.get(form).label;
  button.removeAttribute("aria-disabled");
  countdowns.delete(form);
  setMessage(form, "");
}

function startCountdown(form, seconds) {
  const button = form.querySelector(".primary");
  const until = Date.now() + seconds * 1000;
  const tick = () => {
    const left = Math.ceil((until - Date.now()) / 1000);
    if (left <= 0) {
      stopCountdown(form);
      return;
    }
    button.textContent = `Try again in ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
  };
  countdowns.set(form, { label: button.textContent, timer: setInterval(tick, 250) });
  button.setAttribute("aria-disabled", "true");
  setMessage(form, "Too many attempts. You can try again when the timer ends.");
  tick();
}

function showFailure(form, { status, data }) {
  if (status === 429) {
    startCountdown(form, data.retry_after);
    return;
  }
  if (status === 422) {
    const names = data.problems.map((problem) => problem.field);
    if (form.id === "create") byId("username-rule").classList.toggle("over", names.includes("username"));
    if (form.id === "create") byId("password-rule").classList.toggle("over", names.includes("password"));
    else setMessage(form, "Check the username and password.");
    setInvalid(form, names);
    return;
  }
  setMessage(form, data.detail);
  setInvalid(form, status === 409 ? ["username"] : ["password"]);
}

async function submit(form, send) {
  const button = form.querySelector(".primary");
  if (button.getAttribute("aria-disabled") === "true") return;
  setMessage(form, "");
  setInvalid(form, []);
  button.setAttribute("aria-disabled", "true");
  try {
    await send();
  } catch {
    setMessage(form, "The login service had a problem. Check that it is running, then try again.");
  } finally {
    if (!countdowns.has(form)) button.removeAttribute("aria-disabled");
  }
}

function openSignIn(username, password, note) {
  byId("login-username").value = username;
  byId("login-password").value = password;
  byId("sign-in-note").textContent = note;
  keepRecord = true;
  location.hash = "sign-in";
}

async function signIn(form) {
  const username = form.username.value;
  const password = form.password.value;
  const result = await request("api/login", { username, password });
  if (result.status !== 200) return showFailure(form, result);
  signedIn = { username: result.data.username, sample: password === SAMPLE_PASSWORD };
  form.password.value = "";
  byId("signed-in-note").textContent = result.data.upgraded
    ? `${result.data.username} has a new hash and the old one is gone. Sign in again and nothing will change.`
    : `${result.data.username} already had a current hash. This lab has no account area, so this is the end of the road.`;
  keepRecord = true;
  location.hash = "signed-in";
  showLogin(result.data);
  revealRecord();
}

function revealRecord() {
  const record = document.querySelector(".record");
  if (record.getBoundingClientRect().left > 0) return;
  const behavior = matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
  setTimeout(() => record.scrollIntoView({ behavior }), 50);
}

async function createAccount(form) {
  const password = form.password.value;
  const result = await request("api/register", { username: form.username.value, password });
  if (result.status !== 201) return showFailure(form, result);
  form.reset();
  byId("username-rule").classList.remove("over");
  showPasswordRule();
  openSignIn(result.data.username, password, "Your account is ready. Sign in to check it.");
  showPolicy();
}

async function createSample(form) {
  const username = `sample-${crypto.getRandomValues(new Uint32Array(1))[0].toString(36)}`;
  const body = { username, password: SAMPLE_PASSWORD, record: form.record.value };
  const result = await request("api/lab/accounts", body);
  if (result.status !== 201) return showFailure(form, result);
  openSignIn(username, SAMPLE_PASSWORD, `This sample is stored with ${describe(selectedSample())}. Sign in to upgrade it.`);
}

function showPasswordRule() {
  if (!policy) return;
  const rule = byId("password-rule");
  const used = encoder.encode(byId("new-password").value).length;
  const over = used > policy.max_password_bytes;
  rule.textContent = over
    ? `${used} of ${policy.max_password_bytes} bytes. bcrypt cannot read past ${policy.max_password_bytes}, so shorten it.`
    : `At least ${policy.min_password_length} characters. ${used} of ${policy.max_password_bytes} bytes used.`;
  rule.classList.toggle("over", over);
}

function viewFromAddress() {
  const id = location.hash.slice(1);
  const allowed = (id !== "demo" || policy?.lab_mode) && (id !== "signed-in" || signedIn);
  if (VIEWS.includes(id) && allowed) return id;
  return policy?.lab_mode ? "demo" : "sign-in";
}

function showView(moveFocus) {
  const active = viewFromAddress();
  for (const view of document.querySelectorAll(".view")) view.hidden = view.id !== active;
  for (const link of document.querySelectorAll("nav a")) {
    if (link.hash === `#${active}`) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (policy && !keepRecord) {
    byId("sign-in-note").textContent = "";
    if (active === "demo") showSample();
    else showPolicy();
  }
  keepRecord = false;
  if (moveFocus) byId(active).querySelector("h1").focus({ preventScroll: true });
  scrollTo(0, 0);
}

const actions = { "sign-in": signIn, create: createAccount, demo: createSample };
for (const form of forms) {
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    submit(form, () => actions[form.id](form));
  });
}

byId("demo").addEventListener("change", showSample);
byId("login-username").addEventListener("input", () => stopCountdown(byId("sign-in")));
byId("again").addEventListener("click", () => {
  openSignIn(signedIn.username, signedIn.sample ? SAMPLE_PASSWORD : "", "");
});

for (const button of document.querySelectorAll(".reveal")) {
  button.addEventListener("click", () => {
    const input = byId(button.getAttribute("aria-controls"));
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    button.textContent = show ? "Hide password" : "Show password";
  });
}

byId("new-password").addEventListener("input", showPasswordRule);
addEventListener("hashchange", () => showView(true));

try {
  policy = (await request("api/policy")).data;
  for (const element of document.querySelectorAll("[data-lab]")) element.hidden = !policy.lab_mode;
  showPasswordRule();
} catch {
  byId("record-detail").textContent = "The login service did not respond. Check that it is running, then reload this page.";
}
await Promise.race([document.fonts.load('1em "Familjen Grotesk"'), new Promise((resolve) => setTimeout(resolve, 1000))]);
document.querySelector("main").removeAttribute("data-loading");
showView(false);
