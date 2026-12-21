// The live demo on /<case>/agent/ (ADR 0006): send one question to the agent's front door and show
// its steps as they arrive. No dependencies. Everything received is put on the page as text, never as HTML.
(() => {
  "use strict";
  const root = document.getElementById("demo");
  if (!root) return;

  const endpoint = root.dataset.endpoint;
  const sitekey = root.dataset.sitekey;
  const part = (name) => root.querySelector(`[data-demo="${name}"]`);
  const form = root.querySelector("form");
  const field = form.elements.question;
  const button = form.querySelector("button[type=submit]");
  const status = part("status");
  const output = part("output");
  const steps = part("steps");
  const answer = part("answer");
  const usage = part("usage");
  const count = part("count");

  const TURNSTILE_SRC = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
  const NOTE =
    "Nobody checked this answer. The evaluation on this page is how often answers like it are right. Read the SQL before you rely on it.";

  let busy = false;
  let closed = false;
  let widget = null;
  let token = null;
  let tokenWaiters = [];
  let turnstileLoading = null;

  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const say = (text) => {
    status.textContent = text;
  };
  const cell = (value) => (value === null ? "NULL" : typeof value === "boolean" ? String(value) : String(value));

  function table(columns, rows) {
    const wrap = el("div", "table-wrap");
    const tableNode = el("table", "data");
    const head = tableNode.createTHead().insertRow();
    for (const column of columns) {
      const th = el("th");
      th.scope = "col";
      th.append(el("code", "", column));
      head.append(th);
    }
    const body = tableNode.createTBody();
    for (const row of rows) {
      const tr = body.insertRow();
      for (const value of row) tr.insertCell().textContent = cell(value);
    }
    wrap.append(tableNode);
    return wrap;
  }

  function code(text, className) {
    const pre = el("pre", className);
    pre.append(el("code", "", text));
    return pre;
  }

  function showStep(step) {
    const item = el("li");
    const title = el("p", "step-tool");
    title.append(el("code", "", step.tool === "describe_table" ? `describe_table(${step.table})` : step.tool));
    if (step.summary) title.append(" ", el("span", "note", step.summary));
    item.append(title);
    if (step.sql) item.append(code(step.sql));
    if (step.error !== undefined) {
      const label = el("p", "step-error");
      label.append(el("span", "badge badge-off", "Error"), " returned to the model:");
      item.append(label, code(step.error, "error"));
    } else if (step.columns) {
      item.append(table(step.columns, step.rows || []));
      if (step.row_count > (step.rows || []).length) {
        item.append(el("p", "note", `Showing ${step.rows.length} of ${step.row_count} rows.`));
      }
    }
    steps.append(item);
  }

  function showAnswer(data) {
    answer.replaceChildren();
    answer.append(el("p", "answer-label", data.cannot_answer ? "The model declined to answer" : "The model's answer"));
    answer.append(el("p", "answer-text demo-answer-text", data.text || ""));
    if (data.sql) answer.append(el("p", "answer-label", "Final SQL"), code(data.sql));
    if (data.assumptions && data.assumptions.length) {
      const list = el("ul");
      for (const assumption of data.assumptions) list.append(el("li", "", assumption));
      answer.append(el("p", "answer-label", "Assumptions it stated"), list);
    }
    answer.append(el("p", "note demo-unchecked", NOTE));
    answer.hidden = false;
  }

  function handle(event, data) {
    if (event === "step") {
      showStep(data);
      say(`Working: ${steps.children.length} tool ${steps.children.length === 1 ? "call" : "calls"} so far.`);
    } else if (event === "answer") {
      showAnswer(data);
      say("");
    } else if (event === "error") {
      say(data.message || "Something went wrong. The question was not answered.");
    } else if (event === "usage") {
      usage.textContent = `${data.input_tokens + data.output_tokens} tokens, ${data.seconds} seconds.`;
    }
  }

  // Server-sent events from a POST: EventSource cannot post, so the stream is read by hand.
  async function readEvents(response) {
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
      let end;
      while ((end = buffer.indexOf("\n\n")) !== -1) {
        const block = buffer.slice(0, end);
        buffer = buffer.slice(end + 2);
        let event = "message";
        const data = [];
        for (const line of block.split("\n")) {
          if (line.startsWith("event:")) event = line.slice(6).trim();
          else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
        }
        if (!data.length) continue;
        try {
          handle(event, JSON.parse(data.join("\n")));
        } catch {
          // A malformed event is skipped; the rest of the stream is still shown.
        }
      }
      if (done) return;
    }
  }

  // Turnstile is loaded the first time the visitor shows interest, not with the page.
  function loadTurnstile() {
    turnstileLoading ??= new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = TURNSTILE_SRC;
      script.async = true;
      script.onload = () => {
        widget = window.turnstile.render(part("challenge"), {
          sitekey,
          callback: (value) => {
            token = value;
            for (const waiter of tokenWaiters.splice(0)) waiter.resolve(value);
          },
          "expired-callback": () => {
            token = null;
          },
          "error-callback": () => {
            for (const waiter of tokenWaiters.splice(0)) waiter.reject(new Error("challenge"));
          },
        });
        resolve();
      };
      script.onerror = () => {
        turnstileLoading = null;
        reject(new Error("challenge"));
      };
      document.head.append(script);
    });
    return turnstileLoading;
  }

  async function takeToken() {
    await loadTurnstile();
    if (!token) {
      await new Promise((resolve, reject) => {
        tokenWaiters.push({ resolve, reject });
        setTimeout(() => reject(new Error("challenge")), 30000);
      });
    }
    const value = token;
    token = null; // a token is good for one question
    return value;
  }

  function setBusy(value) {
    busy = value;
    button.disabled = value || closed;
    field.readOnly = value;
    for (const example of root.querySelectorAll('[data-demo="example"]')) example.disabled = value || closed;
  }

  async function ask(question) {
    if (busy || closed) return;
    setBusy(true);
    steps.replaceChildren();
    answer.hidden = true;
    usage.textContent = "";
    part("asked").textContent = question;
    output.hidden = true;
    try {
      say("Checking that you are not a bot…");
      const challenge = await takeToken();
      say("Sending the question…");
      const response = await fetch(`${endpoint}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, token: challenge }),
      });
      const type = response.headers.get("Content-Type") || "";
      if (!response.ok || !type.startsWith("text/event-stream")) {
        const refused = await response.json().catch(() => ({}));
        say(refused.message || "The demo is not available right now. The recorded runs below show how it answers.");
        return;
      }
      output.hidden = false;
      say("The agent is working…");
      await readEvents(response);
      if (answer.hidden && !status.textContent.trim()) say("The answer did not arrive. Try again.");
    } catch (error) {
      say(
        error && error.message === "challenge"
          ? "The check that you are not a bot could not be completed. Reload the page and try again."
          : "The demo could not be reached. The recorded runs below show how it answers.",
      );
    } finally {
      if (window.turnstile && widget !== null) window.turnstile.reset(widget);
      setBusy(false);
    }
  }

  function updateCount() {
    count.textContent = `${field.value.length} of ${field.maxLength} characters`;
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const question = field.value.trim();
    if (question) ask(question);
  });
  field.addEventListener("focus", () => void loadTurnstile().catch(() => {}), { once: true });
  field.addEventListener("input", updateCount);
  field.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });
  for (const example of root.querySelectorAll('[data-demo="example"]')) {
    example.addEventListener("click", () => {
      field.value = example.textContent;
      updateCount();
      ask(field.value);
    });
  }
  updateCount();

  // The kill switch: when the demo is off, say so before anyone types.
  fetch(`${endpoint}/status`)
    .then((response) => response.json())
    .then((state) => {
      if (state.open !== true) throw new Error("closed");
    })
    .catch(() => {
      closed = true;
      setBusy(false);
      field.disabled = true;
      say("The live demo is switched off right now. The recorded runs below show how it answers.");
    });
})();
