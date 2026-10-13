import { listReceipts, uploadReceipt } from "./apiClient.js";

const tableBody = document.querySelector("#receipts-body");
const searchInput = document.querySelector("#vendor-search");
const searchButton = document.querySelector("#search-button");
const uploadInput = document.querySelector("#file-input");
const uploadButton = document.querySelector("#upload-button");
const statusEl = document.querySelector("#upload-status");

function formatTotal(total) {
  return total == null ? "-" : `$${total.toFixed(2)}`;
}

function renderReceipts(items) {
  tableBody.innerHTML = "";
  for (const receipt of items) {
    const row = document.createElement("tr");
    if (receipt.status === "FAILED") row.classList.add("row-failed");
    row.innerHTML = `
      <td>${receipt.vendor ?? "-"}</td>
      <td>${receipt.date ?? "-"}</td>
      <td class="col-total">${formatTotal(receipt.total)}</td>
      <td><span class="status">${receipt.status}</span></td>
    `;
    tableBody.appendChild(row);
  }
}

async function refresh(vendor) {
  const { items } = await listReceipts(vendor ? { vendor } : {});
  renderReceipts(items);
}

searchButton.addEventListener("click", () => refresh(searchInput.value.trim()));
searchInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") refresh(searchInput.value.trim());
});

uploadButton.addEventListener("click", async () => {
  const file = uploadInput.files[0];
  if (!file) {
    statusEl.textContent = "Pick a file first.";
    return;
  }
  statusEl.textContent = "Uploading...";
  await uploadReceipt(file);
  statusEl.textContent = "Uploaded, processing...";
  await refresh();
  setTimeout(refresh, 2500);
});

refresh();
