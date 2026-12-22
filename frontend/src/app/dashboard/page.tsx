"use client";

import {
  AlertTriangle,
  Check,
  ChefHat,
  Clock,
  Copy,
  FileCheck2,
  FileSpreadsheet,
  MessageSquare,
  Mic,
  PackageCheck,
  PhoneCall,
  PhoneOff,
  Send,
  ShoppingCart,
  TrendingUp,
  Upload,
  Users,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { getSupabaseBrowserClient } from "@/lib/supabase";

type BaseUnit = "kg" | "L" | "pcs";
type FlagType = "ok" | "watch" | "overcharged";
type ToneType = "polite" | "firm" | "urgent";
type TabType =
  | "audit"
  | "orders"
  | "vendors"
  | "matching"
  | "recipes"
  | "gpo"
  | "expiry"
  | "waste"
  | "forecast"
  | "voice";
type POStatus = "draft" | "sent" | "confirmed" | "received" | "cancelled";

interface NormalizedLineItem {
  raw_description: string;
  canonical_name: string;
  base_unit: BaseUnit;
  raw_qty: number;
  raw_unit: string;
  unit_price: number;
  normalized_base_qty: number;
  normalized_unit_price: number;
  gst_rate: number;
  hsn_code: string | null;
  line_total: number;
  benchmark_unit_price: number | null;
  price_creep_pct: number | null;
  estimated_overcharge: number;
  flag: FlagType;
}

interface InvoiceAuditResponse {
  vendor_name: string;
  vendor_phone: string | null;
  vendor_gstin: string | null;
  invoice_number: string | null;
  invoice_date: string | null;
  total_amount: number;
  total_estimated_savings: number;
  flagged_items_count: number;
  items: NormalizedLineItem[];
  whatsapp_counter_offer: string;
  email_counter_offer: string;
  used_demo_fallback: boolean;
}

interface Vendor {
  id: string;
  name: string;
  phone: string | null;
  whatsapp_number: string | null;
  gstin: string | null;
  fssai_number: string | null;
  payment_terms_days: number;
  reliability_score: number;
  total_orders: number;
  avg_price_variance_pct: number;
}

interface PurchaseOrder {
  id: string;
  vendor_id: string;
  vendor_name: string;
  vendor_whatsapp: string | null;
  status: POStatus;
  channel: "whatsapp" | "email";
  total_estimated: number;
  dispatch_message: string;
  delivery_note: string | null;
}

interface MatchLineResult {
  ingredient_name: string;
  unit: BaseUnit;
  po_amount: number;
  received_amount: number;
  invoiced_amount: number;
  qty_variance: number;
  rate_variance: number;
  overcharge_amount: number;
  status: "matched" | "short_shipped" | "rate_mismatch" | "overbilled";
  note: string;
}

interface ThreeWayMatchResponse {
  match_status: "matched" | "discrepancy";
  vendor_name: string;
  total_po_amount: number;
  total_received_amount: number;
  total_invoiced_amount: number;
  payable_recommended: number;
  total_disputed_amount: number;
  lines: MatchLineResult[];
}

interface RecipeIngredientCost {
  ingredient_name: string;
  qty_per_dish: number;
  unit: BaseUnit;
  current_unit_price: number;
  line_cost: number;
}

interface RecipeCost {
  id: string;
  dish_name: string;
  category: string;
  selling_price: number;
  target_food_cost_pct: number;
  total_ingredient_cost: number;
  actual_food_cost_pct: number;
  gross_margin_inr: number;
  margin_alert: boolean;
  ingredients: RecipeIngredientCost[];
}

interface GPOPool {
  id: string;
  city: string;
  neighborhood: string;
  ingredient_name: string;
  unit: BaseUnit;
  target_bulk_qty: number;
  committed_qty: number;
  participating_outlets: number;
  market_unit_price: number;
  pooled_unit_price: number;
  discount_pct: number;
  status: "open" | "locked" | "fulfilled";
}

interface ExpiryAlert {
  id: string;
  ingredient_name: string;
  qty_remaining: number;
  unit: BaseUnit;
  days_until_expiry: number;
  severity: "critical" | "use_soon" | "fresh";
  recommendation: string;
}

interface WasteSummaryItem {
  ingredient_name: string;
  unit: BaseUnit;
  purchased_qty_30d: number;
  wasted_qty_30d: number;
  waste_pct: number;
  estimated_loss_inr: number;
  recommended_order_cut_pct: number;
}

interface PricePoint {
  month: string;
  price_inr: number;
  is_forecast: boolean;
}

interface IngredientForecast {
  ingredient_name: string;
  unit: BaseUnit;
  current_price: number;
  forecast_next_month: number;
  expected_change_pct: number;
  action: "lock_rate" | "buy_spot" | "stock_up";
  rationale: string;
  series: PricePoint[];
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function formatINR(value: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(value);
}

function ForecastChart({ series }: { series: PricePoint[] }) {
  const width = 320;
  const height = 104;
  const padX = 12;
  const padY = 14;
  const prices = series.map((p) => p.price_inr);
  const minP = Math.min(...prices) * 0.96;
  const maxP = Math.max(...prices) * 1.04;
  const span = Math.max(1, maxP - minP);

  const coords = series.map((pt, i) => {
    const x = padX + (i / Math.max(1, series.length - 1)) * (width - padX * 2);
    const y = height - padY - ((pt.price_inr - minP) / span) * (height - padY * 2);
    return { ...pt, x, y };
  });

  const histPoints = coords.filter((c) => !c.is_forecast);
  const forecastStart = histPoints[histPoints.length - 1];
  const forecastPoints = forecastStart
    ? [forecastStart, ...coords.filter((c) => c.is_forecast)]
    : coords.filter((c) => c.is_forecast);

  const toPath = (pts: typeof coords) =>
    pts.map((p, idx) => `${idx === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");

  return (
    <div className="space-y-1.5">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="h-24 w-full overflow-visible"
        role="img"
        aria-label="Wholesale price trend"
      >
        <line
          x1={padX}
          y1={height - padY}
          x2={width - padX}
          y2={height - padY}
          stroke="rgba(28,25,23,0.08)"
          strokeWidth="1"
        />
        <line
          x1={padX}
          y1={height / 2}
          x2={width - padX}
          y2={height / 2}
          stroke="rgba(28,25,23,0.06)"
          strokeDasharray="3 3"
          strokeWidth="1"
        />
        {histPoints.length > 1 && (
          <path
            d={toPath(histPoints)}
            fill="none"
            stroke="#1C1917"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}
        {forecastPoints.length > 1 && (
          <path
            d={toPath(forecastPoints)}
            fill="none"
            stroke="#B83B24"
            strokeWidth="2"
            strokeDasharray="4 4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}
        {coords.map((c) => (
          <circle
            key={c.month}
            cx={c.x}
            cy={c.y}
            r={c.is_forecast ? 3 : 2.5}
            fill={c.is_forecast ? "#B83B24" : "#1C1917"}
          />
        ))}
      </svg>
      <div className="flex justify-between px-1 font-mono text-[11px] tabular-nums text-[#78716C]">
        {series.map((p) => (
          <span key={p.month} className={p.is_forecast ? "text-[#B83B24]" : ""}>
            {p.month}
          </span>
        ))}
      </div>
    </div>
  );
}

const NAV_GROUPS: {
  label: string;
  items: { key: TabType; label: string; icon: typeof FileSpreadsheet }[];
}[] = [
  {
    label: "Procurement",
    items: [
      { key: "audit", label: "Invoice audit", icon: FileSpreadsheet },
      { key: "orders", label: "Purchase orders", icon: ShoppingCart },
      { key: "vendors", label: "Suppliers", icon: Users },
      { key: "voice", label: "Voice calls", icon: PhoneCall },
    ],
  },
  {
    label: "Cost control",
    items: [
      { key: "matching", label: "3-way match", icon: FileCheck2 },
      { key: "recipes", label: "Recipe costing", icon: ChefHat },
      { key: "gpo", label: "Group buying", icon: PackageCheck },
    ],
  },
  {
    label: "Intelligence",
    items: [
      { key: "expiry", label: "Expiry & stock", icon: Clock },
      { key: "waste", label: "Waste analytics", icon: AlertTriangle },
      { key: "forecast", label: "Price forecast", icon: TrendingUp },
    ],
  },
];

export default function Home() {
  const [activeTab, setActiveTab] = useState<TabType>("audit");

  // Phase 1 state
  const [audit, setAudit] = useState<InvoiceAuditResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tone, setTone] = useState<ToneType>("polite");
  const [channel, setChannel] = useState<"whatsapp" | "email">("whatsapp");
  const [draftText, setDraftText] = useState("");
  const [copied, setCopied] = useState(false);

  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [posSuggestions, setPosSuggestions] = useState<
    {
      ingredient_name: string;
      unit: BaseUnit;
      consumed_qty: number;
      stock_on_hand: number;
      suggested_order_qty: number;
      estimated_unit_price: number;
      estimated_cost: number;
    }[]
  >([]);
  const [orders, setOrders] = useState<PurchaseOrder[]>([]);
  const [poVendorId, setPoVendorId] = useState("");
  const [poItemName, setPoItemName] = useState("Amul Butter");
  const [poQty, setPoQty] = useState("10");
  const [poUnit, setPoUnit] = useState("kg");
  const [poPrice, setPoPrice] = useState("520");
  const [poNote, setPoNote] = useState("Deliver before 9 AM");
  const [vendorNameInput, setVendorNameInput] = useState("");
  const [vendorWaInput, setVendorWaInput] = useState("");

  // Phase 2 state
  const [matchResult, setMatchResult] = useState<ThreeWayMatchResponse | null>(null);
  const [recipes, setRecipes] = useState<RecipeCost[]>([]);
  const [gpoPools, setGpoPools] = useState<GPOPool[]>([]);
  const [gpoJoinQty, setGpoJoinQty] = useState<Record<string, string>>({});

  // Phase 3 state
  const [expiryAlerts, setExpiryAlerts] = useState<ExpiryAlert[]>([]);
  const [batchIng, setBatchIng] = useState("Fresh Paneer");
  const [batchQty, setBatchQty] = useState("5");
  const [batchDays, setBatchDays] = useState("2");
  const [wasteItems, setWasteItems] = useState<WasteSummaryItem[]>([]);
  const [wasteIng, setWasteIng] = useState("Tomato");
  const [wasteQty, setWasteQty] = useState("2");
  const [forecasts, setForecasts] = useState<IngredientForecast[]>([]);

  // Voice Negotiation Simulator state
  const [voiceVendor, setVoiceVendor] = useState("Gupta Dairy & Wholesale Traders");
  const [voiceItem, setVoiceItem] = useState("Amul Butter");
  const [voiceQty, setVoiceQty] = useState("20");
  const [voiceUnit, setVoiceUnit] = useState<BaseUnit>("kg");
  const [voiceTarget, setVoiceTarget] = useState("520");
  const [voiceWalkAway, setVoiceWalkAway] = useState("545");
  const [voiceLang, setVoiceLang] = useState<"Hinglish" | "Hindi" | "English">("Hinglish");
  const [callState, setCallState] = useState<"idle" | "connecting" | "live">("idle");
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const [voiceTextInput, setVoiceTextInput] = useState("");
  const [transcript, setTranscript] = useState<
    { speaker: "mandi" | "supplier"; text: string }[]
  >([]);
  const [extractedQuote, setExtractedQuote] = useState<{
    quoted_unit_price: number | null;
    delivery_eta: string | null;
    summary: string;
  } | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const micStreamRef = useRef<MediaStream | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const nextPlayTimeRef = useRef<number>(0);
  const activeSourcesRef = useRef<AudioBufferSourceNode[]>([]);

  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [userEmail, setUserEmail] = useState<string | null>(null);
  const [invoiceHistory, setInvoiceHistory] = useState<
    {
      id: string;
      vendor_name: string;
      invoice_number: string | null;
      invoice_date: string | null;
      total_amount: number;
      status: string;
    }[]
  >([]);

  function authHeaders(extra?: Record<string, string>): Record<string, string> {
    const base: Record<string, string> = { ...(extra ?? {}) };
    if (accessToken) base.Authorization = `Bearer ${accessToken}`;
    return base;
  }

  async function loadAllData(tokenOverride?: string | null) {
    const headers: Record<string, string> = tokenOverride
      ? { Authorization: `Bearer ${tokenOverride}` }
      : {};
    try {
      const [vRes, poRes, recRes, gpoRes, expRes, wstRes, fctRes, invRes] = await Promise.all([
        fetch(`${API_BASE}/api/v1/vendors`, { headers }),
        fetch(`${API_BASE}/api/v1/purchase-orders`, { headers }),
        fetch(`${API_BASE}/api/v1/recipes`, { headers }),
        fetch(`${API_BASE}/api/v1/gpo/pools`),
        fetch(`${API_BASE}/api/v1/intelligence/expiry-alerts`, { headers }),
        fetch(`${API_BASE}/api/v1/intelligence/waste-analytics`, { headers }),
        fetch(`${API_BASE}/api/v1/intelligence/price-forecast`),
        fetch(`${API_BASE}/api/v1/invoices`, { headers }),
      ]);
      if (vRes.ok) {
        const vData: Vendor[] = await vRes.json();
        setVendors(vData);
        if (!poVendorId && vData.length > 0) setPoVendorId(vData[0].id);
      }
      if (poRes.ok) setOrders(await poRes.json());
      if (recRes.ok) setRecipes(await recRes.json());
      if (gpoRes.ok) setGpoPools(await gpoRes.json());
      if (expRes.ok) setExpiryAlerts(await expRes.json());
      if (wstRes.ok) setWasteItems(await wstRes.json());
      if (fctRes.ok) setForecasts(await fctRes.json());
      if (invRes.ok) setInvoiceHistory(await invRes.json());
    } catch {
      // Backend may be offline during static build
    }
  }

  useEffect(() => {
    async function init() {
      const supabase = getSupabaseBrowserClient();
      if (supabase) {
        const { data } = await supabase.auth.getSession();
        const token = data.session?.access_token ?? null;
        setAccessToken(token);
        setUserEmail(data.session?.user?.email ?? null);
        await loadAllData(token);
      } else {
        await loadAllData(null);
      }
    }
    init();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleSignOut() {
    const supabase = getSupabaseBrowserClient();
    if (supabase) await supabase.auth.signOut();
    setAccessToken(null);
    setUserEmail(null);
    await loadAllData(null);
  }

  async function runDemoAudit() {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/invoices/audit/demo`, {
        method: "POST",
        headers: authHeaders(),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Request failed (${res.status})`);
      }
      const data: InvoiceAuditResponse = await res.json();
      setAudit(data);
      setTone("polite");
      setDraftText(
        channel === "whatsapp" ? data.whatsapp_counter_offer : data.email_counter_offer
      );
      await loadAllData(accessToken);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run demo audit");
    } finally {
      setLoading(false);
    }
  }

  async function handleFileUpload(file: File) {
    setLoading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`${API_BASE}/api/v1/invoices/audit`, {
        method: "POST",
        headers: authHeaders(),
        body: formData,
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Upload failed (${res.status})`);
      }
      const data: InvoiceAuditResponse = await res.json();
      setAudit(data);
      setTone("polite");
      setDraftText(
        channel === "whatsapp" ? data.whatsapp_counter_offer : data.email_counter_offer
      );
      await loadAllData(accessToken);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to audit invoice");
    } finally {
      setLoading(false);
    }
  }

  async function switchTone(nextTone: ToneType) {
    if (!audit) return;
    setTone(nextTone);
    try {
      const res = await fetch(`${API_BASE}/api/v1/invoices/counter-offer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          vendor_name: audit.vendor_name,
          items: audit.items,
          tone: nextTone,
        }),
      });
      if (!res.ok) return;
      const data: { whatsapp_counter_offer: string; email_counter_offer: string } =
        await res.json();
      setAudit({
        ...audit,
        whatsapp_counter_offer: data.whatsapp_counter_offer,
        email_counter_offer: data.email_counter_offer,
      });
      setDraftText(
        channel === "whatsapp" ? data.whatsapp_counter_offer : data.email_counter_offer
      );
      await loadAllData(accessToken);
    } catch {
      // Keep existing draft
    }
  }

  function switchChannel(nextChannel: "whatsapp" | "email") {
    setChannel(nextChannel);
    if (!audit) return;
    setDraftText(
      nextChannel === "whatsapp" ? audit.whatsapp_counter_offer : audit.email_counter_offer
    );
  }

  async function copyDraft() {
    if (!draftText) return;
    await navigator.clipboard.writeText(draftText);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  async function handleCreatePO(e: React.FormEvent) {
    e.preventDefault();
    if (!poVendorId) return;
    const res = await fetch(`${API_BASE}/api/v1/purchase-orders`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        vendor_id: poVendorId,
        channel: "whatsapp",
        delivery_note: poNote || null,
        items: [
          {
            ingredient_name: poItemName,
            qty: Number(poQty) || 1,
            unit: poUnit,
            expected_unit_price: Number(poPrice) || 0,
          },
        ],
      }),
    });
    if (res.ok) {
      const created: PurchaseOrder = await res.json();
      setOrders((prev) => [created, ...prev]);
    }
  }

  async function updatePOStatus(poId: string, status: POStatus) {
    const res = await fetch(`${API_BASE}/api/v1/purchase-orders/${poId}/status`, {
      method: "PATCH",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ status }),
    });
    if (res.ok) {
      const updated: PurchaseOrder = await res.json();
      setOrders((prev) => prev.map((o) => (o.id === poId ? updated : o)));
    }
  }

  async function handleCreateVendor(e: React.FormEvent) {
    e.preventDefault();
    if (!vendorNameInput.trim()) return;
    const res = await fetch(`${API_BASE}/api/v1/vendors`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        name: vendorNameInput.trim(),
        whatsapp_number: vendorWaInput.trim() || null,
        payment_terms_days: 7,
        reliability_score: 4.5,
      }),
    });
    if (res.ok) {
      const created: Vendor = await res.json();
      setVendors((prev) => [...prev, created]);
      setVendorNameInput("");
      setVendorWaInput("");
    }
  }

  async function runSampleThreeWayMatch() {
    const res = await fetch(`${API_BASE}/api/v1/matching/three-way`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        vendor_name: "Gupta Dairy & Wholesale Traders",
        lines: [
          {
            ingredient_name: "Amul Butter",
            unit: "kg",
            po_qty: 20,
            po_unit_price: 520,
            received_qty: 18,
            invoiced_qty: 20,
            invoiced_unit_price: 575,
          },
          {
            ingredient_name: "Refined Sunflower Oil",
            unit: "L",
            po_qty: 45,
            po_unit_price: 142,
            received_qty: 45,
            invoiced_qty: 45,
            invoiced_unit_price: 163.33,
          },
          {
            ingredient_name: "Fresh Paneer",
            unit: "kg",
            po_qty: 4,
            po_unit_price: 310,
            received_qty: 4,
            invoiced_qty: 4,
            invoiced_unit_price: 310,
          },
        ],
      }),
    });
    if (res.ok) setMatchResult(await res.json());
  }

  async function handleJoinGpo(poolId: string) {
    const qty = Number(gpoJoinQty[poolId] || "25");
    if (qty <= 0) return;
    const res = await fetch(`${API_BASE}/api/v1/gpo/pools/${poolId}/join`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ qty }),
    });
    if (res.ok) {
      const updated: GPOPool = await res.json();
      setGpoPools((prev) => prev.map((p) => (p.id === poolId ? updated : p)));
    }
  }

  async function handleAddBatch(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch(`${API_BASE}/api/v1/intelligence/stock-batches`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        ingredient_name: batchIng,
        qty_remaining: Number(batchQty) || 1,
        unit: "kg",
        days_until_expiry: Number(batchDays) || 1,
      }),
    });
    if (res.ok) {
      const created: ExpiryAlert = await res.json();
      setExpiryAlerts((prev) =>
        [...prev, created].sort((a, b) => a.days_until_expiry - b.days_until_expiry)
      );
    }
  }

  async function handleLogWaste(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch(`${API_BASE}/api/v1/intelligence/waste-logs`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        ingredient_name: wasteIng,
        wasted_qty: Number(wasteQty) || 1,
        unit: "kg",
        reason: "spoilage",
      }),
    });
    if (res.ok) setWasteItems(await res.json());
  }

  async function syncPosRequisition() {
    const res = await fetch(`${API_BASE}/api/v1/integrations/pos/sample-requisition`);
    if (res.ok) setPosSuggestions(await res.json());
  }

  async function downloadAccountingExport(format: "tally_xml" | "zoho_csv") {
    if (!audit) return;
    const res = await fetch(`${API_BASE}/api/v1/integrations/accounting/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        format,
        vendor_name: audit.vendor_name,
        vendor_gstin: audit.vendor_gstin,
        invoice_number: audit.invoice_number,
        invoice_date: audit.invoice_date,
        total_amount: audit.total_amount,
        items: audit.items,
      }),
    });
    if (!res.ok) return;
    const blob = new Blob([await res.text()], {
      type: format === "tally_xml" ? "application/xml" : "text/csv",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = format === "tally_xml" ? "mandi-tally-voucher.xml" : "mandi-zoho-bill.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  function stopVoiceCall() {
    wsRef.current?.close();
    wsRef.current = null;
    processorRef.current?.disconnect();
    processorRef.current = null;
    micStreamRef.current?.getTracks().forEach((t) => t.stop());
    micStreamRef.current = null;
    activeSourcesRef.current.forEach((s) => {
      try {
        s.stop();
      } catch {
        // already stopped
      }
    });
    activeSourcesRef.current = [];
    audioCtxRef.current?.close();
    audioCtxRef.current = null;
    nextPlayTimeRef.current = 0;
    setCallState("idle");
  }

  function playPcm24k(base64Audio: string) {
    const ctx = audioCtxRef.current;
    if (!ctx) return;
    const binary = atob(base64Audio);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    const int16 = new Int16Array(bytes.buffer);
    const float32 = new Float32Array(int16.length);
    for (let i = 0; i < int16.length; i++) float32[i] = int16[i] / 32768;

    const audioBuf = ctx.createBuffer(1, float32.length, 24000);
    audioBuf.copyToChannel(float32, 0);
    const src = ctx.createBufferSource();
    src.buffer = audioBuf;
    src.connect(ctx.destination);
    const startAt = Math.max(ctx.currentTime, nextPlayTimeRef.current);
    src.start(startAt);
    nextPlayTimeRef.current = startAt + audioBuf.duration;
    activeSourcesRef.current.push(src);
    src.onended = () => {
      activeSourcesRef.current = activeSourcesRef.current.filter((s) => s !== src);
    };
  }

  async function startVoiceCall() {
    setVoiceError(null);
    setExtractedQuote(null);
    setTranscript([]);
    setCallState("connecting");

    try {
      const ctx = new AudioContext();
      audioCtxRef.current = ctx;
      nextPlayTimeRef.current = ctx.currentTime;

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
      });
      micStreamRef.current = stream;

      const wsBase = API_BASE.replace(/^http/, "ws");
      const params = new URLSearchParams({
        vendor_name: voiceVendor,
        item: voiceItem,
        qty: voiceQty,
        unit: voiceUnit,
        target_price: voiceTarget,
        walk_away_price: voiceWalkAway,
        language: voiceLang,
      });
      const ws = new WebSocket(`${wsBase}/api/v1/voice/negotiate?${params.toString()}`);
      wsRef.current = ws;

      ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === "ready") {
          setCallState("live");
        } else if (msg.type === "audio" && msg.data) {
          playPcm24k(msg.data);
        } else if (msg.type === "interrupted") {
          activeSourcesRef.current.forEach((s) => {
            try {
              s.stop();
            } catch {
              // ignore
            }
          });
          activeSourcesRef.current = [];
          if (audioCtxRef.current) nextPlayTimeRef.current = audioCtxRef.current.currentTime;
        } else if (msg.type === "transcript" && msg.text) {
          setTranscript((prev) => {
            const last = prev[prev.length - 1];
            if (last && last.speaker === msg.speaker) {
              return [...prev.slice(0, -1), { speaker: msg.speaker, text: last.text + msg.text }];
            }
            return [...prev, { speaker: msg.speaker, text: msg.text }];
          });
        } else if (msg.type === "error") {
          setVoiceError(msg.message || "Voice session error");
          stopVoiceCall();
        }
      };

      ws.onerror = () => {
        setVoiceError("WebSocket connection to backend failed.");
        stopVoiceCall();
      };
      ws.onclose = () => {
        setCallState("idle");
      };

      const source = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;
      const ratio = ctx.sampleRate / 16000;

      processor.onaudioprocess = (e) => {
        if (ws.readyState !== WebSocket.OPEN) return;
        const input = e.inputBuffer.getChannelData(0);
        const outLen = Math.floor(input.length / ratio);
        const pcm16 = new Int16Array(outLen);
        for (let i = 0; i < outLen; i++) {
          const sample = Math.max(-1, Math.min(1, input[Math.floor(i * ratio)]));
          pcm16[i] = sample < 0 ? sample * 32768 : sample * 32767;
        }
        const bytes = new Uint8Array(pcm16.buffer);
        let binary = "";
        for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]);
        ws.send(JSON.stringify({ type: "audio", data: btoa(binary) }));
      };

      source.connect(processor);
      processor.connect(ctx.destination);
    } catch (err) {
      setVoiceError(
        err instanceof Error ? err.message : "Microphone permission or audio setup failed."
      );
      stopVoiceCall();
    }
  }

  function sendVoiceTextTurn(e: React.FormEvent) {
    e.preventDefault();
    if (!voiceTextInput.trim() || wsRef.current?.readyState !== WebSocket.OPEN) return;
    const text = voiceTextInput.trim();
    wsRef.current.send(JSON.stringify({ type: "text", text }));
    setTranscript((prev) => [...prev, { speaker: "supplier", text }]);
    setVoiceTextInput("");
  }

  async function handleExtractVoiceQuote() {
    const joined = transcript.map((t) => `${t.speaker}: ${t.text}`).join("\n");
    const res = await fetch(`${API_BASE}/api/v1/voice/extract-quote`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        vendor_name: voiceVendor,
        item: voiceItem,
        unit: voiceUnit,
        transcript: joined,
      }),
    });
    if (res.ok) setExtractedQuote(await res.json());
  }

  const whatsappUrl = audit
    ? `https://wa.me/${(audit.vendor_phone || "").replace(/\D/g, "")}?text=${encodeURIComponent(
        draftText
      )}`
    : "#";

  const activeNavItem = NAV_GROUPS.flatMap((g) => g.items).find((i) => i.key === activeTab);
  const activeGroup =
    NAV_GROUPS.find((g) => g.items.some((i) => i.key === activeTab)) ?? NAV_GROUPS[0];

  return (
    <div className="flex min-h-screen bg-[#FAF9F6] text-[#1C1917]">
      {/* Left Sidebar Navigation */}
      <aside className="hidden w-60 shrink-0 flex-col border-r border-black/8 bg-[#F5F3EE] px-4 py-6 lg:flex">
        <div className="flex items-center gap-2.5 px-2">
          <img
            src="/mandi-logo.jpg"
            alt="Mandi"
            className="h-7 w-7 rounded-lg object-cover ring-1 ring-black/8"
          />
          <div>
            <div className="text-sm font-semibold tracking-tight">Mandi</div>
            <div className="text-xs text-[#78716C]">Purchasing ledger</div>
          </div>
        </div>

        <nav className="mt-6 space-y-6">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <div className="px-2 pb-2 text-xs font-medium text-[#78716C]">{group.label}</div>
              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = activeTab === item.key;
                  return (
                    <button
                      key={item.key}
                      type="button"
                      onClick={() => setActiveTab(item.key)}
                      className={`flex h-9 w-full items-center gap-2.5 rounded-lg px-2.5 text-sm transition-colors ${
                        active
                          ? "bg-white font-medium text-[#1C1917] shadow-xs ring-1 ring-black/6"
                          : "text-[#57534E] hover:bg-black/4 hover:text-[#1C1917]"
                      }`}
                    >
                      <Icon className="h-4 w-4 shrink-0 text-[#78716C]" strokeWidth={1.5} />
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="mt-auto space-y-2 rounded-xl border border-black/8 bg-white p-3 text-xs text-[#57534E]">
          <div className="truncate font-medium text-[#1C1917]">
            {userEmail ? userEmail : "Demo outlet"}
          </div>
          <div className="flex items-center justify-between text-[#78716C]">
            <span>{userEmail ? "Signed in" : "Gurugram · Demo"}</span>
            {userEmail ? (
              <button
                type="button"
                onClick={handleSignOut}
                className="font-medium text-[#B83B24] hover:underline"
              >
                Sign out
              </button>
            ) : (
              <Link href="/login" className="font-medium text-[#B83B24] hover:underline">
                Sign in
              </Link>
            )}
          </div>
        </div>
      </aside>

      {/* Main Content Shell */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Compact Grouped Tab Bar (< lg screens) */}
        <header className="border-b border-black/8 bg-white px-4 py-3 lg:hidden">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <img
                src="/mandi-logo.jpg"
                alt="Mandi"
                className="h-7 w-7 rounded-lg object-cover ring-1 ring-black/8"
              />
              <span className="text-sm font-semibold">Mandi</span>
            </div>

            <div className="flex rounded-lg border border-black/8 bg-[#F5F3EE] p-0.5 text-xs">
              {NAV_GROUPS.map((group) => {
                const isGroupActive = group.label === activeGroup.label;
                return (
                  <button
                    key={group.label}
                    type="button"
                    onClick={() => setActiveTab(group.items[0].key)}
                    className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                      isGroupActive
                        ? "bg-white text-[#1C1917] shadow-xs"
                        : "text-[#78716C] hover:text-[#1C1917]"
                    }`}
                  >
                    {group.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-black/6 pt-2.5">
            {activeGroup.items.map((item) => {
              const Icon = item.icon;
              const active = activeTab === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setActiveTab(item.key)}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors ${
                    active
                      ? "bg-[#FDF2F0] text-[#B83B24] ring-1 ring-[#B83B24]/20"
                      : "text-[#57534E] hover:bg-[#FAF9F6] hover:text-[#1C1917]"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5 shrink-0" strokeWidth={1.5} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 space-y-6 p-6 lg:p-8">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-black/8 pb-4">
            <div>
              <h1 className="text-xl font-medium tracking-tight text-[#1C1917]">
                {activeNavItem?.label}
              </h1>
              <p className="mt-0.5 text-sm text-[#57534E]">
                Normalize vendor bills, track price creep, and protect kitchen margins
              </p>
            </div>
          </div>

          {activeTab === "audit" && (
            <div className="space-y-6">
              <section className="flex flex-col justify-between gap-4 rounded-xl border border-black/8 bg-white p-6 md:flex-row md:items-center">
                <div className="max-w-xl space-y-1">
                  <h2 className="text-base font-medium">Audit a supplier invoice</h2>
                  <p className="text-sm text-[#57534E]">
                    Upload a bill photo or PDF. Mandi converts peti, bori, and tin units into ₹/kg
                    or ₹/L and drafts a counter-offer for your approval.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-[#B83B24] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#9E311D]">
                    <Upload className="h-4 w-4" strokeWidth={1.5} />
                    <span>{loading ? "Analyzing" : "Upload invoice"}</span>
                    <input
                      type="file"
                      accept="image/jpeg,image/png,image/webp,application/pdf"
                      className="hidden"
                      disabled={loading}
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleFileUpload(file);
                      }}
                    />
                  </label>

                  <button
                    type="button"
                    onClick={runDemoAudit}
                    disabled={loading}
                    className="rounded-lg border border-black/10 bg-white px-4 py-2 text-sm font-medium text-[#1C1917] transition-colors hover:bg-[#F5F3EE] disabled:opacity-50"
                  >
                    Try sample bill
                  </button>
                </div>
              </section>

              {error && (
                <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
                  {error}
                </div>
              )}

              {audit && (
                <div className="space-y-6">
                  <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                    <div className="rounded-xl border border-black/8 bg-white p-5">
                      <p className="text-xs text-[#78716C]">Supplier</p>
                      <p className="mt-1 text-base font-medium">{audit.vendor_name}</p>
                      <p className="mt-1 font-mono text-xs tabular-nums text-[#78716C]">
                        {audit.invoice_number || "Bill"} · {audit.invoice_date || "Recent"}
                      </p>
                    </div>

                    <div className="rounded-xl border border-black/8 bg-white p-5">
                      <p className="text-xs text-[#78716C]">Invoice total</p>
                      <p className="mt-1 font-mono text-2xl font-medium tabular-nums">
                        {formatINR(audit.total_amount)}
                      </p>
                      <p className="mt-1 text-xs text-[#78716C]">
                        {audit.items.length} line items normalized
                      </p>
                    </div>

                    <div className="rounded-xl border border-black/8 bg-white p-5">
                      <p className="text-xs text-[#78716C]">Price-creep alerts</p>
                      <p className="mt-1 font-mono text-2xl font-medium tabular-nums text-[#B83B24]">
                        {audit.flagged_items_count} flagged
                      </p>
                      <p className="mt-1 text-xs text-[#78716C]">Above outlet benchmark</p>
                    </div>

                    <div className="rounded-xl border border-black/8 bg-white p-5">
                      <p className="text-xs text-[#78716C]">Recoverable savings</p>
                      <p className="mt-1 font-mono text-2xl font-medium tabular-nums text-[#15803D]">
                        {formatINR(audit.total_estimated_savings)}
                      </p>
                      <p className="mt-1 text-xs text-[#78716C]">On this single invoice</p>
                    </div>
                  </section>

                  <div className="grid gap-6 lg:grid-cols-3">
                    <section className="overflow-hidden rounded-xl border border-black/8 bg-white lg:col-span-2">
                      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-black/8 px-5 py-4">
                        <h3 className="text-sm font-medium">Normalized SKU ledger</h3>
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => downloadAccountingExport("tally_xml")}
                            className="rounded-lg border border-black/10 px-2.5 py-1 text-xs font-medium text-[#57534E] transition-colors hover:bg-[#FAF9F6] hover:text-[#1C1917]"
                          >
                            Tally XML
                          </button>
                          <button
                            type="button"
                            onClick={() => downloadAccountingExport("zoho_csv")}
                            className="rounded-lg border border-black/10 px-2.5 py-1 text-xs font-medium text-[#57534E] transition-colors hover:bg-[#FAF9F6] hover:text-[#1C1917]"
                          >
                            Zoho CSV
                          </button>
                        </div>
                      </div>
                      <div className="overflow-x-auto">
                        <table className="w-full text-left text-sm">
                          <thead className="border-b border-black/8 bg-[#FAF9F6] text-xs font-medium text-[#57534E]">
                            <tr>
                              <th className="px-4 py-3">Item</th>
                              <th className="px-4 py-3 text-right">Base qty</th>
                              <th className="px-4 py-3 text-right">Billed rate</th>
                              <th className="px-4 py-3 text-right">Benchmark</th>
                              <th className="px-4 py-3 text-right">Variance</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-black/6">
                            {audit.items.map((item, idx) => (
                              <tr
                                key={`${item.raw_description}-${idx}`}
                                className={`transition-colors hover:bg-[#FAF9F6] ${
                                  item.flag === "overcharged"
                                    ? "border-l-2 border-l-[#B83B24]"
                                    : ""
                                }`}
                              >
                                <td className="px-4 py-3">
                                  <div className="font-medium text-[#1C1917]">
                                    {item.canonical_name}
                                  </div>
                                  <div className="text-xs text-[#78716C]">
                                    {item.raw_description} ({item.raw_qty} {item.raw_unit})
                                  </div>
                                </td>
                                <td className="px-4 py-3 text-right font-mono tabular-nums text-[#57534E]">
                                  {item.normalized_base_qty} {item.base_unit}
                                </td>
                                <td className="px-4 py-3 text-right font-mono font-medium tabular-nums">
                                  {formatINR(item.normalized_unit_price)}/{item.base_unit}
                                </td>
                                <td className="px-4 py-3 text-right font-mono tabular-nums text-[#57534E]">
                                  {item.benchmark_unit_price
                                    ? `${formatINR(item.benchmark_unit_price)}/${item.base_unit}`
                                    : "—"}
                                </td>
                                <td className="px-4 py-3 text-right font-mono text-xs tabular-nums">
                                  {item.flag === "overcharged" && (
                                    <span className="inline-flex rounded-md bg-red-50 px-2 py-0.5 font-medium text-[#B83B24]">
                                      +{item.price_creep_pct}%
                                    </span>
                                  )}
                                  {item.flag === "watch" && (
                                    <span className="inline-flex rounded-md bg-amber-50 px-2 py-0.5 font-medium text-[#B45309]">
                                      +{item.price_creep_pct}%
                                    </span>
                                  )}
                                  {item.flag === "ok" && (
                                    <span className="inline-flex rounded-md bg-emerald-50 px-2 py-0.5 font-medium text-[#15803D]">
                                      Fair
                                    </span>
                                  )}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </section>

                    <section className="flex flex-col rounded-xl border border-black/8 bg-white p-5">
                      <div className="flex items-center justify-between">
                        <h3 className="text-sm font-medium">Counter-offer draft</h3>
                        <div className="flex rounded-lg border border-black/8 bg-[#FAF9F6] p-0.5 text-xs">
                          <button
                            type="button"
                            onClick={() => switchChannel("whatsapp")}
                            className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                              channel === "whatsapp"
                                ? "bg-white text-[#1C1917] shadow-xs"
                                : "text-[#78716C]"
                            }`}
                          >
                            WhatsApp
                          </button>
                          <button
                            type="button"
                            onClick={() => switchChannel("email")}
                            className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                              channel === "email"
                                ? "bg-white text-[#1C1917] shadow-xs"
                                : "text-[#78716C]"
                            }`}
                          >
                            Email
                          </button>
                        </div>
                      </div>

                      <div className="mt-3 flex gap-2">
                        {(["polite", "firm", "urgent"] as ToneType[]).map((t) => (
                          <button
                            key={t}
                            type="button"
                            onClick={() => switchTone(t)}
                            className={`rounded-lg border px-2.5 py-1 text-xs font-medium capitalize transition-colors ${
                              tone === t
                                ? "border-[#B83B24] bg-[#FDF2F0] text-[#B83B24]"
                                : "border-black/8 text-[#57534E] hover:bg-[#FAF9F6]"
                            }`}
                          >
                            {t}
                          </button>
                        ))}
                      </div>

                      <textarea
                        value={draftText}
                        onChange={(e) => setDraftText(e.target.value)}
                        rows={10}
                        className="mt-3 w-full flex-1 rounded-lg border border-black/10 bg-[#FAF9F6] p-3 text-sm leading-relaxed text-[#1C1917] focus:border-[#B83B24] focus:outline-none"
                      />

                      <div className="mt-4 flex gap-2">
                        <button
                          type="button"
                          onClick={copyDraft}
                          className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-black/10 bg-white px-3 py-2 text-sm font-medium transition-colors hover:bg-[#FAF9F6]"
                        >
                          {copied ? (
                            <Check className="h-4 w-4 text-[#15803D]" strokeWidth={1.5} />
                          ) : (
                            <Copy className="h-4 w-4 text-[#78716C]" strokeWidth={1.5} />
                          )}
                          <span>{copied ? "Copied" : "Copy draft"}</span>
                        </button>
                        {channel === "whatsapp" && (
                          <a
                            href={whatsappUrl}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-[#1C1917] px-3 py-2 text-sm font-medium text-white transition-colors hover:bg-[#332E2A]"
                          >
                            <MessageSquare className="h-4 w-4" strokeWidth={1.5} />
                            <span>Open WhatsApp</span>
                          </a>
                        )}
                      </div>
                    </section>
                  </div>
                </div>
              )}
              {invoiceHistory.length > 0 && (
                <section className="overflow-hidden rounded-xl border border-black/8 bg-white">
                  <div className="border-b border-black/8 px-5 py-4">
                    <h3 className="text-sm font-medium">
                      Recent audited bills ({invoiceHistory.length})
                    </h3>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-black/8 bg-[#FAF9F6] text-xs font-medium text-[#57534E]">
                        <tr>
                          <th className="px-4 py-3">Supplier</th>
                          <th className="px-4 py-3">Bill number</th>
                          <th className="px-4 py-3">Date</th>
                          <th className="px-4 py-3 text-right">Total</th>
                          <th className="px-4 py-3 text-right">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-black/6">
                        {invoiceHistory.map((inv) => (
                          <tr key={inv.id} className="hover:bg-[#FAF9F6]">
                            <td className="px-4 py-3 font-medium">{inv.vendor_name}</td>
                            <td className="px-4 py-3 font-mono text-xs text-[#57534E]">
                              {inv.invoice_number || "—"}
                            </td>
                            <td className="px-4 py-3 font-mono text-xs tabular-nums text-[#78716C]">
                              {inv.invoice_date || "Recent"}
                            </td>
                            <td className="px-4 py-3 text-right font-mono tabular-nums">
                              {formatINR(inv.total_amount)}
                            </td>
                            <td className="px-4 py-3 text-right text-xs capitalize text-[#15803D]">
                              {inv.status}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}
            </div>
          )}

          {activeTab === "orders" && (
            <div className="grid gap-6 lg:grid-cols-3">
              <form
                onSubmit={handleCreatePO}
                className="space-y-4 rounded-xl border border-black/8 bg-white p-5"
              >
                <h2 className="text-sm font-medium">New purchase order</h2>
                <div>
                  <label className="block text-xs text-[#57534E]">Supplier</label>
                  <select
                    value={poVendorId}
                    onChange={(e) => setPoVendorId(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                  >
                    {vendors.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-[#57534E]">Ingredient</label>
                  <input
                    value={poItemName}
                    onChange={(e) => setPoItemName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                  />
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <div>
                    <label className="block text-xs text-[#57534E]">Qty</label>
                    <input
                      type="number"
                      value={poQty}
                      onChange={(e) => setPoQty(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 font-mono text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[#57534E]">Unit</label>
                    <input
                      value={poUnit}
                      onChange={(e) => setPoUnit(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[#57534E]">Target ₹</label>
                    <input
                      type="number"
                      value={poPrice}
                      onChange={(e) => setPoPrice(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 font-mono text-sm tabular-nums"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs text-[#57534E]">Delivery note</label>
                  <input
                    value={poNote}
                    onChange={(e) => setPoNote(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  className="w-full rounded-lg bg-[#B83B24] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#9E311D]"
                >
                  Create PO draft
                </button>
              </form>

              <section className="space-y-4 lg:col-span-2">
                <div className="rounded-xl border border-black/8 bg-white p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h2 className="text-sm font-medium">POS smart reorder</h2>
                      <p className="text-xs text-[#78716C]">
                        Suggested quantities from Petpooja dish sales minus current stock
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={syncPosRequisition}
                      className="rounded-lg border border-black/10 px-3 py-1.5 text-xs font-medium transition-colors hover:bg-[#FAF9F6]"
                    >
                      Sync POS sales
                    </button>
                  </div>
                  {posSuggestions.length > 0 && (
                    <div className="mt-4 divide-y divide-black/6 border-t border-black/6">
                      {posSuggestions.map((s) => (
                        <div
                          key={s.ingredient_name}
                          className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-xs"
                        >
                          <div>
                            <span className="font-medium text-[#1C1917]">{s.ingredient_name}</span>
                            <span className="ml-2 font-mono tabular-nums text-[#78716C]">
                              Used {s.consumed_qty} {s.unit} · On hand {s.stock_on_hand} {s.unit}
                            </span>
                          </div>
                          <div className="flex items-center gap-3">
                            <span className="font-mono font-medium tabular-nums text-[#B83B24]">
                              Order {s.suggested_order_qty} {s.unit}
                            </span>
                            <button
                              type="button"
                              onClick={() => {
                                setPoItemName(s.ingredient_name);
                                setPoQty(String(s.suggested_order_qty));
                                setPoUnit(s.unit);
                                setPoPrice(String(s.estimated_unit_price));
                              }}
                              className="rounded-md border border-black/10 px-2 py-1 font-medium hover:bg-[#FAF9F6]"
                            >
                              Fill PO
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <h2 className="text-sm font-medium">Active orders ({orders.length})</h2>
                {orders.length === 0 ? (
                  <div className="rounded-xl border border-dashed border-black/12 bg-white p-8 text-center text-sm text-[#78716C]">
                    No purchase orders yet. Create one to generate a WhatsApp dispatch
                  </div>
                ) : (
                  orders.map((po) => (
                    <div
                      key={po.id}
                      className="space-y-3 rounded-xl border border-black/8 bg-white p-5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <p className="font-medium">{po.vendor_name}</p>
                          <p className="font-mono text-xs tabular-nums text-[#78716C]">
                            {formatINR(po.total_estimated)} · {po.status}
                          </p>
                        </div>
                        <div className="flex flex-wrap gap-2">
                          {po.status === "draft" && (
                            <button
                              type="button"
                              onClick={() => updatePOStatus(po.id, "sent")}
                              className="rounded-lg border border-black/10 px-3 py-1 text-xs font-medium hover:bg-[#FAF9F6]"
                            >
                              Mark sent
                            </button>
                          )}
                          {po.status === "sent" && (
                            <button
                              type="button"
                              onClick={() => updatePOStatus(po.id, "confirmed")}
                              className="rounded-lg border border-black/10 px-3 py-1 text-xs font-medium hover:bg-[#FAF9F6]"
                            >
                              Mark confirmed
                            </button>
                          )}
                          {po.status === "confirmed" && (
                            <button
                              type="button"
                              onClick={() => updatePOStatus(po.id, "received")}
                              className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-[#15803D]"
                            >
                              Mark received
                            </button>
                          )}
                          {po.dispatch_message && (
                            <a
                              href={`https://wa.me/${(po.vendor_whatsapp || "").replace(
                                /\D/g,
                                ""
                              )}?text=${encodeURIComponent(po.dispatch_message)}`}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 rounded-lg bg-[#1C1917] px-3 py-1 text-xs font-medium text-white"
                            >
                              <Send className="h-3 w-3" strokeWidth={1.5} />
                              <span>WhatsApp</span>
                            </a>
                          )}
                        </div>
                      </div>
                      {po.dispatch_message && (
                        <pre className="whitespace-pre-wrap rounded-lg bg-[#FAF9F6] p-3 font-sans text-xs text-[#57534E]">
                          {po.dispatch_message}
                        </pre>
                      )}
                    </div>
                  ))
                )}
              </section>
            </div>
          )}

          {activeTab === "vendors" && (
            <div className="grid gap-6 lg:grid-cols-3">
              <form
                onSubmit={handleCreateVendor}
                className="space-y-4 rounded-xl border border-black/8 bg-white p-5"
              >
                <h2 className="text-sm font-medium">Add approved supplier</h2>
                <div>
                  <label className="block text-xs text-[#57534E]">Business name</label>
                  <input
                    value={vendorNameInput}
                    onChange={(e) => setVendorNameInput(e.target.value)}
                    placeholder="Sharma Packaging Works"
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs text-[#57534E]">WhatsApp number</label>
                  <input
                    value={vendorWaInput}
                    onChange={(e) => setVendorWaInput(e.target.value)}
                    placeholder="+91 98765 43210"
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  className="w-full rounded-lg bg-[#B83B24] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#9E311D]"
                >
                  Save supplier
                </button>
              </form>

              <section className="overflow-hidden rounded-xl border border-black/8 bg-white lg:col-span-2">
                <div className="border-b border-black/8 px-5 py-4">
                  <h2 className="text-sm font-medium">Supplier scorecard</h2>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-black/8 bg-[#FAF9F6] text-xs font-medium text-[#57534E]">
                      <tr>
                        <th className="px-4 py-3">Supplier</th>
                        <th className="px-4 py-3 text-right">Reliability</th>
                        <th className="px-4 py-3 text-right">Price variance</th>
                        <th className="px-4 py-3 text-right">Credit terms</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-black/6">
                      {vendors.map((v) => (
                        <tr key={v.id} className="hover:bg-[#FAF9F6]">
                          <td className="px-4 py-3">
                            <div className="font-medium">{v.name}</div>
                            <div className="font-mono text-xs text-[#78716C]">
                              {v.whatsapp_number || v.phone || "No phone"} ·{" "}
                              {v.gstin ? `GSTIN ${v.gstin}` : "Unregistered"}
                            </div>
                          </td>
                          <td className="px-4 py-3 text-right font-mono tabular-nums">
                            {v.reliability_score.toFixed(1)} / 5.0
                          </td>
                          <td className="px-4 py-3 text-right font-mono text-xs tabular-nums">
                            <span
                              className={`inline-flex rounded-md px-2 py-0.5 font-medium ${
                                v.avg_price_variance_pct > 5
                                  ? "bg-red-50 text-[#B83B24]"
                                  : "bg-emerald-50 text-[#15803D]"
                              }`}
                            >
                              +{v.avg_price_variance_pct.toFixed(1)}%
                            </span>
                          </td>
                          <td className="px-4 py-3 text-right font-mono text-xs tabular-nums text-[#57534E]">
                            {v.payment_terms_days > 0 ? `${v.payment_terms_days} days` : "COD"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </div>
          )}

          {activeTab === "matching" && (
            <div className="space-y-6">
              <section className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-black/8 bg-white p-6">
                <div>
                  <h2 className="text-base font-medium">3-way PO-to-invoice matching</h2>
                  <p className="mt-1 text-sm text-[#57534E]">
                    Verify purchase order, kitchen received weight, and vendor bill before payment
                  </p>
                </div>
                <button
                  type="button"
                  onClick={runSampleThreeWayMatch}
                  className="rounded-lg bg-[#B83B24] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#9E311D]"
                >
                  Run sample 3-way match
                </button>
              </section>

              {matchResult && (
                <div className="space-y-4">
                  <div className="grid gap-4 sm:grid-cols-3">
                    <div className="rounded-xl border border-black/8 bg-white p-5">
                      <p className="text-xs text-[#78716C]">Invoiced total</p>
                      <p className="mt-1 font-mono text-2xl font-medium tabular-nums">
                        {formatINR(matchResult.total_invoiced_amount)}
                      </p>
                    </div>
                    <div className="rounded-xl border border-black/8 bg-white p-5">
                      <p className="text-xs text-[#78716C]">Recommended payable</p>
                      <p className="mt-1 font-mono text-2xl font-medium tabular-nums text-[#15803D]">
                        {formatINR(matchResult.payable_recommended)}
                      </p>
                    </div>
                    <div className="rounded-xl border border-black/8 bg-white p-5">
                      <p className="text-xs text-[#78716C]">Disputed overcharge</p>
                      <p className="mt-1 font-mono text-2xl font-medium tabular-nums text-[#B83B24]">
                        {formatINR(matchResult.total_disputed_amount)}
                      </p>
                    </div>
                  </div>

                  <div className="overflow-hidden rounded-xl border border-black/8 bg-white">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-black/8 bg-[#FAF9F6] text-xs font-medium text-[#57534E]">
                        <tr>
                          <th className="px-4 py-3">Ingredient</th>
                          <th className="px-4 py-3 text-right">PO / Received</th>
                          <th className="px-4 py-3 text-right">Invoiced</th>
                          <th className="px-4 py-3 text-right">Overcharge</th>
                          <th className="px-4 py-3 text-right">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-black/6">
                        {matchResult.lines.map((l) => (
                          <tr
                            key={l.ingredient_name}
                            className={
                              l.status !== "matched" ? "border-l-2 border-l-[#B83B24]" : ""
                            }
                          >
                            <td className="px-4 py-3">
                              <div className="font-medium">{l.ingredient_name}</div>
                              <div className="text-xs text-[#78716C]">{l.note}</div>
                            </td>
                            <td className="px-4 py-3 text-right font-mono tabular-nums">
                              {formatINR(l.po_amount)} / {formatINR(l.received_amount)}
                            </td>
                            <td className="px-4 py-3 text-right font-mono tabular-nums">
                              {formatINR(l.invoiced_amount)}
                            </td>
                            <td className="px-4 py-3 text-right font-mono font-medium tabular-nums text-[#B83B24]">
                              {formatINR(l.overcharge_amount)}
                            </td>
                            <td className="px-4 py-3 text-right text-xs">
                              <span
                                className={`inline-flex rounded-md px-2 py-0.5 font-medium capitalize ${
                                  l.status === "matched"
                                    ? "bg-emerald-50 text-[#15803D]"
                                    : "bg-red-50 text-[#B83B24]"
                                }`}
                              >
                                {l.status.replace("_", " ")}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === "recipes" && (
            <div className="grid gap-6 md:grid-cols-2">
              {recipes.map((r) => (
                <div
                  key={r.id}
                  className="space-y-4 rounded-xl border border-black/8 bg-white p-5"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="text-base font-medium">{r.dish_name}</h3>
                      <p className="mt-0.5 font-mono text-xs tabular-nums text-[#78716C]">
                        {r.category} · Menu {formatINR(r.selling_price)}
                      </p>
                    </div>
                    <span
                      className={`rounded-md px-2.5 py-1 font-mono text-xs font-medium tabular-nums ${
                        r.margin_alert
                          ? "bg-red-50 text-[#B83B24]"
                          : "bg-emerald-50 text-[#15803D]"
                      }`}
                    >
                      {r.actual_food_cost_pct}% vs {r.target_food_cost_pct}% target
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-3 rounded-lg bg-[#FAF9F6] p-3 text-sm">
                    <div>
                      <p className="text-xs text-[#78716C]">Ingredient cost</p>
                      <p className="font-mono font-medium tabular-nums">
                        {formatINR(r.total_ingredient_cost)}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-[#78716C]">Gross margin</p>
                      <p className="font-mono font-medium tabular-nums text-[#15803D]">
                        {formatINR(r.gross_margin_inr)}
                      </p>
                    </div>
                  </div>

                  <ul className="divide-y divide-black/6 text-xs">
                    {r.ingredients.map((ing) => (
                      <li
                        key={ing.ingredient_name}
                        className="flex items-center justify-between py-2"
                      >
                        <span className="text-[#57534E]">
                          {ing.ingredient_name} ({ing.qty_per_dish} {ing.unit})
                        </span>
                        <span className="font-mono font-medium tabular-nums">
                          {formatINR(ing.line_cost)}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}

          {activeTab === "gpo" && (
            <div className="grid gap-6 md:grid-cols-3">
              {gpoPools.map((pool) => {
                const pct = Math.min(
                  100,
                  Math.round((pool.committed_qty / pool.target_bulk_qty) * 100)
                );
                return (
                  <div
                    key={pool.id}
                    className="flex flex-col justify-between space-y-4 rounded-xl border border-black/8 bg-white p-5"
                  >
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-[#78716C]">{pool.neighborhood}</span>
                        <span className="rounded-md bg-emerald-50 px-2 py-0.5 font-mono font-medium tabular-nums text-[#15803D]">
                          -{pool.discount_pct}%
                        </span>
                      </div>
                      <h3 className="text-base font-medium">{pool.ingredient_name}</h3>
                      <div className="flex items-baseline gap-2 font-mono tabular-nums">
                        <span className="text-xl font-medium text-[#B83B24]">
                          {formatINR(pool.pooled_unit_price)}/{pool.unit}
                        </span>
                        <span className="text-xs text-[#78716C] line-through">
                          {formatINR(pool.market_unit_price)}/{pool.unit}
                        </span>
                      </div>
                    </div>

                    <div className="space-y-1.5">
                      <div className="flex justify-between font-mono text-xs tabular-nums text-[#57534E]">
                        <span>
                          {pool.committed_qty} / {pool.target_bulk_qty} {pool.unit}
                        </span>
                        <span>{pool.participating_outlets} outlets</span>
                      </div>
                      <div className="h-1.5 overflow-hidden rounded-full bg-black/8">
                        <div
                          className="h-full rounded-full bg-[#B83B24]"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>

                    {pool.status === "open" ? (
                      <div className="flex gap-2">
                        <input
                          type="number"
                          value={gpoJoinQty[pool.id] ?? "25"}
                          onChange={(e) =>
                            setGpoJoinQty((prev) => ({ ...prev, [pool.id]: e.target.value }))
                          }
                          className="w-20 rounded-lg border border-black/10 bg-[#FAF9F6] px-2.5 py-1.5 font-mono text-sm tabular-nums"
                        />
                        <button
                          type="button"
                          onClick={() => handleJoinGpo(pool.id)}
                          className="flex-1 rounded-lg bg-[#B83B24] px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-[#9E311D]"
                        >
                          Commit {pool.unit}
                        </button>
                      </div>
                    ) : (
                      <div className="rounded-lg bg-[#FAF9F6] py-2 text-center text-xs font-medium capitalize text-[#78716C]">
                        Pool {pool.status}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {activeTab === "expiry" && (
            <div className="grid gap-6 lg:grid-cols-3">
              <form
                onSubmit={handleAddBatch}
                className="space-y-4 rounded-xl border border-black/8 bg-white p-5"
              >
                <h2 className="text-sm font-medium">Log perishable stock batch</h2>
                <div>
                  <label className="block text-xs text-[#57534E]">Ingredient</label>
                  <input
                    value={batchIng}
                    onChange={(e) => setBatchIng(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs text-[#57534E]">Qty (kg)</label>
                    <input
                      type="number"
                      value={batchQty}
                      onChange={(e) => setBatchQty(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 font-mono text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[#57534E]">Days left</label>
                    <input
                      type="number"
                      value={batchDays}
                      onChange={(e) => setBatchDays(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 font-mono text-sm tabular-nums"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  className="w-full rounded-lg bg-[#B83B24] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#9E311D]"
                >
                  Add batch
                </button>
              </form>

              <section className="overflow-hidden rounded-xl border border-black/8 bg-white lg:col-span-2">
                <div className="border-b border-black/8 px-5 py-4">
                  <h2 className="text-sm font-medium">Shelf-life & expiry queue</h2>
                </div>
                <div className="divide-y divide-black/6">
                  {expiryAlerts.map((a) => (
                    <div
                      key={a.id}
                      className={`flex flex-wrap items-center justify-between gap-4 px-5 py-4 ${
                        a.severity === "critical" ? "border-l-2 border-l-[#B83B24]" : ""
                      }`}
                    >
                      <div className="space-y-0.5">
                        <div className="flex items-center gap-2">
                          <span className="font-medium">{a.ingredient_name}</span>
                          <span className="font-mono text-xs tabular-nums text-[#78716C]">
                            {a.qty_remaining} {a.unit}
                          </span>
                        </div>
                        <p className="text-xs text-[#57534E]">{a.recommendation}</p>
                      </div>
                      <span
                        className={`rounded-md px-2.5 py-1 font-mono text-xs font-medium tabular-nums ${
                          a.severity === "critical"
                            ? "bg-red-50 text-[#B83B24]"
                            : a.severity === "use_soon"
                              ? "bg-amber-50 text-[#B45309]"
                              : "bg-emerald-50 text-[#15803D]"
                        }`}
                      >
                        {a.days_until_expiry}d left
                      </span>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}

          {activeTab === "waste" && (
            <div className="grid gap-6 lg:grid-cols-3">
              <form
                onSubmit={handleLogWaste}
                className="space-y-4 rounded-xl border border-black/8 bg-white p-5"
              >
                <h2 className="text-sm font-medium">Log kitchen waste</h2>
                <div>
                  <label className="block text-xs text-[#57534E]">Ingredient</label>
                  <input
                    value={wasteIng}
                    onChange={(e) => setWasteIng(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs text-[#57534E]">Wasted qty (kg)</label>
                  <input
                    type="number"
                    step="0.5"
                    value={wasteQty}
                    onChange={(e) => setWasteQty(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 font-mono text-sm tabular-nums"
                  />
                </div>
                <button
                  type="submit"
                  className="w-full rounded-lg bg-[#B83B24] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#9E311D]"
                >
                  Log waste
                </button>
              </form>

              <section className="overflow-hidden rounded-xl border border-black/8 bg-white lg:col-span-2">
                <div className="border-b border-black/8 px-5 py-4">
                  <h2 className="text-sm font-medium">30-day waste-to-order correlation</h2>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-black/8 bg-[#FAF9F6] text-xs font-medium text-[#57534E]">
                      <tr>
                        <th className="px-4 py-3">Ingredient</th>
                        <th className="px-4 py-3 text-right">Bought / Wasted</th>
                        <th className="px-4 py-3 text-right">Waste %</th>
                        <th className="px-4 py-3 text-right">Est. loss</th>
                        <th className="px-4 py-3 text-right">Suggested PO cut</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-black/6">
                      {wasteItems.map((w) => (
                        <tr key={w.ingredient_name}>
                          <td className="px-4 py-3 font-medium">{w.ingredient_name}</td>
                          <td className="px-4 py-3 text-right font-mono tabular-nums text-[#57534E]">
                            {w.purchased_qty_30d} / {w.wasted_qty_30d} {w.unit}
                          </td>
                          <td className="px-4 py-3 text-right font-mono tabular-nums">
                            {w.waste_pct}%
                          </td>
                          <td className="px-4 py-3 text-right font-mono font-medium tabular-nums text-[#B83B24]">
                            {formatINR(w.estimated_loss_inr)}
                          </td>
                          <td className="px-4 py-3 text-right font-mono text-xs tabular-nums">
                            {w.recommended_order_cut_pct > 0
                              ? `-${w.recommended_order_cut_pct}% next PO`
                              : "Optimal"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </div>
          )}

          {activeTab === "forecast" && (
            <div className="grid gap-6 md:grid-cols-3">
              {forecasts.map((f) => (
                <div
                  key={f.ingredient_name}
                  className="flex flex-col justify-between space-y-4 rounded-xl border border-black/8 bg-white p-5"
                >
                  <div className="space-y-1">
                    <div className="flex items-center justify-between">
                      <h3 className="text-base font-medium">{f.ingredient_name}</h3>
                      <span
                        className={`rounded-md px-2 py-0.5 text-xs font-medium ${
                          f.action === "stock_up"
                            ? "bg-red-50 text-[#B83B24]"
                            : f.action === "lock_rate"
                              ? "bg-amber-50 text-[#B45309]"
                              : "bg-emerald-50 text-[#15803D]"
                        }`}
                      >
                        {f.action.replace("_", " ")}
                      </span>
                    </div>
                    <div className="flex items-baseline gap-2 font-mono tabular-nums">
                      <span className="text-xl font-medium">
                        {formatINR(f.current_price)}/{f.unit}
                      </span>
                      <span
                        className={`text-xs ${
                          f.expected_change_pct > 0 ? "text-[#B83B24]" : "text-[#15803D]"
                        }`}
                      >
                        {f.expected_change_pct > 0 ? "+" : ""}
                        {f.expected_change_pct}% next mo
                      </span>
                    </div>
                  </div>

                  <ForecastChart series={f.series} />

                  <p className="text-xs leading-relaxed text-[#57534E]">{f.rationale}</p>
                </div>
              ))}
            </div>
          )}

          {activeTab === "voice" && (
            <div className="grid gap-6 lg:grid-cols-3">
              <div className="space-y-4 rounded-xl border border-black/8 bg-white p-5">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-medium">Negotiation call setup</h2>
                  <span
                    className={`rounded-md px-2 py-0.5 font-mono text-xs font-medium ${
                      callState === "live"
                        ? "bg-emerald-50 text-[#15803D]"
                        : callState === "connecting"
                          ? "bg-amber-50 text-[#B45309]"
                          : "bg-[#FAF9F6] text-[#78716C]"
                    }`}
                  >
                    {callState === "live"
                      ? "Live"
                      : callState === "connecting"
                        ? "Connecting"
                        : "Idle"}
                  </span>
                </div>

                <div>
                  <label className="block text-xs text-[#57534E]">Supplier</label>
                  <input
                    value={voiceVendor}
                    onChange={(e) => setVoiceVendor(e.target.value)}
                    disabled={callState !== "idle"}
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                  />
                </div>

                <div className="grid grid-cols-3 gap-2">
                  <div className="col-span-2">
                    <label className="block text-xs text-[#57534E]">Item</label>
                    <input
                      value={voiceItem}
                      onChange={(e) => setVoiceItem(e.target.value)}
                      disabled={callState !== "idle"}
                      className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[#57534E]">Qty ({voiceUnit})</label>
                    <input
                      type="number"
                      value={voiceQty}
                      onChange={(e) => setVoiceQty(e.target.value)}
                      disabled={callState !== "idle"}
                      className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 font-mono text-sm tabular-nums"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs text-[#57534E]">Target ₹/{voiceUnit}</label>
                    <input
                      type="number"
                      value={voiceTarget}
                      onChange={(e) => setVoiceTarget(e.target.value)}
                      disabled={callState !== "idle"}
                      className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 font-mono text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[#57534E]">Walk-away ₹</label>
                    <input
                      type="number"
                      value={voiceWalkAway}
                      onChange={(e) => setVoiceWalkAway(e.target.value)}
                      disabled={callState !== "idle"}
                      className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 font-mono text-sm tabular-nums"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs text-[#57534E]">Language</label>
                  <select
                    value={voiceLang}
                    onChange={(e) =>
                      setVoiceLang(e.target.value as "Hinglish" | "Hindi" | "English")
                    }
                    disabled={callState !== "idle"}
                    className="mt-1 w-full rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm"
                  >
                    <option value="Hinglish">Hinglish</option>
                    <option value="Hindi">Hindi</option>
                    <option value="English">English</option>
                  </select>
                </div>

                {voiceError && (
                  <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
                    {voiceError}
                  </div>
                )}

                {callState === "idle" ? (
                  <button
                    type="button"
                    onClick={startVoiceCall}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[#B83B24] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#9E311D]"
                  >
                    <Mic className="h-4 w-4" strokeWidth={1.5} />
                    <span>Start live call</span>
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={stopVoiceCall}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[#1C1917] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[#332E2A]"
                  >
                    <PhoneOff className="h-4 w-4" strokeWidth={1.5} />
                    <span>End call</span>
                  </button>
                )}
              </div>

              <section className="flex flex-col justify-between space-y-4 rounded-xl border border-black/8 bg-white p-5 lg:col-span-2">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-black/8 pb-3">
                  <div>
                    <h3 className="text-sm font-medium">Live call transcript (Gemini 4 Live)</h3>
                    <p className="text-xs text-[#78716C]">
                      Speak into your mic as the supplier, or type a reply below
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={handleExtractVoiceQuote}
                    disabled={transcript.length === 0}
                    className="rounded-lg border border-black/10 px-3 py-1.5 text-xs font-medium transition-colors hover:bg-[#FAF9F6] disabled:opacity-40"
                  >
                    Extract quote
                  </button>
                </div>

                <div className="min-h-[240px] max-h-[360px] space-y-3 overflow-y-auto rounded-lg bg-[#FAF9F6] p-4 text-sm">
                  {transcript.length === 0 ? (
                    <p className="text-xs text-[#78716C]">
                      Click Start live call. Mandi will greet {voiceVendor}, disclose it is an AI
                      purchasing assistant, and negotiate toward ₹{voiceTarget}/{voiceUnit}.
                    </p>
                  ) : (
                    transcript.map((entry, idx) => (
                      <div
                        key={idx}
                        className={`flex flex-col ${
                          entry.speaker === "mandi" ? "items-start" : "items-end"
                        }`}
                      >
                        <span className="mb-0.5 text-[11px] font-medium text-[#78716C]">
                          {entry.speaker === "mandi" ? "Mandi" : "Supplier (you)"}
                        </span>
                        <div
                          className={`max-w-[85%] rounded-lg px-3 py-2 text-xs leading-relaxed ${
                            entry.speaker === "mandi"
                              ? "border border-black/8 bg-white text-[#1C1917]"
                              : "bg-[#1C1917] text-white"
                          }`}
                        >
                          {entry.text}
                        </div>
                      </div>
                    ))
                  )}
                </div>

                <form onSubmit={sendVoiceTextTurn} className="flex gap-2">
                  <input
                    value={voiceTextInput}
                    onChange={(e) => setVoiceTextInput(e.target.value)}
                    placeholder="Type supplier reply (e.g. Best rate is ₹530/kg, delivery 8 AM)"
                    disabled={callState !== "live"}
                    className="flex-1 rounded-lg border border-black/10 bg-[#FAF9F6] px-3 py-2 text-sm disabled:opacity-50"
                  />
                  <button
                    type="submit"
                    disabled={callState !== "live"}
                    className="rounded-lg border border-black/10 px-4 py-2 text-sm font-medium hover:bg-[#FAF9F6] disabled:opacity-50"
                  >
                    Send
                  </button>
                </form>

                {extractedQuote && (
                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-[#15803D]">
                    <span>{extractedQuote.summary}</span>
                    {extractedQuote.quoted_unit_price !== null && (
                      <button
                        type="button"
                        onClick={() => {
                          setPoItemName(voiceItem);
                          setPoQty(voiceQty);
                          setPoUnit(voiceUnit);
                          setPoPrice(String(extractedQuote.quoted_unit_price));
                          setActiveTab("orders");
                        }}
                        className="rounded-md bg-[#15803D] px-3 py-1 font-medium text-white"
                      >
                        Fill PO
                      </button>
                    )}
                  </div>
                )}
              </section>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
