// Chuyển Âm — frontend
//
// Nối thẳng vào API ở backend/main.py. Không có framework, không build step.

const API = "http://127.0.0.1:8000/api";
const MAX_CHARS = 100000; // khớp MAX_TEXT_CHARS trong backend/config.py
const MIN_REF_SECONDS = 3;
const MAX_REF_SECONDS = 30;
const GAP_SECONDS = 0.15; // khớp GAP_SECONDS trong backend/config.py

const $ = (id) => document.getElementById(id);

const state = {
  voices: [],
  selected: "", // "" = giọng mặc định của engine (chỉ khi engine có giọng sẵn)
  // F5-TTS là zero-shot cloning: không có giọng riêng, luôn cần mẫu. Backend
  // báo qua /api/health; khi bật thì bỏ hẳn ô "Giọng mặc định" đi.
  needsReference: false,
  audio: null, // HTMLAudioElement của kết quả hiện tại
  blobUrl: null,
  recorder: null,
  chunks: [],
  sample: null, // WAV Blob đã chuyển đổi, sẵn sàng upload
  recTimer: null,
  meterCtx: null, // AudioContext của sóng trực tiếp
  meterRaf: null,
  heardSound: false, // có nghe thấy gì trong lúc ghi không
  streamCtx: null, // AudioContext phát các đoạn đang stream về
  sources: [], // các đoạn đã xếp lịch phát, giữ để dừng được
};

// =========================================================================
// Tiện ích
// =========================================================================

const fmtTime = (s) => {
  if (!isFinite(s)) return "0:00";
  const m = Math.floor(s / 60);
  return `${m}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
};

function showError(el, msg) {
  el.textContent = msg;
  el.hidden = !msg;
}

/** Đọc thông điệp lỗi mà FastAPI trả về, không nuốt mất chi tiết. */
async function errorMessage(res) {
  try {
    const data = await res.json();
    if (typeof data.detail === "string") return data.detail;
    // Lỗi 422 của Pydantic có detail là mảng.
    if (Array.isArray(data.detail)) return data.detail.map((d) => d.msg).join("; ");
  } catch {
    /* không phải JSON */
  }
  return `Lỗi máy chủ (HTTP ${res.status})`;
}

// =========================================================================
// Chuyển audio sang WAV
//
// Backend đọc mẫu bằng librosa/soundfile, mà soundfile KHÔNG đọc được WEBM —
// đúng định dạng MediaRecorder xuất ra — và máy không có ffmpeg để dự phòng.
// Nên phải chuyển sang WAV ngay tại trình duyệt: nó luôn giải mã được thứ
// chính nó vừa ghi, và WAV thì soundfile đọc chắc chắn.
// =========================================================================

async function toWavBlob(blob) {
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  try {
    const buf = await ctx.decodeAudioData(await blob.arrayBuffer());
    return encodeWav(downmixMono(buf), buf.sampleRate);
  } finally {
    ctx.close();
  }
}

function downmixMono(buf) {
  if (buf.numberOfChannels === 1) return buf.getChannelData(0);
  const out = new Float32Array(buf.length);
  for (let ch = 0; ch < buf.numberOfChannels; ch++) {
    const data = buf.getChannelData(ch);
    for (let i = 0; i < buf.length; i++) out[i] += data[i] / buf.numberOfChannels;
  }
  return out;
}

/** WAV mono PCM 16-bit. Backend tự resample về 24kHz nên giữ nguyên tần số gốc. */
function encodeWav(samples, sampleRate) {
  const buf = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buf);
  const str = (off, s) => {
    for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i));
  };

  str(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  str(8, "WAVEfmt ");
  view.setUint32(16, 16, true); // kích thước khối fmt
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true); // byte/giây
  view.setUint16(32, 2, true); // khối căn chỉnh
  view.setUint16(34, 16, true); // bit/mẫu
  str(36, "data");
  view.setUint32(40, samples.length * 2, true);

  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([buf], { type: "audio/wav" });
}

// =========================================================================
// Trạng thái backend
// =========================================================================

async function checkHealth() {
  try {
    const res = await fetch(`${API}/health`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const h = await res.json();
    state.needsReference = Boolean(h.needs_reference);
    $("status").dataset.state = "ok";
    $("status-text").textContent = `engine: ${h.engine} · device: ${h.device}`;
    return true;
  } catch (err) {
    $("status").dataset.state = "error";
    $("status-text").textContent = "Chưa kết nối được backend";
    console.error("Không gọi được /api/health:", err);
    return false;
  }
}

// =========================================================================
// Thư viện giọng
// =========================================================================

async function loadVoices() {
  try {
    const res = await fetch(`${API}/voices`);
    if (!res.ok) throw new Error(await errorMessage(res));
    state.voices = await res.json();
  } catch (err) {
    state.voices = [];
    console.error("Không nạp được thư viện giọng:", err);
  }
  renderVoices();
}

const ICON_MIC = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15a3 3 0 003-3V6a3 3 0 00-6 0v6a3 3 0 003 3z"/><path d="M6 11a6 6 0 0012 0M12 17v4"/></svg>`;
const ICON_TRASH = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M10 11v6M14 11v6M5 7l1 13h12l1-13M9 7V4h6v3"/></svg>`;

function voiceCard({ id, name, meta, deletable }) {
  const el = document.createElement("div");
  el.className = "voice-card" + (state.selected === id ? " is-selected" : "");
  el.innerHTML = `
    <div class="voice-icon">${ICON_MIC}</div>
    <div class="voice-body">
      <div class="voice-title">
        <p class="voice-name"></p>
        ${state.selected === id ? '<span class="dot"></span>' : ""}
      </div>
      <p class="voice-meta"></p>
    </div>`;
  // Tên do người dùng đặt — gán qua textContent để không dính HTML injection.
  el.querySelector(".voice-name").textContent = name;
  el.querySelector(".voice-meta").textContent = meta;

  el.addEventListener("click", () => {
    state.selected = id;
    $("voice").value = id;
    renderVoices();
  });

  if (deletable) {
    const del = document.createElement("button");
    del.className = "voice-del";
    del.innerHTML = ICON_TRASH;
    del.setAttribute("aria-label", `Xoá giọng ${name}`);
    del.addEventListener("click", (e) => {
      e.stopPropagation(); // đừng chọn giọng khi bấm xoá
      deleteVoice(id, name);
    });
    el.appendChild(del);
  }
  return el;
}

function renderVoices() {
  const list = $("voice-list");
  list.innerHTML = "";

  // Chỉ bày "Giọng mặc định" khi engine thật sự có giọng sẵn. Với F5-TTS thì
  // không — bày ra chỉ để bấm vào rồi báo lỗi là lừa người dùng.
  const options = state.needsReference ? [] : [{ id: "", name: "Giọng mặc định" }];

  if (!state.needsReference) {
    list.appendChild(
      voiceCard({
        id: "",
        name: "Giọng mặc định",
        meta: "Giọng sẵn của engine",
        deletable: false,
      })
    );
  }

  for (const v of state.voices) {
    list.appendChild(
      voiceCard({
        id: v.id,
        name: v.name,
        meta: `Mẫu ${v.duration.toFixed(1)} giây`,
        deletable: true,
      })
    );
    options.push({ id: v.id, name: v.name });
  }

  if (!list.children.length) {
    const p = document.createElement("p");
    p.className = "empty";
    p.textContent = "Chưa có giọng nào. Thêm một giọng để bắt đầu.";
    list.appendChild(p);
  }

  $("voice-count").textContent = String(options.length);

  // Nếu giọng đang chọn không còn hợp lệ, lùi về lựa chọn đầu tiên có thật.
  if (!options.some((o) => o.id === state.selected)) {
    state.selected = options.length ? options[0].id : "";
  }

  const sel = $("voice");
  sel.innerHTML = "";
  for (const v of options) {
    const opt = document.createElement("option");
    opt.value = v.id;
    opt.textContent = v.name;
    sel.appendChild(opt);
  }
  sel.value = state.selected;
  sel.disabled = options.length === 0;
  updateSpeakState();
}

/** Không có giọng nào thì không đọc được — F5-TTS bắt buộc phải có mẫu. */
function updateSpeakState() {
  const hasText = $("text").value.trim().length > 0;
  const hasVoice = !state.needsReference || state.voices.length > 0;
  $("speak").disabled = !(hasText && hasVoice);
}

async function deleteVoice(id, name) {
  if (!confirm(`Xoá giọng "${name}"? Không khôi phục được.`)) return;
  const res = await fetch(`${API}/voices/${id}`, { method: "DELETE" });
  if (!res.ok) {
    alert(await errorMessage(res));
    return;
  }
  if (state.selected === id) state.selected = ""; // quay về giọng mặc định
  await loadVoices();
}

// =========================================================================
// Tổng hợp giọng nói
// =========================================================================

/**
 * Đọc văn bản, phát từng đoạn NGAY khi backend tổng hợp xong đoạn đó.
 *
 * Tổng thời gian không đổi, nhưng câu đầu vang lên sau vài giây thay vì phải
 * chờ hết bài. Với bài dài đây là khác biệt giữa dùng được và tưởng app treo.
 *
 * Backend trả NDJSON: mỗi dòng một đoạn WAV base64 độc lập. Giải mã xong đoạn
 * nào là xếp lịch phát nối đuôi đoạn trước bằng Web Audio, nên không có khe hở
 * giữa các đoạn dù mạng/model trả về không đều.
 */
async function speak() {
  const text = $("text").value.trim();
  if (!text) return;

  showError($("tts-error"), "");
  stopPlayback();
  $("speak").disabled = true;
  $("result").hidden = false;

  const voiceName = state.selected
    ? state.voices.find((v) => v.id === state.selected)?.name ?? "?"
    : "mặc định";

  const actx = new (window.AudioContext || window.webkitAudioContext)();
  state.streamCtx = actx;
  const buffers = [];
  let nextStart = 0; // mốc thời gian của AudioContext để nối đoạn kế tiếp

  try {
    const res = await fetch(`${API}/tts/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, voice_id: state.selected || null }),
    });
    if (!res.ok) throw new Error(await errorMessage(res));

    const t0 = performance.now() / 1000;

    for await (const part of ndjson(res)) {
      const buf = await actx.decodeAudioData(b64ToBytes(part.audio).buffer);
      buffers.push(buf);

      if (part.i === 0) {
        // Model tạo audio CHẬM HƠN tốc độ phát (~1.2x thời gian thực). Phát
        // ngay từ đoạn đầu thì tiếng sẽ đuổi kịp khâu tổng hợp rồi đứt quãng
        // giữa các đoạn.
        //
        // Đoạn k phát lúc  T + (k-1)·a  và chỉ sẵn sàng lúc  k·e
        // (a = độ dài audio một đoạn, e = thời gian tạo một đoạn).
        // Cần T + (k-1)·a ≥ k·e với mọi k; chặt nhất ở k = n, cho ra:
        //     T = n·(e − a) + a
        // Lùi đúng chừng ấy là liền mạch, mà vẫn sớm hơn nhiều so với chờ hết.
        const e = performance.now() / 1000 - t0;
        const a = buf.duration;
        const headStart = Math.max(0, (part.n - 1) * (e - a));
        nextStart = actx.currentTime + headStart;
      }

      const at = Math.max(actx.currentTime + 0.05, nextStart);
      const src = actx.createBufferSource();
      src.buffer = buf;
      src.connect(actx.destination);
      src.start(at);
      state.sources.push(src);
      nextStart = at + buf.duration + GAP_SECONDS;

      $("speak-label").textContent = `Đang đọc ${part.i + 1}/${part.n}…`;
      $("result-meta").textContent = `24kHz · giọng: ${voiceName} · đoạn ${part.i + 1}/${part.n}`;
    }

    // Xong: ghép tất cả thành một WAV để có thanh tua, dạng sóng và nút tải.
    const full = concatBuffers(buffers, actx.sampleRate, GAP_SECONDS);
    const blob = encodeWav(full, actx.sampleRate);
    if (state.blobUrl) URL.revokeObjectURL(state.blobUrl); // tránh rò bộ nhớ
    state.blobUrl = URL.createObjectURL(blob);
    $("result-meta").textContent = `24kHz · giọng: ${voiceName}`;
    await mountPlayer(state.blobUrl, blob);
  } catch (err) {
    showError($("tts-error"), err.message);
  } finally {
    $("speak").disabled = false;
    $("speak-label").textContent = "Đọc văn bản";
  }
}

/** Đọc luồng NDJSON, trả từng object ngay khi đủ một dòng. */
async function* ndjson(res) {
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  let buf = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let nl;
    while ((nl = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, nl).trim();
      buf = buf.slice(nl + 1);
      if (line) yield JSON.parse(line);
    }
  }
  if (buf.trim()) yield JSON.parse(buf);
}

function b64ToBytes(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}

/** Nối các đoạn thành một mảng mẫu, chèn quãng nghỉ giống backend. */
function concatBuffers(buffers, sampleRate, gapSeconds) {
  const gap = Math.round(gapSeconds * sampleRate);
  const total =
    buffers.reduce((s, b) => s + b.length, 0) + gap * Math.max(0, buffers.length - 1);
  const out = new Float32Array(total);
  let at = 0;
  buffers.forEach((b, i) => {
    out.set(b.getChannelData(0), at);
    at += b.length + (i < buffers.length - 1 ? gap : 0);
  });
  return out;
}

/** Dừng mọi đoạn đang phát dở — gọi trước khi đọc lần mới. */
function stopPlayback() {
  state.sources.forEach((s) => {
    try {
      s.stop();
    } catch {
      /* đã dừng rồi */
    }
  });
  state.sources = [];
  if (state.streamCtx) {
    state.streamCtx.close();
    state.streamCtx = null;
  }
  if (state.audio) {
    state.audio.pause();
    state.audio = null;
  }
}

// =========================================================================
// Trình phát + dạng sóng
// =========================================================================

async function mountPlayer(url, blob) {
  if (state.audio) state.audio.pause();
  const audio = new Audio(url);
  state.audio = audio;

  setPlayIcon(false);
  $("progress-fill").style.width = "0%";
  $("t-cur").textContent = "0:00";
  $("playhead").hidden = true;

  audio.addEventListener("loadedmetadata", () => {
    $("t-total").textContent = fmtTime(audio.duration);
  });
  audio.addEventListener("timeupdate", () => {
    const pct = (audio.currentTime / audio.duration) * 100;
    $("progress-fill").style.width = `${pct}%`;
    $("t-cur").textContent = fmtTime(audio.currentTime);
    $("playhead").hidden = false;
    $("playhead").style.left = `${pct}%`;
  });
  audio.addEventListener("ended", () => setPlayIcon(false));

  await drawWave(blob);
}

function setPlayIcon(playing) {
  $("play-icon").innerHTML = playing
    ? '<path d="M7 5h4v14H7zM13 5h4v14h-4z" fill="currentColor" stroke="none"/>'
    : '<path d="M8 5l11 7-11 7z" fill="currentColor" stroke="none"/>';
  $("play").setAttribute("aria-label", playing ? "Tạm dừng" : "Phát");
}

/** Vẽ dạng sóng từ chính audio vừa nhận — không phải hình trang trí. */
async function drawWave(blob) {
  const canvas = $("wave");
  const ctx2d = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  canvas.width = w * dpr;
  canvas.height = h * dpr;
  ctx2d.scale(dpr, dpr);
  ctx2d.clearRect(0, 0, w, h);

  let data;
  try {
    const actx = new (window.AudioContext || window.webkitAudioContext)();
    const buf = await actx.decodeAudioData(await blob.arrayBuffer());
    data = buf.getChannelData(0);
    actx.close();
  } catch {
    return; // không vẽ được thì thôi, trình phát vẫn chạy
  }

  const barW = 3;
  const gap = 1;
  const bars = Math.floor(w / (barW + gap));
  const step = Math.floor(data.length / bars);

  ctx2d.fillStyle = "#ffbf00";
  for (let i = 0; i < bars; i++) {
    let peak = 0;
    for (let j = 0; j < step; j++) {
      peak = Math.max(peak, Math.abs(data[i * step + j] || 0));
    }
    const barH = Math.max(2, peak * (h - 16));
    ctx2d.fillRect(i * (barW + gap), (h - barH) / 2, barW, barH);
  }
}

function seek(e) {
  if (!state.audio || !isFinite(state.audio.duration)) return;
  const rect = e.currentTarget.getBoundingClientRect();
  const pct = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
  state.audio.currentTime = pct * state.audio.duration;
}

// =========================================================================
// Ghi âm mẫu giọng
// =========================================================================

/**
 * Vẽ sóng trực tiếp từ micro trong lúc ghi.
 *
 * Không phải trang trí: nếu các cột nhảy theo giọng thì luồng thu chắc chắn
 * đang chạy. Người nói mà màn hình đứng im thì không biết máy có nghe không.
 */
function startMeter(stream) {
  const actx = new (window.AudioContext || window.webkitAudioContext)();
  const analyser = actx.createAnalyser();
  analyser.fftSize = 64;
  analyser.smoothingTimeConstant = 0.6;
  actx.createMediaStreamSource(stream).connect(analyser);

  const canvas = $("rec-wave");
  const ctx2d = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  canvas.width = w * dpr;
  canvas.height = h * dpr;
  ctx2d.scale(dpr, dpr);

  const BARS = 13;
  const data = new Uint8Array(analyser.frequencyBinCount);
  const barW = 4;
  const gap = (w - BARS * barW) / (BARS - 1);

  // roundRect chỉ có từ Safari 16+. Thiếu nó thì draw() ném lỗi mỗi khung
  // hình và sóng đứng im — đúng triệu chứng ta đang sửa. Lùi về góc vuông.
  const bar = (x, y, bw, bh) => {
    ctx2d.beginPath();
    if (ctx2d.roundRect) ctx2d.roundRect(x, y, bw, bh, 2);
    else ctx2d.rect(x, y, bw, bh);
    ctx2d.fill();
  };

  const draw = () => {
    state.meterRaf = requestAnimationFrame(draw);
    analyser.getByteFrequencyData(data);
    ctx2d.clearRect(0, 0, w, h);
    ctx2d.fillStyle = "#ffbf00";

    let loudest = 0;
    for (let i = 0; i < BARS; i++) {
      const v = data[i] / 255;
      loudest = Math.max(loudest, v);
      const barH = Math.max(3, v * h);
      bar(i * (barW + gap), (h - barH) / 2, barW, barH);
    }
    if (loudest > 0.02) state.heardSound = true;
  };
  draw();

  state.meterCtx = actx;
}

function stopMeter() {
  cancelAnimationFrame(state.meterRaf);
  state.meterRaf = null;
  if (state.meterCtx) {
    state.meterCtx.close();
    state.meterCtx = null;
  }
  const canvas = $("rec-wave");
  canvas.getContext("2d").clearRect(0, 0, canvas.width, canvas.height);
}

function resetRecorder() {
  clearInterval(state.recTimer);
  stopMeter();
  if (state.recorder && state.recorder.state !== "inactive") state.recorder.stop();
  state.recorder = null;
  state.chunks = [];
  state.sample = null;
  state.heardSound = false;
  $("rec-area").dataset.state = "idle";
  $("rec-timer").textContent = "0:00";
  $("rec-help").innerHTML = `Ghi âm ${MIN_REF_SECONDS} đến ${MAX_REF_SECONDS} giây.<br>Đọc tự nhiên, tránh tiếng ồn.`;
  updateSaveState();
}

async function startRecording() {
  showError($("modal-error"), "");
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (err) {
    // Người dùng từ chối quyền, hoặc trang không chạy trên localhost/https.
    showError($("modal-error"), "Không truy cập được micro. Kiểm tra quyền micro của trình duyệt.");
    return;
  }

  state.chunks = [];
  state.heardSound = false;
  const rec = new MediaRecorder(stream);
  state.recorder = rec;

  rec.ondataavailable = (e) => e.data.size && state.chunks.push(e.data);
  rec.onstop = async () => {
    stream.getTracks().forEach((t) => t.stop()); // tắt đèn micro
    clearInterval(state.recTimer);
    stopMeter();
    try {
      state.sample = await toWavBlob(new Blob(state.chunks, { type: rec.mimeType }));
      $("rec-area").dataset.state = "done";
      $("rec-help").textContent = "Đã ghi xong. Bấm micro để ghi lại.";
      // Micro mở nhưng không nghe thấy gì: gần như luôn là nhầm thiết bị đầu
      // vào. Nói ngay còn hơn để backend trả "gần như im lặng" sau khi lưu.
      if (!state.heardSound) {
        showError(
          $("modal-error"),
          "Không nghe thấy âm thanh nào trong lúc ghi. Kiểm tra micro đang chọn trong Cài đặt hệ thống."
        );
      }
    } catch (err) {
      showError($("modal-error"), "Không xử lý được bản ghi. Thử ghi lại.");
      $("rec-area").dataset.state = "idle";
    }
    updateSaveState();
  };

  rec.start();
  startMeter(stream);
  $("rec-area").dataset.state = "recording";
  $("rec-help").textContent = "Đang ghi… bấm lại để dừng.";

  const t0 = Date.now();
  state.recTimer = setInterval(() => {
    const secs = (Date.now() - t0) / 1000;
    $("rec-timer").textContent = fmtTime(secs);
    // Tự dừng ở mức tối đa — backend cắt bớt phần thừa, ghi thêm chỉ phí.
    if (secs >= MAX_REF_SECONDS) rec.stop();
  }, 100);
}

function toggleRecording() {
  if (state.recorder && state.recorder.state === "recording") {
    state.recorder.stop();
  } else {
    startRecording();
  }
}

async function pickFile(file) {
  showError($("modal-error"), "");
  try {
    state.sample = await toWavBlob(file);
    $("rec-area").dataset.state = "done";
    $("rec-timer").textContent = "—";
    $("rec-help").textContent = `Đã chọn: ${file.name}`;
  } catch {
    showError($("modal-error"), "Không đọc được file âm thanh này.");
    state.sample = null;
  }
  updateSaveState();
}

/**
 * Khoá nút Lưu khi chưa đủ dữ kiện — và NÓI RÕ còn thiếu gì.
 *
 * Nút xám câm là cái bẫy: thiếu bản ghi hay thiếu tên giọng đều xám như
 * nhau, người dùng gõ xong nội dung thấy nút vẫn xám thì tưởng ô nội dung
 * hỏng, trong khi thứ thiếu nằm ở chỗ khác.
 */
function updateSaveState() {
  const missing = [];
  if (!state.sample) missing.push("bản ghi âm");
  if (!$("v-name").value.trim()) missing.push("tên giọng");
  if (!$("v-reftext").value.trim()) missing.push("nội dung vừa đọc");

  $("v-save").disabled = missing.length > 0;
  $("save-hint").textContent = missing.length ? `Còn thiếu: ${missing.join(", ")}` : "";
}

async function saveVoice() {
  showError($("modal-error"), "");
  $("v-save").disabled = true;
  $("v-save").textContent = "Đang lưu…";

  const fd = new FormData();
  fd.append("name", $("v-name").value.trim());
  fd.append("ref_text", $("v-reftext").value.trim());
  fd.append("sample", state.sample, "mau.wav");

  try {
    const res = await fetch(`${API}/voices`, { method: "POST", body: fd });
    // 400 ở đây là lỗi người dùng sửa được (mẫu quá ngắn, im lặng) — hiện
    // nguyên văn thông điệp tiếng Việt từ backend/audio.py.
    if (!res.ok) throw new Error(await errorMessage(res));

    const v = await res.json();
    closeModal();
    await loadVoices();
    state.selected = v.id; // chọn luôn giọng vừa tạo
    $("voice").value = v.id;
    renderVoices();
  } catch (err) {
    showError($("modal-error"), err.message);
  } finally {
    $("v-save").textContent = "Lưu giọng";
    updateSaveState();
  }
}

function openModal() {
  $("v-name").value = "";
  $("v-reftext").value = "";
  showError($("modal-error"), "");
  resetRecorder();
  $("overlay").hidden = false;
  $("v-name").focus();
}

function closeModal() {
  resetRecorder();
  $("overlay").hidden = true;
}

// =========================================================================
// Nối sự kiện
// =========================================================================

const nf = new Intl.NumberFormat("vi-VN");

$("text").addEventListener("input", () => {
  const len = $("text").value.length;
  $("counter").textContent = `${nf.format(len)} / ${nf.format(MAX_CHARS)} ký tự`;
  $("counter").classList.toggle("near-limit", len > MAX_CHARS * 0.9);
  updateSpeakState();
});

$("speak").addEventListener("click", speak);
$("voice").addEventListener("change", (e) => {
  state.selected = e.target.value;
  renderVoices();
});

$("play").addEventListener("click", () => {
  if (!state.audio) return;
  if (state.audio.paused) {
    state.audio.play();
    setPlayIcon(true);
  } else {
    state.audio.pause();
    setPlayIcon(false);
  }
});
$("progress").addEventListener("click", seek);
$("wave-wrap").addEventListener("click", seek);

function saveAs(url, name) {
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
}

$("download").addEventListener("click", () => {
  if (state.blobUrl) saveAs(state.blobUrl, "chuyenam.wav");
});

// MP3 phải nhờ backend mã hoá (trình duyệt không có bộ mã hoá MP3). Gửi WAV
// đã có sẵn đi chuyển đổi — KHÔNG gọi lại /api/tts, vì đó là bắt model đọc
// lại từ đầu để ra đúng thứ đang nằm trong bộ nhớ.
$("download-mp3").addEventListener("click", async () => {
  if (!state.blobUrl) return;
  const btn = $("download-mp3");
  btn.disabled = true;
  try {
    const wav = await (await fetch(state.blobUrl)).blob();
    const fd = new FormData();
    fd.append("file", wav, "chuyenam.wav");
    const res = await fetch(`${API}/convert/mp3`, { method: "POST", body: fd });
    if (!res.ok) throw new Error(await errorMessage(res));
    const url = URL.createObjectURL(await res.blob());
    saveAs(url, "chuyenam.mp3");
    URL.revokeObjectURL(url);
  } catch (err) {
    showError($("tts-error"), err.message);
  } finally {
    btn.disabled = false;
  }
});

$("add-voice").addEventListener("click", openModal);
$("modal-close").addEventListener("click", closeModal);
$("modal-cancel").addEventListener("click", closeModal);
$("overlay").addEventListener("click", (e) => e.target === $("overlay") && closeModal());
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !$("overlay").hidden) closeModal();
});

$("rec-btn").addEventListener("click", toggleRecording);
$("upload-btn").addEventListener("click", () => $("file-input").click());
$("file-input").addEventListener("change", (e) => e.target.files[0] && pickFile(e.target.files[0]));
$("v-name").addEventListener("input", updateSaveState);
$("v-reftext").addEventListener("input", updateSaveState);
$("v-save").addEventListener("click", saveVoice);

// =========================================================================

(async function init() {
  if (await checkHealth()) await loadVoices();
})();
