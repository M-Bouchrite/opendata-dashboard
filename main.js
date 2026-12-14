const byId = id => document.getElementById(id);
const counter = createCounter({
  name: byId("chosen"), total: byId("total"), status: byId("count-status"),
  refresh: byId("refresh"), raw: byId("raw")
});

async function loadChoices() {
  const menu = byId("choices");
  const status = byId("menu-status");
  byId("retry-list").hidden = true;
  status.textContent = "Loading datasets…";
  try {
    const response = await fetch("/api/datasets");
    if (!response.ok) throw new Error("Request failed");
    const { Items } = await response.json();
    if (!Array.isArray(Items) || !Items.length) throw new Error("Missing datasets");
    menu.replaceChildren();
    for (const dataset of Items) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = dataset.Shortname;
      button.setAttribute("aria-pressed", "false");
      button.onclick = () => {
        for (const option of menu.children) {
          option.setAttribute("aria-pressed", String(option === button));
        }
        byId("refresh").onclick = () => counter(dataset);
        counter(dataset);
      };
      menu.appendChild(button);
    }
    status.textContent = "";
  } catch {
    status.textContent = "Could not load the dataset list.";
    byId("retry-list").hidden = false;
  }
}

async function browseCatalog() {
  byId("retry-catalog").hidden = true;
  await loadDatasets(byId("datasets"), byId("message"));
  byId("retry-catalog").hidden = !byId("message").textContent.startsWith("Could not");
}

byId("retry-list").onclick = loadChoices;
byId("retry-catalog").onclick = browseCatalog;
document.querySelector("details").addEventListener("toggle", browseCatalog, { once: true });
loadChoices();
