let selectedFile = null;
let analysisData = null;

const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const analyzeBtn = document.getElementById('analyzeBtn');
const scenarioOutput = document.getElementById('scenarioOutput');
const metaOutput = document.getElementById('metaOutput');
const framesEl = document.getElementById('frames');
const assetsEl = document.getElementById('assets');
const refreshPromptBtn = document.getElementById('refreshPromptBtn');
const exportBtn = document.getElementById('exportBtn');
const videoOutput = document.getElementById('videoOutput');

function initDnD() {
  ['dragenter', 'dragover'].forEach((name) => {
    dropZone.addEventListener(name, (e) => {
      e.preventDefault();
      dropZone.classList.add('drag');
    });
  });
  ['dragleave', 'drop'].forEach((name) => {
    dropZone.addEventListener(name, (e) => {
      e.preventDefault();
      dropZone.classList.remove('drag');
    });
  });
  dropZone.addEventListener('drop', (e) => {
    selectedFile = e.dataTransfer.files?.[0] || null;
    showFileName();
  });
  dropZone.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', () => {
    selectedFile = fileInput.files?.[0] || null;
    showFileName();
  });
}

function showFileName() {
  if (!selectedFile) return;
  metaOutput.textContent = `선택 파일: ${selectedFile.name}`;
}

function renderScenario(scenario) {
  scenarioOutput.textContent = JSON.stringify({
    incidentOverview: scenario.incidentOverview,
    causeOrVulnerability: scenario.causeOrVulnerability,
    resultAndActions: scenario.resultAndActions,
    insight: scenario.insight,
  }, null, 2);
}

function renderAssets(assets) {
  assetsEl.innerHTML = '';
  assets.forEach((asset) => {
    const item = document.createElement('div');
    item.innerHTML = `<img src="${asset.path}" alt="asset" /><small>${asset.description}</small>`;
    assetsEl.appendChild(item);
  });
}

function frameCard(frame, assets) {
  const div = document.createElement('div');
  div.className = 'frame';
  const options = ['<option value="">(없음)</option>']
    .concat(assets.map((a) => `<option value="${a.path}" ${a.path === frame.selectedAsset ? 'selected' : ''}>${a.description}</option>`))
    .join('');

  div.innerHTML = `
    <strong>${frame.frameNumber} - ${frame.section}</strong>
    <label>길이(초, 최대 10)
      <input type="number" min="1" max="10" value="${frame.durationSec}" data-k="durationSec" />
    </label>
    <label>내레이션(script)
      <textarea data-k="script">${frame.script}</textarea>
    </label>
    <label>자막(subtitle)
      <textarea data-k="subtitle">${frame.subtitle}</textarea>
    </label>
    <label>시각자료 선택
      <select data-k="selectedAsset">${options}</select>
    </label>
    <label>화면 프롬프트(자동 재생성 대상)
      <textarea data-k="visualPrompt">${frame.visualPrompt}</textarea>
    </label>
  `;

  [...div.querySelectorAll('[data-k]')].forEach((input) => {
    input.addEventListener('input', (e) => {
      const key = e.target.dataset.k;
      frame[key] = key === 'durationSec' ? Number(e.target.value) : e.target.value;
    });
  });

  return div;
}

function renderFrames() {
  framesEl.innerHTML = '';
  if (!analysisData) return;
  analysisData.storyboard.frames.forEach((frame) => {
    framesEl.appendChild(frameCard(frame, analysisData.extractedAssets));
  });
}

analyzeBtn.addEventListener('click', async () => {
  if (!selectedFile) {
    alert('PDF 파일을 먼저 선택하세요.');
    return;
  }

  const form = new FormData();
  form.append('file', selectedFile);
  const response = await fetch('/api/analyze', { method: 'POST', body: form });
  const json = await response.json();
  if (!json.ok) return;
  analysisData = json.data;

  metaOutput.textContent = JSON.stringify(analysisData.meta, null, 2);
  renderScenario(analysisData.scenario);
  renderAssets(analysisData.extractedAssets);
  renderFrames();
});

refreshPromptBtn.addEventListener('click', async () => {
  if (!analysisData) return;
  const form = new FormData();
  form.append('storyboard_json', JSON.stringify(analysisData.storyboard));
  const response = await fetch('/api/storyboard/refresh-prompts', { method: 'POST', body: form });
  const json = await response.json();
  if (json.ok) {
    analysisData.storyboard = json.data;
    renderFrames();
  }
});

exportBtn.addEventListener('click', async () => {
  if (!analysisData) return;
  const form = new FormData();
  form.append('storyboard_json', JSON.stringify(analysisData.storyboard));
  const response = await fetch('/api/video/export', { method: 'POST', body: form });
  const json = await response.json();
  if (!json.ok) return;
  videoOutput.innerHTML = `<a href="${json.data.downloadUrl}" download>MP4 다운로드</a>`;
});

initDnD();
