// The window in the language of who sits at it. The English sentence is the key: one without a translation stays as it is written in the code.
export const LANGUAGES = ['it', 'es', 'fr', 'de', 'ar', 'ca', 'cs', 'da', 'el', 'fi', 'he', 'hi', 'hr', 'hu', 'id', 'ja', 'ko', 'ms', 'nb', 'nl', 'pl', 'pt-BR', 'pt-PT', 'ro', 'ru', 'sk', 'sv', 'th', 'tr', 'uk', 'vi', 'zh-Hans', 'zh-Hant'];
let said = {};

/** `values` fill the {holes} of the sentence. */
export const t = (english, values = {}) => (said[english] ?? english).replace(/\{(\w+)\}/g, (hole, k) => values[k] ?? hole);
/** The same object with every sentence in it translated, its {holes} left open. */
export const spoken = (words) => (typeof words === 'string' ? said[words] ?? words : Object.fromEntries(Object.entries(words).map(([k, v]) => [k, spoken(v)])));

/** The first of `wanted` (navigator.languages) that there is, or 'en'. */
export function nearest(wanted) {
  for (const tag of wanted) {
    const [of, ...rest] = tag.split(/[-_]/), more = rest.join('-');
    const code = { zh: /Hant|TW|HK|MO/i.test(more) ? 'zh-Hant' : 'zh-Hans', pt: /PT/i.test(more) ? 'pt-PT' : 'pt-BR', no: 'nb', nn: 'nb', iw: 'he', in: 'id' }[of] ?? of;
    if (code === 'en' || LANGUAGES.includes(code)) return code;
  }
  return 'en';
}
/** `folder`: where the files of the languages are. */
export async function speak(folder, wanted) {
  const code = nearest(wanted);
  said = code === 'en' ? {} : await fetch(`${folder}/${code}.json`).then((r) => (r.ok ? r.json() : {}), () => ({}));
  return code;
}
