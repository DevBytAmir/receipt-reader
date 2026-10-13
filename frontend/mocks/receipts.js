// Shaped exactly like the real API's receipt items, so swapping apiClient.js
// over to the real backend later doesn't change anything else in the app.
export const mockReceipts = [
  {
    receiptId: "11111111-1111-1111-1111-111111111111",
    s3Key: "raw/trader-joes.jpg",
    vendor: "Trader Joe's",
    date: "2026-09-14",
    total: 24.57,
    status: "PROCESSED",
    rawText: "Trader Joe's\nOrganic Bananas  1.99\nTOTAL  24.57",
    createdAt: "2026-09-14T12:00:00Z",
  },
  {
    receiptId: "22222222-2222-2222-2222-222222222222",
    s3Key: "raw/costco.jpg",
    vendor: "Costco",
    date: "2026-09-20",
    total: 142.10,
    status: "PROCESSED",
    rawText: "Costco Wholesale\nTOTAL  142.10",
    createdAt: "2026-09-20T09:30:00Z",
  },
  {
    receiptId: "33333333-3333-3333-3333-333333333333",
    s3Key: "raw/blurry-receipt.jpg",
    vendor: null,
    date: null,
    total: null,
    status: "FAILED",
    rawText: "",
    createdAt: "2026-09-21T15:45:00Z",
  },
];
