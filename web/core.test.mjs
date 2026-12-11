import { test } from 'node:test';
import assert from 'node:assert/strict';
import { tokenize, protectedToken, renderMarkdown, markingBudget, estimateEmphasis, PRESETS } from './core.mjs';

test('preset output has meaningful emphasis within the 25% word limit', () => {
  for (const preset of Object.values(PRESETS)) {
    const words = tokenize(preset.text).map((word, index) => ({ ...word, level: preset.marks[index] || 0 }));
    assert.ok(words.filter(word => word.level).length <= markingBudget(words));
    assert.match(renderMarkdown(words, preset.tone), /\*/);
  }
});

test('code tokens and literal asterisks survive rendering without HTML interpretation', () => {
  const words = tokenize('Please fix auth_service.py getUser() src/auth.js foo::bar and <script> *literal* now');
  words[2].level = 3;
  words[3].level = 3;
  words[8].level = 1;
  const output = renderMarkdown(words);
  assert.ok(output.includes('auth_service.py getUser() src/auth.js foo::bar'));
  assert.ok(output.includes('<script>'));
  assert.ok(output.includes('\\*literal\\*'));
  for (const token of ['auth_service.py', 'getUser()', 'src/auth.js', 'foo::bar', 'camelCase.', '/tmp', 'v1.0', 'C:\\Windows', '\\\\server\\share']) assert.equal(protectedToken(token), true);
  assert.equal(protectedToken('yesterday.'), false);
});

test('rendering enforces marking budget, tone threshold, and safe command prefixes', () => {
  const words = tokenize('!please really fix this login issue right now').map(word => ({ ...word, level: 3 }));
  assert.equal(renderMarkdown(words), '***!PLEASE REALLY*** fix this login issue right now');
  assert.equal(renderMarkdown(tokenize('/command')), ' /command');
  assert.equal(renderMarkdown(tokenize('#heading')), ' #heading');
  assert.equal(renderMarkdown(tokenize('!shell')), ' !shell');
  assert.equal(renderMarkdown(tokenize('Please fix this test'), 'frustrated'), 'Please fix this test');
  const strong = tokenize('Please fix this test'); strong[1].level = 2;
  assert.equal(renderMarkdown(strong, 'frustrated'), '[frustrated] Please **fix** this test [/]');
});

test('punctuation stays outside marks and line breaks are preserved', () => {
  const words = tokenize('Please fix this\nnow!'); words[3].level = 3;
  assert.equal(renderMarkdown(words), 'Please fix this\n***NOW***!');
});

test('adjacent words keep their individually selected emphasis levels', () => {
  const words = tokenize('Please really fix this test for me now');
  words[1].level = 1; words[2].level = 3;
  assert.equal(renderMarkdown(words), 'Please *really* ***FIX*** this test for me now');
});

test('standalone punctuation cannot produce empty emphasis delimiters', () => {
  const words = tokenize('Please pause ... then fix this test now'); words[2].level = 2;
  assert.equal(renderMarkdown(words), 'Please pause ... then fix this test now');
  for (const token of ['...', '…', '!', '**', '—']) assert.equal(protectedToken(token), true);
});

test('relative loudness detects a loud word, not a uniformly loud utterance', () => {
  const segment = [{ text: 'please fix the broken login test right now', start: 0, end: 8 }];
  const samples = Array.from({ length: 80 }, (_, i) => ({ time: i / 10, db: i >= 30 && i < 40 ? -12 : -36 }));
  const words = estimateEmphasis(segment, samples);
  assert.deepEqual(words.filter(word => word.level).map(word => word.text), ['broken']);
  assert.equal(words[3].level, 3);
  assert.equal(estimateEmphasis(segment, samples.map(sample => ({ ...sample, db: -12 }))).filter(word => word.level).length, 0);
  assert.equal(estimateEmphasis(segment, []).filter(word => word.level).length, 0);
});
