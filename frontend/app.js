import { listReceipts, getReceipt, uploadReceipt } from "./apiClient.js";

const tableBody = document.querySelector("#receipts-body");
const searchInput = document.querySelector("#vendor-search");
const searchButton = document.querySelector("#search-button");
const uploadInput = document.querySelector("#file-input");
const uploadButton = document.querySelector("#upload-button");
const statusEl = document.querySelector("#upload-status");
const errorEl = document.querySelector("#receipts-error");
const detailOverlay = document.querySelector("#detail-overlay");
const detailFields = document.querySelector("#detail-fields");
const detailRawText = document.querySelector("#detail-raw-text");
const detailClose = document.querySelector("#detail-close");

function formatTotal(total) {
  return total == null ? "-" : `$${total.toFixed(2)}`;
}

function showError(message) {
  errorEl.textContent = message;
  errorEl.hidden = !message;
}

function renderReceipts(items) {
  tableBody.innerHTML = "";
  for (const receipt of items) {
    const row = document.createElement("tr");
    row.dataset.receiptId = receipt.receiptId;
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
  showError("");
  tableBody.innerHTML = `<tr><td colspan="4">Loading...</td></tr>`;
  try {
    const { items } = await listReceipts(vendor ? { vendor } : {});
    renderReceipts(items);
  } catch (err) {
    tableBody.innerHTML = "";
    showError("Couldn't load receipts, try again.");
  }
}

function showDetail(receipt) {
  detailFields.innerHTML = `
    <dt>Vendor</dt><dd>${receipt.vendor ?? "-"}</dd>
    <dt>Date</dt><dd>${receipt.date ?? "-"}</dd>
    <dt>Total</dt><dd>${formatTotal(receipt.total)}</dd>
    <dt>Status</dt><dd>${receipt.status}</dd>
  `;
  detailRawText.textContent = receipt.rawText || "(no extracted text)";
  detailOverlay.hidden = false;
}

function hideDetail() {
  detailOverlay.hidden = true;
}

tableBody.addEventListener("click", async (event) => {
  const row = event.target.closest("tr");
  const receiptId = row?.dataset.receiptId;
  if (!receiptId) return;
  try {
    const receipt = await getReceipt(receiptId);
    if (receipt) showDetail(receipt);
  } catch (err) {
    showError("Couldn't load receipt detail, try again.");
  }
});

detailClose.addEventListener("click", hideDetail);
detailOverlay.addEventListener("click", (event) => {
  if (event.target === detailOverlay) hideDetail();
});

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
  try {
    await uploadReceipt(file);
    statusEl.textContent = "Uploaded, processing...";
    await refresh();
    setTimeout(refresh, 2500);
  } catch (err) {
    statusEl.textContent = "Upload failed, try again.";
  }
});

refresh();
