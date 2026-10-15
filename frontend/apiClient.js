// Swap point for going from mock data to the real backend: once issue #1's
// stack is deployed, edit frontend/config.js (copy it from config.example.js
// if it doesn't exist yet) with the real API Gateway URL and USE_MOCK=false.
// Every function below already has its real fetch() call written, nothing
// else in the app needs to change.
import { mockReceipts } from "./mocks/receipts.js";
import { USE_MOCK, API_BASE_URL } from "./config.js";

let mockState = [...mockReceipts];

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// Throws a descriptive error (HTTP status + response body) instead of
// letting a failed fetch surface as a generic "failed to fetch" or a
// JSON-parse error on an HTML/XML error page. Lets the UI show the
// person what actually went wrong instead of just "try again".
async function assertOk(res, what) {
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`${what} failed: ${res.status} ${res.statusText}${body ? ` — ${body}` : ""}`);
  }
  return res;
}

export async function listReceipts({ vendor } = {}) {
  if (USE_MOCK) {
    await delay(200);
    const items = vendor
      ? mockState.filter((r) => r.vendor?.toLowerCase() === vendor.toLowerCase())
      : mockState;
    return { items };
  }

  const path = vendor ? "/search" : "/receipts";
  const url = new URL(API_BASE_URL + path);
  if (vendor) url.searchParams.set("vendor", vendor);
  const res = await fetch(url);
  await assertOk(res, "Listing receipts");
  return res.json();
}

export async function getReceipt(id) {
  if (USE_MOCK) {
    await delay(150);
    return mockState.find((r) => r.receiptId === id) ?? null;
  }

  const res = await fetch(`${API_BASE_URL}/receipts/${id}`);
  if (res.status === 404) return null;
  await assertOk(res, "Fetching receipt");
  return res.json();
}

export async function uploadReceipt(file) {
  if (USE_MOCK) {
    await delay(300);
    const receiptId = crypto.randomUUID();
    const pending = {
      receiptId,
      s3Key: `raw/${file.name}`,
      vendor: null,
      date: null,
      total: null,
      status: "PROCESSING",
      rawText: "",
      createdAt: new Date().toISOString(),
    };
    mockState = [pending, ...mockState];

    // fakes the real S3 -> Textract -> DynamoDB pipeline finishing a couple
    // seconds later, so the demo shows a status flip without a real backend
    setTimeout(() => {
      const index = mockState.findIndex((r) => r.receiptId === receiptId);
      if (index !== -1) {
        mockState[index] = {
          ...mockState[index],
          vendor: "Mock Vendor",
          date: new Date().toISOString().slice(0, 10),
          total: 12.34,
          status: "PROCESSED",
          rawText: "Mock Vendor\nTOTAL  12.34",
        };
      }
    }, 2000);

    return { key: pending.s3Key };
  }

  const urlRes = await fetch(
    `${API_BASE_URL}/upload-url?fileName=${encodeURIComponent(file.name)}`
  );
  await assertOk(urlRes, "Getting an upload URL");
  const { uploadUrl, key } = await urlRes.json();

  const putRes = await fetch(uploadUrl, { method: "PUT", body: file });
  await assertOk(putRes, "Uploading the file to S3");

  return { key };
}
