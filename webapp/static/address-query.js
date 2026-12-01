"use strict";

// Optional extension to the frozen viewer. It shares the opened image, selected
// street ID and viewport, and never writes a map or changes POI behavior.
const addressQuery = {serial: 0, result: null, item: null, epoch: null, edge: null};

function clearAddressQuery() {
  addressQuery.serial += 1;
  addressQuery.result = null;
  if (mapState.selectedEdge === addressQuery.edge) mapState.selectedEdge = null;
  addressQuery.edge = null;
  $("address-result").textContent = "";
  $("address-locate").disabled = false;
}

async function locateAddress() {
  clearAddressQuery();
  drawMap();
  const text = $("name-id-input").value.trim();
  const numeric = $("address-number").value.trim();
  if (!/^\d+$/.test(text) || Number(text) > 65535 ||
      (numeric && (!/^-?\d+$/.test(numeric) || Number(numeric) < -2147483648 || Number(numeric) > 2147483647))) {
    $("address-result").textContent = "Enter a street ID (0–65535) and a whole house number, or leave the number blank.";
    return;
  }
  if (!state.itemId) {
    $("address-result").textContent = "Select a detailed map member first.";
    return;
  }
  const item = state.itemId, epoch = state.discEpoch, serial = addressQuery.serial;
  const current = () => isCurrentItem(item, epoch) && serial === addressQuery.serial;
  $("address-locate").disabled = true;
  $("address-result").textContent = "Locating address…";
  try {
    const result = await fetchJSON(`/api/item/${encodeURIComponent(item)}/address-position`, {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({streetIDs: [Number(text)], number: numeric ? Number(numeric) : 0, discPath: state.discPath}),
    });
    if (!current()) return;
    if (!result || ![-1, 0].includes(result.status)) throw new Error('Invalid address response');
    if (result.status !== 0) {
      $("address-result").textContent = "No matching address in this member.";
      return;
    }
    addressQuery.result = result;
    addressQuery.item = item;
    addressQuery.epoch = epoch;
    const label = result.selection === "house-number" ? `number ${result.requestedHouseNumber}` : "no number";
    $("address-result").textContent = `Street ${result.queriedStreetID} · ${label} · road ${toHex(result.reference)} · native point ${result.mapPoint.x}, ${result.mapPoint.y}`;
    const main = mapCache[item] && mapCache[item].main;
    if (main) {
      const index = main.edges.findIndex(edge => edge.recordOffset === result.roadRecordOffset);
      if (index >= 0) {
        addressQuery.edge = {name: main.name, index};
        mapState.selectedEdge = addressQuery.edge;
      }
    }
    drawMap();
  } catch (error) {
    if (current()) $("address-result").textContent = error.message;
  } finally {
    if (current()) $("address-locate").disabled = false;
  }
}

function installAddressQuery() {
  $("name-id-input").setAttribute("aria-label", "Street name ID");
  const controls = document.createElement("div");
  controls.className = "map-toolbar";
  controls.innerHTML = '<label for="address-number">House number</label> ' +
    '<input id="address-number" type="text" inputmode="numeric" size="10" placeholder="No number"> ' +
    '<button id="address-locate">Locate address</button> <button id="address-clear">Clear address</button> ' +
    '<span class="hint">Uses the street ID above. Blank number selects a street point.</span>';
  const result = document.createElement("div");
  result.id = "address-result";
  result.className = "hint";
  result.setAttribute("role", "status");
  result.setAttribute("aria-live", "polite");
  $("map-canvas-wrap").before(controls, result);
  $("address-locate").onclick = locateAddress;
  $("address-clear").onclick = () => { clearAddressQuery(); drawMap(); };
  $("address-number").onkeydown = event => { if (event.key === "Enter") locateAddress(); };
  for (const id of ["address-number", "name-id-input"]) {
    $(id).addEventListener("input", () => { clearAddressQuery(); drawMap(); });
  }
  const originalSelect = selectItem;
  selectItem = async function(id) {
    clearAddressQuery();
    $("address-number").value = "";
    return originalSelect(id);
  };
  const originalReset = resetDiscView;
  resetDiscView = function() { clearAddressQuery(); originalReset(); };
  const originalDraw = drawMap;
  drawMap = function() {
    originalDraw();
    const result = addressQuery.result;
    if (!result || !isCurrentItem(addressQuery.item, addressQuery.epoch)) return;
    const main = mapCache[state.itemId] && mapCache[state.itemId].main;
    if (!main || !main.points.length) return;
    const rect = $("map-canvas-wrap").getBoundingClientRect();
    const view = computeViewport(main, {w: rect.width, h: rect.height});
    const point = view.project(result.mapPoint);
    if (!Number.isFinite(point.x) || !Number.isFinite(point.y)) return;
    const context = $("map-canvas").getContext("2d");
    context.save();
    context.beginPath();
    context.arc(point.x, point.y, 7, 0, 2 * Math.PI);
    context.fillStyle = "#ffcf4a";
    context.strokeStyle = "#06141c";
    context.lineWidth = 2;
    context.fill();
    context.stroke();
    context.restore();
  };
}

installAddressQuery();
