import { useSyncExternalStore } from "react";
import { en, type Key } from "./en";
import { hi } from "./hi";
import { hpoHi } from "./hpo.hi";

export type Lang = "en" | "hi";
export type { Key };
export const LANGS: Lang[] = ["en", "hi"];
export const LANG_NAME: Record<Lang, string> = { en: "English", hi: "हिन्दी" };
const STORE = "clario.lang";
const dict: Record<Lang, Record<Key, string>> = { en, hi };

function detect(): Lang {
  try {
    const s = localStorage.getItem(STORE);
    if (s === "en" || s === "hi") return s;
  } catch { /* storage blocked: fall through */ }
  return typeof navigator !== "undefined" && navigator.language?.toLowerCase().startsWith("hi") ? "hi" : "en";
}

let current: Lang = detect();
const listeners = new Set<() => void>();
if (typeof document !== "undefined") document.documentElement.lang = current;

export function getLang(): Lang { return current; }
export function setLang(l: Lang) {
  if (l === current) return;
  current = l;
  try { localStorage.setItem(STORE, l); } catch { /* ignore */ }
  if (typeof document !== "undefined") document.documentElement.lang = l;
  listeners.forEach((f) => f());
}
const subscribe = (f: () => void) => { listeners.add(f); return () => { listeners.delete(f); }; };

/** Re-renders the component when the language changes. */
export function useLang(): Lang { return useSyncExternalStore(subscribe, getLang, getLang); }

type Params = Record<string, string | number>;
const fill = (s: string, p?: Params) => {
  return p ? s.replace(/\{(\w+)\}/g, (_, k: string) => String(p[k] ?? `{${k}}`)) : s;
};

/** Translate a key in the current language. Works outside components; use useT() inside them so they re-render. */
export function t(key: Key, params?: Params): string { return fill(dict[current][key] ?? en[key], params); }
/** Plural: picks key_one when n is 1, else key_other. `n` is available as {n}. */
export function tn(base: string, n: number, params?: Params): string {
  return t(`${base}_${n === 1 ? "one" : "other"}` as Key, { n, ...params });
}

export function useT() {
  const lang = useLang();
  return { t, tn, lang };
}

/** Plain Hindi name for an HPO term in Hindi; otherwise the label as given. */
const LAY_EN: Record<string, string> = { "HP:0001025": "Hives" };
export function termLabel(hpoId: string | null | undefined, fallback: string): string {
  if (current === "en" && hpoId && LAY_EN[hpoId]) return LAY_EN[hpoId];
  return current === "hi" && hpoId && hpoHi[hpoId] ? hpoHi[hpoId] : fallback;
}

/** Second line under a term for the patient: everyday label, never the HPO code. In Hindi only when we have a
 * Hindi name (never the English clinical label). Null when it would repeat the name already shown. */
export function patientTermLine(hpoId: string | null | undefined, label: string, shown: string): string | null {
  if (!hpoId) return null;
  const line = current === "hi" ? hpoHi[hpoId] : (LAY_EN[hpoId] ?? label);
  if (!line) return null;
  const norm = (x: string) => x.replace(/^(not |no |नहीं )/i, "").trim().toLowerCase();
  return norm(line) === norm(shown) ? null : line;
}

/** Name of an extracted entity for the patient. In Hindi, a term with no Hindi name and no ontology code
 * (a trigger, a relative's condition) is shown as the patient's own words instead of an English clinical name. */
export function entityName(x: { hpo_id: string | null; canonical: string; quote?: string | null; family_history?: boolean }): string {
  if (x.family_history && x.quote) return x.quote;
  if (current === "hi" && !x.hpo_id && x.quote) return x.quote;
  return termLabel(x.hpo_id, x.canonical);
}

/** Entry texts the server writes in English when it imports documents ("Imported documents (3 pages)"). */
export function entryText(text: string): string {
  const m = /^Imported documents \((\d+) pages?\)$/.exec(text);
  return m ? tn("entry.imported", Number(m[1])) : text;
}
