import { listReceipts, getReceipt, uploadReceipt } from "./apiClient.js";

const tableBody = document.querySelector("#receipts-body");
const searchInput = document.querySelector("#vendor-search");
const searchButton = document.querySelector("#search-button");
const uploadInput = document.querySelector("#file-input");
const fileNameEl = document.querySelector("#file-name");
const uploadButton = document.querySelector("#upload-button");
const statusEl = document.querySelector("#upload-status");
const errorEl = document.querySelector("#receipts-error");
const detailOverlay = document.querySelector("#detail-overlay");
const detailFields = document.querySelector("#detail-fields");
const detailRawText = document.querySelector("#detail-raw-text");
const detailClose = document.querySelector("#detail-close");

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value ?? "";
  return div.innerHTML;
}

function formatTotal(total) {
  return total == null ? '<span class="not-detected">not detected</span>' : `$${total.toFixed(2)}`;
}

function formatField(value) {
  return value ? escapeHtml(value) : '<span class="not-detected">not detected</span>';
}

function statusBadge(status) {
  const cls = status === "PROCESSED" ? "status-ok" : status === "FAILED" ? "status-failed" : "status-pending";
  return `<span class="status ${cls}">${escapeHtml(status)}</span>`;
}

function showError(message) {
  errorEl.textContent = message;
  errorEl.hidden = !message;
}

function renderReceipts(items) {
  tableBody.innerHTML = "";
  if (items.length === 0) {
    tableBody.innerHTML = `<tr><td colspan="4" class="empty-row">No receipts yet.</td></tr>`;
    return;
  }
  for (const receipt of items) {
    const row = document.createElement("tr");
    row.dataset.receiptId = receipt.receiptId;
    if (receipt.status === "FAILED") row.classList.add("row-failed");
    row.innerHTML = `
      <td>${formatField(receipt.vendor)}</td>
      <td>${formatField(receipt.date)}</td>
      <td class="col-total">${formatTotal(receipt.total)}</td>
      <td>${statusBadge(receipt.status)}</td>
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
    console.error(err);
    tableBody.innerHTML = "";
    showError(`Couldn't load receipts: ${err.message}`);
  }
}

function showDetail(receipt) {
  detailFields.innerHTML = `
    <dt>Vendor</dt><dd>${formatField(receipt.vendor)}</dd>
    <dt>Date</dt><dd>${formatField(receipt.date)}</dd>
    <dt>Total</dt><dd>${formatTotal(receipt.total)}</dd>
    <dt>Status</dt><dd>${statusBadge(receipt.status)}</dd>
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
    console.error(err);
    showError(`Couldn't load receipt detail: ${err.message}`);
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

// The ingest Lambda runs after the upload and Textract can take several
// seconds, so ask for the new receipt until it is PROCESSED or FAILED.
async function pollForReceipt(receiptId, { intervalMs = 2000, timeoutMs = 45000 } = {}) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const receipt = await getReceipt(receiptId);
      if (receipt && (receipt.status === "PROCESSED" || receipt.status === "FAILED")) {
        return receipt;
      }
    } catch (err) {
      console.error(err);
    }
    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }
  return null;
}

uploadInput.addEventListener("change", () => {
  fileNameEl.textContent = uploadInput.files[0]?.name ?? "No file selected";
});

uploadButton.addEventListener("click", async () => {
  const file = uploadInput.files[0];
  if (!file) {
    statusEl.textContent = "Pick a file first.";
    return;
  }
  statusEl.textContent = "Uploading...";
  uploadButton.disabled = true;
  try {
    const { receiptId } = await uploadReceipt(file);
    uploadInput.value = "";
    fileNameEl.textContent = "No file selected";
    statusEl.textContent = "Uploaded, processing...";
    await refresh(searchInput.value.trim());
    const found = await pollForReceipt(receiptId);
    if (found) {
      await refresh(searchInput.value.trim());
      statusEl.textContent = found.status === "FAILED"
        ? "Processed, but Textract couldn't read it. Click it for details."
        : "Done.";
    } else {
      statusEl.textContent = "Still processing. Hit Search to check again.";
    }
  } catch (err) {
    console.error(err);
    statusEl.textContent = `Upload failed: ${err.message}`;
  } finally {
    uploadButton.disabled = false;
  }
});

refresh();
