// Load datasets and display them on the page.
// Tests can provide a simulated request using requestData.
async function loadDatasets(list, message, requestData = fetch) {
  // Clear previous results.
  list.textContent = "";
  message.textContent = "Loading datasets...";

  try {
    const response = await requestData(
      "/api/catalog"
    );

    if (!response.ok) {
      throw new Error("Request failed");
    }

    const data = await response.json();

    if (!Array.isArray(data.Items)) {
      throw new Error("Unexpected response");
    }

    if (data.Items.length === 0) {
      message.textContent = "No datasets available.";
      return;
    }

    for (const dataset of data.Items) {
      const item = document.createElement("li");
      item.textContent = dataset.Shortname || dataset.Id;
      list.appendChild(item);
    }

    message.textContent = "";
  } catch (error) {
    message.textContent =
      "Could not load datasets. Please try again later.";
  }
}

// A newer selection always wins, even when the previous request finishes later.
function createCounter(view, requestData = fetch) {
  let latest = 0;
  return async function select(dataset) {
    const current = ++latest;
    const url = "/api/count?dataset=" + encodeURIComponent(dataset.Id);
    view.name.textContent = dataset.Shortname;
    view.total.textContent = "";
    view.status.textContent = "Counting records…";
    view.refresh.hidden = false;
    view.refresh.disabled = true;
    view.refresh.textContent = "Refresh count";
    view.raw.hidden = true;
    try {
      const response = await requestData(url);
      if (!response.ok) throw new Error("Request failed");
      const data = await response.json();
      if (current !== latest) return;
      if (data.dataset !== dataset.Id || !Number.isSafeInteger(data.count) || data.count < 0) {
        throw new Error("Unexpected record count");
      }
      view.total.textContent = data.count.toLocaleString("en-US");
      view.status.textContent = data.count === 1 ? "record" : "records";
      view.raw.href = url;
      view.raw.hidden = false;
    } catch {
      if (current !== latest) return;
      view.status.textContent = "Could not load the record count. Please try again.";
      view.refresh.textContent = "Try again";
    } finally {
      if (current === latest) view.refresh.disabled = false;
    }
  };
}
