const chatArea = document.getElementById("chatArea");
const emptyState = document.getElementById("emptyState");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const sourcePanel = document.getElementById("sourcePanel");
const sourceTitle = document.getElementById("sourceTitle");
const sourceContent = document.getElementById("sourceContent");

async function loadDocuments() {
  try {
    const response = await fetch("/documents");
    const data = await response.json();
    const list = document.getElementById("documentList");
    list.innerHTML = "";
    data.documents.forEach((doc) => {
      const item = document.createElement("div");
      item.className = "document-item";
      item.innerHTML = `
        <div class="document-icon">PDF</div>
        <div class="document-meta">
          <span class="document-name">${escapeHtml(doc.name)}</span>
          <div class="document-pages">${doc.pages} pages</div>
        </div>
        <button class="delete-document" title="Remove document" data-name="${escapeHtml(doc.name)}">×</button>
      `;
      list.appendChild(item);
    });
    list.querySelectorAll(".delete-document").forEach((button) => {
      button.addEventListener("click", async () => {
        const name = button.dataset.name;
        if (name === "insurance.pdf") return;
        if (!confirm(`Remove ${name}?`)) return;
        await fetch(`/documents/${encodeURIComponent(name)}`, { method: "DELETE" });
        await loadDocuments();
      });
    });
  } catch (error) {
    console.error(error);
  }
}

async function loadSummary() {
  try {
    const response = await fetch("/summary");
    const data = await response.json();
    const grid = document.getElementById("overviewGrid");
    if (!grid) return;
    grid.innerHTML = "";
    data.topics.slice(0, 12).forEach((topic) => {
      const card = document.createElement("article");
      card.className = "overview-card";
      card.innerHTML = `
        <strong>${escapeHtml(topic.title)}</strong>
        <p>${escapeHtml(topic.note)}</p>
        <span>PDF · Page ${topic.page}</span>
      `;
      grid.appendChild(card);
    });
  } catch (error) {
    console.error(error);
  }
}

async function loadPlans() {
  try {
    const response = await fetch("/plans");
    const data = await response.json();
    const grid = document.getElementById("planGrid");
    if (!grid) return;
    grid.innerHTML = "";
    data.plans.forEach((plan) => {
      const planImages = {
        Health: "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?auto=format&fit=crop&w=600&q=82",
        Life: "https://images.unsplash.com/photo-1450101499163-c8848c66ca85?auto=format&fit=crop&w=600&q=82",
        Motor: "https://images.unsplash.com/photo-1492144534655-ae79c964c9d7?auto=format&fit=crop&w=600&q=82",
        Travel: "https://images.unsplash.com/photo-1436491865332-7a61a109cc05?auto=format&fit=crop&w=600&q=82",
        Home: "https://images.unsplash.com/photo-1564013799919-ab600027ffc6?auto=format&fit=crop&w=600&q=82",
        Business: "https://images.unsplash.com/photo-1521737711867-e3b97375f902?auto=format&fit=crop&w=600&q=82",
      };
      const card = document.createElement("button");
      card.className = "plan-card";
      const monthly = plan.monthly || Math.round(plan.price / 12);
      card.innerHTML = `
        <img src="${planImages[plan.category]}" alt="${escapeHtml(plan.category)} insurance">
        ${plan.popular ? '<span class="popular-tag">Popular</span>' : ""}
        <span class="insurer-name">${escapeHtml(plan.insurer)}</span>
        <strong>${escapeHtml(plan.name)}</strong>
        <span>${escapeHtml(plan.category)} · ${escapeHtml(plan.type)}</span>
        <p>${escapeHtml(plan.summary)}</p>
        <div class="plan-price">₹${monthly.toLocaleString("en-IN")} <small>/ month</small></div>
        <div class="annual-price">₹${plan.price.toLocaleString("en-IN")} billed yearly</div>
        <div class="plan-meta">${escapeHtml(plan.cover)}</div>
      `;
      card.addEventListener("click", () => {
        sendMessage(`Compare ${plan.insurer} ${plan.name}, cover ${plan.cover}, monthly price ₹${monthly}, and yearly price ₹${plan.price}`);
      });
      grid.appendChild(card);
    });
  } catch (error) {
    console.error(error);
  }
}

async function openDashboard() {
  try {
    const [dashboardResponse, documentsResponse, categoriesResponse] = await Promise.all([
      fetch("/dashboard"),
      fetch("/documents"),
      fetch("/categories"),
    ]);
    const dashboard = await dashboardResponse.json();
    const documents = await documentsResponse.json();
    const categories = await categoriesResponse.json();

    setActiveView("dashboard");
    chatArea.innerHTML = `
      <div class="dashboard-page">
        <button class="back-button" id="backToPlans">← Back to plans</button>
        <div class="dashboard-heading">
          <div>
            <span>INSURANCE MANAGEMENT</span>
            <h2>Coverage dashboard</h2>
          </div>
        </div>
        <div class="dashboard-stats">
          <article><strong>${dashboard.documentCount}</strong><span>Documents</span></article>
          <article><strong>${dashboard.categoryCount}</strong><span>Categories</span></article>
          <article><strong>${dashboard.planCount}</strong><span>Plans</span></article>
          <article><strong>${dashboard.companies}</strong><span>Insurers</span></article>
        </div>
        <div class="dashboard-columns">
          <section class="dashboard-panel">
            <h3>Document management</h3>
            ${documents.documents.map((doc) => `
              <div class="dashboard-document">
                <div class="document-icon">PDF</div>
                <div><strong>${escapeHtml(doc.name)}</strong><span>${doc.pages} pages</span></div>
              </div>
            `).join("")}
          </section>
          <section class="dashboard-panel">
            <h3>Insurance categories</h3>
            ${categories.categories.map((category) => `
              <article class="dashboard-category">
                <strong>${escapeHtml(category.name)}</strong>
                <p>${escapeHtml(category.description)}</p>
                <div>${category.details.map((detail) => `<span>${escapeHtml(detail)}</span>`).join("")}</div>
              </article>
            `).join("")}
          </section>
        </div>
        <p class="price-notice">${escapeHtml(dashboard.priceStatus)}. Confirm current premiums and terms with the insurer.</p>
      </div>
    `;
    document.getElementById("backToPlans").addEventListener("click", openMarketplace);
    chatArea.scrollTop = 0;
  } catch (error) {
    appendBotMessage("Dashboard data could not be loaded.", [], "low");
  }
}

async function openMarketplace() {
  setActiveView("plans");
  chatArea.innerHTML = `
    <div class="marketplace">
      <button class="back-button" id="backToHome">← Back</button>
      <div class="marketplace-heading">
        <div>
          <span>COMPARE & CHOOSE</span>
          <h2>Insurance plans</h2>
        </div>
        <div class="billing-toggle" aria-label="Billing period">
          <button class="active" data-period="monthly">Monthly</button>
          <button data-period="yearly">Yearly</button>
        </div>
      </div>
      <div class="category-filter" id="categoryFilter">
        <button class="active" data-category="All">All plans</button>
        <button data-category="Health">Health</button>
        <button data-category="Life">Life</button>
        <button data-category="Motor">Motor</button>
        <button data-category="Travel">Travel</button>
        <button data-category="Home">Home</button>
        <button data-category="Business">Business</button>
      </div>
      <div class="marketplace-grid" id="marketplaceGrid"></div>
    </div>
  `;

  document.getElementById("backToHome").addEventListener("click", openChatHome);
  chatArea.scrollTop = 0;

  const response = await fetch("/plans");
  const data = await response.json();
  let billing = "monthly";
  let selectedCategory = "All";
  const grid = document.getElementById("marketplaceGrid");

  function renderPlans() {
    grid.innerHTML = "";
    data.plans
      .filter((plan) => selectedCategory === "All" || plan.category === selectedCategory)
      .forEach((plan) => {
        const planImages = {
          Health: "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?auto=format&fit=crop&w=700&q=82",
          Life: "https://images.unsplash.com/photo-1450101499163-c8848c66ca85?auto=format&fit=crop&w=700&q=82",
          Motor: "https://images.unsplash.com/photo-1492144534655-ae79c964c9d7?auto=format&fit=crop&w=700&q=82",
          Travel: "https://images.unsplash.com/photo-1436491865332-7a61a109cc05?auto=format&fit=crop&w=700&q=82",
          Home: "https://images.unsplash.com/photo-1564013799919-ab600027ffc6?auto=format&fit=crop&w=700&q=82",
          Business: "https://images.unsplash.com/photo-1521737711867-e3b97375f902?auto=format&fit=crop&w=700&q=82",
        };
        const monthly = plan.monthly || Math.round(plan.price / 12);
        const card = document.createElement("article");
        card.className = "marketplace-card";
        card.innerHTML = `
          <img src="${planImages[plan.category]}" alt="${escapeHtml(plan.category)} insurance">
          ${plan.popular ? '<span class="popular-badge">Popular</span>' : ""}
          <div class="marketplace-card-body">
            <span class="insurer-label">${escapeHtml(plan.insurer)}</span>
            <h3>${escapeHtml(plan.name)}</h3>
            <p>${escapeHtml(plan.summary)}</p>
            <div class="cover-line"><span>Cover</span><strong>${escapeHtml(plan.cover)}</strong></div>
            <div class="marketplace-price">
              <strong>₹${(billing === "monthly" ? monthly : plan.price).toLocaleString("en-IN")}</strong>
              <span>/ ${billing === "monthly" ? "month" : "year"}</span>
            </div>
            <button class="plan-action" data-plan="${escapeHtml(plan.name)}">View plan</button>
          </div>
        `;
        card.querySelector(".plan-action").addEventListener("click", () => {
          sendMessage(`Explain ${plan.insurer} ${plan.name}, cover ${plan.cover}, monthly price ₹${monthly}, yearly price ₹${plan.price}, benefits and exclusions`);
        });
        grid.appendChild(card);
      });
  }

  document.querySelectorAll(".billing-toggle button").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".billing-toggle button").forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      billing = button.dataset.period;
      renderPlans();
    });
  });
  document.querySelectorAll(".category-filter button").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".category-filter button").forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      selectedCategory = button.dataset.category;
      renderPlans();
    });
  });
  renderPlans();
}

function openChatHome() {
  setActiveView("chat");
  chatArea.innerHTML = `
    <div class="empty-state" id="emptyState">
      <div class="welcome-icon">C</div>
      <h2>How can I help you today?</h2>
      <p>Ask a question or choose an insurance category.</p>
      <div class="category-grid" id="chatCategoryGrid">
        <button class="category-card" data-category="Health insurance"><img src="https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?auto=format&fit=crop&w=900&q=88" alt="Health"><span class="category-icon health">+</span><strong>Health</strong><small>Medical & hospitalization</small></button>
        <button class="category-card" data-category="Life insurance"><img src="https://images.unsplash.com/photo-1450101499163-c8848c66ca85?auto=format&fit=crop&w=900&q=88" alt="Life"><span class="category-icon life">L</span><strong>Life</strong><small>Protection & financial planning</small></button>
        <button class="category-card" data-category="Motor insurance"><img src="https://images.unsplash.com/photo-1492144534655-ae79c964c9d7?auto=format&fit=crop&w=900&q=88" alt="Motor"><span class="category-icon motor">M</span><strong>Motor</strong><small>Car & motorcycle cover</small></button>
        <button class="category-card" data-category="Travel insurance"><img src="https://images.unsplash.com/photo-1436491865332-7a61a109cc05?auto=format&fit=crop&w=900&q=88" alt="Travel"><span class="category-icon travel">T</span><strong>Travel</strong><small>Trips, baggage & emergencies</small></button>
        <button class="category-card" data-category="Home insurance"><img src="https://images.unsplash.com/photo-1564013799919-ab600027ffc6?auto=format&fit=crop&w=900&q=88" alt="Home"><span class="category-icon home">H</span><strong>Home</strong><small>Property & belongings</small></button>
        <button class="category-card" data-category="Business insurance"><img src="https://images.unsplash.com/photo-1521737711867-e3b97375f902?auto=format&fit=crop&w=900&q=88" alt="Business"><span class="category-icon business">B</span><strong>Business</strong><small>Assets & liability cover</small></button>
      </div>
      <div class="suggestions">
        <button>How do I file a claim?</button>
        <button>What is not covered?</button>
        <button>Compare health plans</button>
        <button>Explain my premium</button>
        <button>Renewal and grace period</button>
        <button>Documents needed for a claim</button>
      </div>
    </div>
  `;
  chatArea.querySelectorAll(".category-card").forEach((button) => {
    button.addEventListener("click", () => sendMessage(`Explain ${button.dataset.category} and answer common questions about it`));
  });
  chatArea.querySelectorAll(".suggestions button").forEach((button) => {
    button.addEventListener("click", () => sendMessage(button.textContent));
  });
  chatArea.scrollTop = 0;
}

function setActiveView(view) {
  document.querySelectorAll(".view-nav-button").forEach((button) => button.classList.remove("active"));
  const id = view === "plans" ? "marketplaceButton" : view === "dashboard" ? "dashboardButton" : "chatButton";
  document.getElementById(id)?.classList.add("active");
}

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value;
  return div.innerHTML;
}

function appendUserMessage(text) {
  if (emptyState) emptyState.remove();
  const row = document.createElement("div");
  row.className = "message-row user";
  row.innerHTML = `<div class="message-content"><div class="message">${escapeHtml(text)}</div></div>`;
  chatArea.appendChild(row);
  chatArea.scrollTop = chatArea.scrollHeight;
}

function appendTyping() {
  const row = document.createElement("div");
  row.className = "message-row";
  row.id = "typingRow";
  row.innerHTML = `
    <div class="avatar">C</div>
    <div class="message typing"><span></span><span></span><span></span></div>
  `;
  chatArea.appendChild(row);
  chatArea.scrollTop = chatArea.scrollHeight;
}

function appendBotMessage(answer, sources, confidence) {
  document.getElementById("typingRow")?.remove();
  const row = document.createElement("div");
  row.className = "message-row";

  const sourceChips = sources.map((source, index) =>
    `<button class="source-chip" data-source-index="${index}">${escapeHtml(source.file)} · Page ${source.page}</button>`
  ).join("");

  row.innerHTML = `
    <div class="avatar">C</div>
    <div class="message-content">
      <div class="message">${escapeHtml(answer)}</div>
      <div class="message-meta">
        ${sourceChips}
        <span class="confidence ${confidence}">${confidence}</span>
      </div>
      <div class="message-actions">
        <button class="copy-button" title="Copy answer">Copy</button>
        <button title="Helpful">👍</button>
        <button title="Not helpful">👎</button>
      </div>
    </div>
  `;

  chatArea.appendChild(row);

  row.querySelector(".copy-button").addEventListener("click", async () => {
    await navigator.clipboard.writeText(answer);
  });
  row.querySelectorAll(".source-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const source = sources[Number(chip.dataset.sourceIndex)];
      openSource(source);
    });
  });

  chatArea.scrollTop = chatArea.scrollHeight;
}

function openSource(source) {
  if (source.kind === "web") {
    sourceTitle.textContent = source.file;
    sourceContent.innerHTML = `
      <div class="source-excerpt">${escapeHtml(source.snippet || "No text excerpt available.")}</div>
      ${source.url ? `<p><a href="${escapeHtml(source.url)}" target="_blank" rel="noopener">Open Google or web search result →</a></p>` : ""}
    `;
  } else {
    sourceTitle.textContent = `${source.file} · Page ${source.page}`;
    sourceContent.innerHTML = `<div class="source-excerpt">${escapeHtml(source.snippet || "No text excerpt available.")}</div>`;
  }
  sourcePanel.classList.add("open");
}

async function sendMessage(text) {
  const message = text.trim();
  if (!message) return;
  appendUserMessage(message);
  messageInput.value = "";
  messageInput.style.height = "auto";
  appendTyping();

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    if (!response.ok) throw new Error("Chat request failed");
    const data = await response.json();
    appendBotMessage(data.answer, data.sources || [], data.confidence || "low");
  } catch (error) {
    appendBotMessage("The chatbot encountered an error. Please try again.", [], "low");
  }
}

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(messageInput.value);
});

messageInput.addEventListener("input", () => {
  messageInput.style.height = "auto";
  messageInput.style.height = `${Math.min(messageInput.scrollHeight, 80)}px`;
});

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});

document.querySelectorAll(".suggestions button").forEach((button) => {
  button.addEventListener("click", () => sendMessage(button.textContent));
});

document.querySelectorAll(".category-card").forEach((button) => {
  button.addEventListener("click", () => {
    sendMessage(`Explain ${button.dataset.category} and answer common questions about it`);
  });
});

document.getElementById("newChat").addEventListener("click", () => {
  openChatHome();
});

document.getElementById("pdfInput").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);
  appendUserMessage(`Upload ${file.name}`);
  appendTyping();
  try {
    const response = await fetch("/documents", { method: "POST", body: formData });
    const data = await response.json();
    appendBotMessage(data.error || data.message, [], "medium");
    await loadDocuments();
  } catch (error) {
    appendBotMessage("Document upload failed.", [], "low");
  }
  event.target.value = "";
});

document.getElementById("closeSource").addEventListener("click", () => {
  sourcePanel.classList.remove("open");
});

document.getElementById("menuButton").addEventListener("click", () => {
  document.getElementById("sidebar").classList.toggle("open");
});

document.getElementById("themeButton").addEventListener("click", () => {
  document.body.classList.toggle("dark");
  const dark = document.body.classList.contains("dark");
  document.getElementById("themeIcon").textContent = dark ? "☀" : "☾";
  document.getElementById("themeLabel").textContent = dark ? "Light mode" : "Dark mode";
});

document.getElementById("dashboardButton").addEventListener("click", () => {
  history.pushState({ view: "dashboard" }, "", "#dashboard");
  openDashboard();
});
document.getElementById("marketplaceButton").addEventListener("click", () => {
  history.pushState({ view: "plans" }, "", "#plans");
  openMarketplace();
});
document.getElementById("chatButton").addEventListener("click", () => {
  history.pushState({ view: "chat" }, "", "#chat");
  openChatHome();
});

window.addEventListener("popstate", (event) => {
  const view = event.state?.view || location.hash.replace("#", "") || "plans";
  if (view === "dashboard") openDashboard();
  else if (view === "chat") openChatHome();
  else openMarketplace();
});

loadDocuments();
loadSummary();
openMarketplace();
