import { test } from 'node:test';
import assert from 'node:assert/strict';
import { tokenize, protectedToken, wordCount, renderMeltdown, markingBudget, estimateEmphasis, PRESETS } from './core.mjs';

test('preset output has meaningful emphasis within the 25% word limit', () => {
  for (const preset of Object.values(PRESETS)) {
    const words = tokenize(preset.text).map((word, index) => ({ ...word, level: preset.marks[index] || 0 }));
    assert.ok(words.filter(word => word.level).length <= markingBudget(words));
    assert.ok(renderMeltdown(words, preset.tone).includes({ firm: '+', excited: '!', annoyed: '^' }[preset.tone]));
  }
});

test('code tokens and literal symbols survive verbatim without HTML interpretation', () => {
  const words = tokenize('Please fix auth_service.py getUser() src/auth.js foo::bar and <script> *literal* now');
  words[2].level = 3;
  words[3].level = 3;
  words[8].level = 1;
  const output = renderMeltdown(words);
  assert.ok(output.includes('auth_service.py getUser() src/auth.js foo::bar'));
  assert.ok(output.includes('<script>'));
  assert.ok(output.includes('*literal*'));
  for (const token of ['auth_service.py', 'getUser()', 'src/auth.js', 'foo::bar', 'camelCase.', '/tmp', 'v1.0', 'C:\\Windows', '\\\\server\\share']) assert.equal(protectedToken(token), true);
  assert.equal(protectedToken('yesterday.'), false);
});

test('rendering enforces marking budget and safe command prefixes', () => {
  const words = tokenize('!please really fix this login issue right now').map(word => ({ ...word, level: 3 }));
  assert.equal(renderMeltdown(words), '+++!please really+++ fix this login issue right now');
  assert.equal(renderMeltdown(tokenize('/command')), ' /command');
  assert.equal(renderMeltdown(tokenize('#heading')), ' #heading');
  assert.equal(renderMeltdown(tokenize('!shell')), ' !shell');
  assert.equal(renderMeltdown(tokenize('Please fix this test'), 'annoyed'), 'Please fix this test');
  const strong = tokenize('Please fix this test'); strong[1].level = 2;
  assert.equal(renderMeltdown(strong, 'annoyed'), 'Please ^^fix^^ this test');
});

test('punctuation stays outside marks and line breaks are preserved', () => {
  const words = tokenize('Please fix this\nnow!'); words[3].level = 3;
  assert.equal(renderMeltdown(words), 'Please fix this\n+++now+++!');
});

test('adjacent words keep their individually selected emphasis levels', () => {
  const words = tokenize('Please really fix this test for me now');
  words[1].level = 1; words[2].level = 3;
  assert.equal(renderMeltdown(words), 'Please +really+ +++fix+++ this test for me now');
});

test('standalone punctuation cannot produce empty emphasis delimiters', () => {
  const words = tokenize('Please pause ... then fix this test now'); words[2].level = 2;
  assert.equal(renderMeltdown(words), 'Please pause ... then fix this test now');
  for (const token of ['...', '…', '!', '**', '—']) assert.equal(protectedToken(token), true);
});

test('Meltdown wraps all three symbol families at each intensity without caps or tone tags', () => {
  for (const [tone, symbol] of [['firm', '+'], ['excited', '!'], ['annoyed', '^'], ['angry', '^']]) {
    for (const level of [1, 2, 3]) {
      const words = tokenize('Please keep these words'); words[1].level = level;
      const marks = symbol.repeat(level);
      assert.equal(renderMeltdown(words, tone), `Please ${marks}keep${marks} these words`);
    }
  }
  const words = tokenize('Please Keep these words'); words[1].level = 3;
  assert.equal(renderMeltdown(words), 'Please +++Keep+++ these words');
  assert.ok(renderMeltdown(tokenize(PRESETS.frustrated.text)).includes('...'));
});

test('literal plus notation and C++ are not wrapped again', () => {
  const words = tokenize('Please keep +existing+ C++ and a+b exactly as written');
  words[2].level = 3; words[3].level = 3; words[5].level = 3;
  assert.equal(renderMeltdown(words), 'Please keep +existing+ C++ and a+b exactly as written');
  for (const token of ['+existing+', '++existing++', '+++existing+++', 'C++', 'a+b']) assert.equal(protectedToken(token), true);
});

test('Meltdown preserves phrase spans and guards generated command-like excitement', () => {
  const words = tokenize('Please keep these words exactly as I said'); words[1].level = 2; words[2].level = 2;
  assert.equal(renderMeltdown(words, 'excited'), 'Please !!keep these!! words exactly as I said');
  const leading = tokenize('Keep these words please'); leading[0].level = 3;
  assert.equal(renderMeltdown(leading, 'excited'), ' !!!Keep!!! these words please');
});

test('literal exclamation marks remain separate from excitement delimiters', () => {
  const words = tokenize('Please fix this now!'); words[3].level = 1;
  assert.equal(renderMeltdown(words, 'excited'), 'Please fix this !now!\\!');
  const phrase = tokenize('Please wow! okay keep these words as written'); phrase[1].level = 2; phrase[2].level = 2;
  assert.equal(renderMeltdown(phrase, 'excited'), 'Please !!wow\\! okay!! keep these words as written');
});

test('long pauses and punctuation are not words and cannot inflate the marking budget', () => {
  const words = tokenize('Please fix this … !!!'); words[1].level = 3;
  assert.equal(wordCount(words), 3);
  assert.equal(markingBudget(words), 0);
  assert.equal(renderMeltdown(words), 'Please fix this … !!!');
  assert.equal(markingBudget(tokenize('Please fix this now …')), 1);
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
