// PII Shield, browser version. A line-by-line port of piishield/shield.py;
// tests/test_js_parity.py checks that both give the same result on every labelled text.
(function (root) {
  "use strict";
  const TYPES = ["CARD", "ID", "EMAIL", "PHONE", "NAME"];
  const UP = "A-ZÀ-ÖØ-Þ", LO = "a-zß-öø-ÿ";
  const CAP = `[${UP}](?:'[${UP}])?[${LO}]+(?:[${UP}][${LO}]+)?(?:-[${UP}]?[${LO}]+)?`;
  const TOKEN = `(?<![${UP}${LO}0-9'])(?:${CAP}|[${UP}]{2,}(?:-[${UP}]{2,})?)(?![${UP}${LO}0-9])`;
  const LOWER_CUE = `(?:^|[^A-Za-z])(?:my name is|my name's|name:)[ \\t]+([${LO}]+(?: [${LO}/]+){0,4})`;
  const OBF_EMAIL = String.raw`(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+ ?(?:\[at\]|\(at\)| at ) ?[A-Za-z0-9-]+(?: ?(?:\[dot\]|\(dot\)| dot |\.) ?[A-Za-z0-9-]+)+(?![A-Za-z0-9-])`;
  const EMAIL = String.raw`(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![A-Za-z0-9-])`;
  const CARD = String.raw`(?<![0-9])[0-9](?:[ -]?[0-9]){12,18}(?![0-9])`;
  const MYKAD = String.raw`(?<![0-9A-Za-z-])([0-9]{2})([0-9]{2})([0-9]{2})-([0-9]{2})-([0-9]{4})(?![0-9A-Za-z])`;
  const ID12 = String.raw`(?<![0-9A-Za-z])([0-9]{2})([0-9]{2})([0-9]{2})([0-9]{6})(?![0-9A-Za-z])`;
  const SSN = String.raw`(?<![0-9A-Za-z-])([0-9]{3})-([0-9]{2})-([0-9]{4})(?![0-9A-Za-z-])`;
  const PASSPORT = String.raw`(?<![0-9A-Za-z])[A-Z]{1,2}[0-9]{6,8}(?![0-9A-Za-z])`;
  const PHONE = String.raw`(?<![A-Za-z0-9+/.-])(?:\+[0-9]{1,3}[ .-]?)?(?:\([0-9]{1,4}\)[ .-]?)?[0-9]{1,5}(?:[ .-]?[0-9]{2,5}){0,5}(?![0-9])`;
  const DATE_RE = /^(?:[0-9]{4}[-./][0-9]{1,2}[-./][0-9]{1,2}|[0-9]{1,2}[-./][0-9]{1,2}[-./][0-9]{4})$/;
  const PLACEHOLDER = String.raw`\[(CARD|ID|EMAIL|PHONE|NAME)_([0-9]+)\]`;
  const DOT_SPLIT = / ?(?:\[dot\]|\(dot\)| dot |\.) ?/i;

  const esc = s => s.replace(/[.*+?^${}()|[\]\\\/]/g, "\\$&");
  const all = (src, flags, text) => [...text.matchAll(new RegExp(src, "g" + (flags || "")))];
  const byLenDesc = list => [...list].sort((a, b) => b.length - a.length);
  const digitsOf = s => s.replace(/[^0-9]/g, "");

  function luhnOk(digits) {
    let total = 0;
    for (let i = 0; i < digits.length; i++) {
      let d = +digits[digits.length - 1 - i];
      if (i % 2 === 1) { d *= 2; if (d > 9) d -= 9; }
      total += d;
    }
    return total % 10 === 0;
  }
  function norm(tok) {
    const isUpper = tok === tok.toUpperCase() && tok !== tok.toLowerCase();
    return tok.length > 1 && isUpper ? tok[0] + tok.slice(1).toLowerCase() : tok;
  }
  function wordListRe(words) {
    return `(?<![a-z0-9])(?:${byLenDesc(words).map(esc).join("|")})(?![a-z0-9])`;
  }
  function lastEnd(src, text) {
    let last = -1;
    for (const m of all(src, "", text)) last = m.index + m[0].length;
    return last;
  }
  const ent = (type, start, end, value, rule) => ({ type, start, end, value, placeholder: "", rule });

  class PIIShield {
    constructor(cfg) {
      this.cfg = cfg;
      this.first = new Set(cfg.first_names);
      this.ambiguous = new Set(cfg.ambiguous_first_names);
      this.surnames = new Set(cfg.surnames);
      this.nonName = new Set(cfg.non_name_words);
      this.connectors = new Set(cfg.name_connectors);
      this.nameLike = new Set([...this.surnames, ...this.first, ...this.ambiguous]);
      this.stopWords = new Set(cfg.stop_words);
      this.lowerNonName = new Set(cfg.non_name_words.map(w => w.toLowerCase()));
      this.honorificRe = new RegExp(`(?:^|[^A-Za-z])(?:${byLenDesc(cfg.honorifics).map(esc).join("|")})\\.?\\s+$`);
      this.cueRe = new RegExp(`(?:^|[^A-Za-z])(?:${byLenDesc(cfg.name_cues).map(esc).join("|")})[,:]?\\s*$`, "i");
      this.phoneCtx = wordListRe(cfg.phone_context);
      this.phoneNeg = wordListRe(cfg.phone_negative_context);
      this.idCtx = wordListRe(cfg.id_context);
      this.passportCtx = wordListRe(cfg.passport_context);
      this.cardPrefixes = cfg.card_prefixes;
    }

    cardPrefixOk(d) {
      for (const p of this.cardPrefixes) {
        if (p.includes("-")) { const [lo, hi] = p.split("-"); const head = d.slice(0, lo.length); if (lo <= head && head <= hi) return true; }
        else if (d.startsWith(p)) return true;
      }
      return false;
    }
    findCards(text) {
      const out = [];
      for (const m of all(CARD, "", text)) {
        const d = digitsOf(m[0]);
        if (d.length >= 13 && d.length <= 19 && luhnOk(d) && this.cardPrefixOk(d)) out.push(ent("CARD", m.index, m.index + m[0].length, m[0], "luhn"));
      }
      return out;
    }
    static dateOk(mm, dd) { return +mm >= 1 && +mm <= 12 && +dd >= 1 && +dd <= 31; }
    findIds(text) {
      const out = [];
      for (const m of all(MYKAD, "", text)) if (PIIShield.dateOk(m[2], m[3])) out.push(ent("ID", m.index, m.index + m[0].length, m[0], "mykad"));
      for (const m of all(ID12, "", text)) {
        const pre = text.slice(Math.max(0, m.index - 30), m.index).toLowerCase();
        if (PIIShield.dateOk(m[2], m[3]) && lastEnd(this.idCtx, pre) >= 0) out.push(ent("ID", m.index, m.index + m[0].length, m[0], "mykad_nodash"));
      }
      for (const m of all(SSN, "", text)) {
        const [area, group, serial] = [m[1], m[2], m[3]];
        if (area !== "000" && area !== "666" && !area.startsWith("9") && group !== "00" && serial !== "0000") out.push(ent("ID", m.index, m.index + m[0].length, m[0], "ssn"));
      }
      for (const m of all(PASSPORT, "", text)) {
        const pre = text.slice(Math.max(0, m.index - 40), m.index).toLowerCase();
        if (lastEnd(this.passportCtx, pre) >= 0) out.push(ent("ID", m.index, m.index + m[0].length, m[0], "passport"));
      }
      return out;
    }
    findEmails(text) {
      const out = all(EMAIL, "", text).map(m => ent("EMAIL", m.index, m.index + m[0].length, m[0], "email"));
      for (const m of all(OBF_EMAIL, "i", text)) {
        const parts = m[0].split(DOT_SPLIT), tld = parts[parts.length - 1];
        if (!m[0].includes("@") && tld.length >= 2 && /^[A-Za-z]+$/.test(tld)) out.push(ent("EMAIL", m.index, m.index + m[0].length, m[0], "email_obfuscated"));
      }
      return out;
    }
    findPhones(text) {
      const out = [];
      for (const m of all(PHONE, "", text)) {
        const s = m[0], d = digitsOf(s);
        if (d.length < 8 || d.length > 15 || DATE_RE.test(s)) continue;
        if (d.length === 10 && ["1300", "1800", "1700"].includes(d.slice(0, 4))) continue;
        const pre = text.slice(Math.max(0, m.index - 30), m.index).toLowerCase();
        let neg = lastEnd(this.phoneNeg, pre);
        if (pre.slice(-3).includes("#")) neg = pre.length;
        const ctx = lastEnd(this.phoneCtx, pre);
        const shape = s[0] === "(" || (s[0] === "0" && d.length >= 9);
        if (s[0] === "+" || ctx > neg || (shape && neg < 0)) out.push(ent("PHONE", m.index, m.index + s.length, s, "phone"));
      }
      return out;
    }
    runs(text) {
      const runs = []; let cur = [];
      for (const m of all(TOKEN, "", text)) {
        const tok = norm(m[0]);
        if (this.nonName.has(tok)) { if (cur.length) runs.push(cur); cur = []; continue; }
        if (cur.length) {
          const prev = cur[cur.length - 1];
          const gap = text.slice(prev.index + prev[0].length, m.index);
          const inner = gap.length >= 2 ? gap.slice(1, -1) : "";
          const joined = gap === " " || (gap.startsWith(" ") && gap.endsWith(" ") && this.connectors.has(inner.toLowerCase()))
            || [" al-", " el-"].includes(gap.toLowerCase());
          if (joined && cur.length < 5) { cur.push(m); continue; }
          runs.push(cur);
        }
        cur = [m];
      }
      if (cur.length) runs.push(cur);
      return runs;
    }
    findNames(text) {
      const out = [];
      for (const run of this.runs(text)) {
        const words = run.map(m => norm(m[0]));
        const pre = text.slice(Math.max(0, run[0].index - 40), run[0].index);
        let first, rule;
        if (this.honorificRe.test(pre)) { rule = "honorific"; first = 0; }
        else if (this.cueRe.test(pre)) { rule = "cue"; first = 0; }
        else {
          const idx = [], amb = [], sur = [];
          words.forEach((w, i) => { if (this.first.has(w)) idx.push(i); if (this.ambiguous.has(w)) amb.push(i); if (this.surnames.has(w)) sur.push(i); });
          if (idx.length) { first = idx[0]; rule = "first_name"; }
          else if (amb.length && words.length >= 2 && new Set([...amb, ...sur]).size >= 2) { first = Math.min(...amb, ...sur); rule = "first_name"; }
          else if (words.length >= 2 && sur.length && sur[sur.length - 1] === words.length - 1) { first = 0; rule = "surname"; }
          else continue;
          while (first > 0 && this.nameLike.has(words[first - 1])) first -= 1;
        }
        const m0 = run[first], m1 = run[run.length - 1], end = m1.index + m1[0].length;
        out.push(ent("NAME", m0.index, end, text.slice(m0.index, end), rule));
      }
      for (const m of all(LOWER_CUE, "i", text)) {
        const words = m[1].split(" "), keep = [];
        for (const w of words) {
          if (this.stopWords.has(w.toLowerCase()) || this.lowerNonName.has(w.toLowerCase())) break;
          keep.push(w);
        }
        while (keep.length && this.connectors.has(keep[keep.length - 1].toLowerCase())) keep.pop();
        if (keep.length && keep[0].length >= 2) {
          const start = m.index + m[0].length - m[1].length, value = keep.join(" ");
          out.push(ent("NAME", start, start + value.length, value, "lowercase_cue"));
        }
      }
      return out;
    }
    findRepeatedNames(text, found) {
      const known = new Set();
      for (const e of found) for (const m of all(TOKEN, "", e.value)) {
        const tok = norm(m[0]);
        if (tok.length >= 3 && !this.nonName.has(tok)) known.add(tok);
      }
      const out = [];
      for (const run of this.runs(text)) {
        const end = run[run.length - 1].index + run[run.length - 1][0].length;
        if (found.some(e => run[0].index < e.end && e.start < end)) continue;
        const words = run.map(m => norm(m[0]));
        const hits = words.map((w, i) => (known.has(w) || this.nameLike.has(w) ? i : -1)).filter(i => i >= 0);
        if (words.some(w => known.has(w))) {
          const m0 = run[hits[0]];
          out.push(ent("NAME", m0.index, end, text.slice(m0.index, end), "repeat"));
        }
      }
      return out;
    }

    detect(text) {
      let names = this.findNames(text);
      names = names.concat(this.findRepeatedNames(text, names));
      const cands = [...this.findCards(text), ...this.findIds(text), ...this.findEmails(text), ...this.findPhones(text), ...names];
      cands.sort((a, b) => (TYPES.indexOf(a.type) - TYPES.indexOf(b.type)) || ((b.end - b.start) - (a.end - a.start)) || (a.start - b.start));
      const kept = [];
      for (const e of cands) if (kept.every(k => e.end <= k.start || e.start >= k.end)) kept.push(e);
      return kept.sort((a, b) => a.start - b.start);
    }
    static key(e) {
      if (["PHONE", "CARD", "ID"].includes(e.type)) return e.type + ":" + e.value.replace(/[^0-9A-Za-z]/g, "").toUpperCase();
      if (e.type === "EMAIL") return "EMAIL:" + e.value.toLowerCase();
      return "NAME:" + e.value;
    }
    redact(text, mode = "placeholder") {
      if (mode !== "placeholder" && mode !== "mask") throw new Error("mode must be 'placeholder' or 'mask'");
      const entities = this.detect(text), counters = Object.fromEntries(TYPES.map(t => [t, 0]));
      for (const m of all(PLACEHOLDER, "", text)) counters[m[1]] = Math.max(counters[m[1]], +m[2]);
      const seen = {}, mapping = {}, parts = []; let pos = 0;
      for (const e of entities) {
        if (mode === "mask") e.placeholder = `[${e.type}]`;
        else {
          const k = PIIShield.key(e);
          if (!(k in seen)) { counters[e.type] += 1; seen[k] = `[${e.type}_${counters[e.type]}]`; mapping[seen[k]] = e.value; }
          e.placeholder = seen[k];
        }
        parts.push(text.slice(pos, e.start), e.placeholder);
        pos = e.end;
      }
      parts.push(text.slice(pos));
      return { text: parts.join(""), entities, mapping };
    }
  }
  function restore(text, mapping) {
    return text.replace(new RegExp(PLACEHOLDER, "g"), m => (m in mapping ? mapping[m] : m));
  }

  const api = { PIIShield, restore, luhnOk, TYPES };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else Object.assign(root, api);
})(typeof window !== "undefined" ? window : globalThis);
