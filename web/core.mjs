// Pure demo logic. No audio, network calls, or user data are retained here.
export const MARKING_FRACTION = 0.25;
export const PRESETS = {
  frustrated: { text: 'Okay, ... why is the login test still failing? I asked you to fix this yesterday.', marks: { 7: 2, 8: 2, 15: 1 }, tone: 'annoyed' },
  excited: { text: 'Oh, that finally works! This is exactly what I was hoping we could build.', marks: { 2: 2, 6: 1 }, tone: 'excited' },
  neutral: { text: 'Please keep the change small and leave auth_service.py exactly as it is.', marks: { 4: 1 }, tone: 'firm' },
};

export function tokenize(text) {
  return Array.from(text.matchAll(/(\s*)(\S+)/g), match => ({ before: match[1], text: match[2], level: 0 }));
}

export function protectedToken(text) {
  // Ignore terminal punctuation; preserve identifiers, paths, calls, and camelCase.
  const bare = text.replace(/[.,!?;:]+$/, '');
  return !/[\p{L}\p{N}]/u.test(text) || /[.\/_()\\*^+]|::|[a-z][A-Z]/.test(bare) || text.startsWith('/');
}

export function wordCount(words) { return words.filter(word => /[\p{L}\p{N}]/u.test(word.text)).length; }
export function markingBudget(words) { return Math.floor(wordCount(words) * MARKING_FRACTION); }

export function renderMeltdown(words, tone = 'firm') {
  let remaining = markingBudget(words);
  const safe = words.map(word => ({ ...word, level: !protectedToken(word.text) && word.level > 0 && remaining-- > 0 ? Math.min(3, Math.floor(word.level)) : 0 }));
  let output = '';
  for (let index = 0; index < safe.length;) {
    const word = safe[index];
    output += word.before;
    if (!word.level) { output += word.text; index++; continue; }
    let end = index + 1;
    let level = word.level;
    while (end < safe.length && safe[end].level === level && !safe[end].before.includes('\n')) {
      end++;
    }
    let phrase = safe.slice(index, end).map((item, offset) => (offset ? item.before : '') + item.text).join('');
    // The symbols themselves carry the signal; no rich-text rendering or caps.
    const punctuation = phrase.match(/[.,!?;:]+$/)?.[0] || '';
    if (punctuation) phrase = phrase.slice(0, -punctuation.length);
    const symbol = tone === 'excited' ? '!' : tone === 'annoyed' || tone === 'angry' ? '^' : '+';
    const marks = symbol.repeat(level);
    // Literal ! punctuation must not become another excitement delimiter.
    const escapeLiteral = text => symbol === '!' ? text.replaceAll('!', '\\!') : text;
    output += marks + escapeLiteral(phrase) + marks + escapeLiteral(punctuation);
    index = end;
  }
  if (/^[\/!#]/.test(output)) output = ' ' + output;
  return output;
}

function median(values) {
  if (!values.length) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  return (sorted[Math.floor((sorted.length - 1) / 2)] + sorted[Math.floor(sorted.length / 2)]) / 2;
}

// Browser recognition has no word timestamps. Spread words across their result
// interval and estimate relative loudness. This is deliberately NOT the native
// engine's pitch/rate/speaker-baseline scoring or a word alignment claim.
export function estimateEmphasis(segments, samples) {
  const words = [];
  const volumes = [];
  for (const segment of segments) {
    const tokens = tokenize(segment.text);
    tokens.forEach((word, index) => {
      if (words.length && index === 0) word.before = ' ';
      const start = segment.start + (segment.end - segment.start) * index / tokens.length;
      const end = segment.start + (segment.end - segment.start) * (index + 1) / tokens.length;
      const frames = samples.filter(sample => sample.time >= start && sample.time < end && sample.db > -60);
      volumes.push(frames.length ? median(frames.map(frame => frame.db)) : null);
      words.push(word);
    });
  }
  const voiced = volumes.filter(value => value !== null);
  const center = median(voiced);
  const scale = Math.max(3, median(voiced.map(value => Math.abs(value - center))) * 1.4826);
  const candidates = words.map((word, index) => ({ index, score: volumes[index] === null ? 0 : (volumes[index] - center) / scale }))
    .filter(item => item.score >= 1 && !protectedToken(words[item.index].text))
    .sort((a, b) => b.score - a.score).slice(0, markingBudget(words));
  for (const candidate of candidates) words[candidate.index].level = candidate.score >= 2.5 ? 3 : candidate.score >= 1.75 ? 2 : 1;
  return words;
}
