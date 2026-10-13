// Swap point for going from mock data to the real backend: once issue #1's
// stack is deployed, set API_BASE_URL to the real API Gateway invoke URL and
// flip USE_MOCK to false. Every function below already has its real fetch()
// call written, nothing else in the app needs to change.
import { mockReceipts } from "./mocks/receipts.js";

const USE_MOCK = true;
const API_BASE_URL = "REPLACE_WITH_API_GATEWAY_URL";

let mockState = [...mockReceipts];

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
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
  return res.json();
}

export async function getReceipt(id) {
  if (USE_MOCK) {
    await delay(150);
    return mockState.find((r) => r.receiptId === id) ?? null;
  }

  const res = await fetch(`${API_BASE_URL}/receipts/${id}`);
  if (res.status === 404) return null;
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

    return pending;
  }

  const { uploadUrl, key } = await fetch(
    `${API_BASE_URL}/upload-url?fileName=${encodeURIComponent(file.name)}`
  ).then((res) => res.json());
  await fetch(uploadUrl, { method: "PUT", body: file });
  return { key };
}
