import Link from "next/link";
import Script from "next/script";

/* type: software
   deal: hero collage, nav nav-split, close close-type, footer footer-columns, rhythm space, buttons tonal, mark dots
   type pairing: manrope (second pairing from start.mjs so h1 fits 3 lines at 48 chars)
   moments: marquee-row (#workflow)
*/

const LANDING_CSS = `
:root {
  --p-bg: #f4efe5; --p-surface: #e7dfcf; --p-ink: #29251e; --p-muted: #675e51;
  --p-accent: #8c6418; --p-accent-ink: #ffffff; --p-action: #8c6418; --p-action-ink: #ffffff;
  --p-inv-bg: #29251e; --p-inv-surface: #35312a; --p-inv-ink: #f4efe5; --p-inv-muted: #a09b92;
  --p-inv-accent: #f4efe5; --p-inv-accent-ink: #29251e; --p-inv-action: #f4efe5; --p-inv-action-ink: #29251e;
  --font-display: "Manrope", system-ui, sans-serif;
  --font-text: "Manrope", system-ui, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
  --display-weight: 500;
  --display-tracking: -0.035em;
  --display-tracking-xl: -0.045em;
  --ly-scale: 0.98;
}
.hero__art {
  background:
    radial-gradient(70% 60% at 18% 12%, color-mix(in oklab, var(--ground-surface) 80%, white), transparent 70%),
    radial-gradient(60% 50% at 90% 100%, color-mix(in oklab, var(--ground-bg) 80%, var(--ground-accent)), transparent 70%),
    var(--ground-bg);
}
.ly-piece--main, .ly-piece--main .d-win__body, .ly-piece--main .d-main { background: #ffffff; }
.hero__art > .ly-piece--note { left: var(--s-6); bottom: var(--s-6); width: 300px; z-index: 2; }
.d-note__line { display: flex; align-items: center; gap: 10px; padding: 7px 0; font-size: 13px; color: #3d4247; border-top: 1px solid rgb(0 0 0 / .06); }
.d-note__line:first-of-type { border-top: 0; }
.d-note__line i { width: 18px; height: 18px; border-radius: 50%; flex: none; display: grid; place-items: center; background: #e7f4ec; color: #17673f; font-style: normal; font-size: 13px; font-weight: 700; }
.d-note__line i.warn { background: #fdf0dc; color: #8a5300; }
.d-note__line b { font-weight: 500; color: #16181a; }
.hero__proof { font-size: var(--t-small); color: var(--muted); }
.ly-piece--main .d-row { grid-template-columns: 36px minmax(0, 1fr) 72px 88px; }
.ly-piece--main .d-main { padding-right: var(--ly-cut-room); }
@media (max-width: 639px) {
  .ly-piece--main .d-side { display: none; }
  .ly-piece--main .d-win__body { grid-template-columns: minmax(0, 1fr); }
  .ly-piece--main .d-main { padding-right: var(--s-4); }
  .ly-piece--main .d-row { grid-template-columns: 32px minmax(0, 1fr) 76px; }
  .ly-piece--main .d-row .num { display: none; }
  .ly-piece--main .d-row:nth-of-type(n+3) { display: none; }
}
.open-cards .panel {
  --p-h: 224px;
  background: radial-gradient(80% 70% at 20% 0%, color-mix(in oklab, var(--ground-surface) 80%, white), transparent 70%), var(--ground-bg);
}
.open-cards .d-card { box-shadow: 0 0 0 1px rgb(0 0 0 / .06), 0 14px 32px -18px rgb(0 0 0 / .35); }
.open-cards .d-note__line:first-of-type { border-top: 1px solid rgb(0 0 0 / .06); }
.open-cards .stage > .at-rise { --ax: 20px; --ay: 24px; --fit-max: 300px; }
.d-receipt { display: grid; gap: 2px; font: 400 13px/1.35 var(--font-text); }
.d-receipt .ln { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 12px; padding: 7px 0; border-top: 1px solid rgb(0 0 0 / .06); color: #3d4247; }
.d-receipt .ln b { font-weight: 500; color: #16181a; }
.d-receipt .ln em { font-style: normal; color: #a3271b; font-family: var(--font-mono); }
@media (max-width: 1023px) { .hero__art > .ly-piece--note { left: var(--s-4); bottom: var(--s-4); width: 270px; } }
.open-cards > .card { grid-column: 1 / -1; }
@media (min-width: 1024px) { .open-cards > .card { grid-column: auto / span 4; } }
@media (min-width: 640px) and (max-width: 1023px) {
  .open-cards > .card { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); grid-auto-rows: min-content; column-gap: var(--s-6); align-content: start; }
  .open-cards > .card > :not(.panel) { grid-column: 1; }
  .open-cards > .card > .panel { grid-column: 2; grid-row: 1 / span 4; --p-h: 208px; margin: calc(var(--c-gap) - var(--c-pad)) calc(var(--c-gap) - var(--c-pad)) calc(var(--c-gap) - var(--c-pad)) 0; border-radius: calc(var(--c-r) - var(--c-gap)); }
}
@media (max-width: 639px) {
  .open-cards .panel { --p-h: 176px; }
  .stage > .at-rise { --ay-sm: 16px; }
  .open-cards > .card > .panel { margin-top: var(--s-5); }
  .d-receipt .ln:nth-of-type(n+3) { display: none; }
}
.pricing-grid > .card { grid-column: 1 / -1; }
@media (min-width: 1024px) { .pricing-grid > .card { grid-column: auto / span 4; } }
.pricing-grid h3 { font-size: var(--t-card); line-height: 1.3; margin: 0; }
.price-num { font: 500 32px/1.1 var(--font-mono); color: var(--ink); margin: var(--s-3) 0 var(--s-2); }
.price-list { list-style: none; padding: 0; margin: var(--s-4) 0 0; display: grid; gap: 8px; font-size: 14px; color: var(--muted); }
#pricing { height: auto; padding-bottom: var(--s-8); }
.mo-marquee__pause {
  border: 0;
  border-radius: var(--r-btn);
  background: var(--surface);
  color: var(--ink);
  min-height: 44px;
  padding: 0 20px;
  font: 500 16px/1 var(--font-text);
  cursor: pointer;
}
`;

export default function LandingPage() {
  return (
    <>
      <link rel="preconnect" href="https://fonts.googleapis.com" />
      <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      <link
        href="https://fonts.googleapis.com/css2?family=Manrope:wght@400..700&family=JetBrains+Mono:wght@400..500&display=swap"
        rel="stylesheet"
      />
      <link rel="stylesheet" href="/assets/system.css" />
      <link rel="stylesheet" href="/assets/ui/cards.css" />
      <link rel="stylesheet" href="/assets/motion/motion.css" />
      <link rel="stylesheet" href="/assets/backgrounds/backgrounds.css" />
      <link rel="stylesheet" href="/assets/layout/layout.css" />
      <link rel="stylesheet" href="/assets/icons/icon.css" />
      <link rel="stylesheet" href="/assets/moments/marquee-row/moment.css" />
      <style dangerouslySetInnerHTML={{ __html: LANDING_CSS }} />

      <Script id="taste-enter" strategy="beforeInteractive">
        {`document.documentElement.classList.add('m-enter');setTimeout(()=>document.documentElement.classList.add('m-enter-done'),700)`}
      </Script>
      <Script src="/assets/backgrounds/backgrounds.js" strategy="beforeInteractive" />

      <header className="nav nav--split">
        <div className="wrap nav__bar">
          <a className="skip-link" href="#top">
            Skip to content
          </a>
          <nav className="nav__links" aria-label="Main">
            <div className="nav__item">
              <a className="nav__link" href="#how">
                Product
              </a>
            </div>
            <div className="nav__item">
              <a className="nav__link" href="#workflow">
                Workflow
              </a>
            </div>
            <div className="nav__item">
              <a className="nav__link" href="#pricing">
                Pricing
              </a>
            </div>
          </nav>

          <a className="nav__logo" href="#top">
            <img
              src="/mandi-logo.jpg"
              alt=""
              width={24}
              height={24}
              style={{ borderRadius: "4px", objectFit: "cover" }}
            />
            Mandi
          </a>

          <div className="nav__actions">
            <Link className="nav__link" href="/dashboard">
              Open app
            </Link>
            <Link className="btn btn--primary" href="/dashboard">
              Audit an invoice
            </Link>
          </div>

          <button className="nav__toggle" type="button" aria-expanded="false" aria-label="Menu">
            <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
              <path
                d="M2 5h14M2 13h14"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinecap="round"
              />
            </svg>
          </button>
        </div>
      </header>

      <main id="top">
        <section className="hero hero--collage" data-enter="" aria-labelledby="hero-h">
          <div className="wrap">
            <div className="hero-text grid hero__grid">
              <div className="hero__text span-5">
                <h1 id="hero-h">Purchasing manager for small kitchens</h1>
                <p className="hero__lead">
                  Mandi reads supplier bills, converts peti and bori into ₹/kg, flags price creep,
                  and drafts WhatsApp counter-offers. Free for 25 bills a month.
                </p>
                <div className="btn-row">
                  <Link className="btn btn--primary" href="/dashboard">
                    Audit an invoice
                  </Link>
                  <a className="btn btn--secondary" href="#how">
                    See how it works
                  </a>
                </div>
                <p className="hero__proof">
                  Exports to TallyPrime XML, Zoho Books CSV, and Petpooja.
                </p>
              </div>

              <div
                className="hero__art span-6 start-7"
                role="img"
                aria-label="Mandi normalized invoice ledger flagging Amul Butter and Sunflower Oil above market benchmark"
              >
                <div className="ly-piece ly-piece--main d-win" aria-hidden="true">
                  <div className="d-win__bar">
                    <span className="d-win__dots">
                      <i />
                      <i />
                      <i />
                    </span>
                    <span>Mandi · Demo Kitchen, Gurugram</span>
                  </div>
                  <div className="d-win__body">
                    <div className="d-side">
                      <span className="is-on">
                        <i />
                        Invoice audit
                      </span>
                      <span>
                        <i />
                        Purchase orders
                      </span>
                      <span>
                        <i />
                        Suppliers
                      </span>
                      <span>
                        <i />
                        3-way match
                      </span>
                      <span>
                        <i />
                        Recipe costing
                      </span>
                      <span className="d-side__label">Intelligence</span>
                      <span>
                        <i />
                        Expiry &amp; stock
                      </span>
                      <span>
                        <i />
                        Price forecast
                      </span>
                    </div>
                    <div className="d-main">
                      <div className="d-main__head">
                        <h4>Normalized SKU ledger</h4>
                        <span className="d-btn">Tally XML</span>
                      </div>
                      <div className="d-tabs">
                        <span className="is-on">All 4</span>
                        <span>Flagged 3</span>
                        <span>Fair 1</span>
                      </div>
                      <div className="d-rows">
                        <div className="d-row">
                          <span className="d-thumb" style={{ background: "#f2e5c6" }} />
                          <div>
                            <b>Amul Butter</b>
                            <small>2 peti · 20 kg</small>
                          </div>
                          <span className="num">₹575/kg</span>
                          <span className="d-chip d-chip--low">+10.6%</span>
                        </div>
                        <div className="d-row">
                          <span className="d-thumb" style={{ background: "#f5dfb8" }} />
                          <div>
                            <b>Sunflower Oil</b>
                            <small>3 tin · 45 L</small>
                          </div>
                          <span className="num">₹163/L</span>
                          <span className="d-chip d-chip--low">+15.0%</span>
                        </div>
                        <div className="d-row">
                          <span className="d-thumb" style={{ background: "#e8cfc8" }} />
                          <div>
                            <b>Red Onion</b>
                            <small>2 bori · 100 kg</small>
                          </div>
                          <span className="num">₹39/kg</span>
                          <span className="d-chip d-chip--out">+21.9%</span>
                        </div>
                        <div className="d-row">
                          <span className="d-thumb" style={{ background: "#e9e4d6" }} />
                          <div>
                            <b>Fresh Paneer</b>
                            <small>4 kg · Gupta Dairy</small>
                          </div>
                          <span className="num">₹310/kg</span>
                          <span className="d-chip">Fair rate</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="ly-piece ly-piece--note d-card" aria-hidden="true" data-ly-steps="700">
                  <div className="d-card__row">
                    <h5>Gupta Dairy</h5>
                    <span className="d-chip" data-step="" data-step-at="4">
                      Draft ready
                    </span>
                  </div>
                  <div className="d-note__line" data-step="">
                    <i className="warn">!</i>
                    <span>
                      <b>3 items</b> billed above benchmark
                    </span>
                  </div>
                  <div className="d-note__line" data-step="">
                    <i>✓</i>
                    <span>
                      <b>₹2,759.85</b> recoverable on 1 bill
                    </span>
                  </div>
                  <div className="d-note__line" data-step="">
                    <i>✓</i>
                    <span>WhatsApp counter-offer ready</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="section" id="how" aria-labelledby="how-h">
          <div className="wrap">
            <div className="section-head">
              <h2 id="how-h">
                From paper bills to fair rates.{" "}
                <span className="muted">Three checks Mandi runs on every invoice.</span>
              </h2>
            </div>
            <div className="grid open-cards">
              <article className="card card--row">
                <h3>Reads messy bills</h3>
                <p>Extracts line items, HSN codes, and GST from WhatsApp photos and PDFs.</p>
                <div
                  className="panel panel--inset"
                  role="img"
                  aria-label="Extracted invoice line items with GST and HSN codes"
                >
                  <div className="stage">
                    <div className="at-rise fit">
                      <div className="d-card d-receipt" aria-hidden="true">
                        <div className="d-card__row">
                          <h5>Bill GDT/1842</h5>
                          <span className="d-chip">Parsed</span>
                        </div>
                        <div className="ln">
                          <span>
                            <b>Amul Btr 500g x 20</b>
                          </span>
                          <em>₹11,500</em>
                        </div>
                        <div className="ln">
                          <span>
                            <b>Fortune Oil 15L Tin</b>
                          </span>
                          <em>₹7,350</em>
                        </div>
                        <div className="ln">
                          <span>
                            <b>Nashik Onion 50kg</b>
                          </span>
                          <em>₹3,900</em>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </article>

              <article className="card card--row">
                <h3>Converts local units</h3>
                <p>
                  Normalizes peti, bori, and tin into ₹/kg and ₹/L for apples-to-apples comparison.
                </p>
                <div
                  className="panel panel--inset"
                  role="img"
                  aria-label="Unit conversion from 2 peti to 20 kg at 575 rupees per kg"
                >
                  <div className="stage">
                    <div className="at-rise fit">
                      <div className="d-card" aria-hidden="true">
                        <div className="d-card__row">
                          <h5>Amul Butter</h5>
                          <span className="d-chip d-chip--low">+10.6%</span>
                        </div>
                        <div
                          className="d-bar"
                          style={{ "--v": "72%", "--d-accent": "#8c6418" } as React.CSSProperties}
                        >
                          <i />
                        </div>
                        <div className="d-note__line">
                          <i className="warn">!</i>
                          <span>
                            2 peti → <b>₹575/kg</b> (vs ₹520)
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </article>

              <article className="card card--row">
                <h3>Drafts counter-offers</h3>
                <p>Writes polite, firm, or urgent WhatsApp replies using your past rates.</p>
                <div
                  className="panel panel--inset"
                  role="img"
                  aria-label="WhatsApp counter-offer draft ready for 1-tap owner approval"
                >
                  <div className="stage">
                    <div className="at-rise fit">
                      <div className="d-card" aria-hidden="true">
                        <div className="d-card__row">
                          <h5>WhatsApp draft</h5>
                          <span className="d-chip">Polite</span>
                        </div>
                        <div className="d-note__line">
                          <i>✓</i>
                          <span>Match ₹520/kg on butter</span>
                        </div>
                        <div className="d-note__line">
                          <i>✓</i>
                          <span>1-tap approval before send</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </article>
            </div>
          </div>
        </section>

        <section className="section" id="workflow" aria-labelledby="workflow-h">
          <div className="wrap">
            <div className="section-head">
              <h2 id="workflow-h">
                Built for Indian kitchens.{" "}
                <span className="muted">Connects POS sales, recipes, and accounting.</span>
              </h2>
            </div>

            <div className="mo-marquee" data-moment="marquee-row" style={{ marginBottom: "32px" }}>
              <div className="mo-marquee__track">
                <div className="mo-marquee__group">
                  <span className="mo-marquee__item">Petpooja POS</span>
                  <span className="mo-marquee__item">TallyPrime XML</span>
                  <span className="mo-marquee__item">Zoho Books CSV</span>
                  <span className="mo-marquee__item">WhatsApp Business</span>
                  <span className="mo-marquee__item">3-Way Matching</span>
                  <span className="mo-marquee__item">Dynamic Recipe Costing</span>
                  <span className="mo-marquee__item">Group Buying Pools</span>
                  <span className="mo-marquee__item">Shelf-Life Alerts</span>
                </div>
                <div className="mo-marquee__group" aria-hidden="true">
                  <span className="mo-marquee__item">Petpooja POS</span>
                  <span className="mo-marquee__item">TallyPrime XML</span>
                  <span className="mo-marquee__item">Zoho Books CSV</span>
                  <span className="mo-marquee__item">WhatsApp Business</span>
                  <span className="mo-marquee__item">3-Way Matching</span>
                  <span className="mo-marquee__item">Dynamic Recipe Costing</span>
                  <span className="mo-marquee__item">Group Buying Pools</span>
                  <span className="mo-marquee__item">Shelf-Life Alerts</span>
                </div>
              </div>
              <button className="mo-marquee__pause" type="button" aria-label="Pause marquee">
                Pause
              </button>
            </div>

            <div className="grid open-cards">
              <article className="card card--row">
                <h3>Matches POs before you pay</h3>
                <p>
                  Compares purchase order, kitchen received weight, and supplier bill to catch
                  short-shipments automatically.
                </p>
                <div className="panel panel--inset" role="img" aria-label="3-way match summary">
                  <div className="stage">
                    <div className="at-rise fit">
                      <div className="d-card" aria-hidden="true">
                        <div className="d-card__row">
                          <h5>3-way match</h5>
                          <span className="d-chip d-chip--low">Disputed</span>
                        </div>
                        <div className="d-note__line">
                          <i className="warn">!</i>
                          <span>Pay ₹16,990 (hold ₹3,100)</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </article>

              <article className="card card--row">
                <h3>Tracks live dish margins</h3>
                <p>
                  Recalculates plate cost and gross margin whenever onion, butter, or oil rates
                  shift.
                </p>
                <div className="panel panel--inset" role="img" aria-label="Recipe food cost card">
                  <div className="stage">
                    <div className="at-rise fit">
                      <div className="d-card" aria-hidden="true">
                        <div className="d-card__row">
                          <h5>Butter Chicken Bowl</h5>
                          <span className="d-chip">24.1%</span>
                        </div>
                        <div className="d-note__line">
                          <i>✓</i>
                          <span>Margin ₹273.37 per plate</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </article>

              <article className="card card--row">
                <h3>Pools neighborhood orders</h3>
                <p>
                  Aggregates staple demand across nearby cafés and bakeries to get distributor bulk
                  rates on oil, butter, and onions.
                </p>
                <div className="panel panel--inset" role="img" aria-label="Group buying pool card">
                  <div className="stage">
                    <div className="at-rise fit">
                      <div className="d-card" aria-hidden="true">
                        <div className="d-card__row">
                          <h5>Sunflower Oil · DLF</h5>
                          <span className="d-chip">-11.5%</span>
                        </div>
                        <div className="d-note__line">
                          <i>✓</i>
                          <span>365 / 500 L · 9 outlets</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </article>
            </div>
          </div>
        </section>

        <section className="section" id="pricing" aria-labelledby="pricing-h">
          <div className="wrap">
            <div className="section-head">
              <h2 id="pricing-h">
                Simple pricing per outlet.{" "}
                <span className="muted">Start free with 25 bills a month.</span>
              </h2>
            </div>

            <div className="grid pricing-grid">
              <article className="card">
                <div className="d-card__row">
                  <h3>Starter</h3>
                  <span className="d-chip">1 outlet</span>
                </div>
                <div className="price-num">₹0</div>
                <div
                  className="d-bar"
                  style={{ "--v": "25%", "--d-accent": "#8c6418" } as React.CSSProperties}
                >
                  <i />
                </div>
                <p>Up to 25 bills a month. Instant audit and WhatsApp counter-offers.</p>
                <div className="d-note__line">
                  <i>✓</i>
                  <span>Photo &amp; PDF invoice OCR</span>
                </div>
                <div className="d-note__line">
                  <i>✓</i>
                  <span>SKU &amp; unit normalization</span>
                </div>
              </article>

              <article className="card">
                <div className="d-card__row">
                  <h3>Growth</h3>
                  <span className="d-chip">Unlimited</span>
                </div>
                <div className="price-num">₹1,499</div>
                <div
                  className="d-bar"
                  style={{ "--v": "65%", "--d-accent": "#8c6418" } as React.CSSProperties}
                >
                  <i />
                </div>
                <p>Per outlet monthly. Unlimited bills, PO dispatch, and accounting export.</p>
                <div className="d-note__line">
                  <i>✓</i>
                  <span>3-way PO matching</span>
                </div>
                <div className="d-note__line">
                  <i>✓</i>
                  <span>TallyPrime XML &amp; Zoho CSV</span>
                </div>
              </article>

              <article className="card">
                <div className="d-card__row">
                  <h3>Pro</h3>
                  <span className="d-chip">Multi-outlet</span>
                </div>
                <div className="price-num">₹2,999</div>
                <div
                  className="d-bar"
                  style={{ "--v": "100%", "--d-accent": "#8c6418" } as React.CSSProperties}
                >
                  <i />
                </div>
                <p>For multi-outlet kitchens. Recipe costing, POS sync, and group buying.</p>
                <div className="d-note__line">
                  <i>✓</i>
                  <span>Dynamic recipe food-cost %</span>
                </div>
                <div className="d-note__line">
                  <i>✓</i>
                  <span>Petpooja &amp; expiry forecasts</span>
                </div>
              </article>
            </div>
          </div>
        </section>
      </main>

      <footer className="footer closing" aria-labelledby="close-h">
        <div className="wrap">
          <div className="closing__cta close--type">
            <div className="section-head">
              <h2 id="close-h">Audit your first supplier bill today</h2>
            </div>
            <Link className="btn btn--primary btn--xl btn--wide" href="/dashboard">
              Audit an invoice
              <svg className="m-arrow" viewBox="0 0 12 12" aria-hidden="true">
                <path className="m-arrow__stem" d="M1 6h8" />
                <path className="m-arrow__head" d="M4.5 2.5 8 6l-3.5 3.5" />
              </svg>
            </Link>
          </div>

          <div className="closing__links">
            <div className="grid">
              <div className="span-6 stack-5">
                <a className="nav__logo" href="#top">
                  <img
                    src="/mandi-logo.jpg"
                    alt=""
                    width={24}
                    height={24}
                    style={{ borderRadius: "4px", objectFit: "cover" }}
                  />
                  Mandi
                </a>
                <p className="footer__lede">Purchasing manager for small food businesses.</p>
              </div>
              <div className="span-3 start-7 footer__col">
                <h4>Product</h4>
                <ul>
                  <li>
                    <a href="#how">Invoice audit</a>
                  </li>
                  <li>
                    <a href="#workflow">3-way matching</a>
                  </li>
                  <li>
                    <a href="#pricing">Pricing</a>
                  </li>
                </ul>
              </div>
              <div className="span-3 footer__col">
                <h4>Workspace</h4>
                <ul>
                  <li>
                    <Link href="/dashboard">Open dashboard</Link>
                  </li>
                  <li>
                    <a href="mailto:hello@mandi.example">Contact</a>
                  </li>
                </ul>
              </div>
            </div>
            <div className="footer__legal">
              <span>&copy; 2026 Mandi</span>
            </div>
          </div>
        </div>
      </footer>

      <Script src="/assets/system.js" type="module" strategy="afterInteractive" />
      <Script src="/assets/layout/layout.js" type="module" strategy="afterInteractive" />
    </>
  );
}
