// Dependency-free DGT codec core: version router, strict parser, validator and canonical encoder.
// Pure functions only. No file, network or clock access. Registries are passed in by the caller.
// A code is a publisher's classification claim; it carries no price, stock, time,
// availability or purchase information, and nothing here infers any.

export const MARK = "8c:";
export const MAX_LENGTH = 96;
const PLAIN = /^[a-z]{2}-[a-z]{2}-[a-z][a-z0-9]{3}$/;
const TOKEN = /^[a-z][a-z0-9]{0,4}$/;
const KEY = /^[a-z]{1,3}$/;
const T = "[a-z][a-z0-9]{0,4}";
const FACET = `[a-z]{1,3}=(?:\\?|~|${T}(?:(?:\\.${T})*[!+])?)`;
const MARKED = new RegExp(`^8c:[a-z]{2}-[a-z]{2}-[a-z][a-z0-9]{3}(?:;${FACET}){1,6}$`);
const CONSTRAINT_IDS = ["C1", "C2", "C3", "C4", "C5", "C6", "C7"];
const BOOK_FORMS_WITHOUT_GENRE = ["essay", "nonf", "poem", "refr"];
const MEDIA_INTERFACES = { ssd: ["nvme", "sata", "usb"], hdd: ["sata", "usb"], card: ["sd"], udrv: ["usb"] };

export class DgtError extends Error {
  constructor(code, detail = "") {
    super(detail ? `${code}: ${detail}` : code);
    this.name = "DgtError";
    this.code = code;
  }
}
const fail = (code, detail) => { throw new DgtError(code, detail); };
const own = (o, k) => Object.hasOwn(o, k);
const isObject = x => x !== null && typeof x === "object" && !Array.isArray(x) && Object.getPrototypeOf(x) === Object.prototype;
const exactKeys = (x, keys) => isObject(x) && Reflect.ownKeys(x).length === keys.length && keys.every(k => own(x, k));

/** JSON.parse that also rejects duplicate object members. */
export function parseJsonStrict(text) {
  const parsed = JSON.parse(text);
  let i = 0;
  const ws = () => { while (i < text.length && /\s/.test(text[i])) i++; };
  const str = () => {
    const start = i++;
    while (i < text.length) {
      const c = text[i++];
      if (c === "\\") { i++; continue; }
      if (c === '"') return JSON.parse(text.slice(start, i));
    }
    return fail("json", "string");
  };
  const value = depth => {
    if (depth > 64) fail("json", "nesting");
    ws();
    if (text[i] === "{") {
      i++; ws();
      if (text[i] === "}") { i++; return; }
      const seen = new Set();
      for (;;) {
        ws();
        const key = str();
        if (seen.has(key)) fail("json-duplicate-key", key);
        seen.add(key);
        ws(); i++;
        value(depth + 1); ws();
        if (text[i++] === "}") return;
      }
    }
    if (text[i] === "[") {
      i++; ws();
      if (text[i] === "]") { i++; return; }
      for (;;) { value(depth + 1); ws(); if (text[i++] === "]") return; }
    }
    if (text[i] === '"') { str(); return; }
    while (i < text.length && !/[\s,\]}]/.test(text[i])) i++;
  };
  value(0);
  return parsed;
}

/**
 * @param {{base: object, ext: object}} registries parsed 0.7-draft2 registry and 0.8-candidate registry
 */
export function createCodec({ base, ext }) {
  if (ext.markPrefix !== MARK || ext.limits.maxCodeLength !== MAX_LENGTH) fail("registry", "grammar limits");
  if (ext.constraints.map(c => c.id).join() !== CONSTRAINT_IDS.join()) fail("registry", "constraint set changed; update the codec");

  // Publication history, oldest first; a registry whose history omits its own revision is refused.
  if (!Array.isArray(ext.revisions) || ext.revisions.at(-1) !== ext.revision) fail("registry", "revision history");

  // Plain whitelist: exact draft2 tuples only.
  const plainCodes = new Map();
  for (const [d, domain] of Object.entries(base.domains))
    for (const [l, subtype] of Object.entries(domain.subtypes))
      for (const t of subtype.engagements) plainCodes.set(`${d}-${t}-${l}`, [d, t, l]);

  // Subtypes usable in marked codes: draft2 ones plus the version-marked additions.
  const subtypes = new Map();
  for (const [d, domain] of Object.entries(base.domains))
    for (const [l, s] of Object.entries(domain.subtypes)) subtypes.set(`${d}-${l}`, { engagements: s.engagements, isNew: false });
  for (const s of ext.newSubtypes) {
    const id = `${s.dd}-${s.ssss}`;
    if (subtypes.has(id) || !own(base.domains, s.dd)) fail("registry", `new subtype ${id}`);
    if (s.engagements.some(t => !own(base.engagements, t))) fail("registry", `new engagement in ${id}`);
    subtypes.set(id, { engagements: s.engagements, isNew: true });
  }

  const facetSets = new Map();
  for (const set of ext.facetSets) {
    const keys = new Map();
    for (const k of [...set.keys].sort((a, b) => (a.key < b.key ? -1 : 1))) {
      const values = k.values.map(v => v.code);
      if (!KEY.test(k.key) || keys.has(k.key) || values.some(v => !TOKEN.test(v)) || new Set(values).size !== values.length)
        fail("registry", `key ${set.id}.${k.key}`);
      keys.set(k.key, { ...k, allowed: new Set(values) });
    }
    for (const a of set.appliesTo) {
      const id = `${a.dd}-${a.ssss}`;
      if (!subtypes.has(id) || facetSets.has(id)) fail("registry", `facet set target ${id}`);
      facetSets.set(id, { id: set.id, status: set.evidenceStatus, keys });
    }
  }

  const meta = (code, record, omit) => ({ code, ...Object.fromEntries(Object.entries(structuredClone(record)).filter(([k]) => k !== omit)) });

  // Same result shape and member order as the draft2 decoder.
  function decodePlain(code) {
    const tuple = plainCodes.get(code);
    if (!tuple) {
      const [d, , l] = code.split("-");
      if (subtypes.get(`${d}-${l}`)?.isNew) fail("version-required", code);
      fail("unknown-code", code);
    }
    const [d, t, l] = tuple;
    const domain = base.domains[d];
    const subtype = domain.subtypes[l];
    const c = base.controls;
    const unknown = {
      domain: d === c.unknownDomain, engagement: t === c.unknownEngagement, form: l[0] === "u",
      subtype: l === c.unknownSubtype || l === c.knownServiceUnknownSubtype || l.endsWith("unk"),
    };
    return {
      version: base.version, revision: base.revision, code,
      domain: meta(d, domain, "subtypes"), engagement: meta(t, base.engagements[t]),
      form: meta(l[0], base.forms[l[0]]), subtype: meta(l, subtype),
      unknown, partial: Object.values(unknown).some(Boolean),
    };
  }

  function parseState(key, raw) {
    if (raw === "?") {
      if (!key.required) fail("state", `${key.key}=? is for required keys only`);
      return { state: "unknown", values: [], complete: null };
    }
    if (raw === "~") {
      if (!key.naAllowed) fail("state", `${key.key} cannot be not-applicable`);
      return { state: "na", values: [], complete: null };
    }
    const marker = raw.endsWith("!") || raw.endsWith("+") ? raw.at(-1) : "";
    if (Boolean(marker) !== key.multi) fail("completeness", key.key);
    const values = (marker ? raw.slice(0, -1) : raw).split(".");
    if (values.length > key.maxValues) fail("value", `${key.key}: too many values`);
    values.forEach((v, i) => {
      if (!key.allowed.has(v)) fail("value", `${key.key}=${v}`);
      if (i && values[i - 1] === v) fail("duplicate", `${key.key} value ${v}`);
      if (i && values[i - 1] > v) fail("order", `${key.key} values`);
    });
    return { state: "asserted", values, complete: marker ? marker === "!" : null };
  }

  function checkConstraints(d, l, isNew, facets) {
    const at = k => (own(facets, k) ? facets[k] : undefined);
    const has = (k, v) => at(k)?.state === "asserted" && at(k).values.includes(v);
    const id = `${d}-${l}`;
    if (id === "gx-dpuz" && !(at("g")?.state === "asserted" && has("g", "puz"))) fail("C2", "dpuz needs g containing puz");
    if (id === "gx-dgam" && has("g", "puz")) fail("C3", "puzzle games use dpuz");
    if (!isNew) {
      const informative = Object.entries(facets).some(([k, f]) => {
        if (f.state === "na") return true;
        if (f.state !== "asserted") return false;
        return !(id === "gx-dpuz" && k === "g" && f.complete === false && f.values.join() === "puz");
      });
      if (!informative) fail("C1", "marked code adds nothing to the plain code");
    }
    if (id === "px-pbok" || id === "px-dbok") {
      const g = at("g");
      if (BOOK_FORMS_WITHOUT_GENRE.some(v => has("f", v)) && g && g.state !== "na") fail("C4", "this book form takes no fiction genre");
      if (g?.state === "na" && !BOOK_FORMS_WITHOUT_GENRE.some(v => has("f", v))) fail("C5", "g=~ needs a non-fiction book form");
    }
    if ((id === "cx-dvid" || id === "cx-eflm") && at("g")?.state === "na" && !has("st", "doc")) fail("C6", "g=~ only with st=doc");
    if (id === "ex-pssd" && at("md")?.state === "asserted" && at("if")?.state === "asserted") {
      const allowed = MEDIA_INTERFACES[at("md").values[0]] ?? [];
      if (!at("if").values.every(v => allowed.includes(v))) fail("C7", "interface not allowed for medium");
    }
  }

  function decodeMarked(code) {
    if (!MARKED.test(code)) fail("syntax", code);
    const [head, ...parts] = code.split(";");
    const [d, t, l] = head.slice(MARK.length).split("-");
    const subtype = subtypes.get(`${d}-${l}`);
    if (!subtype) fail("unknown-code", head);
    if (!subtype.engagements.includes(t)) fail("engagement", head);
    const set = facetSets.get(`${d}-${l}`);
    if (!set) fail("no-facet-set", head);
    if (set.status !== "tested-candidate") fail("hold", set.id);
    const facets = {};
    let previous = "";
    for (const part of parts) {
      const [name, raw] = part.split("=");
      if (name === previous) fail("duplicate", `key ${name}`);
      if (name < previous) fail("order", "keys");
      previous = name;
      const key = set.keys.get(name);
      if (!key) fail("unknown-key", name);
      facets[name] = parseState(key, raw);
    }
    for (const key of set.keys.values()) if (key.required && !own(facets, key.key)) fail("missing-required", key.key);
    checkConstraints(d, l, subtype.isNew, facets);
    return {
      version: ext.version, revision: ext.revision, code,
      base: { domain: d, engagement: t, subtype: l }, facets,
      engagementUnknown: t === base.controls.unknownEngagement,
    };
  }

  /** Version router. Input is never trimmed, case-folded or otherwise normalized. */
  function decode(input) {
    if (typeof input !== "string" || input.length > MAX_LENGTH || !/^[\x00-\x7f]*$/.test(input)) fail("input");
    if (input.startsWith(MARK)) return decodeMarked(input); // never retried without the mark
    if (!PLAIN.test(input)) fail("syntax", input);
    return decodePlain(input);
  }

  /**
   * Canonical encoder. Input: { base: {domain, engagement, subtype}, facets: {key: {state, values, complete}} }.
   * Sorts keys and values; never drops, adds or de-duplicates anything.
   */
  function encode(input) {
    if (!exactKeys(input, ["base", "facets"]) || !exactKeys(input.base, ["domain", "engagement", "subtype"]) || !isObject(input.facets))
      fail("encode-shape", "expected exactly base and facets");
    const { domain, engagement, subtype } = input.base;
    if (![domain, engagement, subtype].every(x => typeof x === "string" && /^[a-z0-9]+$/.test(x))) fail("encode-shape", "base");
    const plain = `${domain}-${engagement}-${subtype}`;
    const names = Object.keys(input.facets).sort();
    if (!names.length) { decodePlain(PLAIN.test(plain) ? plain : fail("syntax", plain)); return plain; }
    const parts = names.map(name => {
      const f = input.facets[name];
      if (!KEY.test(name) || !exactKeys(f, ["state", "values", "complete"]) || !Array.isArray(f.values)) fail("encode-shape", name);
      if (f.state === "unknown" || f.state === "na") {
        if (f.values.length || f.complete !== null) fail("encode-shape", `${name}: ${f.state} carries no values`);
        return `${name}=${f.state === "na" ? "~" : "?"}`;
      }
      if (f.state !== "asserted" || !f.values.length || !f.values.every(v => typeof v === "string" && TOKEN.test(v))) fail("encode-shape", name);
      if (![true, false, null].includes(f.complete) || (f.complete === null && f.values.length > 1)) fail("completeness", name);
      return `${name}=${[...f.values].sort().join(".")}${f.complete === null ? "" : f.complete ? "!" : "+"}`;
    });
    const code = `${MARK}${plain};${parts.join(";")}`;
    decode(code);
    return code;
  }

  /** Encoder input equivalent to a decode() result. */
  function toInput(result) {
    if (result.base) return { base: { ...result.base }, facets: structuredClone(result.facets) };
    return { base: { domain: result.domain.code, engagement: result.engagement.code, subtype: result.subtype.code }, facets: {} };
  }

  /** An omitted key is "unstated" (unknown), never false. */
  function getFacet(result, key) {
    return result.facets && own(result.facets, key) ? result.facets[key] : { state: "unstated", values: [], complete: null };
  }

  const revisions = ext.revisions;

  /**
   * Filter helper: "match" | "no-match" | "unknown" | "not-applicable".
   * A value outside the vocabulary is "unknown", never a negative. publishedRevision is the registry
   * revision stored with the code: a value added after it, or an unrecognized or missing revision
   * (when more than one exists), cannot be excluded either.
   */
  function match(result, key, value, { publishedRevision } = {}) {
    const f = getFacet(result, key);
    if (f.state === "na") return "not-applicable";
    if (f.state !== "asserted") return "unknown";
    if (f.values.includes(value)) return "match";
    if (f.complete === false) return "unknown";
    const { domain, subtype } = result.base;
    const known = facetSets.get(`${domain}-${subtype}`).keys.get(key).values.find(v => v.code === value);
    if (!known) return "unknown";
    const published = publishedRevision ?? (revisions.length === 1 ? revisions[0] : null);
    const then = revisions.indexOf(published);
    if (then < 0 || revisions.indexOf(known.since ?? revisions[0]) > then) return "unknown";
    return "no-match";
  }

  /** Short human-readable summary in "en" or "ko". */
  function summarize(result, lang = "en") {
    if (lang !== "en" && lang !== "ko") fail("language", lang);
    const ko = lang === "ko";
    const code = result.code;
    const { domain: d, engagement: t, subtype: l } = toInput(result).base;
    const added = ext.newSubtypes.find(s => s.dd === d && s.ssss === l);
    const label = x => (ko ? x.ko : x.label);
    const head = `${label(base.domains[d])} / ${label(base.engagements[t])} / ${label(added ?? base.domains[d].subtypes[l])}`;
    if (!result.facets) return `${code}: ${head}`;
    const set = facetSets.get(`${d}-${l}`);
    const facets = Object.entries(result.facets).map(([name, f]) => {
      const key = set.keys.get(name);
      const title = ko ? key.ko : key.en;
      if (f.state === "unknown") return `${title}: ${ko ? "미확인" : "unknown"}`;
      if (f.state === "na") return `${title}: ${ko ? "해당 없음" : "not applicable"}`;
      const names = f.values.map(v => { const x = key.values.find(y => y.code === v); return ko ? x.ko : x.en; }).join(", ");
      const note = f.complete === null ? "" : f.complete ? (ko ? " (전부)" : " (complete)") : (ko ? " (더 있을 수 있음)" : " (there may be others)");
      return `${title}: ${names}${note}`;
    });
    return `${code}: ${head}; ${facets.join("; ")}`;
  }

  return Object.freeze({
    decode, encode, toInput, getFacet, match, summarize,
    plainCodes: Object.freeze([...plainCodes.keys()]),
  });
}
