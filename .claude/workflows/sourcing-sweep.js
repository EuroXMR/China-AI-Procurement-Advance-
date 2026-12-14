export const meta = {
  name: 'sourcing-sweep',
  description: 'Find and verify suppliers, price benchmarks and compliance for one product, then write a procurement pack',
  whenToUse: 'Start of a sourcing project (/source). args: {product, destination, quantity, today}',
  phases: [
    { title: 'Sweep', detail: 'marketplaces, factory sites, price benchmarks, compliance in parallel' },
    { title: 'Verify', detail: 'adversarial check of each supplier candidate' },
    { title: 'Synthesize', detail: 'shortlist, target prices, RFQ text, enquiry template, levers' },
  ],
}

const A = args || {}
if (!A.product) throw new Error('sourcing-sweep needs args.product (full spec text)')
const DEST = A.destination || 'Australia'
const PRODUCT = `PRODUCT: ${A.product}\nDestination: ${DEST}. Quantity: ${A.quantity || '1 evaluation sample first, possible small volume later'}. Today: ${A.today || 'unknown'}.`

const TOOLS = `Tools: load WebSearch via ToolSearch ("select:WebSearch") and use it heavily (standard mode, extended when thin). If available, mcp__OpenSEO__scrape_page can read single pages (use sparingly, it costs credits). Marketplaces like alibaba.com may block direct fetches: rely on search snippets and scrapes. Do NOT log in, submit forms or contact anyone. Record only facts you saw, with source URLs. Never invent emails, prices or company claims: leave fields empty when unknown.`

const SUPPLIERS = { type: 'object', properties: {
  suppliers: { type: 'array', items: { type: 'object', properties: {
    name: { type: 'string' }, platform: { type: 'string' }, url: { type: 'string' },
    likely_type: { type: 'string', description: 'manufacturer / trading company / unknown' },
    spec_claims: { type: 'string' }, price_seen: { type: 'string', description: 'with currency and incoterm if stated' },
    moq: { type: 'string' }, sample_policy: { type: 'string' }, ships_to_destination: { type: 'string' },
    contact_email_or_channel: { type: 'string' }, notes: { type: 'string' },
  }, required: ['name', 'url'] } },
  search_notes: { type: 'string' },
}, required: ['suppliers'] }

const BENCH = { type: 'object', properties: {
  benchmarks: { type: 'array', items: { type: 'object', properties: {
    seller: { type: 'string' }, country: { type: 'string' }, url: { type: 'string' }, config: { type: 'string' },
    price: { type: 'string' }, recency: { type: 'string' } }, required: ['seller', 'price'] } },
  component_costs: { type: 'string', description: 'cost of key components/raw parts if findable (sets a price floor)' },
  grade_discounts: { type: 'string', description: 'typical discounts for B-grade, cosmetic defects, older stock, volume' },
  summary: { type: 'string' },
}, required: ['benchmarks', 'summary'] }

const COMPLIANCE = { type: 'object', properties: {
  export_controls_origin: { type: 'string' }, import_rules_destination: { type: 'string' },
  hs_code_duty_tax: { type: 'string' }, product_standards_certification: { type: 'string' },
  shipping_and_carriers: { type: 'string' }, implications_for_supplier_selection: { type: 'string' },
  sources: { type: 'array', items: { type: 'string' } },
}, required: ['export_controls_origin', 'import_rules_destination', 'implications_for_supplier_selection', 'sources'] }

phase('Sweep')
const [mkt, fac, bench, comp] = await parallel([
  () => agent(`${PRODUCT}\n\nFind as many credible supplier listings as possible for this product on Alibaba.com, Made-in-China.com, Global Sources, DHgate, AliExpress and 1688. Use many query variants (model names, spec terms, synonyms). Aim for 20+ distinct suppliers that match or nearly match the spec. ${TOOLS}`, { label: 'marketplaces', schema: SUPPLIERS }),
  () => agent(`${PRODUCT}\n\nFind manufacturers and OEM/ODM factories that sell this product through their OWN websites (not marketplaces), mainly in China but also elsewhere if relevant. Capture public contact emails exactly as published. Aim for 15+. ${TOOLS}`, { label: 'factories-direct', schema: SUPPLIERS }),
  () => agent(`${PRODUCT}\n\nBuild price benchmarks for negotiation leverage: factory/marketplace prices, retail prices in ${DEST} and other Western markets, cost of key components (price floor), and typical discounts for grades, defects or volume. ${TOOLS}`, { label: 'benchmarks', schema: BENCH }),
  () => agent(`${PRODUCT}\n\nCompliance and logistics facts that decide which suppliers can actually deliver to ${DEST}: export controls at origin, import rules/permits at destination, HS code, duty and VAT/GST (incl. low-value thresholds), mandatory standards/certifications (e.g. RCM, SAA, CE, FCC), carrier restrictions and typical sample shipping cost. Then say what this means for supplier selection. Cite official sources. ${TOOLS}`, { label: 'compliance', schema: COMPLIANCE }),
])

const all = [...(mkt?.suppliers || []), ...(fac?.suppliers || [])]
// Dedup: same supplier = same normalised name AND same site host (two shops can share a name prefix).
const host = u => { try { return new URL(u).hostname.replace(/^www\./, '') } catch { return '' } }
const byKey = new Map()
let merged = 0
for (const s of all) {
  const n = (s.name || '').toLowerCase().replace(/[^a-z0-9]/g, '')
  if (!n) continue
  const k = n + '|' + host(s.url)
  const prev = byKey.get(k)
  if (!prev) { byKey.set(k, { ...s }); continue }
  merged++
  const contacts = new Set([prev.contact_email_or_channel, s.contact_email_or_channel].filter(Boolean))
  prev.contact_email_or_channel = [...contacts].join('; ')
  for (const [f, v] of Object.entries(s)) if (v && !prev[f]) prev[f] = v
}
const cands = [...byKey.values()]
log(`${cands.length} unique supplier candidates (${merged} duplicates merged)`)

phase('Verify')
const VERDICTS = { type: 'object', properties: { verdicts: { type: 'array', items: { type: 'object', properties: {
  name: { type: 'string' }, viable: { type: 'boolean' }, viability_score: { type: 'number', description: '0-10' },
  manufacturer_evidence: { type: 'string' }, red_flags: { type: 'string' }, corrected_contact: { type: 'string' },
}, required: ['name', 'viable', 'viability_score'] } } }, required: ['verdicts'] }
const half = Math.ceil(cands.length / 2)
const verified = await parallel([cands.slice(0, half), cands.slice(half)].filter(b => b.length).map((b, i) => () =>
  agent(`${PRODUCT}\n\nAdversarially verify these supplier candidates. For each: does the listing/site exist and really match the spec (watch for keyword-stuffed listings of a different or lower-grade product)? Manufacturer or trader? Red flags (scam patterns, impossible prices, no export to ${DEST}, sanctioned entities, controlled-item marketing)? Copy the contact channel exactly from the source, never guess. Default to viable=false when you cannot substantiate. ${TOOLS}\n\nCandidates:\n${JSON.stringify(b, null, 1)}`,
    { label: `verify-${i + 1}`, phase: 'Verify', schema: VERDICTS })))
const verdicts = verified.filter(Boolean).flatMap(v => v.verdicts)

phase('Synthesize')
const pack = await agent(`${PRODUCT}\n\nYou are the procurement lead. Using ONLY the data below, write a concise procurement pack in markdown:\n1. SHORTLIST of the 10-15 most viable suppliers, ranked: Supplier | Platform/URL | Type | Spec claim | Price seen | MOQ | Contact | Why shortlisted. Then one line on excluded/deprioritised ones and why.\n2. PRICE BENCHMARK: what the market shows, and how landed cost is built (freight, duty, VAT/GST, broker). Do NOT put targets here.\n3. COMPLIANCE: 4-6 bullets and how they change supplier selection.\n4. ALIBABA RFQ (Post Buying Request) ready to paste: product name, quantity, detailed requirement, list of what to provide (manufacturer status, test/spec data for the actual unit, price EXW and DAP separately, price breaks, lead time, warranty, payment terms, lawful-export confirmation). No budget, no commitment; end with "If the sample meets our requirements and the commercial terms are competitive, we may consider a larger order."\n5. OPENING EMAIL template with {{supplier}}, {{name}}, {{title}}, {{brand}}, {{email}}, {{website}} placeholders.\n6. NEGOTIATION LEVERS specific to this product, using only genuine data.\nAll prices are "seen in listings", not quotes. Invent nothing.\n\nAfter section 6, write a line containing exactly <!-- INTERNAL --> and then an INTERNAL TARGETS section: opening offer, realistic target and walk-away ceiling for the sample (product only), with reasoning. That part is stored privately and never shown to suppliers.\n\nSUPPLIERS:\n${JSON.stringify(cands)}\n\nVERDICTS:\n${JSON.stringify(verdicts)}\n\nBENCHMARKS:\n${JSON.stringify(bench)}\n\nCOMPLIANCE:\n${JSON.stringify(comp)}`,
  { label: 'synthesize', phase: 'Synthesize' })

const [publicPack, internal = ''] = String(pack || '').split('<!-- INTERNAL -->')
return { pack: publicPack.trim(), internal: internal.trim(), suppliers: cands, verdicts, bench, comp }
