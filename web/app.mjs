import { PRESETS, tokenize, protectedToken, wordCount, markingBudget, renderMeltdown, estimateEmphasis } from './core.mjs';

const $ = id => document.getElementById(id);
const transcript = $('transcript');
const tone = $('tone');
let words = [];
let currentPreset = 'frustrated';
let activeSession = null;
let statusTimer;

function notify(message) {
  clearTimeout(statusTimer);
  $('status').textContent = message;
  statusTimer = setTimeout(() => { $('status').textContent = ''; }, 6000);
}

function updateOutput() {
  const output = renderMeltdown(words, tone.value);
  $('output').textContent = output || 'Your words will appear here.';
  $('plain-preview').value = output;
  $('rich-preview').textContent = output;
  $('copy-output').disabled = words.length === 0;
  const count = words.filter(word => word.level > 0).length;
  $('budget').textContent = `${count} of ${wordCount(words)} words marked · 25% max`;
  document.querySelectorAll('[data-preset]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.preset === currentPreset)));
}

function drawWords() {
  const editor = $('word-editor');
  editor.replaceChildren();
  words.forEach((word, index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'word';
    button.textContent = word.text;
    button.dataset.level = word.level;
    button.disabled = protectedToken(word.text);
    button.title = button.disabled ? 'Code and file names stay unchanged' : 'Tap to cycle emphasis';
    button.setAttribute('aria-label', `${word.text}: ${['normal', 'light', 'strong', 'intense'][word.level]}${button.disabled ? ', protected text' : ', change emphasis'}`);
    button.addEventListener('click', () => {
      if (!word.level && words.filter(item => item.level > 0).length >= markingBudget(words)) {
        notify(wordCount(words) < 4 ? 'Add at least four words to mark one while keeping the 25% limit.' : 'At the 25% limit. Clear another word before marking this one.');
        return;
      }
      words[index].level = (word.level + 1) % 4;
      currentPreset = null;
      drawWords();
      editor.children[index]?.focus({ preventScroll: true });
    });
    editor.append(button);
  });
  updateOutput();
}

function applyPreset(name) {
  const preset = PRESETS[name];
  if (!preset || activeSession) return;
  currentPreset = name;
  transcript.value = preset.text;
  tone.value = preset.tone;
  words = tokenize(preset.text).map((word, index) => ({ ...word, level: preset.marks[index] || 0 }));
  drawWords();
}

document.querySelectorAll('[data-preset]').forEach(button => button.addEventListener('click', () => applyPreset(button.dataset.preset)));
transcript.addEventListener('input', () => {
  words = tokenize(transcript.value);
  currentPreset = null;
  drawWords();
});
tone.addEventListener('change', () => { currentPreset = null; updateOutput(); });
$('clear-emphasis').addEventListener('click', () => {
  words.forEach(word => { word.level = 0; });
  tone.value = 'firm';
  currentPreset = null;
  drawWords();
  notify('Emphasis cleared.');
});
$('copy-output').addEventListener('click', async () => {
  const output = renderMeltdown(words, tone.value);
  try {
    await navigator.clipboard.writeText(output);
    notify('Meltdown text copied. Paste into a plain-text field or rich-text editor.');
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents($('output'));
    selection.removeAllRanges();
    selection.addRange(range);
    $('output').focus();
    notify('Automatic copy is unavailable. The text is selected; use your browser’s Copy command.');
  }
});

$('copy-agent-prompt').addEventListener('click', async () => {
  const prompt = $('agent-prompt');
  try {
    await navigator.clipboard.writeText(prompt.textContent);
    $('agent-copy-status').textContent = 'Agent prompt copied. Paste it before your Meltdown text.';
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents(prompt);
    selection.removeAllRanges();
    selection.addRange(range);
    prompt.focus();
    $('agent-copy-status').textContent = 'Automatic copy is unavailable. The prompt is selected; use your browser’s Copy command.';
  }
});

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const AudioContext = window.AudioContext || window.webkitAudioContext;
const voiceAvailable = Boolean(window.isSecureContext && SpeechRecognition && AudioContext && navigator.mediaDevices?.getUserMedia);
const record = $('record');
const consent = $('voice-consent');
const voiceStatus = $('voice-status');
voiceStatus.textContent = voiceAvailable ? 'Enable browser dictation above to try it. Nothing starts until you tap.' : 'Voice is unavailable here. Try current Chrome or Safari over HTTPS, or use the editable examples.';
consent.disabled = !voiceAvailable;
consent.addEventListener('change', () => {
  if (!consent.checked && activeSession) stopVoice(true);
  record.disabled = !voiceAvailable || !consent.checked;
});

function setBusy(busy) {
  transcript.disabled = busy;
  document.querySelectorAll('[data-preset]').forEach(button => { button.disabled = busy; });
}

function cleanup(session) {
  if (session.cleaned) return;
  session.cleaned = true;
  clearTimeout(session.limitTimer);
  clearTimeout(session.endTimer);
  cancelAnimationFrame(session.animation);
  session.stream?.getTracks().forEach(track => track.stop());
  if (session.context && session.context.state !== 'closed') session.context.close().catch(() => {});
  session.samples.length = 0;
  session.segments.length = 0;
  if (activeSession !== session) return;
  activeSession = null;
  record.classList.remove('recording');
  record.setAttribute('aria-pressed', 'false');
  record.disabled = !voiceAvailable || !consent.checked;
  $('record-label').textContent = 'Start speaking';
  $('level-meter').value = 0;
  setBusy(false);
}

function finishVoice(session) {
  if (session.cleaned) return;
  if (session.segments.length && !session.cancelled && !session.error) {
    words = estimateEmphasis(session.segments, session.samples);
    transcript.value = words.map(word => word.before + word.text).join('').trim();
    tone.value = 'firm';
    currentPreset = null;
    drawWords();
    if (!session.error) voiceStatus.textContent = 'Done. Review the transcript and adjust emphasis before copying. Tone is yours to choose.';
  } else if (!session.error && !session.cancelled) {
    voiceStatus.textContent = 'No speech was recognized. Your previous text is unchanged. Try again or type your words.';
  }
  cleanup(session);
}

function stopVoice(cancel = false) {
  const session = activeSession;
  if (!session) return;
  session.cancelled = cancel;
  record.disabled = true;
  $('record-label').textContent = 'Finishing…';
  session.stream?.getTracks().forEach(track => track.stop());
  cancelAnimationFrame(session.animation);
  clearTimeout(session.limitTimer);
  if (!session.recognition) { cleanup(session); return; }
  if (cancel) {
    try { session.recognition.abort(); } catch { /* Already stopped. */ }
    voiceStatus.textContent = 'Recording stopped. Your previous text is unchanged.';
    cleanup(session);
  } else {
    try { session.recognition.stop(); } catch { finishVoice(session); }
    session.endTimer = setTimeout(() => {
      try { session.recognition.abort(); } catch { /* Already stopped. */ }
      finishVoice(session);
    }, 2500);
  }
}

record.addEventListener('click', async () => {
  if (activeSession) { stopVoice(); return; }
  if (!voiceAvailable || !consent.checked) return;
  const session = { samples: [], segments: [], cleaned: false, cancelled: false, lastBoundary: 0 };
  activeSession = session;
  setBusy(true);
  record.disabled = true;
  $('record-label').textContent = 'Allow microphone…';
  voiceStatus.textContent = 'Allow microphone access when your browser asks.';
  try {
    session.stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, autoGainControl: false, echoCancellation: false, noiseSuppression: false } });
    if (session.cleaned) { session.stream.getTracks().forEach(track => track.stop()); return; }
    session.context = new AudioContext();
    await session.context.resume();
    if (session.cleaned) return;
    const source = session.context.createMediaStreamSource(session.stream);
    const analyser = session.context.createAnalyser();
    analyser.fftSize = 2048;
    source.connect(analyser);
    const buffer = new Float32Array(analyser.fftSize);
    session.recognition = new SpeechRecognition();
    session.recognition.lang = 'en-US';
    session.recognition.continuous = true;
    session.recognition.interimResults = false;
    session.recognition.onstart = () => {
      if (session.cleaned) { session.recognition.abort(); return; }
      session.start = performance.now();
      record.disabled = false;
      record.classList.add('recording');
      record.setAttribute('aria-pressed', 'true');
      $('record-label').textContent = 'Stop speaking';
      voiceStatus.textContent = 'Listening. Say a short prompt, then tap Stop. Stops automatically after 30 seconds.';
      const measure = () => {
        if (session.cleaned || session.cancelled) return;
        analyser.getFloatTimeDomainData(buffer);
        const rms = Math.sqrt(buffer.reduce((sum, value) => sum + value * value, 0) / buffer.length);
        const db = 20 * Math.log10(Math.max(rms, 0.00001));
        session.samples.push({ time: (performance.now() - session.start) / 1000, db });
        $('level-meter').value = Math.max(0, Math.min(100, (db + 60) / 60 * 100));
        session.animation = requestAnimationFrame(measure);
      };
      measure();
      session.limitTimer = setTimeout(() => stopVoice(), 30000);
    };
    session.recognition.onresult = event => {
      if (session.cleaned || session.cancelled) return;
      for (let index = event.resultIndex; index < event.results.length; index++) {
        if (!event.results[index].isFinal) continue;
        const text = event.results[index][0].transcript.trim();
        if (!text) continue;
        // Result arrival time is an estimate, not speech-aligned timing.
        const end = (performance.now() - session.start) / 1000;
        session.segments.push({ text, start: session.lastBoundary, end });
        session.lastBoundary = end;
      }
    };
    session.recognition.onerror = event => {
      if (session.cleaned) return;
      session.error = true;
      const messages = {
        'not-allowed': 'Microphone or speech access was denied. Allow it in browser settings, then try again.',
        'service-not-allowed': 'Your browser blocked its speech service. Try a supported browser or edit an example.',
        'audio-capture': 'No microphone is available. Connect one, or use the text demo.',
        'network': 'The browser speech service could not connect. Try again, or use the editable examples.',
        'no-speech': 'No speech was detected. Move closer to the microphone and try again.',
        'aborted': 'Browser dictation stopped. Try again, or use the text demo.',
      };
      voiceStatus.textContent = messages[event.error] || 'Browser dictation could not finish. Try again, or edit an example.';
      finishVoice(session);
    };
    session.recognition.onend = () => finishVoice(session);
    session.recognition.start();
    // Some engines never emit start/end if their service cannot launch.
    session.endTimer = setTimeout(() => {
      if (session.start || session.cleaned) return;
      session.error = true;
      voiceStatus.textContent = 'The browser speech service did not start. Try again, or use the text demo.';
      try { session.recognition.abort(); } catch { /* Not running. */ }
      cleanup(session);
    }, 10000);
  } catch (error) {
    voiceStatus.textContent = error.name === 'NotAllowedError' ? 'Microphone access was denied. Allow it in browser settings, or use the text demo.' : 'Could not start browser dictation. Check your microphone, or use the editable examples.';
    cleanup(session);
  }
});

document.addEventListener('visibilitychange', () => { if (document.hidden) stopVoice(true); });
window.addEventListener('pagehide', () => stopVoice(true));
applyPreset('frustrated');
