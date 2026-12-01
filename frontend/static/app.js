const $ = (selector) => document.querySelector(selector);
const form = $("#analyze-form");
const profileField = $("#profile");
const jobSelect = $("#job-select");
const analyzeButton = $("#analyze-button");
const formError = $("#form-error");
const customRole = $("#custom-role");
let latestResult = null;

const sampleProfile = `First-year BTech student interested in backend engineering and applied AI.\n\nCampus Event Finder — Python, Flask, SQLite\nBuilt a small event search app for a class project. Designed SQLite tables for events and categories, wrote search queries, and added a REST endpoint that returned filtered event results. Tested it with 12 classmates and fixed issues they reported.\n\nStudy Notes Search — Python\nCreated a command-line tool that splits lecture notes into passages and finds matching sections with TF-IDF cosine similarity. Compared five example queries against keyword search and wrote down where the ranking failed.\n\nCoursework: Python programming, data structures, introductory databases. Currently learning FastAPI and Git.`;

function showError(message) {
  formError.textContent = message;
  formError.classList.toggle("hidden", !message);
}

async function loadSetup() {
  try {
    const [metaResponse, jobsResponse] = await Promise.all([
      fetch("/api/meta"),
      fetch("/api/jobs"),
    ]);
    if (!metaResponse.ok || !jobsResponse.ok) throw new Error("Could not load FitCheck data.");
    const meta = await metaResponse.json();
    const jobs = await jobsResponse.json();
    jobSelect.replaceChildren();
    for (const job of jobs) {
      const option = document.createElement("option");
      option.value = job.id;
      option.textContent = `${job.title} · ${job.source_label}`;
      jobSelect.append(option);
    }
    $("#mode-label").textContent = meta.ai_enabled
      ? "Embeddings + structured AI assessment enabled"
      : "Local demo mode · no API key needed";
    $("#profile-privacy").textContent = meta.ai_enabled
      ? "Profile text is sent to OpenAI for this analysis; FitCheck does not save it."
      : "Profile text is processed locally and is not saved by FitCheck.";
  } catch (error) {
    showError(`${error.message} Start the API server and refresh this page.`);
    $("#mode-label").textContent = "API is not connected";
  }
}

profileField.addEventListener("input", () => {
  $("#char-count").textContent = `${profileField.value.length.toLocaleString()} / 12,000`;
});

$("#sample-profile").addEventListener("click", () => {
  profileField.value = sampleProfile;
  profileField.dispatchEvent(new Event("input"));
  showError("");
});

$("#toggle-role-form").addEventListener("click", () => {
  customRole.classList.toggle("hidden");
});

$("#save-role").addEventListener("click", async () => {
  showError("");
  const requirements = $("#role-requirements").value.split(/\r?\n/).map((value) => value.trim()).filter(Boolean);
  const payload = {
    title: $("#role-title").value.trim(),
    company: $("#role-company").value.trim(),
    description: $("#role-description").value.trim(),
    requirements,
  };
  try {
    const response = await fetch("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Could not save this role.");
    await loadSetup();
    jobSelect.value = String(data.id);
    customRole.classList.add("hidden");
    $("#toggle-role-form").textContent = "＋  Add another job description";
  } catch (error) {
    showError(error.message);
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError("");
  if (!jobSelect.value) return showError("Choose a role first.");
  analyzeButton.disabled = true;
  analyzeButton.querySelector("span:first-child").textContent = "Checking evidence…";
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_id: Number(jobSelect.value), profile_text: profileField.value.trim() }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Could not analyze this profile.");
    latestResult = data;
    renderResult(data);
  } catch (error) {
    showError(error.message);
  } finally {
    analyzeButton.disabled = false;
    analyzeButton.querySelector("span:first-child").textContent = "Check my fit";
  }
});

function renderResult(result) {
  $("#result-title").textContent = result.job.title;
  $("#result-company").textContent = `${result.job.company} · ${result.assessments.length} requirements`;
  $("#result-summary").textContent = result.summary;
  $("#score-value").textContent = result.score;
  $("#score-ring").style.setProperty("--score", `${result.score}%`);
  $("#result-mode").textContent = `${result.mode === "openai_structured" ? "AI + evidence retrieval" : "Local rules"} · ${result.retrieval_mode.replaceAll("_", " ")}`;

  const counts = $("#counts-row");
  counts.replaceChildren();
  const labels = { proven: "Proven", possible: "Possible", unverified: "Unverified" };
  for (const key of ["proven", "possible", "unverified"]) {
    const chip = document.createElement("span");
    chip.className = "count-chip";
    chip.innerHTML = `<b>${result.counts[key]}</b> ${labels[key]}`;
    counts.append(chip);
  }

  const list = $("#assessment-list");
  list.replaceChildren();
  if (result.provider_warning) {
    const warning = document.createElement("div");
    warning.className = "provider-warning";
    warning.textContent = result.provider_warning;
    list.append(warning);
  }
  for (const item of result.assessments) {
    const card = document.createElement("article");
    card.className = "assessment";
    const main = document.createElement("div");
    main.className = "assessment-main";

    const title = document.createElement("div");
    title.className = "requirement-title";
    title.append(document.createTextNode(item.requirement));
    const pill = document.createElement("span");
    pill.className = `status-pill ${item.status}`;
    pill.textContent = item.status;
    title.append(pill);

    const explanation = document.createElement("div");
    const reason = document.createElement("p");
    reason.className = "assessment-reason";
    reason.textContent = item.reason;
    explanation.append(reason);
    for (const evidence of item.evidence) {
      const quote = document.createElement("blockquote");
      quote.className = "evidence-quote";
      const source = document.createElement("span");
      source.textContent = `PROFILE EVIDENCE · ${evidence.id}`;
      quote.append(source, document.createTextNode(`“${evidence.text}”`));
      explanation.append(quote);
    }
    if (item.follow_up_question) {
      const question = document.createElement("p");
      question.className = "follow-up";
      question.textContent = `Question: ${item.follow_up_question}`;
      explanation.append(question);
    }

    const action = document.createElement("div");
    action.className = "next-action";
    const actionLabel = document.createElement("b");
    actionLabel.textContent = "NEXT MOVE";
    action.append(actionLabel, document.createTextNode(item.next_action));
    main.append(title, explanation, action);
    card.append(main);
    list.append(card);
  }

  const results = $("#results");
  results.classList.remove("hidden");
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

document.querySelectorAll("[data-rating]").forEach((button) => {
  button.addEventListener("click", async () => {
    try {
      const response = await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rating: button.dataset.rating, note: "" }),
      });
      if (!response.ok) throw new Error("Feedback could not be saved.");
      document.querySelectorAll("[data-rating]").forEach((item) => item.classList.remove("selected"));
      button.classList.add("selected");
    } catch (error) {
      showError(error.message);
    }
  });
});

loadSetup();

