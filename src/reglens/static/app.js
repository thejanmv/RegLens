"use strict";

const form = document.getElementById("form");
const box = document.getElementById("question");
const submit = document.getElementById("submit");
const result = document.getElementById("result");

// Everything is added as text, never as HTML: answers and quotes come from a model.
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function show(question, ...nodes) {
  result.replaceChildren(el("p", question, "asked"), ...nodes);
  result.hidden = false;
}

function citation(c) {
  const card = el("article", "", "citation");
  card.append(el("strong", `${c.document}, ${c.clause}`));
  const onPage = c.page && !c.clause.includes("page") ? `, PDF page ${c.page}` : "";
  card.append(el("span", c.version + onPage, "meta"));
  card.append(el("blockquote", c.quote));
  if (c.url.startsWith("https://")) {
    const link = el("a", "Open the source document");
    link.href = c.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    card.append(link);
  }
  return card;
}

function render(question, data) {
  if (!data.answered) {
    show(
      question,
      el("p", data.answer, "answer"),
      el("p", "RegLens only answers when it can quote a clause that supports it. Try naming the topic more exactly, or check the standard yourself."),
    );
    return;
  }
  const nodes = [el("p", data.answer, "answer")];
  if (data.confidence !== "high") {
    nodes.push(el("p", "The model was not fully sure of this answer. Read the clause closely.", "low"));
  }
  const heading = data.citations.length === 1 ? "Source clause" : "Source clauses";
  show(question, ...nodes, el("h2", heading), ...data.citations.map(citation));
}

const ERRORS = {
  422: "Questions need to be between 5 and 500 characters.",
  429: "Too many questions right now. Wait a minute, then ask again.",
  503: "The AI model isn't available right now. Try again in a few minutes.",
};

async function ask(question) {
  submit.disabled = true;
  submit.textContent = "Searching…";
  show(question, el("p", "Searching the documents and checking the clauses…"));
  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    if (response.ok) {
      render(question, await response.json());
    } else {
      const message = ERRORS[response.status] || "Something went wrong on our side. Try again.";
      show(question, el("p", message, "low"));
    }
  } catch {
    show(question, el("p", "Couldn't reach RegLens. Check your connection and try again.", "low"));
  } finally {
    submit.disabled = false;
    submit.textContent = "Ask";
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = box.value.trim();
  if (question && !submit.disabled) ask(question);
});

document.getElementById("examples").addEventListener("click", (event) => {
  if (event.target.tagName !== "BUTTON" || submit.disabled) return;
  box.value = event.target.textContent;
  form.requestSubmit();
});
