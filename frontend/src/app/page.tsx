"use client";

import { useEffect, useState } from "react";

type BaseUnit = "kg" | "L" | "pcs";
type FlagType = "ok" | "watch" | "overcharged";
type ToneType = "polite" | "firm" | "urgent";
type TabType = "audit" | "orders" | "vendors";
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

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function formatINR(value: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(value);
}

export default function Home() {
  const [activeTab, setActiveTab] = useState<TabType>("audit");

  // Audit state
  const [audit, setAudit] = useState<InvoiceAuditResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tone, setTone] = useState<ToneType>("polite");
  const [channel, setChannel] = useState<"whatsapp" | "email">("whatsapp");
  const [draftText, setDraftText] = useState("");
  const [copied, setCopied] = useState(false);

  // Vendors & POs state
  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [orders, setOrders] = useState<PurchaseOrder[]>([]);
  const [poVendorId, setPoVendorId] = useState("");
  const [poItemName, setPoItemName] = useState("Amul Butter");
  const [poQty, setPoQty] = useState("10");
  const [poUnit, setPoUnit] = useState("kg");
  const [poPrice, setPoPrice] = useState("520");
  const [poNote, setPoNote] = useState("Deliver before 9 AM");
  const [vendorNameInput, setVendorNameInput] = useState("");
  const [vendorWaInput, setVendorWaInput] = useState("");

  async function loadProcurementData() {
    try {
      const [vRes, poRes] = await Promise.all([
        fetch(`${API_BASE}/api/v1/vendors`),
        fetch(`${API_BASE}/api/v1/purchase-orders`),
      ]);
      if (vRes.ok) {
        const vData: Vendor[] = await vRes.json();
        setVendors(vData);
        if (!poVendorId && vData.length > 0) setPoVendorId(vData[0].id);
      }
      if (poRes.ok) {
        setOrders(await poRes.json());
      }
    } catch {
      // Backend might not be running during static render
    }
  }

  useEffect(() => {
    loadProcurementData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function runDemoAudit() {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/invoices/audit/demo`, { method: "POST" });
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
    } catch {
      // Keep current draft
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
      headers: { "Content-Type": "application/json" },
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
      headers: { "Content-Type": "application/json" },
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
      headers: { "Content-Type": "application/json" },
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

  const whatsappUrl = audit
    ? `https://wa.me/${(audit.vendor_phone || "").replace(/\D/g, "")}?text=${encodeURIComponent(
        draftText
      )}`
    : "#";

  return (
    <div className="min-h-screen bg-[#FAF7F2] text-[#1F1A17]">
      <header className="border-b border-[#E7DFD3] bg-[#FFFDF9]">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#C84B31] text-sm font-bold text-white">
              M
            </span>
            <div>
              <h1 className="text-lg font-semibold tracking-tight">MANDI</h1>
              <p className="text-xs text-[#6E6259]">AI Purchasing Manager · Phase 1 MVP</p>
            </div>
          </div>

          <nav className="flex rounded-xl border border-[#E7DFD3] bg-[#F5EFE6] p-1 text-sm">
            {(
              [
                ["audit", "Invoice Audit"],
                ["orders", "Purchase Orders"],
                ["vendors", "Suppliers & Scorecard"],
              ] as [TabType, string][]
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setActiveTab(key)}
                className={`rounded-lg px-3.5 py-1.5 font-medium transition ${
                  activeTab === key
                    ? "bg-white text-[#1F1A17] shadow-xs"
                    : "text-[#6E6259] hover:text-[#1F1A17]"
                }`}
              >
                {label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-8 px-6 py-8">
        {activeTab === "audit" && (
          <>
            <section className="rounded-2xl border border-[#E7DFD3] bg-[#FFFDF9] p-6 shadow-xs">
              <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
                <div className="max-w-xl space-y-2">
                  <h2 className="text-2xl font-semibold tracking-tight">
                    Spot vendor price creep in 30 seconds
                  </h2>
                  <p className="text-sm leading-relaxed text-[#5A4E45]">
                    Upload a vendor bill (photo or PDF). MANDI normalizes local units like{" "}
                    <span className="font-medium text-[#1F1A17]">peti, bori, and tin</span> into
                    base rates (₹/kg, ₹/L), benchmarks against market prices, and drafts a 1-tap
                    WhatsApp counter-offer.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <label className="cursor-pointer rounded-xl bg-[#C84B31] px-4 py-2.5 text-sm font-medium text-white transition hover:bg-[#AE3E26]">
                    {loading ? "Analyzing..." : "Upload Invoice (Photo / PDF)"}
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
                    className="rounded-xl border border-[#D8CEC0] bg-white px-4 py-2.5 text-sm font-medium text-[#1F1A17] transition hover:bg-[#F5EFE6] disabled:opacity-50"
                  >
                    Try Sample Supplier Bill
                  </button>
                </div>
              </div>

              {error && (
                <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
                  {error}
                </div>
              )}
            </section>

            {audit && (
              <div className="space-y-6">
                <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-xl border border-[#E7DFD3] bg-[#FFFDF9] p-4">
                    <p className="text-xs font-medium uppercase tracking-wider text-[#6E6259]">
                      Supplier
                    </p>
                    <p className="mt-1 text-base font-semibold">{audit.vendor_name}</p>
                    <p className="mt-0.5 text-xs text-[#6E6259]">
                      {audit.invoice_number || "Bill"} · {audit.invoice_date || "Recent"}
                    </p>
                  </div>

                  <div className="rounded-xl border border-[#E7DFD3] bg-[#FFFDF9] p-4">
                    <p className="text-xs font-medium uppercase tracking-wider text-[#6E6259]">
                      Invoice Total
                    </p>
                    <p className="mt-1 text-2xl font-semibold">{formatINR(audit.total_amount)}</p>
                    <p className="mt-0.5 text-xs text-[#6E6259]">
                      {audit.items.length} line items parsed
                    </p>
                  </div>

                  <div className="rounded-xl border border-[#E7DFD3] bg-[#FFFDF9] p-4">
                    <p className="text-xs font-medium uppercase tracking-wider text-[#6E6259]">
                      Price-Creep Alerts
                    </p>
                    <p className="mt-1 text-2xl font-semibold text-[#C84B31]">
                      {audit.flagged_items_count} flagged
                    </p>
                    <p className="mt-0.5 text-xs text-[#6E6259]">Above regional/past benchmark</p>
                  </div>

                  <div className="rounded-xl border border-[#D4E4D4] bg-[#F2F8F2] p-4">
                    <p className="text-xs font-medium uppercase tracking-wider text-[#2E5E2E]">
                      Recoverable Savings
                    </p>
                    <p className="mt-1 text-2xl font-semibold text-[#1E4620]">
                      {formatINR(audit.total_estimated_savings)}
                    </p>
                    <p className="mt-0.5 text-xs text-[#3B6E3B]">On this single invoice</p>
                  </div>
                </section>

                <div className="grid gap-6 lg:grid-cols-3">
                  <section className="overflow-hidden rounded-2xl border border-[#E7DFD3] bg-[#FFFDF9] lg:col-span-2">
                    <div className="border-b border-[#E7DFD3] px-5 py-4">
                      <h3 className="text-base font-semibold">SKU & Unit Normalization Audit</h3>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-sm">
                        <thead className="bg-[#F5EFE6] text-xs uppercase tracking-wider text-[#5A4E45]">
                          <tr>
                            <th className="px-4 py-3">Item (Raw → Canonical)</th>
                            <th className="px-4 py-3">Normalized Qty</th>
                            <th className="px-4 py-3">Billed Rate</th>
                            <th className="px-4 py-3">Benchmark</th>
                            <th className="px-4 py-3">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#EFE8DC]">
                          {audit.items.map((item, idx) => (
                            <tr
                              key={`${item.raw_description}-${idx}`}
                              className="hover:bg-[#FAF7F2]"
                            >
                              <td className="px-4 py-3">
                                <div className="font-medium text-[#1F1A17]">
                                  {item.canonical_name}
                                </div>
                                <div className="text-xs text-[#6E6259]">
                                  {item.raw_description} ({item.raw_qty} {item.raw_unit})
                                </div>
                              </td>
                              <td className="px-4 py-3 text-[#3D352E]">
                                {item.normalized_base_qty} {item.base_unit}
                              </td>
                              <td className="px-4 py-3 font-medium">
                                {formatINR(item.normalized_unit_price)}/{item.base_unit}
                              </td>
                              <td className="px-4 py-3 text-[#5A4E45]">
                                {item.benchmark_unit_price
                                  ? `${formatINR(item.benchmark_unit_price)}/${item.base_unit}`
                                  : "—"}
                              </td>
                              <td className="px-4 py-3">
                                {item.flag === "overcharged" && (
                                  <span className="inline-flex rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-medium text-red-800">
                                    +{item.price_creep_pct}% Over
                                  </span>
                                )}
                                {item.flag === "watch" && (
                                  <span className="inline-flex rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-800">
                                    +{item.price_creep_pct}% Watch
                                  </span>
                                )}
                                {item.flag === "ok" && (
                                  <span className="inline-flex rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-800">
                                    Fair Rate
                                  </span>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </section>

                  <section className="flex flex-col rounded-2xl border border-[#E7DFD3] bg-[#FFFDF9] p-5">
                    <div className="flex items-center justify-between">
                      <h3 className="text-base font-semibold">1-Tap Counter-Offer</h3>
                      <div className="flex rounded-lg border border-[#E7DFD3] bg-[#F5EFE6] p-0.5 text-xs">
                        <button
                          type="button"
                          onClick={() => switchChannel("whatsapp")}
                          className={`rounded-md px-2.5 py-1 font-medium ${
                            channel === "whatsapp" ? "bg-white shadow-xs" : "text-[#6E6259]"
                          }`}
                        >
                          WhatsApp
                        </button>
                        <button
                          type="button"
                          onClick={() => switchChannel("email")}
                          className={`rounded-md px-2.5 py-1 font-medium ${
                            channel === "email" ? "bg-white shadow-xs" : "text-[#6E6259]"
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
                          className={`rounded-lg border px-2.5 py-1 text-xs font-medium capitalize transition ${
                            tone === t
                              ? "border-[#C84B31] bg-[#FDF1EE] text-[#C84B31]"
                              : "border-[#E7DFD3] text-[#5A4E45] hover:bg-[#F5EFE6]"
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
                      className="mt-3 w-full flex-1 rounded-xl border border-[#E7DFD3] bg-[#FAF7F2] p-3 text-sm leading-relaxed text-[#1F1A17] focus:border-[#C84B31] focus:outline-none"
                    />

                    <div className="mt-4 flex gap-2">
                      <button
                        type="button"
                        onClick={copyDraft}
                        className="flex-1 rounded-xl border border-[#D8CEC0] bg-white px-3 py-2 text-sm font-medium transition hover:bg-[#F5EFE6]"
                      >
                        {copied ? "Copied!" : "Copy Draft"}
                      </button>
                      {channel === "whatsapp" && (
                        <a
                          href={whatsappUrl}
                          target="_blank"
                          rel="noreferrer"
                          className="flex-1 rounded-xl bg-[#25D366] px-3 py-2 text-center text-sm font-medium text-white transition hover:bg-[#1FB858]"
                        >
                          Open WhatsApp
                        </a>
                      )}
                    </div>
                  </section>
                </div>
              </div>
            )}
          </>
        )}

        {activeTab === "orders" && (
          <div className="grid gap-6 lg:grid-cols-3">
            <form
              onSubmit={handleCreatePO}
              className="space-y-4 rounded-2xl border border-[#E7DFD3] bg-[#FFFDF9] p-5"
            >
              <h2 className="text-base font-semibold">Create WhatsApp Purchase Order</h2>
              <div>
                <label className="block text-xs font-medium text-[#5A4E45]">Supplier</label>
                <select
                  value={poVendorId}
                  onChange={(e) => setPoVendorId(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[#D8CEC0] bg-white px-3 py-2 text-sm"
                >
                  {vendors.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-[#5A4E45]">Ingredient</label>
                <input
                  value={poItemName}
                  onChange={(e) => setPoItemName(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[#D8CEC0] bg-white px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-xs font-medium text-[#5A4E45]">Qty</label>
                  <input
                    type="number"
                    value={poQty}
                    onChange={(e) => setPoQty(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-[#D8CEC0] bg-white px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#5A4E45]">Unit</label>
                  <input
                    value={poUnit}
                    onChange={(e) => setPoUnit(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-[#D8CEC0] bg-white px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#5A4E45]">Target ₹</label>
                  <input
                    type="number"
                    value={poPrice}
                    onChange={(e) => setPoPrice(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-[#D8CEC0] bg-white px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-[#5A4E45]">Delivery Note</label>
                <input
                  value={poNote}
                  onChange={(e) => setPoNote(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[#D8CEC0] bg-white px-3 py-2 text-sm"
                />
              </div>
              <button
                type="submit"
                className="w-full rounded-xl bg-[#C84B31] px-4 py-2.5 text-sm font-medium text-white hover:bg-[#AE3E26]"
              >
                Generate PO Draft
              </button>
            </form>

            <section className="space-y-4 lg:col-span-2">
              <h2 className="text-base font-semibold">Active Purchase Orders ({orders.length})</h2>
              {orders.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-[#D8CEC0] bg-[#FFFDF9] p-8 text-center text-sm text-[#6E6259]">
                  No purchase orders yet. Create one on the left to generate a WhatsApp dispatch.
                </div>
              ) : (
                orders.map((po) => (
                  <div
                    key={po.id}
                    className="space-y-3 rounded-2xl border border-[#E7DFD3] bg-[#FFFDF9] p-5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="font-semibold">{po.vendor_name}</p>
                        <p className="text-xs text-[#6E6259]">
                          Est. Total: {formatINR(po.total_estimated)} · Status:{" "}
                          <span className="font-medium uppercase">{po.status}</span>
                        </p>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {po.status === "draft" && (
                          <button
                            type="button"
                            onClick={() => updatePOStatus(po.id, "sent")}
                            className="rounded-lg border border-[#D8CEC0] px-3 py-1 text-xs font-medium hover:bg-[#F5EFE6]"
                          >
                            Mark Sent
                          </button>
                        )}
                        {po.status === "sent" && (
                          <button
                            type="button"
                            onClick={() => updatePOStatus(po.id, "confirmed")}
                            className="rounded-lg border border-[#D8CEC0] px-3 py-1 text-xs font-medium hover:bg-[#F5EFE6]"
                          >
                            Mark Confirmed
                          </button>
                        )}
                        {po.status === "confirmed" && (
                          <button
                            type="button"
                            onClick={() => updatePOStatus(po.id, "received")}
                            className="rounded-lg border border-[#D4E4D4] bg-[#F2F8F2] px-3 py-1 text-xs font-medium text-[#1E4620]"
                          >
                            Mark Received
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
                            className="rounded-lg bg-[#25D366] px-3 py-1 text-xs font-medium text-white"
                          >
                            Send on WhatsApp
                          </a>
                        )}
                      </div>
                    </div>
                    {po.dispatch_message && (
                      <pre className="whitespace-pre-wrap rounded-xl bg-[#FAF7F2] p-3 font-sans text-xs text-[#3D352E]">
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
              className="space-y-4 rounded-2xl border border-[#E7DFD3] bg-[#FFFDF9] p-5"
            >
              <h2 className="text-base font-semibold">Add Approved Supplier</h2>
              <div>
                <label className="block text-xs font-medium text-[#5A4E45]">Business Name</label>
                <input
                  value={vendorNameInput}
                  onChange={(e) => setVendorNameInput(e.target.value)}
                  placeholder="e.g. Sharma Packaging Works"
                  className="mt-1 w-full rounded-xl border border-[#D8CEC0] bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-[#5A4E45]">WhatsApp Number</label>
                <input
                  value={vendorWaInput}
                  onChange={(e) => setVendorWaInput(e.target.value)}
                  placeholder="+91 98..."
                  className="mt-1 w-full rounded-xl border border-[#D8CEC0] bg-white px-3 py-2 text-sm"
                />
              </div>
              <button
                type="submit"
                className="w-full rounded-xl bg-[#C84B31] px-4 py-2.5 text-sm font-medium text-white hover:bg-[#AE3E26]"
              >
                Save Supplier
              </button>
            </form>

            <section className="overflow-hidden rounded-2xl border border-[#E7DFD3] bg-[#FFFDF9] lg:col-span-2">
              <div className="border-b border-[#E7DFD3] px-5 py-4">
                <h2 className="text-base font-semibold">Supplier Scorecard</h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-[#F5EFE6] text-xs uppercase tracking-wider text-[#5A4E45]">
                    <tr>
                      <th className="px-4 py-3">Supplier</th>
                      <th className="px-4 py-3">Reliability</th>
                      <th className="px-4 py-3">Price Variance</th>
                      <th className="px-4 py-3">Credit Terms</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EFE8DC]">
                    {vendors.map((v) => (
                      <tr key={v.id} className="hover:bg-[#FAF7F2]">
                        <td className="px-4 py-3">
                          <div className="font-medium">{v.name}</div>
                          <div className="text-xs text-[#6E6259]">
                            {v.whatsapp_number || v.phone || "No phone"} ·{" "}
                            {v.gstin ? `GSTIN ${v.gstin}` : "Unregistered"}
                          </div>
                        </td>
                        <td className="px-4 py-3 font-medium">
                          {v.reliability_score.toFixed(1)} / 5.0
                        </td>
                        <td className="px-4 py-3">
                          <span
                            className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium ${
                              v.avg_price_variance_pct > 5
                                ? "bg-red-100 text-red-800"
                                : "bg-emerald-100 text-emerald-800"
                            }`}
                          >
                            +{v.avg_price_variance_pct.toFixed(1)}%
                          </span>
                        </td>
                        <td className="px-4 py-3 text-[#5A4E45]">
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
      </main>
    </div>
  );
}
