"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  FileUp,
  IndianRupee,
  MessageSquare,
  RefreshCw,
  Sparkles,
  TrendingDown,
} from "lucide-react";

type ItemStatus = "overpriced" | "fair" | "great_deal" | "math_error" | "unmapped";
type Tone = "professional" | "warm" | "hinglish";

interface AuditedLineItem {
  raw_name: string;
  canonical_sku: string | null;
  canonical_name: string;
  base_unit: string;
  normalized_quantity: number;
  billed_rate_per_base_unit: number;
  benchmark_rate_per_base_unit: number | null;
  line_total_inr: number;
  expected_line_total_inr: number;
  math_discrepancy_inr: number;
  potential_savings_inr: number;
  variance_percent: number | null;
  status: ItemStatus;
}

interface InvoiceAuditResult {
  audit_id: string;
  vendor_name: string;
  vendor_gstin: string | null;
  invoice_number: string | null;
  invoice_date: string | null;
  city: string;
  source: "gemini_ocr" | "sample_demo";
  total_billed_inr: number;
  total_potential_savings_inr: number;
  total_math_discrepancy_inr: number;
  flagged_count: number;
  items: AuditedLineItem[];
  negotiation_draft: string;
  whatsapp_url: string | null;
}

interface AuditSummary {
  audit_id: string;
  created_at: string;
  vendor_name: string;
  city: string;
  total_billed_inr: number;
  total_potential_savings_inr: number;
  flagged_count: number;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const STATUS_BADGE: Record<ItemStatus, { label: string; classes: string }> = {
  overpriced: {
    label: "Overpriced",
    classes: "bg-amber-100 text-amber-800 border-amber-200",
  },
  math_error: {
    label: "Math Error",
    classes: "bg-rose-100 text-rose-800 border-rose-200",
  },
  fair: {
    label: "Fair Rate",
    classes: "bg-slate-100 text-slate-700 border-slate-200",
  },
  great_deal: {
    label: "Great Deal",
    classes: "bg-emerald-100 text-emerald-800 border-emerald-200",
  },
  unmapped: {
    label: "Unmapped SKU",
    classes: "bg-purple-100 text-purple-800 border-purple-200",
  },
};

function formatINR(value: number) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(value);
}

export default function HomePage() {
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [geminiConfigured, setGeminiConfigured] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [vendorPhone, setVendorPhone] = useState("");
  const [tone, setTone] = useState<Tone>("professional");
  const [audit, setAudit] = useState<InvoiceAuditResult | null>(null);
  const [history, setHistory] = useState<AuditSummary[]>([]);
  const [copied, setCopied] = useState(false);

  async function loadHealthAndHistory() {
    try {
      const [hRes, listRes] = await Promise.all([
        fetch(`${API_BASE}/health`),
        fetch(`${API_BASE}/api/v1/invoices`),
      ]);
      if (hRes.ok) {
        const h = await hRes.json();
        setApiOnline(true);
        setGeminiConfigured(Boolean(h.gemini_configured));
      } else {
        setApiOnline(false);
      }
      if (listRes.ok) {
        setHistory(await listRes.json());
      }
    } catch {
      setApiOnline(false);
    }
  }

  useEffect(() => {
    loadHealthAndHistory();
  }, []);

  async function runDemo(sampleKey: "bengaluru_cafe" | "mumbai_bakery") {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ sample_key: sampleKey, tone });
      if (vendorPhone.trim()) params.set("vendor_phone", vendorPhone.trim());

      const res = await fetch(`${API_BASE}/api/v1/invoices/demo?${params.toString()}`, {
        method: "POST",
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || "Failed to run demo audit");
      }
      const data: InvoiceAuditResult = await res.json();
      setAudit(data);
      loadHealthAndHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to connect to API");
    } finally {
      setLoading(false);
    }
  }

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("tone", tone);
      if (vendorPhone.trim()) form.append("vendor_phone", vendorPhone.trim());

      const res = await fetch(`${API_BASE}/api/v1/invoices/audit`, {
        method: "POST",
        body: form,
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || "Invoice upload failed");
      }
      const data: InvoiceAuditResult = await res.json();
      setAudit(data);
      loadHealthAndHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setLoading(false);
      e.target.value = "";
    }
  }

  async function refreshDraft(nextTone: Tone) {
    setTone(nextTone);
    if (!audit) return;
    try {
      const res = await fetch(`${API_BASE}/api/v1/negotiations/draft`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          vendor_name: audit.vendor_name,
          vendor_phone: vendorPhone.trim() || null,
          tone: nextTone,
          items: audit.items,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setAudit({
          ...audit,
          negotiation_draft: data.message,
          whatsapp_url: data.whatsapp_url,
        });
      }
    } catch {
      // Keep current draft if offline
    }
  }

  async function loadSavedAudit(auditId: string) {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/invoices/${auditId}`);
      if (res.ok) {
        setAudit(await res.json());
      }
    } finally {
      setLoading(false);
    }
  }

  function copyDraft() {
    if (!audit) return;
    navigator.clipboard.writeText(audit.negotiation_draft);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Top Navbar */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500 text-xl shadow-sm">
              🥭
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-slate-900">
                MANDI <span className="text-xs font-medium text-amber-600">INDIA BETA</span>
              </h1>
              <p className="text-xs text-slate-500">
                AI Purchasing Manager &amp; WhatsApp Negotiation Copilot
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium ${
                apiOnline
                  ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                  : "border-rose-200 bg-rose-50 text-rose-700"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  apiOnline ? "bg-emerald-500" : "bg-rose-500"
                }`}
              />
              {apiOnline === null ? "Checking API..." : apiOnline ? "API Online" : "API Offline"}
            </span>
            {apiOnline && (
              <span className="hidden rounded-full border border-slate-200 bg-slate-100 px-2.5 py-1 text-slate-600 sm:inline-block">
                {geminiConfigured ? "Gemini OCR Ready" : "Demo Mode (No Gemini Key)"}
              </span>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
        {/* Upload & Demo Controls */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                2-Minute Invoice Audit
              </h2>
              <p className="text-sm text-slate-500">
                Upload a vendor bill (photo/PDF) or test with a sample Indian F&amp;B invoice to
                normalize local units (<em>peti, bori, tin</em>) and spot overcharges.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-slate-800">
                <FileUp className="h-4 w-4" />
                Upload Bill (Image/PDF)
                <input
                  type="file"
                  accept="image/*,application/pdf"
                  onChange={handleFileUpload}
                  className="hidden"
                  disabled={loading}
                />
              </label>

              <button
                onClick={() => runDemo("bengaluru_cafe")}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300 bg-amber-50 px-3.5 py-2.5 text-sm font-medium text-amber-900 transition hover:bg-amber-100 disabled:opacity-50"
              >
                <Sparkles className="h-4 w-4 text-amber-600" />
                Sample: Bengaluru Café
              </button>

              <button
                onClick={() => runDemo("mumbai_bakery")}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
              >
                <Sparkles className="h-4 w-4 text-slate-500" />
                Sample: Mumbai Bakery
              </button>
            </div>
          </div>

          <div className="mt-4 grid gap-3 border-t border-slate-100 pt-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-slate-600">
                Vendor WhatsApp Number (optional, for 1-tap send)
              </label>
              <input
                type="text"
                placeholder="e.g. 9876543210"
                value={vendorPhone}
                onChange={(e) => setVendorPhone(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm focus:border-amber-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600">
                Negotiation Message Tone
              </label>
              <div className="mt-1 flex gap-2">
                {(["professional", "warm", "hinglish"] as Tone[]).map((t) => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => refreshDraft(t)}
                    className={`rounded-lg border px-3 py-1.5 text-xs font-medium capitalize transition ${
                      tone === t
                        ? "border-amber-500 bg-amber-50 text-amber-900"
                        : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {t}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {error && (
            <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
              {error}
            </div>
          )}
        </section>

        {/* Loading State */}
        {loading && (
          <div className="flex items-center justify-center gap-2 rounded-2xl border border-slate-200 bg-white p-10 text-sm text-slate-600">
            <RefreshCw className="h-4 w-4 animate-spin text-amber-600" />
            Parsing line items, normalizing Indian wholesale units, and benchmarking rates...
          </div>
        )}

        {/* Audit Result */}
        {audit && !loading && (
          <div className="space-y-6">
            {/* KPI Row */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                  Total Billed <IndianRupee className="h-4 w-4 text-slate-400" />
                </div>
                <p className="mt-2 text-2xl font-bold text-slate-900">
                  {formatINR(audit.total_billed_inr)}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {audit.vendor_name} ({audit.city})
                </p>
              </div>

              <div className="rounded-2xl border border-emerald-200 bg-emerald-50/60 p-4 shadow-sm">
                <div className="flex items-center justify-between text-xs font-medium text-emerald-700">
                  Immediate Savings Found <TrendingDown className="h-4 w-4 text-emerald-600" />
                </div>
                <p className="mt-2 text-2xl font-bold text-emerald-800">
                  {formatINR(audit.total_potential_savings_inr)}
                </p>
                <p className="mt-1 text-xs text-emerald-700">
                  ~{formatINR(audit.total_potential_savings_inr * 4)} / month est.
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                  Flagged Line Items <AlertTriangle className="h-4 w-4 text-amber-500" />
                </div>
                <p className="mt-2 text-2xl font-bold text-slate-900">
                  {audit.flagged_count} / {audit.items.length}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Items above benchmark or with billing errors
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex items-center justify-between text-xs font-medium text-slate-500">
                  Math / GST Discrepancy <CheckCircle2 className="h-4 w-4 text-slate-400" />
                </div>
                <p className="mt-2 text-2xl font-bold text-slate-900">
                  {formatINR(audit.total_math_discrepancy_inr)}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {audit.invoice_number || "Bill #" + audit.audit_id}
                </p>
              </div>
            </div>

            {/* Line Items + Negotiation Copilot */}
            <div className="grid gap-6 lg:grid-cols-3">
              {/* Line Item Table */}
              <div className="lg:col-span-2 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                <div className="border-b border-slate-200 px-5 py-4">
                  <h3 className="text-sm font-semibold text-slate-900">
                    Normalized SKU &amp; Rate Comparison
                  </h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                      <tr>
                        <th className="px-4 py-3">Item (Normalized)</th>
                        <th className="px-4 py-3">Qty</th>
                        <th className="px-4 py-3">Billed Rate</th>
                        <th className="px-4 py-3">Benchmark</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3 text-right">Savings</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {audit.items.map((item, idx) => {
                        const badge = STATUS_BADGE[item.status];
                        return (
                          <tr key={idx} className="hover:bg-slate-50/70">
                            <td className="px-4 py-3">
                              <div className="font-medium text-slate-900">
                                {item.canonical_name}
                              </div>
                              <div className="text-xs text-slate-500">{item.raw_name}</div>
                            </td>
                            <td className="px-4 py-3 text-slate-700">
                              {item.normalized_quantity} {item.base_unit}
                            </td>
                            <td className="px-4 py-3 font-medium text-slate-900">
                              ₹{item.billed_rate_per_base_unit.toFixed(1)}/{item.base_unit}
                            </td>
                            <td className="px-4 py-3 text-slate-600">
                              {item.benchmark_rate_per_base_unit !== null
                                ? `₹${item.benchmark_rate_per_base_unit.toFixed(1)}/${item.base_unit}`
                                : "—"}
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${badge.classes}`}
                              >
                                {badge.label}
                                {item.variance_percent !== null && item.variance_percent > 0
                                  ? ` (+${item.variance_percent}%)`
                                  : ""}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-right font-semibold text-emerald-700">
                              {item.potential_savings_inr > 0
                                ? formatINR(item.potential_savings_inr)
                                : "—"}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* WhatsApp Negotiation Copilot */}
              <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div>
                  <div className="flex items-center gap-2">
                    <MessageSquare className="h-4 w-4 text-emerald-600" />
                    <h3 className="text-sm font-semibold text-slate-900">
                      1-Tap WhatsApp Counter-Offer
                    </h3>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Review, edit if needed, and send straight to your supplier.
                  </p>

                  <textarea
                    value={audit.negotiation_draft}
                    onChange={(e) =>
                      setAudit({ ...audit, negotiation_draft: e.target.value })
                    }
                    rows={10}
                    className="mt-3 w-full rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs leading-relaxed text-slate-800 focus:border-amber-500 focus:bg-white focus:outline-none"
                  />
                </div>

                <div className="mt-4 flex gap-2">
                  <button
                    type="button"
                    onClick={copyDraft}
                    className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <Copy className="h-3.5 w-3.5" />
                    {copied ? "Copied!" : "Copy Text"}
                  </button>
                  {audit.whatsapp_url && (
                    <a
                      href={audit.whatsapp_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2 text-xs font-medium text-white hover:bg-emerald-700"
                    >
                      <MessageSquare className="h-3.5 w-3.5" />
                      Open WhatsApp
                    </a>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Recent Audits History */}
        {history.length > 0 && (
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900">Recent Saved Audits</h3>
            <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {history.map((item) => (
                <button
                  key={item.audit_id}
                  onClick={() => loadSavedAudit(item.audit_id)}
                  className="flex items-center justify-between rounded-xl border border-slate-200 p-3 text-left transition hover:border-amber-300 hover:bg-amber-50/40"
                >
                  <div>
                    <div className="text-sm font-medium text-slate-900">
                      {item.vendor_name}
                    </div>
                    <div className="text-xs text-slate-500">
                      {item.city} • {item.flagged_count} flagged
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-semibold text-emerald-700">
                      +{formatINR(item.total_potential_savings_inr)}
                    </div>
                    <div className="text-[11px] text-slate-400">
                      of {formatINR(item.total_billed_inr)}
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}
