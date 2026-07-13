export type Business = {
  id: string;
  name: string;
  gstin: string;
  healthScore: number;
  confidence: "High" | "Medium" | "Low";
  riskFlag: "Low" | "Medium" | "High";
  lastUpdated: string;
  history: { month: string; score: number }[];
};

export const MOCK_BUSINESSES: Business[] = [
  {
    id: "B-1001",
    name: "Apex Manufacturing Solutions",
    gstin: "27AADCA2230M1Z8",
    healthScore: 840,
    confidence: "High",
    riskFlag: "Low",
    lastUpdated: "2026-07-13T10:00:00Z",
    history: [
      { month: "Jan", score: 790 },
      { month: "Feb", score: 810 },
      { month: "Mar", score: 805 },
      { month: "Apr", score: 825 },
      { month: "May", score: 830 },
      { month: "Jun", score: 840 },
    ],
  },
  {
    id: "B-1002",
    name: "Global Export Traders",
    gstin: "07AAACG2345C1Z1",
    healthScore: 620,
    confidence: "Medium",
    riskFlag: "Medium",
    lastUpdated: "2026-07-12T14:30:00Z",
    history: [
      { month: "Jan", score: 650 },
      { month: "Feb", score: 660 },
      { month: "Mar", score: 645 },
      { month: "Apr", score: 630 },
      { month: "May", score: 625 },
      { month: "Jun", score: 620 },
    ],
  },
  {
    id: "B-1003",
    name: "TechNova IT Services",
    gstin: "29AABCD1234E1Z2",
    healthScore: 490,
    confidence: "High",
    riskFlag: "High",
    lastUpdated: "2026-07-10T09:15:00Z",
    history: [
      { month: "Jan", score: 560 },
      { month: "Feb", score: 540 },
      { month: "Mar", score: 510 },
      { month: "Apr", score: 495 },
      { month: "May", score: 505 },
      { month: "Jun", score: 490 },
    ],
  },
  {
    id: "B-1004",
    name: "Pioneer Logistics Private Ltd",
    gstin: "27AAACD9876C1Z3",
    healthScore: 710,
    confidence: "Low",
    riskFlag: "Medium",
    lastUpdated: "2026-07-11T16:45:00Z",
    history: [
      { month: "Jan", score: 690 },
      { month: "Feb", score: 700 },
      { month: "Mar", score: 695 },
      { month: "Apr", score: 715 },
      { month: "May", score: 720 },
      { month: "Jun", score: 710 },
    ],
  }
];

export async function fetchBusinesses(): Promise<Business[]> {
  // Simulate network delay
  return new Promise((resolve) => setTimeout(() => resolve(MOCK_BUSINESSES), 800));
}

export async function fetchBusinessById(id: string): Promise<Business | undefined> {
  return new Promise((resolve) => 
    setTimeout(() => resolve(MOCK_BUSINESSES.find(b => b.id === id)), 800)
  );
}
