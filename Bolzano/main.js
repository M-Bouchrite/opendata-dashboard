document.getElementById("parking-station").addEventListener("click", () => loadParking());
loadParking();
loadDatasets(document.getElementById("datasets"), document.getElementById("message"));
document.getElementById("search").onsubmit = event => {
  event.preventDefault();
  if (!document.getElementById("parking-station").disabled) loadParking();
};
