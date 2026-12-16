// Load datasets and display them on the page.
// Tests can provide a simulated request using requestData.
async function loadDatasets(list, message, requestData = fetch) {
  // Clear previous results.
  list.textContent = "";
  message.textContent = "Loading datasets...";

  try {
    const response = await requestData(
      "https://tourism.api.opendatahub.com/v1/MetaData?pagesize=1000"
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

// The server provides both the box and the stations. The browser only plots them.
function plotStations(stations, bounds) {
  const { west, south, east, north } = bounds;
  const points = document.getElementById("points");
  const select = document.getElementById("station");
  const previous = select.value;
  points.replaceChildren();
  select.replaceChildren();

  for (const [side, value] of Object.entries(bounds)) {
    const unit = side === "west" || side === "east" ? "E" : "N";
    document.getElementById(side).textContent = value.toFixed(2) + "° " + unit;
  }

  for (const [index, station] of stations.entries()) {
    const dot = document.createElement("div");
    dot.className = "dot";
    dot.style.left = 100 * (station.longitude - west) / (east - west) + "%";
    dot.style.bottom = 100 * (station.latitude - south) / (north - south) + "%";
    dot.title = station.name + (station.active === false ? " (inactive)" : "");
    dot.onclick = () => {
      select.selectedIndex = index;
      select.onchange();
    };
    points.appendChild(dot);
    select.add(new Option(dot.title, station.id));
  }
  select.onchange = () => {
    const index = select.selectedIndex;
    const station = stations[index];
    showAvailability(station.id);
    points.querySelector(".selected")?.classList.remove("selected");
    points.children[index].classList.add("selected");
    document.getElementById("coordinates").textContent =
      station.latitude.toFixed(5) + "° N  ·  " + station.longitude.toFixed(5) + "° E";
  };
  if (stations.length) {
    const saved = stations.findIndex(s => s.id === previous && previous !== "");
    const firstActive = stations.findIndex(s => s.active === true);
    select.selectedIndex = saved >= 0 ? saved : Math.max(0, firstActive);
    select.onchange();
  }
}

async function loadParking(requestData = fetch) {
  const button = document.getElementById("parking-station");
  const output = document.getElementById("parking-count");
  const selection = document.getElementById("selection");
  const box = document.getElementById("box");
  button.disabled = true;
  selection.hidden = box.hidden = true;
  requestNumber++;
  const name = document.getElementById("name").value.trim();
  output.textContent = "Loading stations…";
  try {
    const response = await requestData(name ? "/stations?name=" + encodeURIComponent(name) : "/stations");
    if (!response.ok) throw new Error("Request failed");
    const { bounds, stations, count } = await response.json();
    if (!Array.isArray(stations) || stations.length !== count) {
      throw new Error("Invalid station list");
    }
    plotStations(stations, bounds);
    const total = document.createElement("strong");
    total.textContent = count;
    const active = stations.filter(s => s.active === true).length;
    let description = count === 1 ? "station record inside the box" : "station records inside the box";
    if (count && stations.every(s => typeof s.active === "boolean")) {
      description += " · " + active + " active";
    }
    output.replaceChildren(total, " " + description);
    selection.hidden = count === 0;
    box.hidden = false;
  } catch {
    selection.hidden = true;
    box.hidden = true;
    output.textContent = "Could not load Bolzano stations. Please try again.";
  } finally {
    button.disabled = false;
  }
}

let requestNumber = 0;
async function showAvailability(id) {
  const request = ++requestNumber;
  const path = "/stations/" + encodeURIComponent(id);
  document.getElementById("detail").href = path;
  document.getElementById("reading").href = path + "/availability";
  const output = document.getElementById("free");
  output.textContent = "Checking the latest reading…";
  try {
    const response = await fetch(path + "/availability");
    if (!response.ok) throw new Error("Reading unavailable");
    const {freeSpaces, measuredAt} = await response.json();
    if (request !== requestNumber) return;
    output.textContent = freeSpaces === null ? "No reading available" :
      freeSpaces + " free spaces · " + new Date(measuredAt).toLocaleString();
  } catch {
    if (request === requestNumber) output.textContent = "Reading request failed. Refresh to retry.";
  }
}
