const blocks = window.ISEE_BLOCKS || [];
const img = document.getElementById("screenshot");
const overlay = document.getElementById("overlay");
const assignments = new Map();

function priorityFor(block) {
  if (assignments.has(block.block_key)) return assignments.get(block.block_key);
  if (["header_or_navigation", "footer"].includes(block.auto_label)) return "Ignore";
  if (block.monitorability_score >= 0.7) return "P1";
  if (block.monitorability_score >= 0.45) return "P2";
  return "P3";
}

function render() {
  overlay.innerHTML = "";
  const scaleX = img.clientWidth / img.naturalWidth;
  const scaleY = img.clientHeight / img.naturalHeight;
  overlay.setAttribute("viewBox", `0 0 ${img.clientWidth} ${img.clientHeight}`);
  overlay.style.height = `${img.clientHeight}px`;
  blocks.forEach((block) => {
    const b = block.bbox;
    const x = b.x * scaleX, y = b.y * scaleY, w = b.width * scaleX, h = b.height * scaleY;
    const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rect.setAttribute("x", x); rect.setAttribute("y", y); rect.setAttribute("width", w); rect.setAttribute("height", h);
    rect.classList.add("block-rect");
    rect.setAttribute("draggable", "true");
    rect.addEventListener("dragstart", (event) => event.dataTransfer.setData("text/plain", block.block_key));
    overlay.appendChild(rect);
    const bg = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    bg.setAttribute("x", x); bg.setAttribute("y", y); bg.setAttribute("width", 42); bg.setAttribute("height", 22);
    bg.classList.add("block-label-bg");
    overlay.appendChild(bg);
    const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
    label.setAttribute("x", x + 6); label.setAttribute("y", y + 15); label.textContent = block.block_key;
    label.classList.add("block-label");
    overlay.appendChild(label);
  });
  renderChips();
}

function renderChips() {
  document.querySelectorAll(".drop-list").forEach((list) => list.innerHTML = "");
  blocks.forEach((block) => {
    const priority = priorityFor(block);
    assignments.set(block.block_key, priority);
    const zone = document.querySelector(`.dropzone[data-priority="${priority}"] .drop-list`);
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.textContent = block.block_key;
    chip.draggable = true;
    chip.title = `${block.auto_label || ""} ${block.sample_text || ""}`;
    chip.addEventListener("dragstart", (event) => event.dataTransfer.setData("text/plain", block.block_key));
    zone.appendChild(chip);
  });
}

document.querySelectorAll(".dropzone").forEach((zone) => {
  zone.addEventListener("dragover", (event) => { event.preventDefault(); zone.classList.add("over"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("over"));
  zone.addEventListener("drop", (event) => {
    event.preventDefault();
    zone.classList.remove("over");
    const key = event.dataTransfer.getData("text/plain");
    assignments.set(key, zone.dataset.priority);
    renderChips();
  });
});

document.getElementById("save-annotation").addEventListener("click", async () => {
  const portalId = document.querySelector(".annotator").dataset.portalId;
  const payload = {
    assignments: blocks.map((block) => ({ block_key: block.block_key, priority: priorityFor(block), admin_label: null }))
  };
  const res = await fetch(`/api/annotation/${portalId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    alert("保存失败");
    return;
  }
  window.location.href = `/portals/${portalId}/confirm`;
});

if (img.complete) render();
img.addEventListener("load", render);
window.addEventListener("resize", render);
