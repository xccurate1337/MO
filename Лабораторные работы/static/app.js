(function () {
  'use strict';

  const state = {
    currentChatId: null,
    chats: {},
    mode: 'rag',
    topK: 5,
    distanceThreshold: 1.50,
    chatModel: 'ministral-3:3b',
    embedModel: 'nomic-embed-text',
    showCitations: false,
    systemPrompt: 'Ты — полезный AI-ассистент. Отвечай подробно, понятно и структурированно. Используй контекст из базы знаний только тогда, когда он относится к вопросу пользователя; если вопрос из другой области, отвечай по своим знаниям без вывода данных из базы.',
    isGenerating: false,
    ttsEngine: 'f5tts',
    ttsVoice: 'jarvis',
    ttsAutoplay: false,
  };

  const DOM = {
    sidebar: document.getElementById('sidebar'),
    btnCollapseSidebar: document.getElementById('btn-collapse-sidebar'),
    btnMobileSidebarToggle: document.getElementById('btn-mobile-sidebar-toggle'),
    btnNewChat: document.getElementById('btn-new-chat'),
    chatHistoryList: document.getElementById('chat-history-list'),
    btnClearHistory: document.getElementById('btn-clear-history'),

    statusOllamaDot: document.querySelector('#status-ollama .status-dot') || document.getElementById('dot-ollama'),
    badgeOllama: document.getElementById('badge-ollama'),
    statusPostgresDot: document.querySelector('#status-postgres .status-dot') || document.getElementById('dot-postgres'),
    badgePostgres: document.getElementById('badge-postgres'),
    statusTtsDot: document.querySelector('#status-tts .status-dot') || document.getElementById('dot-tts'),
    badgeTts: document.getElementById('badge-tts'),
    statusTtsRow: document.getElementById('status-tts'),

    selectTtsEngine: document.getElementById('select-tts-engine'),
    selectTtsVoice: document.getElementById('select-tts-voice'),
    toggleTtsAutoplay: document.getElementById('toggle-tts-autoplay'),
    btnMicInput: document.getElementById('btn-mic-input'),

    modeRagBtn: document.getElementById('mode-rag'),
    modeDirectBtn: document.getElementById('mode-direct'),
    btnRibbonRag: document.getElementById('btn-ribbon-rag'),
    btnRibbonDirect: document.getElementById('btn-ribbon-direct'),
    badgeActiveMode: document.getElementById('badge-active-mode'),
    badgeActiveModel: document.getElementById('badge-active-model'),
    badgeActiveK: document.getElementById('badge-active-k'),
    inputModeLabel: document.getElementById('input-mode-label'),

    sliderTopK: document.getElementById('slider-top-k'),
    valTopK: document.getElementById('val-top-k'),
    sliderDistance: document.getElementById('slider-distance'),
    valDistance: document.getElementById('val-distance'),
    selectChatModel: document.getElementById('select-chat-model'),
    selectEmbedModel: document.getElementById('select-embed-model'),
    toggleCitations: document.getElementById('toggle-citations'),
    btnResetParams: document.getElementById('btn-reset-params'),

    statDocsCount: document.getElementById('stat-docs-count'),
    statChunksCount: document.getElementById('stat-chunks-count'),
    btnOpenUploadModal: document.getElementById('btn-open-upload-modal'),
    btnViewKbDocs: document.getElementById('btn-view-kb-docs'),
    btnOpenRetrievalTester: document.getElementById('btn-open-retrieval-tester'),

    btnEditPrompt: document.getElementById('btn-edit-prompt'),
    promptPreviewBox: document.getElementById('prompt-preview-box'),

    chatTitle: document.getElementById('chat-title'),
    btnExportChat: document.getElementById('btn-export-chat'),
    btnClearChat: document.getElementById('btn-clear-chat'),
    messagesContainer: document.getElementById('messages-container'),
    welcomeHero: document.getElementById('welcome-hero'),
    promptInput: document.getElementById('prompt-input'),
    btnSend: document.getElementById('btn-send'),

    modalSettings: document.getElementById('modal-settings'),
    btnOpenSettings: document.getElementById('btn-open-settings'),
    btnHeaderKb: document.getElementById('btn-header-kb'),
    quickModePill: document.getElementById('quick-mode-pill'),
    ribbonKLabel: document.getElementById('ribbon-k-label'),
    ribbonVoiceLabel: document.getElementById('ribbon-voice-label'),

    modalUpload: document.getElementById('modal-upload'),
    modalDocsList: document.getElementById('modal-docs-list'),
    modalTester: document.getElementById('modal-tester'),
    modalPrompt: document.getElementById('modal-prompt'),

    fileDropZone: document.getElementById('file-drop-zone'),
    inputFileSelect: document.getElementById('input-file-select'),
    fileChosenName: document.getElementById('file-chosen-name'),
    inputDocTitle: document.getElementById('input-doc-title'),
    textareaDocContent: document.getElementById('textarea-doc-content'),
    inputChunkSize: document.getElementById('input-chunk-size'),
    inputChunkOverlap: document.getElementById('input-chunk-overlap'),
    btnSubmitIndexing: document.getElementById('btn-submit-indexing'),

    testerQueryInput: document.getElementById('tester-query-input'),
    testerKInput: document.getElementById('tester-k-input'),
    btnRunTester: document.getElementById('btn-run-tester'),
    testerResultsArea: document.getElementById('tester-results-area'),

    textareaSystemPrompt: document.getElementById('textarea-system-prompt'),
    btnSavePrompt: document.getElementById('btn-save-prompt'),
    btnDefaultPrompt: document.getElementById('btn-default-prompt'),

    toastContainer: document.getElementById('toast-container'),
  };

  function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    DOM.toastContainer.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transition = 'opacity 0.2s ease';
      setTimeout(() => toast.remove(), 200);
    }, 3500);
  }

  function openSettingsTab(tabId) {
    if (DOM.modalSettings) DOM.modalSettings.classList.add('open');
    const tabBtn = document.querySelector(`.settings-tab-btn[data-tab="${tabId}"]`);
    if (tabBtn) tabBtn.click();
  }

  function autoResizeTextarea() {
    DOM.promptInput.style.height = 'auto';
    DOM.promptInput.style.height = Math.min(DOM.promptInput.scrollHeight, 180) + 'px';
  }

  function updateModeUI(mode) {
    state.mode = mode;
    const isRag = mode === 'rag';
    if (DOM.modeRagBtn) DOM.modeRagBtn.classList.toggle('active', isRag);
    if (DOM.modeDirectBtn) DOM.modeDirectBtn.classList.toggle('active', !isRag);
    if (DOM.btnRibbonRag) DOM.btnRibbonRag.classList.toggle('active', isRag);
    if (DOM.btnRibbonDirect) DOM.btnRibbonDirect.classList.toggle('active', !isRag);

    const quickRag = document.getElementById('quick-mode-rag');
    const quickDirect = document.getElementById('quick-mode-direct');
    if (quickRag) quickRag.classList.toggle('active', isRag);
    if (quickDirect) quickDirect.classList.toggle('active', !isRag);

    if (DOM.badgeActiveMode) DOM.badgeActiveMode.textContent = isRag ? 'RAG' : 'Direct';
    if (DOM.quickModePill) DOM.quickModePill.classList.toggle('pill-direct', !isRag);
    if (DOM.inputModeLabel) DOM.inputModeLabel.textContent = isRag ? `RAG Режим (K=${state.topK})` : 'Direct Режим (без KB)';
    if (DOM.promptInput) {
      DOM.promptInput.placeholder = isRag
        ? 'Задайте вопрос базе знаний (RAG по документам)...'
        : 'Задайте любой обычный вопрос модели напрямую (без поиска по базе)...';
    }
  }

  function updateTopKUI(k) {
    state.topK = k;
    if (DOM.valTopK) DOM.valTopK.textContent = k;
    if (DOM.badgeActiveK) DOM.badgeActiveK.textContent = `K=${k}`;
    if (DOM.ribbonKLabel) DOM.ribbonKLabel.textContent = `Top-K: ${k}`;

    const quickSliderK = document.getElementById('quick-slider-k');
    const quickSliderKVal = document.getElementById('quick-slider-k-val');
    if (quickSliderK) quickSliderK.value = k;
    if (quickSliderKVal) quickSliderKVal.textContent = k;
    if (DOM.sliderTopK) DOM.sliderTopK.value = k;

    if (state.mode === 'rag' && DOM.inputModeLabel) {
      DOM.inputModeLabel.textContent = `RAG Режим (K=${k})`;
    }
  }

  function updateVoiceRibbon() {
    if (!DOM.ribbonVoiceLabel) return;
    const v = state.ttsVoice || 'jarvis';
    DOM.ribbonVoiceLabel.textContent = v === 'titan_quest' ? 'Женский голос' : 'Мужской голос';
  }

  let recognition = null;
  let isRecording = false;

  function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      if (DOM.btnMicInput) {
        DOM.btnMicInput.title = 'Голосовой ввод не поддерживается вашим браузером (нужен Chrome/Edge)';
        DOM.btnMicInput.style.opacity = '0.4';
      }
      return null;
    }
    const rec = new SpeechRecognition();
    rec.lang = 'ru-RU';
    rec.interimResults = true;
    rec.continuous = false;

    rec.onstart = () => {
      isRecording = true;
      if (DOM.btnMicInput) {
        DOM.btnMicInput.classList.add('recording');
        DOM.btnMicInput.title = 'Идет запись... Нажмите для завершения';
      }
    };

    rec.onresult = (event) => {
      let transcript = '';
      for (let i = event.resultIndex; i < event.results.length; ++i) {
        transcript += event.results[i][0].transcript;
      }
      DOM.promptInput.value = transcript;
      autoResizeTextarea();
    };

    rec.onerror = (e) => {
      console.warn('SpeechRecognition error:', e);
      stopRecording();
    };

    rec.onend = () => {
      stopRecording();
    };

    return rec;
  }

  function toggleRecording() {
    if (!recognition) {
      recognition = initSpeechRecognition();
    }
    if (!recognition) {
      showToast('Голосовой ввод доступен в Google Chrome и Microsoft Edge', 'error');
      return;
    }
    if (isRecording) {
      recognition.stop();
    } else {
      try {
        recognition.start();
      } catch (err) {
        console.warn('Recognition start error:', err);
      }
    }
  }

  function stopRecording() {
    isRecording = false;
    if (DOM.btnMicInput) {
      DOM.btnMicInput.classList.remove('recording');
      DOM.btnMicInput.title = 'Голосовой ввод (микрофон)';
    }
  }

  let currentAudio = null;
  let currentSpeakBtn = null;
  let activeTtsToken = 0;

  const SPEAK_PLAY_ICON = '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor" stroke="none"><polygon points="6 4 20 12 6 20 6 4"/></svg>';
  const SPEAK_PAUSE_ICON = '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor" stroke="none"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>';

  function setSpeakBtnState(btn, mode) {
    if (!btn) return;
    btn.classList.remove('playing', 'speaking', 'loading');
    if (mode === 'playing') {
      btn.classList.add('playing');
      btn.innerHTML = SPEAK_PAUSE_ICON;
      btn.title = 'Остановить озвучку';
    } else if (mode === 'loading') {
      btn.classList.add('loading');
      btn.innerHTML = SPEAK_PLAY_ICON;
      btn.title = 'Синтез речи...';
    } else {
      btn.innerHTML = SPEAK_PLAY_ICON;
      btn.title = 'Озвучить';
    }
  }

  function setTtsProgress(btn, pct, visible) {
    if (!btn || !btn.parentElement) return;
    const pill = btn.parentElement.querySelector('.tts-progress-pill');
    if (!pill) return;
    if (!visible) {
      pill.style.display = 'none';
      return;
    }
    const clamped = Math.max(0, Math.min(100, Math.round(pct || 0)));
    pill.style.display = 'inline-flex';
    const fill = pill.querySelector('.tts-progress-fill');
    const lbl = pill.querySelector('.tts-progress-pct');
    if (fill) fill.style.width = `${clamped}%`;
    if (lbl) lbl.textContent = `${clamped}%`;
  }

  function cleanupAudio() {
    activeTtsToken++;
    if (currentAudio) {
      currentAudio.pause();
      currentAudio = null;
    }
    if (window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    if (currentSpeakBtn) {
      setSpeakBtnState(currentSpeakBtn, 'idle');
      setTtsProgress(currentSpeakBtn, 0, false);
      currentSpeakBtn = null;
    }
  }

  async function speakMessage(content, voice, btn) {
    const wasSameBtn = currentSpeakBtn === btn;
    if (currentAudio || (currentSpeakBtn && wasSameBtn)) {
      cleanupAudio();
      if (wasSameBtn) return;
    } else if (currentSpeakBtn) {
      cleanupAudio();
    }

    let plainText = (content || '')
      .replace(/```[\s\S]*?```/g, '')
      .replace(/`([^`]+)`/g, '$1')
      .replace(/[*_#~>\[\]\(\)]/g, '')
      .replace(/\s+/g, ' ')
      .trim();

    if (!plainText) {
      showToast('Нет текста для озвучки', 'error');
      return;
    }

    if (plainText.length > 1200) {
      const boundary = plainText.slice(0, 1200).lastIndexOf('.');
      const boundaryExcl = plainText.slice(0, 1200).lastIndexOf('!');
      const boundaryQ = plainText.slice(0, 1200).lastIndexOf('?');
      const lastEnd = Math.max(boundary, boundaryExcl, boundaryQ);
      if (lastEnd > 300) {
        plainText = plainText.slice(0, lastEnd + 1);
      } else {
        plainText = plainText.slice(0, 1200);
      }
    }

    const activeVoice = voice || state.ttsVoice || 'jarvis';
    const voiceLabel = activeVoice === 'titan_quest' ? 'Женский голос' : 'Мужской голос';
    showToast(`Озвучивание: ${voiceLabel}...`);

    const token = ++activeTtsToken;
    currentSpeakBtn = btn;
    setSpeakBtnState(btn, 'loading');
    setTtsProgress(btn, 5, true);

    try {
      const startRes = await fetch('/api/tts/synthesize_job', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: plainText, voice: activeVoice, speed: 1.0 }),
      });
      if (!startRes.ok) throw new Error(`HTTP ${startRes.status}`);
      const { job_id } = await startRes.json();

      while (token === activeTtsToken) {
        await new Promise(r => setTimeout(r, 220));
        if (token !== activeTtsToken) return;
        const stRes = await fetch(`/api/tts/synthesize_job/${job_id}`);
        if (!stRes.ok) throw new Error(`HTTP ${stRes.status}`);
        const st = await stRes.json();
        setTtsProgress(btn, st.progress || 10, true);
        if (st.status === 'completed') break;
        if (st.status === 'failed') throw new Error(st.error || 'Ошибка синтеза');
      }
      if (token !== activeTtsToken) return;

      const audioRes = await fetch(`/api/tts/synthesize_job/${job_id}/audio`);
      if (!audioRes.ok) throw new Error(`HTTP ${audioRes.status}`);
      const blob = await audioRes.blob();
      if (token !== activeTtsToken) return;

      const audioUrl = URL.createObjectURL(blob);
      const audio = new Audio(audioUrl);
      audio.volume = 1.0;
      audio.muted = false;
      currentAudio = audio;
      setSpeakBtnState(btn, 'playing');
      setTtsProgress(btn, 0, true);

      audio.ontimeupdate = () => {
        if (token === activeTtsToken && audio.duration > 0) {
          setTtsProgress(btn, (audio.currentTime / audio.duration) * 100, true);
        }
      };

      audio.onended = () => {
        URL.revokeObjectURL(audioUrl);
        setSpeakBtnState(btn, 'idle');
        setTtsProgress(btn, 0, false);
        currentAudio = null;
        currentSpeakBtn = null;
      };

      audio.onerror = () => {
        URL.revokeObjectURL(audioUrl);
        setSpeakBtnState(btn, 'idle');
        setTtsProgress(btn, 0, false);
        currentAudio = null;
        currentSpeakBtn = null;
        showToast('Ошибка воспроизведения аудио в браузере', 'error');
      };

      try {
        await audio.play();
      } catch (playErr) {
        console.warn('Autoplay prevented:', playErr);
        setSpeakBtnState(btn, 'idle');
        setTtsProgress(btn, 0, false);
      }
    } catch (err) {
      if (token !== activeTtsToken) return;
      console.error('TTS error:', err);
      showToast('Ошибка синтеза речи', 'error');
      setSpeakBtnState(btn, 'idle');
      setTtsProgress(btn, 0, false);
      currentSpeakBtn = null;
    }
  }

  function speakText(text, btnElement = null) {
    return speakMessage(text, state.ttsVoice, btnElement);
  }

  function loadFromStorage() {
    try {
      const savedChats = localStorage.getItem('rag_webui_chats');
      if (savedChats) state.chats = JSON.parse(savedChats);

      const savedTopK = localStorage.getItem('rag_webui_top_k');
      if (savedTopK) {
        updateTopKUI(parseInt(savedTopK, 10));
        if (DOM.sliderTopK) DOM.sliderTopK.value = state.topK;
      }

      let savedVoice = localStorage.getItem('rag_webui_voice_v1');
      if (!savedVoice) {
        savedVoice = 'jarvis';
        localStorage.setItem('rag_voice', 'jarvis');
        localStorage.setItem('rag_webui_voice_v1', 'jarvis');
      }
      state.ttsVoice = savedVoice;
      if (DOM.selectTtsVoice) DOM.selectTtsVoice.value = savedVoice;
      updateVoiceRibbon();

      const savedDist = localStorage.getItem('rag_webui_distance');
      if (savedDist) {
        state.distanceThreshold = parseFloat(savedDist);
        if (DOM.sliderDistance) DOM.sliderDistance.value = state.distanceThreshold;
        if (DOM.valDistance) DOM.valDistance.textContent = state.distanceThreshold.toFixed(2);
      }

      const savedPrompt = localStorage.getItem('rag_webui_system_prompt');
      if (savedPrompt) {
        state.systemPrompt = savedPrompt;
        if (DOM.promptPreviewBox) DOM.promptPreviewBox.textContent = savedPrompt;
      }
    } catch (e) {
      console.warn('LocalStorage error:', e);
    }
  }

  function saveChatsToStorage() {
    try {
      localStorage.setItem('rag_webui_chats', JSON.stringify(state.chats));
    } catch (e) {
      console.warn('LocalStorage save error:', e);
    }
  }

  async function checkHealth() {
    try {
      const res = await fetch('/api/health');
      if (!res.ok) throw new Error('Health check error');
      const data = await res.json();

      const headerModelDot = document.getElementById('header-model-dot');
      const sidebarModelsList = document.getElementById('sidebar-models-list');
      const sidebarModelsCount = document.getElementById('sidebar-models-count');
      const headerDropdown = document.getElementById('header-model-dropdown');

      const modelsToShow = (data.ollama && data.ollama.connected && data.ollama.models && data.ollama.models.length > 0)
        ? data.ollama.models
        : ['llama3.2:3b', 'qwen2.5:7b', 'gemma3:4b'];
      const ollamaOnline = Boolean(data.ollama && data.ollama.connected);

      if (ollamaOnline) {
        if (DOM.statusOllamaDot) DOM.statusOllamaDot.className = 'status-dot dot-green';
        if (DOM.badgeOllama) DOM.badgeOllama.textContent = 'online';
        if (headerModelDot) {
          headerModelDot.className = 'status-dot dot-green';
          headerModelDot.title = 'Ollama подключена и активна';
        }
      } else {
        if (DOM.statusOllamaDot) DOM.statusOllamaDot.className = 'status-dot dot-red';
        if (DOM.badgeOllama) DOM.badgeOllama.textContent = 'offline';
        if (headerModelDot) {
          headerModelDot.className = 'status-dot dot-red';
          headerModelDot.title = 'Ollama оффлайн';
        }
      }

      if (DOM.selectChatModel) DOM.selectChatModel.innerHTML = '';
      if (sidebarModelsList) sidebarModelsList.innerHTML = '';
      if (headerDropdown) headerDropdown.innerHTML = '';
      if (sidebarModelsCount) sidebarModelsCount.textContent = ollamaOnline ? data.ollama.models.length : 0;

      modelsToShow.forEach((m, idx) => {
        const opt = document.createElement('option');
        opt.value = m;
        opt.textContent = m;
        if (m === state.chatModel || (ollamaOnline && (m.includes('ministral') || m.includes('llama') || m === data.defaults?.chat_model))) {
          opt.selected = true;
          state.chatModel = m;
        } else if (idx === 0 && !modelsToShow.includes(state.chatModel)) {
          opt.selected = true;
          state.chatModel = m;
        }
        if (DOM.selectChatModel) DOM.selectChatModel.appendChild(opt);

        const dotClass = ollamaOnline ? 'dot-green' : 'dot-gray';

        if (headerDropdown) {
          const hOpt = document.createElement('div');
          hOpt.className = 'header-model-opt' + (m === state.chatModel ? ' active' : '');
          hOpt.dataset.model = m;
          hOpt.innerHTML = `<span class="status-dot ${dotClass}"></span><span>${escapeHtml(m)}</span>`;
          hOpt.addEventListener('click', (e) => {
            e.stopPropagation();
            headerDropdown.classList.remove('open');
            selectActiveModel(m);
          });
          headerDropdown.appendChild(hOpt);
        }

        if (sidebarModelsList) {
          const item = document.createElement('div');
          item.className = 'sidebar-model-item' + (m === state.chatModel ? ' active' : '');
          item.dataset.model = m;
          item.innerHTML = `
            <div class="sidebar-model-info">
              <span class="status-dot ${dotClass}"></span>
              <span class="sidebar-model-name" title="${escapeHtml(m)}">${escapeHtml(m)}</span>
            </div>
            <span class="model-status-pill">${ollamaOnline ? 'Готова' : 'Локально'}</span>
          `;
          item.addEventListener('click', () => {
            selectActiveModel(m);
          });
          sidebarModelsList.appendChild(item);
        }
      });
      updateHeaderModelLabel(state.chatModel);

      if (data.database && data.database.connected) {
        if (DOM.statusPostgresDot) DOM.statusPostgresDot.className = 'status-dot dot-green';
        if (DOM.badgePostgres) DOM.badgePostgres.textContent = 'online';
        if (DOM.statDocsCount) DOM.statDocsCount.textContent = data.database.documents || 0;
        if (DOM.statChunksCount) DOM.statChunksCount.textContent = data.database.chunks || 0;
      } else {
        if (DOM.statusPostgresDot) DOM.statusPostgresDot.className = 'status-dot dot-red';
        if (DOM.badgePostgres) DOM.badgePostgres.textContent = 'offline';
      }

      if (data.yolo) {
        const dotYolo = document.querySelector('#status-yolo .status-dot');
        const badgeYolo = document.getElementById('badge-yolo');
        if (dotYolo && badgeYolo) {
          if (data.yolo.loaded) {
            dotYolo.className = 'status-dot dot-green';
            badgeYolo.textContent = (data.yolo.device || 'online').toUpperCase();
          } else {
            dotYolo.className = 'status-dot dot-red';
            badgeYolo.textContent = 'ошибка';
          }
        }
        const badgeDev = document.getElementById('badge-yolo-device-text');
        if (badgeDev) {
          badgeDev.textContent = `${data.yolo.model || 'YOLO-World'} · ${(data.yolo.device || 'CPU').toUpperCase()}`;
        }
      }

      if (data.tts && data.tts.connected) {
        if (DOM.statusTtsDot) DOM.statusTtsDot.className = 'status-dot dot-green';
        if (DOM.badgeTts) DOM.badgeTts.textContent = 'online';
        if (DOM.statusTtsRow) DOM.statusTtsRow.title = 'F5-TTS Voice Server: активен';
      } else if (data.tts && data.tts.starting) {
        if (DOM.statusTtsDot) DOM.statusTtsDot.className = 'status-dot dot-yellow';
        if (DOM.badgeTts) DOM.badgeTts.textContent = 'загрузка весов...';
        if (DOM.statusTtsRow) DOM.statusTtsRow.title = 'F5-TTS Voice Server: загрузка весов...';
      } else {
        if (DOM.statusTtsDot) DOM.statusTtsDot.className = 'status-dot dot-gray';
        if (DOM.badgeTts) DOM.badgeTts.textContent = 'offline (клик для старта)';
        if (DOM.statusTtsRow) DOM.statusTtsRow.title = 'F5-TTS Voice Server: оффлайн (нажмите для запуска)';
      }

      if (data.avatar && typeof updateAvatarHealthUI === 'function') {
        updateAvatarHealthUI(data.avatar);
      }
    } catch (err) {
      if (DOM.statusOllamaDot) DOM.statusOllamaDot.className = 'status-dot dot-red';
      if (DOM.badgeOllama) DOM.badgeOllama.textContent = 'ошибка';
      const headerModelDot = document.getElementById('header-model-dot');
      if (headerModelDot) headerModelDot.className = 'status-dot dot-red';
      const sidebarModelsCount = document.getElementById('sidebar-models-count');
      if (sidebarModelsCount) sidebarModelsCount.textContent = '0';
      if (DOM.statusPostgresDot) DOM.statusPostgresDot.className = 'status-dot dot-red';
      if (DOM.badgePostgres) DOM.badgePostgres.textContent = 'ошибка';
      if (DOM.statusTtsDot) DOM.statusTtsDot.className = 'status-dot dot-gray';
      if (DOM.badgeTts) DOM.badgeTts.textContent = 'offline';

      const dotLtx = document.querySelector('#status-ltx .status-dot');
      const badgeLtx = document.getElementById('badge-ltx');
      if (dotLtx) dotLtx.className = 'status-dot dot-gray';
      if (badgeLtx) badgeLtx.textContent = 'оффлайн';

      const dotLs = document.querySelector('#status-latentsync .status-dot');
      const badgeLs = document.getElementById('badge-latentsync');
      if (dotLs) dotLs.className = 'status-dot dot-gray';
      if (badgeLs) badgeLs.textContent = 'оффлайн';
    }
  }

  function createNewChat() {
    const id = 'chat_' + Date.now();
    const newChat = {
      id: id,
      title: 'Новый диалог',
      created_at: new Date().toISOString(),
      messages: [],
    };
    state.chats[id] = newChat;
    state.currentChatId = id;
    saveChatsToStorage();
    renderChatHistory();
    renderCurrentChat();
    DOM.promptInput.focus();
  }

  function selectChat(id) {
    if (!state.chats[id]) return;
    state.currentChatId = id;
    renderChatHistory();
    renderCurrentChat();
  }

  function deleteChat(id, e) {
    if (e) e.stopPropagation();
    delete state.chats[id];
    saveChatsToStorage();

    if (state.currentChatId === id) {
      const remainingIds = Object.keys(state.chats);
      if (remainingIds.length > 0) {
        selectChat(remainingIds[0]);
      } else {
        createNewChat();
      }
    } else {
      renderChatHistory();
    }
    showToast('Диалог удален');
  }

  function renderChatHistory() {
    if (!DOM.chatHistoryList) return;
    DOM.chatHistoryList.innerHTML = '';
    const chatIds = Object.keys(state.chats).reverse();

    if (chatIds.length === 0) {
      DOM.chatHistoryList.innerHTML = '<div style="font-size:0.75rem; color:var(--text-muted); text-align:center; padding:10px;">Нет сохраненных диалогов</div>';
      return;
    }

    chatIds.forEach(id => {
      const chat = state.chats[id];
      const item = document.createElement('div');
      item.className = 'history-item' + (id === state.currentChatId ? ' active' : '');
      item.innerHTML = `
        <span class="history-title" title="${escapeHtml(chat.title)}">${escapeHtml(chat.title)}</span>
        <button class="btn-delete-history" title="Удалить диалог">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>
      `;
      item.addEventListener('click', () => selectChat(id));
      item.querySelector('.btn-delete-history').addEventListener('click', (ev) => deleteChat(id, ev));
      DOM.chatHistoryList.appendChild(item);
    });
  }

  function renderCurrentChat() {
    const currentChat = state.chats[state.currentChatId];
    if (!currentChat) return;

    if (DOM.chatTitle) DOM.chatTitle.textContent = currentChat.title;
    DOM.messagesContainer.innerHTML = '';

    const tokensEl = document.getElementById('tokens-count');
    if (tokensEl) {
      if (currentChat.messages.length === 0) {
        tokensEl.textContent = '0 tokens';
      } else {
        const lastBot = [...currentChat.messages].reverse().find(m => m.role === 'assistant');
        if (lastBot && lastBot.content) {
          const estTokens = Math.max(1, Math.round(lastBot.content.trim().split(/\s+/).length * 1.3));
          tokensEl.textContent = `${estTokens} tokens`;
        } else {
          tokensEl.textContent = '0 tokens';
        }
      }
    }

    if (currentChat.messages.length === 0) {
      DOM.messagesContainer.appendChild(DOM.welcomeHero);
      DOM.welcomeHero.style.display = 'flex';
      return;
    }

    DOM.welcomeHero.style.display = 'none';
    currentChat.messages.forEach(msg => {
      appendMessageToDOM(msg);
    });
    scrollToBottom();
  }

  function appendMessageToDOM(msg) {
    const isUser = msg.role === 'user';
    const row = document.createElement('div');
    row.className = `message-row ${isUser ? 'user-row' : 'bot-row'}`;
    row.dataset.msgId = msg.id || ('m_' + Date.now());

    const avatarHtml = isUser
      ? `<div class="message-avatar avatar-user">Вы</div>`
      : `<div class="message-avatar avatar-bot" style="background:#0F1011; border:1px solid #23252A; border-radius:6px; width:28px; height:28px; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
          <svg class="brand-logo-svg" width="16" height="16" viewBox="0 0 24 24" fill="none">
            <path d="M4 19L11 5H15L8 19H4Z" fill="#E4F222"/>
            <path d="M12 19L19 5H21L14 19H12Z" fill="#E4F222" fill-opacity="0.85"/>
          </svg>
        </div>`;

    let contentHtml = '';
    if (isUser) {
      contentHtml = `<div class="bubble bubble-user">${escapeHtml(msg.content).replace(/\n/g, '<br>')}</div>`;
    } else {
      const parsedMarkdown = marked.parse(msg.content || '');
      let citationsHtml = '';

      let metricsHtml = '';
      if (msg.metrics) {
        metricsHtml = `
          <div class="metrics-bar">
            ${msg.metrics.mode === 'rag' && msg.metrics.retrieval_sec ? `<span class="metrics-item">Поиск: ${msg.metrics.retrieval_sec}s</span><span>·</span>` : ''}
            <span class="metrics-item">Ответ: ${msg.metrics.generation_sec || msg.metrics.total_sec || 0}s</span>
            <span>·</span>
            <span class="metrics-item">Всего: ${msg.metrics.total_sec || 0}s</span>
            <span>·</span>
            <span class="metrics-item">${msg.metrics.mode === 'rag' ? 'RAG' : 'Direct'}</span>
          </div>
        `;
      }

      contentHtml = `
        <div class="bubble bubble-bot">
          <div class="bot-msg-meta">
            <span class="bot-meta-name">Open WebUI</span>
            <span class="bot-meta-dot"></span>
            <span class="bot-meta-status">Готово</span>
          </div>
          <div class="bot-text">${parsedMarkdown}</div>
          ${citationsHtml}
          ${metricsHtml}
          ${createMessageActionsHtml()}
        </div>
      `;
    }

    if (isUser) {
      row.innerHTML = `<div class="message-content-box">${contentHtml}</div>${avatarHtml}`;
    } else {
      row.innerHTML = `${avatarHtml}<div class="message-content-box">${contentHtml}</div>`;
    }

    row.querySelectorAll('.citation-pill').forEach(pill => {
      pill.addEventListener('click', () => {
        const idx = pill.dataset.chunkIdx;
        const detail = row.querySelector(`#chunk-detail-${idx}`);
        if (detail) {
          detail.classList.toggle('open');
        }
      });
    });

    if (!isUser) {
      attachMessageActionListeners(row, msg.content);
    }

    DOM.messagesContainer.appendChild(row);

    if (!isUser) {
      row.querySelectorAll('pre code').forEach(block => {
        hljs.highlightElement(block);
      });
    }

    return row;
  }

  function createMessageActionsHtml() {
    return `
      <div class="message-actions-toolbar">
        <button class="btn-msg-action btn-copy-msg" title="Копировать ответ">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
            <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
          </svg>
        </button>
        <button class="btn-msg-action btn-thumb-up" title="Полезный ответ">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"/>
          </svg>
        </button>
        <button class="btn-msg-action btn-thumb-down" title="Неточный ответ">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3zm7-13h3a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-3"/>
          </svg>
        </button>
        <button class="btn-msg-action btn-share-msg" title="Поделиться ссылкой">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/>
            <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>
          </svg>
        </button>
        <button class="btn-msg-action btn-speak-msg" title="Озвучить">
          ${SPEAK_PLAY_ICON}
        </button>
        <div class="tts-progress-pill" style="display:none;">
          <div class="tts-progress-track"><div class="tts-progress-fill"></div></div>
          <span class="tts-progress-pct">0%</span>
        </div>
      </div>
    `;
  }

  function attachMessageActionListeners(container, textContent) {
    const copyBtn = container.querySelector('.btn-copy-msg');
    if (copyBtn) {
      copyBtn.addEventListener('click', () => {
        navigator.clipboard.writeText(textContent || '').then(() => {
          showToast('Текст скопирован в буфер', 'success');
        }).catch(() => {
          showToast('Не удалось скопировать', 'error');
        });
      });
    }

    const thumbUp = container.querySelector('.btn-thumb-up');
    const thumbDown = container.querySelector('.btn-thumb-down');
    if (thumbUp) {
      thumbUp.addEventListener('click', () => {
        const wasActive = thumbUp.classList.contains('active');
        thumbUp.classList.toggle('active');
        if (thumbDown) thumbDown.classList.remove('active');
        if (!wasActive) showToast('Спасибо за отзыв!', 'success');
      });
    }
    if (thumbDown) {
      thumbDown.addEventListener('click', () => {
        const wasActive = thumbDown.classList.contains('active');
        thumbDown.classList.toggle('active');
        if (thumbUp) thumbUp.classList.remove('active');
        if (!wasActive) showToast('Отзыв учтён', 'info');
      });
    }

    const speakBtn = container.querySelector('.btn-speak-msg');
    if (speakBtn) {
      speakBtn.addEventListener('click', () => {
        speakMessage(textContent, state.ttsVoice, speakBtn);
      });
    }

    const regenBtn = container.querySelector('.btn-regenerate-msg');
    if (regenBtn) {
      regenBtn.addEventListener('click', () => {
        regenerateLastResponse();
      });
    }
  }

  function regenerateLastResponse() {
    if (state.isGenerating) return;
    const currentChat = state.chats[state.currentChatId];
    if (!currentChat || !currentChat.messages || currentChat.messages.length === 0) return;

    let lastBotIdx = -1;
    for (let i = currentChat.messages.length - 1; i >= 0; i--) {
      if (currentChat.messages[i].role === 'assistant') {
        lastBotIdx = i;
        break;
      }
    }
    if (lastBotIdx === -1) return;

    let lastUserIdx = -1;
    for (let i = lastBotIdx - 1; i >= 0; i--) {
      if (currentChat.messages[i].role === 'user') {
        lastUserIdx = i;
        break;
      }
    }
    if (lastUserIdx === -1) return;

    const promptText = currentChat.messages[lastUserIdx].content;
    currentChat.messages.splice(lastUserIdx, lastBotIdx - lastUserIdx + 1);
    saveChatsToStorage();
    renderCurrentChat();

    DOM.promptInput.value = promptText;
    autoResizeTextarea();
    sendMessage();
  }

  function scrollToBottom() {
    DOM.messagesContainer.scrollTop = DOM.messagesContainer.scrollHeight;
  }

  function escapeHtml(text) {
    if (!text) return '';
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  async function sendMessage() {
    const text = DOM.promptInput.value.trim();
    if (!text || state.isGenerating) return;

    if (!state.currentChatId || !state.chats[state.currentChatId]) {
      createNewChat();
    }

    const currentChat = state.chats[state.currentChatId];

    if (currentChat.messages.length === 0) {
      currentChat.title = text.length > 32 ? text.slice(0, 32) + '...' : text;
      DOM.chatTitle.textContent = currentChat.title;
      renderChatHistory();
    }

    DOM.welcomeHero.style.display = 'none';

    const userMsg = {
      id: 'usr_' + Date.now(),
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    };
    currentChat.messages.push(userMsg);
    appendMessageToDOM(userMsg);

    DOM.promptInput.value = '';
    autoResizeTextarea();
    scrollToBottom();

    state.isGenerating = true;
    DOM.btnSend.disabled = true;

    const botMsgId = 'bot_' + Date.now();
    const botMsg = {
      id: botMsgId,
      role: 'assistant',
      content: '',
      context: [],
      metrics: null,
      timestamp: new Date().toISOString(),
    };

    const botRow = document.createElement('div');
    botRow.className = 'message-row bot-row';
    botRow.dataset.msgId = botMsgId;
    botRow.innerHTML = `
      <div class="message-avatar avatar-bot">AI</div>
      <div class="message-content-box">
        <div class="bubble bubble-bot">
          <div class="bot-text"><span class="status-dot dot-gray" style="display:inline-block; margin-right:6px;"></span><em>Поиск контекста и генерация...</em></div>
          <div class="bot-stream-citations"></div>
          <div class="bot-stream-metrics"></div>
        </div>
      </div>
    `;
    DOM.messagesContainer.appendChild(botRow);
    scrollToBottom();

    const botTextEl = botRow.querySelector('.bot-text');
    const citationsContainer = botRow.querySelector('.bot-stream-citations');
    const metricsContainer = botRow.querySelector('.bot-stream-metrics');

    let fullAnswer = '';
    let contextRows = [];
    let retrievalSec = 0;

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          mode: state.mode,
          k: state.topK,
          distance_threshold: state.distanceThreshold,
          embed_model: state.embedModel,
          chat_model: state.chatModel,
          system_prompt: state.systemPrompt,
          stream: true,
        }),
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || `HTTP ${res.status}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop();

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.slice(6).trim();
            if (!jsonStr) continue;

            try {
              const eventData = JSON.parse(jsonStr);

              if (eventData.type === 'start') {
                contextRows = eventData.context || [];
                retrievalSec = eventData.retrieval_sec || 0;
              } else if (eventData.type === 'token') {
                fullAnswer += eventData.token;
                botTextEl.innerHTML = marked.parse(fullAnswer);
                scrollToBottom();
                const tokensEl = document.getElementById('tokens-count');
                if (tokensEl) {
                  const estTokens = Math.max(1, Math.round(fullAnswer.trim().split(/\s+/).length * 1.3));
                  tokensEl.textContent = `${estTokens} tokens`;
                }
              } else if (eventData.type === 'done') {
                botMsg.metrics = {
                  retrieval_sec: retrievalSec,
                  generation_sec: eventData.generation_sec,
                  total_sec: eventData.total_sec,
                  mode: state.mode,
                };
                metricsContainer.innerHTML = `
                  <div class="metrics-bar">
                    ${state.mode === 'rag' ? `<span class="metrics-item">Поиск: ${retrievalSec}s</span><span>·</span>` : ''}
                    <span class="metrics-item">Ответ: ${eventData.generation_sec}s</span>
                    <span>·</span>
                    <span class="metrics-item">Всего: ${eventData.total_sec}s</span>
                    <span>·</span>
                    <span class="metrics-item">${state.mode === 'rag' ? 'RAG (Контекст)' : 'Direct'}</span>
                  </div>
                  ${createMessageActionsHtml()}
                `;
                attachMessageActionListeners(botRow, fullAnswer);
                if (state.ttsAutoplay) {
                  const streamSpeakBtn = botRow.querySelector('.btn-speak-msg');
                  if (streamSpeakBtn) speakMessage(fullAnswer, state.ttsVoice, streamSpeakBtn);
                }
              } else if (eventData.type === 'error') {
                throw new Error(eventData.error);
              }
            } catch (err) {
              console.warn('SSE parse error:', err);
            }
          }
        }
      }

      botMsg.content = fullAnswer;
      botMsg.context = contextRows;
      currentChat.messages.push(botMsg);
      saveChatsToStorage();

      botRow.querySelectorAll('pre code').forEach(block => {
        hljs.highlightElement(block);
      });

    } catch (err) {
      botTextEl.innerHTML = `<span style="color:var(--red-color)">Ошибка: ${escapeHtml(err.message)}</span>`;
      showToast(err.message, 'error');
    } finally {
      state.isGenerating = false;
      DOM.btnSend.disabled = false;
      scrollToBottom();
    }
  }

  async function loadKnowledgeBaseDocs() {
    const container = document.getElementById('docs-table-container');
    const chunksContainer = document.getElementById('chunks-preview-container');
    chunksContainer.style.display = 'none';

    container.innerHTML = '<p class="loading-placeholder">Загрузка документов...</p>';

    try {
      const res = await fetch('/api/documents');
      if (!res.ok) throw new Error('Не удалось получить список документов');
      const data = await res.json();

      if (!data.documents || data.documents.length === 0) {
        container.innerHTML = '<p class="setting-hint">В таблице `documents` пока нет записей. Нажмите «Загрузить текст», чтобы добавить.</p>';
        return;
      }

      let html = `
        <table class="docs-table">
          <thead>
            <tr>
              <th>Название документа</th>
              <th>Чанков</th>
              <th>Действия</th>
            </tr>
          </thead>
          <tbody>
      `;

      data.documents.forEach(d => {
        html += `
          <tr>
            <td><strong>${escapeHtml(d.title)}</strong></td>
            <td><span class="setting-val-badge">${d.chunk_count}</span></td>
            <td>
              <button class="btn-text-small btn-view-chunks" data-title="${escapeHtml(d.title)}">Посмотреть чанки</button>
              &nbsp;|&nbsp;
              <button class="btn-text-small btn-delete-doc" data-title="${escapeHtml(d.title)}" style="color:var(--red-color)">Удалить</button>
            </td>
          </tr>
        `;
      });

      html += '</tbody></table>';
      container.innerHTML = html;

      container.querySelectorAll('.btn-view-chunks').forEach(btn => {
        btn.addEventListener('click', () => loadDocChunks(btn.dataset.title));
      });

      container.querySelectorAll('.btn-delete-doc').forEach(btn => {
        btn.addEventListener('click', () => deleteDoc(btn.dataset.title));
      });

    } catch (e) {
      container.innerHTML = `<p style="color:var(--red-color)">Ошибка: ${e.message}</p>`;
    }
  }

  async function loadDocChunks(title) {
    const chunksContainer = document.getElementById('chunks-preview-container');
    const chunksTitle = document.getElementById('chunks-preview-title');
    const chunksList = document.getElementById('chunks-list-cards');

    chunksTitle.textContent = `Чанки документа: ${title}`;
    chunksList.innerHTML = '<p class="setting-hint">Загрузка...</p>';
    chunksContainer.style.display = 'block';

    try {
      const res = await fetch(`/api/documents/${encodeURIComponent(title)}/chunks`);
      const data = await res.json();

      if (!data.chunks || data.chunks.length === 0) {
        chunksList.innerHTML = '<p class="setting-hint">Нет чанков</p>';
        return;
      }

      chunksList.innerHTML = data.chunks.map(ch => `
        <div class="chunk-card">
          <div style="font-weight:600; color:var(--text-accent); margin-bottom:4px;">Чанк #${ch.chunk_number} (${ch.full_length} символов):</div>
          <div>${escapeHtml(ch.preview)}</div>
        </div>
      `).join('');
    } catch (e) {
      chunksList.innerHTML = `<p style="color:var(--red-color)">Ошибка: ${e.message}</p>`;
    }
  }

  async function deleteDoc(title) {
    if (!confirm(`Вы действительно хотите удалить документ "${title}" и все его чанки из базы?`)) return;

    try {
      const res = await fetch(`/api/documents/${encodeURIComponent(title)}`, { method: 'DELETE' });
      if (!res.ok) throw new Error('Ошибка удаления');
      showToast(`Документ "${title}" удален`);
      loadKnowledgeBaseDocs();
      checkHealth();
    } catch (e) {
      showToast(e.message, 'error');
    }
  }

  async function submitIndexing() {
    const activeTab = document.querySelector('.tabs-control .tab-btn.active').dataset.tab;
    const chunkSize = parseInt(DOM.inputChunkSize.value, 10) || 800;
    const overlap = parseInt(DOM.inputChunkOverlap.value, 10) || 200;
    const embedModel = DOM.selectEmbedModel.value;

    const btn = DOM.btnSubmitIndexing;
    const btnText = btn.querySelector('.btn-text');
    const spinner = btn.querySelector('.spinner');

    btn.disabled = true;
    btnText.textContent = 'Индексация...';

    try {
      if (activeTab === 'tab-upload-file') {
        const file = DOM.inputFileSelect.files[0];
        if (!file) throw new Error('Пожалуйста, выберите файл для загрузки');

        const formData = new FormData();
        formData.append('file', file);
        formData.append('chunk_size', chunkSize);
        formData.append('overlap', overlap);
        formData.append('embed_model', embedModel);

        const res = await fetch('/api/documents/upload', {
          method: 'POST',
          body: formData,
        });

        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || 'Ошибка загрузки');
        }

        const resData = await res.json();
        showToast(`Файл "${resData.title}" проиндексирован: ${resData.chunks_indexed} чанков!`);
      } else {
        const title = DOM.inputDocTitle.value.trim();
        const content = DOM.textareaDocContent.value.trim();

        if (!title) throw new Error('Укажите название документа');
        if (!content) throw new Error('Введите содержимое документа');

        const res = await fetch('/api/documents/index', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            title: title,
            content: content,
            chunk_size: chunkSize,
            overlap: overlap,
            embed_model: embedModel,
          }),
        });

        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || 'Ошибка индексации');
        }

        const resData = await res.json();
        showToast(`Документ "${resData.title}" проиндексирован: ${resData.chunks_indexed} чанков!`);
      }

      DOM.modalUpload.classList.remove('open');
      checkHealth();
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      btn.disabled = false;
      btnText.textContent = 'Индексировать в PostgreSQL';
    }
  }

  async function runRetrievalTester() {
    const query = DOM.testerQueryInput.value.trim();
    const k = parseInt(DOM.testerKInput.value, 10) || 5;

    if (!query) {
      showToast('Введите поисковый запрос', 'error');
      return;
    }

    DOM.testerResultsArea.innerHTML = '<p class="setting-hint" style="margin:auto;">Вычисление косинусного расстояния в pgvector...</p>';

    try {
      const res = await fetch('/api/rag/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: query,
          k: k,
          embed_model: state.embedModel,
        }),
      });

      if (!res.ok) throw new Error('Ошибка поиска');
      const data = await res.json();

      if (!data.results || data.results.length === 0) {
        DOM.testerResultsArea.innerHTML = '<p class="setting-hint" style="margin:auto;">Ничего не найдено</p>';
        return;
      }

      DOM.testerResultsArea.innerHTML = data.results.map((r, i) => {
        const distClass = r.distance < 0.6 ? 'pill-dist-good' : (r.distance < 1.0 ? 'pill-dist-med' : '');
        return `
          <div class="tester-chunk-card">
            <div class="tester-chunk-meta">
              <span><strong>#${i + 1}</strong> • ${escapeHtml(r.title)} (чанк #${r.chunk_number})</span>
              <span class="${distClass}">distance: ${r.distance.toFixed(4)}</span>
            </div>
            <div class="tester-chunk-text">${escapeHtml(r.content)}</div>
          </div>
        `;
      }).join('');

    } catch (e) {
      DOM.testerResultsArea.innerHTML = `<p style="color:var(--red-color); margin:auto;">Ошибка: ${e.message}</p>`;
    }
  }

  function exportChatMarkdown() {
    const currentChat = state.chats[state.currentChatId];
    if (!currentChat || currentChat.messages.length === 0) {
      showToast('В диалоге нет сообщений для экспорта', 'error');
      return;
    }

    let md = `# ${currentChat.title}\n\n`;
    md += `*Дата: ${new Date(currentChat.created_at).toLocaleString()}*\n\n---\n\n`;

    currentChat.messages.forEach(m => {
      const author = m.role === 'user' ? '### Пользователь' : '### Ассистент';
      md += `${author}\n\n${m.content}\n\n`;

      if (m.context && m.context.length > 0) {
        md += `> **Использованные чанки контекста (${m.context.length}):**\n`;
        m.context.forEach((c, idx) => {
          md += `> - [${idx + 1}] ${c.title} (чанк #${c.chunk_number}, distance: ${c.distance.toFixed(4)})\n`;
        });
        md += '\n';
      }
      md += '---\n\n';
    });

    const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${currentChat.title.replace(/[^a-zA-Zа-яА-Я0-9_-]/g, '_')}.md`;
    a.click();
    URL.revokeObjectURL(url);
    showToast('Диалог экспортирован в Markdown!');
  }

  function openModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.add('open');
  }
  function closeModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove('open');
  }
  window.openModal = openModal;
  window.closeModal = closeModal;

  window.toggleSidebarGroup = function(groupId) {
    const el = document.getElementById(groupId);
    if (el) el.classList.toggle('collapsed');
  };

  function updateHeaderModelLabel(modelName) {
    const label = document.getElementById('header-active-model-name');
    if (label) label.textContent = modelName;
  }
  window.updateHeaderModelLabel = updateHeaderModelLabel;

  function selectActiveModel(modelName) {
    state.chatModel = modelName;
    if (DOM.selectChatModel) DOM.selectChatModel.value = modelName;
    updateHeaderModelLabel(modelName);
    document.querySelectorAll('#sidebar-models-list .sidebar-model-item').forEach(el => {
      el.classList.toggle('active', el.dataset.model === modelName);
    });
    document.querySelectorAll('#header-model-dropdown .header-model-opt').forEach(el => {
      el.classList.toggle('active', el.dataset.model === modelName);
    });
    showToast(`Выбрана модель: ${modelName}`, 'info');
  }
  window.selectActiveModel = selectActiveModel;

  function initEventListeners() {

    DOM.promptInput.addEventListener('input', autoResizeTextarea);
    DOM.promptInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });

    DOM.btnSend.addEventListener('click', sendMessage);

    const modelTrigger = document.getElementById('header-model-dropdown-trigger');
    const modelDropdown = document.getElementById('header-model-dropdown');
    if (modelTrigger && modelDropdown) {
      modelTrigger.addEventListener('click', (ev) => {
        if (ev.target.closest('.header-model-opt')) return;
        modelDropdown.classList.toggle('open');
      });
      document.addEventListener('click', (ev) => {
        if (!modelTrigger.contains(ev.target)) {
          modelDropdown.classList.remove('open');
        }
      });
      modelDropdown.querySelectorAll('.header-model-opt').forEach(optEl => {
        optEl.addEventListener('click', (e) => {
          e.stopPropagation();
          modelDropdown.classList.remove('open');
          if (optEl.dataset.model) selectActiveModel(optEl.dataset.model);
        });
      });
    }
    document.querySelectorAll('#sidebar-models-list .sidebar-model-item').forEach(el => {
      el.addEventListener('click', () => {
        if (el.dataset.model) selectActiveModel(el.dataset.model);
      });
    });

    const btnSearch = document.getElementById('btn-header-search');
    if (btnSearch) {
      btnSearch.addEventListener('click', () => {
        const query = prompt('Поиск в истории диалогов:');
        if (query && query.trim()) {
          const matched = Object.keys(state.chats).find(id => {
            const c = state.chats[id];
            return c.title.toLowerCase().includes(query.toLowerCase()) ||
              c.messages.some(m => m.content.toLowerCase().includes(query.toLowerCase()));
          });
          if (matched) {
            selectChat(matched);
            showToast('Найден подходящий диалог', 'success');
          } else {
            showToast('Ничего не найдено', 'info');
          }
        }
      });
    }

    if (DOM.btnCollapseSidebar && DOM.sidebar) {
      DOM.btnCollapseSidebar.addEventListener('click', () => {
        const isCollapsed = DOM.sidebar.classList.toggle('collapsed');
        DOM.btnCollapseSidebar.title = isCollapsed ? 'Развернуть боковую панель' : 'Свернуть боковую панель';
      });
    }

    if (DOM.btnMobileSidebarToggle && DOM.sidebar) {
      DOM.btnMobileSidebarToggle.addEventListener('click', () => {
        if (window.innerWidth <= 768) {
          DOM.sidebar.classList.toggle('open');
        } else {
          DOM.sidebar.classList.toggle('collapsed');
        }
      });
    }

    window.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === 'k' || e.key.toLowerCase() === 'n')) {
        e.preventDefault();
        if (DOM.btnNewChat) DOM.btnNewChat.click();
      }
    });

    if (DOM.btnNewChat) {
      DOM.btnNewChat.addEventListener('click', () => {
        if (mmState.activeSection === 'multimodal' || mmState.activeSection === 'mm') {
          const btnNewMm = document.getElementById('btn-new-mm-chat');
          if (btnNewMm) btnNewMm.click();
          else if (typeof createMmChat === 'function') createMmChat();
        } else if (mmState.activeSection === 'avatar' || mmState.activeSection === 'video') {
          if (typeof startNewAvatarChat === 'function') startNewAvatarChat();
        } else {
          createNewChat();
        }
      });
    }

    if (DOM.btnClearChat) {
      DOM.btnClearChat.addEventListener('click', () => {
        const currentChat = state.chats[state.currentChatId];
        if (currentChat && confirm('Очистить сообщения в текущем диалоге?')) {
          currentChat.messages = [];
          saveChatsToStorage();
          renderCurrentChat();
        }
      });
    }

    if (DOM.btnClearHistory) {
      DOM.btnClearHistory.addEventListener('click', () => {
        if (confirm('Удалить ВСЕ сохраненные диалоги?')) {
          state.chats = {};
          saveChatsToStorage();
          createNewChat();
        }
      });
    }

    if (DOM.btnExportChat) {
      DOM.btnExportChat.addEventListener('click', exportChatMarkdown);
    }

    if (DOM.btnRibbonRag) {
      DOM.btnRibbonRag.addEventListener('click', () => updateModeUI('rag'));
    }
    if (DOM.btnRibbonDirect) {
      DOM.btnRibbonDirect.addEventListener('click', () => updateModeUI('direct'));
    }
    if (DOM.modeRagBtn) {
      DOM.modeRagBtn.addEventListener('click', () => updateModeUI('rag'));
    }
    if (DOM.modeDirectBtn) {
      DOM.modeDirectBtn.addEventListener('click', () => updateModeUI('direct'));
    }
    if (DOM.quickModePill) {
      DOM.quickModePill.addEventListener('click', () => updateModeUI(state.mode === 'rag' ? 'direct' : 'rag'));
    }
    if (DOM.inputModeLabel) {
      DOM.inputModeLabel.addEventListener('click', () => updateModeUI(state.mode === 'rag' ? 'direct' : 'rag'));
    }

    if (DOM.btnOpenSettings && DOM.modalSettings) {
      DOM.btnOpenSettings.addEventListener('click', () => {
        DOM.modalSettings.classList.add('open');
      });
    }

    const btnHeaderMore = document.getElementById('btn-header-more');
    const headerDropdown = document.getElementById('header-dropdown-menu');
    if (btnHeaderMore && headerDropdown) {
      btnHeaderMore.addEventListener('click', (e) => {
        e.stopPropagation();
        headerDropdown.classList.toggle('open');
      });
    }

    const menuItemExport = document.getElementById('menu-item-export');
    if (menuItemExport) {
      menuItemExport.addEventListener('click', () => {
        if (headerDropdown) headerDropdown.classList.remove('open');
        exportChatMarkdown();
      });
    }

    const menuItemKb = document.getElementById('menu-item-kb');
    if (menuItemKb) {
      menuItemKb.addEventListener('click', () => {
        if (headerDropdown) headerDropdown.classList.remove('open');
        openSettingsTab('set-tab-kb');
      });
    }

    const menuItemSettings = document.getElementById('menu-item-settings');
    if (menuItemSettings) {
      menuItemSettings.addEventListener('click', () => {
        if (headerDropdown) headerDropdown.classList.remove('open');
        DOM.modalSettings.classList.add('open');
      });
    }

    const menuItemClear = document.getElementById('menu-item-clear');
    if (menuItemClear) {
      menuItemClear.addEventListener('click', () => {
        if (headerDropdown) headerDropdown.classList.remove('open');
        DOM.btnClearChat.click();
      });
    }

    const headerSearchInput = document.getElementById('header-search-input');
    if (headerSearchInput) {
      headerSearchInput.addEventListener('input', (e) => {
        const query = e.target.value.toLowerCase().trim();
        const items = DOM.chatHistoryList.querySelectorAll('.history-item');
        items.forEach(it => {
          const titleEl = it.querySelector('.history-title');
          const title = titleEl ? titleEl.textContent.toLowerCase() : '';
          it.style.display = (!query || title.includes(query)) ? 'flex' : 'none';
        });
      });
    }

    if (DOM.btnHeaderKb && DOM.modalSettings) {
      DOM.btnHeaderKb.addEventListener('click', () => {
        openSettingsTab('set-tab-kb');
      });
    }

    const btnInputMore = document.getElementById('btn-input-more');
    const inputMorePopover = document.getElementById('input-more-popover');
    if (btnInputMore && inputMorePopover) {
      btnInputMore.addEventListener('click', (e) => {
        e.stopPropagation();
        inputMorePopover.classList.toggle('open');
        const genPop = document.getElementById('gen-settings-popover');
        if (genPop) genPop.classList.remove('open');
      });
    }

    const btnPopDoc = document.getElementById('btn-popover-upload-doc');
    if (btnPopDoc) {
      btnPopDoc.addEventListener('click', () => {
        if (inputMorePopover) inputMorePopover.classList.remove('open');
        const dDoc = document.getElementById('input-direct-doc');
        if (dDoc) dDoc.click();
      });
    }

    const btnPopKb = document.getElementById('btn-popover-open-kb');
    if (btnPopKb) {
      btnPopKb.addEventListener('click', () => {
        if (inputMorePopover) inputMorePopover.classList.remove('open');
        openSettingsTab('set-tab-kb');
      });
    }

    const btnPopPrompt = document.getElementById('btn-popover-system-prompt');
    if (btnPopPrompt) {
      btnPopPrompt.addEventListener('click', () => {
        if (inputMorePopover) inputMorePopover.classList.remove('open');
        openSettingsTab('set-tab-llm');
      });
    }

    const btnAttachDoc = document.getElementById('btn-input-attach-doc');
    const inputDirectDoc = document.getElementById('input-direct-doc');
    if (btnAttachDoc && inputDirectDoc) {
      btnAttachDoc.addEventListener('click', () => inputDirectDoc.click());
      inputDirectDoc.addEventListener('change', () => {
        if (inputDirectDoc.files && inputDirectDoc.files[0]) {
          const file = inputDirectDoc.files[0];
          if (DOM.modalUpload) DOM.modalUpload.classList.add('open');
          if (DOM.fileChosenName) DOM.fileChosenName.textContent = `Выбран: ${file.name}`;
          if (DOM.inputDocTitle && !DOM.inputDocTitle.value) {
            DOM.inputDocTitle.value = file.name.replace(/\.[^/.]+$/, '');
          }
          try {
            const dt = new DataTransfer();
            dt.items.add(file);
            if (DOM.inputFileSelect) DOM.inputFileSelect.files = dt.files;
          } catch (e) {
            console.warn('DataTransfer not available:', e);
          }
          showToast(`Файл «${file.name}» выбран для индексации`, 'info');
          inputDirectDoc.value = '';
        }
      });
    }

    const btnAttachImg = document.getElementById('btn-input-attach-img');
    const inputDirectImg = document.getElementById('input-direct-img');
    if (btnAttachImg && inputDirectImg) {
      btnAttachImg.addEventListener('click', () => inputDirectImg.click());
      inputDirectImg.addEventListener('change', () => {
        if (inputDirectImg.files && inputDirectImg.files[0]) {
          const file = inputDirectImg.files[0];
          switchSection('multimodal');
          stageFile(file);
          showToast(`Изображение «${file.name}» загружено в режим анализа`, 'success');
          inputDirectImg.value = '';
        }
      });
    }

    const btnInputGenSettings = document.getElementById('btn-input-gen-settings');
    const genSettingsPopover = document.getElementById('gen-settings-popover');
    if (btnInputGenSettings && genSettingsPopover) {
      btnInputGenSettings.addEventListener('click', (e) => {
        e.stopPropagation();
        genSettingsPopover.classList.toggle('open');
        if (inputMorePopover) inputMorePopover.classList.remove('open');
      });
    }

    const quickModeRag = document.getElementById('quick-mode-rag');
    if (quickModeRag) {
      quickModeRag.addEventListener('click', () => updateModeUI('rag'));
    }
    const quickModeDirect = document.getElementById('quick-mode-direct');
    if (quickModeDirect) {
      quickModeDirect.addEventListener('click', () => updateModeUI('direct'));
    }

    const quickSliderK = document.getElementById('quick-slider-k');
    if (quickSliderK) {
      quickSliderK.addEventListener('input', (e) => {
        updateTopKUI(parseInt(e.target.value, 10));
        localStorage.setItem('rag_webui_top_k', state.topK);
      });
    }

    const quickToggleCitations = document.getElementById('quick-toggle-citations');
    if (quickToggleCitations) {
      quickToggleCitations.checked = state.showCitations;
      quickToggleCitations.addEventListener('change', (e) => {
        state.showCitations = e.target.checked;
        if (DOM.toggleCitations) DOM.toggleCitations.checked = e.target.checked;
      });
    }

    document.addEventListener('click', (e) => {
      if (headerDropdown && !headerDropdown.contains(e.target) && btnHeaderMore && !btnHeaderMore.contains(e.target)) {
        headerDropdown.classList.remove('open');
      }
      if (inputMorePopover && !inputMorePopover.contains(e.target) && btnInputMore && !btnInputMore.contains(e.target)) {
        inputMorePopover.classList.remove('open');
      }
      if (genSettingsPopover && !genSettingsPopover.contains(e.target) && btnInputGenSettings && !btnInputGenSettings.contains(e.target)) {
        genSettingsPopover.classList.remove('open');
      }
    });

    document.querySelectorAll('.settings-tab-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.settings-tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.settings-tab-content').forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        const targetId = btn.dataset.tab;
        const targetContent = document.getElementById(targetId);
        if (targetContent) targetContent.classList.add('active');
      });
    });

    if (DOM.sliderTopK) {
      DOM.sliderTopK.addEventListener('input', (e) => {
        updateTopKUI(parseInt(e.target.value, 10));
        localStorage.setItem('rag_webui_top_k', state.topK);
      });
    }

    if (DOM.sliderDistance) {
      DOM.sliderDistance.addEventListener('input', (e) => {
        state.distanceThreshold = parseFloat(e.target.value);
        DOM.valDistance.textContent = state.distanceThreshold.toFixed(2);
        localStorage.setItem('rag_webui_distance', state.distanceThreshold);
      });
    }

    if (DOM.selectChatModel) {
      DOM.selectChatModel.addEventListener('change', (e) => {
        state.chatModel = e.target.value;
        if (DOM.badgeActiveModel) DOM.badgeActiveModel.textContent = state.chatModel;
        const sidebarModelsList = document.getElementById('sidebar-models-list');
        if (sidebarModelsList) {
          sidebarModelsList.querySelectorAll('.sidebar-model-item').forEach(el => {
            const nameEl = el.querySelector('.sidebar-model-name');
            if (nameEl && nameEl.textContent.trim() === state.chatModel) {
              el.classList.add('active');
            } else {
              el.classList.remove('active');
            }
          });
        }
      });
    }

    if (DOM.selectEmbedModel) {
      DOM.selectEmbedModel.addEventListener('change', (e) => {
        state.embedModel = e.target.value;
      });
    }

    if (DOM.toggleCitations) {
      DOM.toggleCitations.addEventListener('change', (e) => {
        state.showCitations = e.target.checked;
      });
    }

    if (DOM.btnResetParams) {
      DOM.btnResetParams.addEventListener('click', () => {
        updateTopKUI(5);
        state.distanceThreshold = 1.50;
        if (DOM.sliderTopK) DOM.sliderTopK.value = 5;
        if (DOM.sliderDistance) DOM.sliderDistance.value = 1.50;
        if (DOM.valDistance) DOM.valDistance.textContent = '1.50';
        showToast('Параметры сброшены');
      });
    }

    if (DOM.selectTtsEngine) {
      DOM.selectTtsEngine.addEventListener('change', (e) => {
        state.ttsEngine = e.target.value;
        const groupVoice = document.getElementById('group-f5tts-voice');
        if (groupVoice) {
          groupVoice.style.display = state.ttsEngine === 'f5tts' ? 'block' : 'none';
        }
        updateVoiceRibbon();
      });
    }

    if (DOM.selectTtsVoice) {
      DOM.selectTtsVoice.addEventListener('change', (e) => {
        state.ttsVoice = e.target.value;
        localStorage.setItem('rag_voice', state.ttsVoice);
        localStorage.setItem('rag_webui_tts_voice', state.ttsVoice);
        localStorage.setItem('rag_webui_voice_v1', state.ttsVoice);
        updateVoiceRibbon();
      });
    }

    if (DOM.toggleTtsAutoplay) {
      DOM.toggleTtsAutoplay.addEventListener('change', (e) => {
        state.ttsAutoplay = e.target.checked;
      });
    }

    const ttsTriggerEl = DOM.badgeTts || DOM.statusTtsRow;
    if (ttsTriggerEl) {
      ttsTriggerEl.style.cursor = 'pointer';
      ttsTriggerEl.addEventListener('click', async () => {
        if (DOM.statusTtsRow && DOM.statusTtsRow.title.includes('активен')) {
          showToast('F5-TTS Voice Server уже активен и готов к озвучке', 'success');
          return;
        }
        if (DOM.badgeTts && DOM.badgeTts.textContent.includes('online')) {
          showToast('F5-TTS Voice Server уже активен и готов к озвучке', 'success');
          return;
        }
        showToast('Запуск F5-TTS в фоновом режиме (загрузка весов ~20-25 сек)...', 'info');
        if (DOM.statusTtsDot) DOM.statusTtsDot.className = 'status-dot dot-yellow';
        if (DOM.badgeTts) DOM.badgeTts.textContent = 'загрузка весов...';
        try {
          const res = await fetch('/api/tts/start', { method: 'POST' });
          const data = await res.json().catch(() => ({}));
          if (data.status === 'error') {
            showToast('Ошибка запуска: ' + (data.message || 'Скрипт недоступен'), 'error');
            if (DOM.statusTtsDot) DOM.statusTtsDot.className = 'status-dot dot-red';
            if (DOM.badgeTts) DOM.badgeTts.textContent = 'ошибка запуска';
            return;
          }
          let pollCount = 0;
          const pollTimer = setInterval(async () => {
            pollCount++;
            await checkHealth();
            const isOnline = (DOM.badgeTts && DOM.badgeTts.textContent.includes('online')) ||
              (DOM.statusTtsRow && DOM.statusTtsRow.title.includes('активен'));
            if (isOnline) {
              clearInterval(pollTimer);
              showToast('F5-TTS Voice Server готов к работе!', 'success');
            } else if (pollCount > 15) {
              clearInterval(pollTimer);
            }
          }, 2500);
        } catch (e) {
          showToast('Ошибка при запуске F5-TTS', 'error');
        }
      });
    }

    if (DOM.btnMicInput) {
      DOM.btnMicInput.addEventListener('click', toggleRecording);
    }

    document.querySelectorAll('.prompt-card').forEach(card => {
      card.addEventListener('click', () => {
        const p = card.dataset.prompt;
        DOM.promptInput.value = p;
        autoResizeTextarea();
        sendMessage();
      });
    });

    if (DOM.btnOpenUploadModal && DOM.modalUpload) {
      DOM.btnOpenUploadModal.addEventListener('click', () => {
        DOM.modalUpload.classList.add('open');
      });
    }

    if (DOM.btnViewKbDocs && DOM.modalDocsList) {
      DOM.btnViewKbDocs.addEventListener('click', () => {
        DOM.modalDocsList.classList.add('open');
        loadKnowledgeBaseDocs();
      });
    }

    if (DOM.btnOpenRetrievalTester && DOM.modalTester) {
      DOM.btnOpenRetrievalTester.addEventListener('click', () => {
        DOM.modalTester.classList.add('open');
        if (DOM.testerQueryInput) DOM.testerQueryInput.focus();
      });
    }

    if (DOM.btnRunTester) {
      DOM.btnRunTester.addEventListener('click', runRetrievalTester);
    }
    if (DOM.testerQueryInput) {
      DOM.testerQueryInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') runRetrievalTester();
      });
    }

    if (DOM.btnEditPrompt && DOM.modalPrompt) {
      DOM.btnEditPrompt.addEventListener('click', () => {
        if (DOM.textareaSystemPrompt) DOM.textareaSystemPrompt.value = state.systemPrompt;
        DOM.modalPrompt.classList.add('open');
      });
    }

    if (DOM.btnSavePrompt) {
      DOM.btnSavePrompt.addEventListener('click', () => {
        if (DOM.textareaSystemPrompt) state.systemPrompt = DOM.textareaSystemPrompt.value.trim();
        if (DOM.promptPreviewBox) DOM.promptPreviewBox.textContent = state.systemPrompt;
        localStorage.setItem('rag_webui_system_prompt', state.systemPrompt);
        if (DOM.modalPrompt) DOM.modalPrompt.classList.remove('open');
        showToast('Системный промпт сохранен');
      });
    }

    if (DOM.btnDefaultPrompt && DOM.textareaSystemPrompt) {
      DOM.btnDefaultPrompt.addEventListener('click', () => {
        const def = 'Ты — интеллектуальный RAG-ассистент базы знаний. Отвечай подробно, структурированно и только на основании предоставленного контекста. Если точного ответа в контексте нет, прямо укажи: "В предоставленном контексте базы знаний ответа нет." Не выдумывай факты. Приводи ссылки на источники и номера чанков, если это уместно.';
        DOM.textareaSystemPrompt.value = def;
      });
    }

    document.querySelectorAll('.modal-close').forEach(btn => {
      btn.addEventListener('click', () => {
        const modalId = btn.dataset.close;
        if (modalId) {
          document.getElementById(modalId).classList.remove('open');
        } else {
          btn.closest('.modal-overlay').classList.remove('open');
        }
      });
    });

    document.querySelectorAll('.modal-overlay').forEach(modal => {
      modal.addEventListener('click', (e) => {
        if (e.target === modal) modal.classList.remove('open');
      });
    });

    document.querySelectorAll('.tabs-control .tab-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.tabs-control .tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(btn.dataset.tab).classList.add('active');
      });
    });

    if (DOM.fileDropZone && DOM.inputFileSelect) {
      DOM.fileDropZone.addEventListener('click', () => DOM.inputFileSelect.click());
      DOM.inputFileSelect.addEventListener('change', () => {
        if (DOM.inputFileSelect.files.length > 0 && DOM.fileChosenName) {
          DOM.fileChosenName.textContent = `Выбран: ${DOM.inputFileSelect.files[0].name}`;
        }
      });

      DOM.fileDropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        DOM.fileDropZone.style.borderColor = 'var(--accent-lime)';
      });

      DOM.fileDropZone.addEventListener('dragleave', () => {
        DOM.fileDropZone.style.borderColor = '';
      });

      DOM.fileDropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        DOM.fileDropZone.style.borderColor = '';
        if (e.dataTransfer.files.length > 0) {
          DOM.inputFileSelect.files = e.dataTransfer.files;
          if (DOM.fileChosenName) {
            DOM.fileChosenName.textContent = `Выбран: ${e.dataTransfer.files[0].name}`;
          }
        }
      });
    }

    if (DOM.btnSubmitIndexing) {
      DOM.btnSubmitIndexing.addEventListener('click', submitIndexing);
    }
  }

  const mmState = {
    activeSection: 'rag',
    currentChatId: null,
    chats: [],
    currentChatData: null,
    mode: 'detect',
    confThreshold: 0.15,
    stagedFile: null,
    stagedBlobUrl: null,
    isAnalyzing: false,
    deleteTargetChatId: null,
  };

  const MM_DOM = {
    btnSectionRag: document.getElementById('btn-section-rag'),
    btnSectionMm: document.getElementById('btn-section-mm'),
    paneSidebarRag: document.getElementById('pane-sidebar-rag'),
    paneSidebarMm: document.getElementById('pane-sidebar-mm'),
    chatWorkspace: document.getElementById('chat-workspace'),
    multimodalWorkspace: document.getElementById('multimodal-workspace'),

    btnNewMmChat: document.getElementById('btn-new-mm-chat'),
    mmChatHistoryList: document.getElementById('mm-chat-history-list'),
    mmChatsCount: document.getElementById('mm-chats-count'),

    btnMmMiniSidebarToggle: document.getElementById('btn-mm-mobile-sidebar-toggle'),
    mmChatTitle: document.getElementById('mm-chat-title'),
    btnMmRenameChat: document.getElementById('btn-mm-rename-chat'),
    btnMmDeleteChat: document.getElementById('btn-mm-delete-chat'),

    btnModeDetect: document.getElementById('mm-btn-mode-detect'),
    btnModeQa: document.getElementById('mm-btn-mode-qa'),
    btnModeVideo: document.getElementById('mm-btn-mode-video'),

    mmConfSlider: document.getElementById('mm-conf-slider'),
    mmConfBadge: document.getElementById('mm-conf-badge'),
    btnMmSampleTest: document.getElementById('btn-mm-sample-test'),
    btnQuickBus: document.getElementById('btn-quick-bus'),

    mmMessagesContainer: document.getElementById('mm-messages-container'),
    mmWelcomeHero: document.getElementById('mm-welcome-hero'),

    mmDropzone: document.getElementById('mm-dropzone'),
    mmFileInput: document.getElementById('mm-file-input'),
    btnBrowseFile: document.getElementById('btn-browse-file'),
    dropzoneIdle: document.getElementById('dropzone-idle'),
    stagedFileCard: document.getElementById('staged-file-card'),
    stagedImgPreview: document.getElementById('staged-img-preview'),
    stagedFilename: document.getElementById('staged-filename'),
    stagedSize: document.getElementById('staged-size'),
    stagedDims: document.getElementById('staged-dims'),
    stagedQaPromptWrap: document.getElementById('staged-qa-prompt-wrap'),
    stagedQaInput: document.getElementById('staged-qa-input'),
    btnRemoveStaged: document.getElementById('btn-remove-staged'),
    btnLaunchAnalysis: document.getElementById('btn-launch-analysis'),
    btnLaunchText: document.getElementById('btn-launch-text'),

    mmStagedMiniBar: document.getElementById('mm-staged-mini-bar'),
    miniStagedThumb: document.getElementById('mini-staged-thumb'),
    miniStagedName: document.getElementById('mini-staged-name'),
    miniStagedSize: document.getElementById('mini-staged-size'),
    btnMiniRemove: document.getElementById('btn-mini-remove'),

    mmBottomFileInput: document.getElementById('mm-bottom-file-input'),
    btnMmAttach: document.getElementById('btn-mm-attach'),
    mmPromptInput: document.getElementById('mm-prompt-input'),
    btnMmSend: document.getElementById('btn-mm-send'),

    modalMmPreview: document.getElementById('modal-mm-preview'),
    mmPreviewModalImg: document.getElementById('mm-preview-modal-img'),
    mmPreviewModalTitle: document.getElementById('mm-preview-modal-title'),
    mmPreviewModalDownload: document.getElementById('mm-preview-modal-download'),

    modalConfirmDelete: document.getElementById('modal-confirm-delete'),
    btnConfirmDeleteAction: document.getElementById('btn-confirm-delete-action'),
  };

  function switchSection(section) {
    mmState.activeSection = section;
    const isRag = section === 'rag';
    const isMm = section === 'mm' || section === 'multimodal';
    const isAvatar = section === 'avatar' || section === 'video';

    const btnRag = document.getElementById('btn-section-rag');
    const btnMm = document.getElementById('btn-section-mm');
    const btnAvatar = document.getElementById('btn-section-avatar');

    const paneRag = document.getElementById('pane-sidebar-rag');
    const paneMm = document.getElementById('pane-sidebar-mm');
    const paneAvatar = document.getElementById('pane-sidebar-avatar');

    const wsChat = document.getElementById('chat-workspace');
    const wsMm = document.getElementById('multimodal-workspace');
    const wsAvatar = document.getElementById('avatar-workspace');

    if (btnRag) btnRag.classList.toggle('active', isRag);
    if (btnMm) btnMm.classList.toggle('active', isMm);
    if (btnAvatar) btnAvatar.classList.toggle('active', isAvatar);

    if (paneRag) paneRag.style.display = isRag ? 'block' : 'none';
    if (paneMm) paneMm.style.display = isMm ? 'block' : 'none';
    if (paneAvatar) paneAvatar.style.display = isAvatar ? 'block' : 'none';

    if (wsChat) wsChat.style.display = isRag ? 'flex' : 'none';
    if (wsMm) wsMm.style.display = isMm ? 'flex' : 'none';
    if (wsAvatar) wsAvatar.style.display = isAvatar ? 'flex' : 'none';

    if (isMm) {
      loadMmChats();
    } else if (isAvatar) {
      if (typeof loadAvatarHistory === 'function') loadAvatarHistory();
      if (typeof refreshAvatarEngineStatus === 'function') refreshAvatarEngineStatus();
    }
  }
  window.switchSection = switchSection;

  function setMmMode(mode) {
    if (mode === 'video') {
      switchSection('avatar');
      return;
    }
    mmState.mode = mode;
    [MM_DOM.btnModeDetect, MM_DOM.btnModeQa].forEach(b => {
      if (b) b.classList.toggle('active', b.dataset.mode === mode);
    });

    if (MM_DOM.stagedQaPromptWrap) {
      MM_DOM.stagedQaPromptWrap.style.display = mode === 'qa' ? 'block' : 'none';
    }
    if (MM_DOM.btnLaunchText) {
      MM_DOM.btnLaunchText.textContent = mode === 'qa' ? 'Анализировать с вопросом' : 'Распознать';
    }
    if (MM_DOM.mmPromptInput) {
      MM_DOM.mmPromptInput.placeholder = mode === 'qa'
        ? 'Задайте вопрос к снимку («Сколько человек?», «Какие предметы?»)...'
        : 'Запустите распознавание или опишите задачу...';
    }
  }
  window.setMmMode = setMmMode;

  async function loadMmChats() {
    try {
      const res = await fetch('/api/multimodal/chats');
      if (!res.ok) throw new Error('Ошибка загрузки сессий');
      const data = await res.json();
      mmState.chats = data.chats || [];
      if (MM_DOM.mmChatsCount) MM_DOM.mmChatsCount.textContent = mmState.chats.length;
      renderMmHistoryList();

      if (mmState.chats.length > 0) {
        if (!mmState.currentChatId || !mmState.chats.find(c => c.id === mmState.currentChatId)) {
          selectMmChat(mmState.chats[0].id);
        }
      } else {
        createMmChat();
      }
    } catch (e) {
      console.error('loadMmChats error:', e);
      showToast('Ошибка загрузки мультимодальных чатов');
    }
  }

  function renderMmHistoryList() {
    if (!MM_DOM.mmChatHistoryList) return;
    MM_DOM.mmChatHistoryList.innerHTML = '';

    if (mmState.chats.length === 0) {
      MM_DOM.mmChatHistoryList.innerHTML = '<div style="font-size:0.75rem; color:var(--text-muted); text-align:center; padding:12px;">Нет сохраненных сессий</div>';
      return;
    }

    mmState.chats.forEach(chat => {
      const item = document.createElement('div');
      item.className = 'history-item' + (chat.id === mmState.currentChatId ? ' active' : '');
      item.innerHTML = `
        <span class="history-title" title="${escapeHtml(chat.title)}">${escapeHtml(chat.title)}</span>
        <button class="btn-delete-history" title="Удалить сессию">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>
      `;
      item.addEventListener('click', () => selectMmChat(chat.id));
      const delBtn = item.querySelector('.btn-delete-history');
      if (delBtn) {
        delBtn.addEventListener('click', (ev) => {
          ev.stopPropagation();
          promptDeleteMmChat(chat.id);
        });
      }
      MM_DOM.mmChatHistoryList.appendChild(item);
    });
  }

  async function createMmChat(title) {
    try {
      const res = await fetch('/api/multimodal/chats', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: title || null, mode: mmState.mode })
      });
      if (!res.ok) throw new Error('Ошибка создания сессии');
      const newChat = await res.json();
      mmState.chats.unshift(newChat);
      mmState.currentChatId = newChat.id;
      mmState.currentChatData = newChat;
      renderMmHistoryList();
      renderMmCurrentChat();
      showToast('Создан новый мультимодальный чат');
    } catch (e) {
      console.error('createMmChat error:', e);
      showToast('Не удалось создать чат');
    }
  }

  async function selectMmChat(chatId) {
    mmState.currentChatId = chatId;
    renderMmHistoryList();
    try {
      const res = await fetch(`/api/multimodal/chats/${chatId}`);
      if (!res.ok) throw new Error('Чат не найден');
      const data = await res.json();
      mmState.currentChatData = data;
      renderMmCurrentChat();
    } catch (e) {
      console.error('selectMmChat error:', e);
    }
  }

  function promptDeleteMmChat(chatId) {
    mmState.deleteTargetChatId = chatId;
    openModal('modal-confirm-delete');
  }

  async function confirmDeleteMmChat() {
    if (!mmState.deleteTargetChatId) return;
    const targetId = mmState.deleteTargetChatId;
    closeModal('modal-confirm-delete');
    try {
      const res = await fetch(`/api/multimodal/chats/${targetId}`, { method: 'DELETE' });
      if (!res.ok) throw new Error('Ошибка удаления');
      showToast('Сессия анализа удалена');
      mmState.chats = mmState.chats.filter(c => c.id !== targetId);
      if (mmState.currentChatId === targetId) {
        if (mmState.chats.length > 0) {
          selectMmChat(mmState.chats[0].id);
        } else {
          createMmChat();
        }
      } else {
        renderMmHistoryList();
      }
    } catch (e) {
      console.error('confirmDeleteMmChat error:', e);
      showToast('Не удалось удалить сессию');
    }
  }

  function renameCurrentMmChat() {
    if (!mmState.currentChatData) return;
    const newName = prompt('Введите новое название сессии:', mmState.currentChatData.title);
    if (!newName || !newName.trim()) return;
    fetch(`/api/multimodal/chats/${mmState.currentChatId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: newName.trim() })
    })
    .then(r => r.json())
    .then(updated => {
      mmState.currentChatData.title = updated.title;
      if (MM_DOM.mmChatTitle) MM_DOM.mmChatTitle.textContent = updated.title;
      const found = mmState.chats.find(c => c.id === mmState.currentChatId);
      if (found) found.title = updated.title;
      renderMmHistoryList();
      showToast('Название обновлено');
    })
    .catch(e => {
      console.error('rename error:', e);
      showToast('Ошибка переименования');
    });
  }

  function stageFile(file) {
    if (!file) return;
    if (!file.type.startsWith('image/')) {
      showToast('Пожалуйста, выберите изображение (JPG, PNG, WEBP, BMP)');
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      showToast('Размер изображения превышает лимит 20 МБ');
      return;
    }

    mmState.stagedFile = file;
    if (mmState.stagedBlobUrl) {
      URL.revokeObjectURL(mmState.stagedBlobUrl);
    }
    mmState.stagedBlobUrl = URL.createObjectURL(file);

    if (MM_DOM.stagedImgPreview) MM_DOM.stagedImgPreview.src = mmState.stagedBlobUrl;
    if (MM_DOM.stagedFilename) MM_DOM.stagedFilename.textContent = file.name;
    if (MM_DOM.stagedSize) MM_DOM.stagedSize.textContent = `${Math.round(file.size / 1024)} KB`;
    if (MM_DOM.stagedDims) {
      const img = new Image();
      img.onload = () => {
        MM_DOM.stagedDims.textContent = `${img.naturalWidth}×${img.naturalHeight} px`;
      };
      img.src = mmState.stagedBlobUrl;
    }

    if (MM_DOM.dropzoneIdle) MM_DOM.dropzoneIdle.style.display = 'none';
    if (MM_DOM.stagedFileCard) MM_DOM.stagedFileCard.style.display = 'flex';

    if (MM_DOM.miniStagedThumb) MM_DOM.miniStagedThumb.src = mmState.stagedBlobUrl;
    if (MM_DOM.miniStagedName) MM_DOM.miniStagedName.textContent = file.name;
    if (MM_DOM.miniStagedSize) MM_DOM.miniStagedSize.textContent = `${Math.round(file.size / 1024)} KB`;
    if (MM_DOM.mmStagedMiniBar) MM_DOM.mmStagedMiniBar.style.display = 'flex';

    if (mmState.mode === 'qa' && MM_DOM.stagedQaPromptWrap) {
      MM_DOM.stagedQaPromptWrap.style.display = 'block';
      if (MM_DOM.stagedQaInput) MM_DOM.stagedQaInput.focus();
    }
  }

  function unstageFile() {
    mmState.stagedFile = null;
    if (mmState.stagedBlobUrl) {
      URL.revokeObjectURL(mmState.stagedBlobUrl);
      mmState.stagedBlobUrl = null;
    }
    if (MM_DOM.dropzoneIdle) MM_DOM.dropzoneIdle.style.display = 'block';
    if (MM_DOM.stagedFileCard) MM_DOM.stagedFileCard.style.display = 'none';
    if (MM_DOM.mmStagedMiniBar) MM_DOM.mmStagedMiniBar.style.display = 'none';
    if (MM_DOM.mmFileInput) MM_DOM.mmFileInput.value = '';
    if (MM_DOM.mmBottomFileInput) MM_DOM.mmBottomFileInput.value = '';
  }

  async function loadSampleBusImage() {
    try {
      showToast('Загрузка тестового изображения...');
      const res = await fetch('/static/sample_bus.jpg');
      if (!res.ok) throw new Error('Не удалось загрузить образец');
      const blob = await res.blob();
      const file = new File([blob], 'bus.jpg', { type: 'image/jpeg' });
      stageFile(file);
      showToast('Тестовое изображение bus.jpg готово к анализу');
    } catch (e) {
      console.error('loadSampleBusImage error:', e);
      showToast('Ошибка загрузки образца bus.jpg');
    }
  }

  async function executeAnalysis() {
    if (!mmState.currentChatId) {
      await createMmChat();
    }
    if (!mmState.stagedFile) {
      showToast('Сначала выберите или перетащите изображение');
      return;
    }
    if (mmState.isAnalyzing) return;

    mmState.isAnalyzing = true;
    if (MM_DOM.btnLaunchAnalysis) MM_DOM.btnLaunchAnalysis.disabled = true;
    if (MM_DOM.btnMmSend) MM_DOM.btnMmSend.disabled = true;
    if (MM_DOM.btnLaunchText) MM_DOM.btnLaunchText.textContent = 'Обработка...';

    const topPrompt = MM_DOM.stagedQaInput ? MM_DOM.stagedQaInput.value.trim() : '';
    const bottomPrompt = MM_DOM.mmPromptInput ? MM_DOM.mmPromptInput.value.trim() : '';
    const promptVal = topPrompt || bottomPrompt;
    const effectiveMode = promptVal ? 'qa' : (mmState.mode || 'detect');

    const formData = new FormData();
    formData.append('file', mmState.stagedFile);
    formData.append('conf_threshold', mmState.confThreshold);
    formData.append('mode', effectiveMode);
    if (promptVal) formData.append('prompt', promptVal);

    try {
      const res = await fetch(`/api/multimodal/chats/${mmState.currentChatId}/analyze`, {
        method: 'POST',
        body: formData,
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.detail || 'Ошибка инференса');
      }

      const newMsg = await res.json();
      unstageFile();
      if (MM_DOM.stagedQaInput) MM_DOM.stagedQaInput.value = '';
      if (MM_DOM.mmPromptInput) MM_DOM.mmPromptInput.value = '';

      if (!mmState.currentChatData) mmState.currentChatData = { messages: [] };
      mmState.currentChatData.messages.push(newMsg);

      renderMmCurrentChat();
      showToast(`Найдено объектов: ${newMsg.total_count} (${newMsg.inference_time_ms} ms)`);
    } catch (e) {
      console.error('executeAnalysis error:', e);
      showToast(`Ошибка: ${e.message}`);
    } finally {
      mmState.isAnalyzing = false;
      if (MM_DOM.btnLaunchAnalysis) MM_DOM.btnLaunchAnalysis.disabled = false;
      if (MM_DOM.btnMmSend) MM_DOM.btnMmSend.disabled = false;
      if (MM_DOM.btnLaunchText) {
        MM_DOM.btnLaunchText.textContent = mmState.mode === 'qa' ? 'Анализировать с вопросом' : 'Распознать';
      }
    }
  }

  function renderMmCurrentChat() {
    if (!MM_DOM.mmMessagesContainer) return;
    if (!mmState.currentChatData) return;

    if (MM_DOM.mmChatTitle) {
      MM_DOM.mmChatTitle.textContent = mmState.currentChatData.title || 'Мультимодальный анализ';
    }

    const messages = mmState.currentChatData.messages || [];
    MM_DOM.mmMessagesContainer.innerHTML = '';

    if (messages.length === 0) {
      MM_DOM.mmMessagesContainer.appendChild(MM_DOM.mmWelcomeHero);
      MM_DOM.mmWelcomeHero.style.display = 'flex';
      return;
    }

    MM_DOM.mmWelcomeHero.style.display = 'none';

    messages.forEach((msg, idx) => {
      const item = document.createElement('div');
      item.className = 'mm-message-item';

      const userCard = document.createElement('div');
      userCard.className = 'mm-user-query-card';
      const promptText = msg.prompt ? escapeHtml(msg.prompt) : 'Запрос на детекцию объектов';
      userCard.innerHTML = `
        <img class="mm-user-thumb" src="${msg.original_image_url}" alt="Исходное фото" title="Нажмите для увеличения" />
        <div class="mm-user-text">
          <div style="font-size:0.7rem; color:var(--accent-cyan); font-family:var(--font-mono); margin-bottom:2px;">[ПОЛЬЗОВАТЕЛЬ · ${escapeHtml(msg.filename || '')}]</div>
          <strong>${promptText}</strong>
        </div>
      `;
      userCard.querySelector('.mm-user-thumb').addEventListener('click', () => {
        openMmImagePreview(msg.original_image_url, `Исходный снимок: ${msg.filename || ''}`);
      });
      item.appendChild(userCard);

      const botCard = document.createElement('div');
      botCard.className = 'mm-bot-result-card';

      let chipsHtml = '';
      if (msg.counts_ru && Object.keys(msg.counts_ru).length > 0) {
        chipsHtml = Object.entries(msg.counts_ru).map(([ruName, count]) => {

          const matching = (msg.detections || []).filter(d => d.class_ru === ruName);
          const topConf = matching.length > 0 ? matching[0].confidence_pct : 0;
          return `
            <div class="mm-object-chip">
              <span class="chip-dot"></span>
              <span class="chip-name">${escapeHtml(ruName)}</span>
              <span class="chip-count">${count} шт.</span>
              <span class="chip-conf">${topConf}%</span>
            </div>
          `;
        }).join('');
      } else {
        chipsHtml = `<div style="font-size:0.8rem; color:var(--text-muted); font-style:italic;">Объекты не зафиксированы при текущем пороге уверенности (${Math.round((msg.conf_threshold || 0.25) * 100)}%).</div>`;
      }

      let qaHtml = '';
      if (msg.mode === 'qa' && msg.text_answer) {
        const parsed = (typeof marked !== 'undefined') ? marked.parse(msg.text_answer) : `<p>${escapeHtml(msg.text_answer)}</p>`;
        qaHtml = `
          <div class="mm-qa-answer-box">
            <div style="font-family:var(--font-mono); font-size:0.7rem; color:var(--accent-cyan); margin-bottom:6px;">// АНАЛИЗ СОДЕРЖИМОГО СНИМКА:</div>
            ${parsed}
          </div>
        `;
      }

      botCard.innerHTML = `
        <div class="mm-image-viewer-box" id="viewer-box-${idx}">
          <img class="mm-main-img" id="img-annot-${idx}" src="${msg.annotated_image_url}" alt="Разметка объектов" />
          <div class="mm-image-toolbar">
            <button class="mm-tool-btn btn-toggle-annot" data-idx="${idx}" title="Показать оригинал / разметку">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
              <span class="toggle-lbl">Оригинал</span>
            </button>
            <button class="mm-tool-btn btn-zoom-annot" title="Открыть на весь экран">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>
              <span>Экран</span>
            </button>
            <a href="${msg.annotated_image_url}?download=1" download class="mm-tool-btn" title="Скачать обработанное изображение">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
              <span>Скачать</span>
            </a>
          </div>
        </div>

        <div class="mm-stats-bar">
          <span class="mm-stat-pill stat-success">
            <strong>Всего:</strong> ${msg.total_count} ${msg.total_count === 1 ? 'объект' : 'объектов'}
          </span>
          <span class="mm-stat-pill stat-info">
            <strong>Время:</strong> ${msg.inference_time_ms} ms
          </span>
          <span class="mm-stat-pill">
            <strong>Порог:</strong> ${Math.round((msg.conf_threshold || 0.25) * 100)}%
          </span>
          <span class="mm-stat-pill">
            <strong>Модель:</strong> ${escapeHtml(msg.model_name || 'YOLO-World v2')}
          </span>
        </div>

        <div class="mm-classes-grid">
          ${chipsHtml}
        </div>

        ${qaHtml}
      `;

      const imgElem = botCard.querySelector(`#img-annot-${idx}`);
      const toggleBtn = botCard.querySelector('.btn-toggle-annot');
      const toggleLbl = botCard.querySelector('.toggle-lbl');
      let showingAnnotated = true;

      toggleBtn.addEventListener('click', () => {
        showingAnnotated = !showingAnnotated;
        imgElem.src = showingAnnotated ? msg.annotated_image_url : msg.original_image_url;
        toggleLbl.textContent = showingAnnotated ? 'Оригинал' : 'Разметка';
      });

      const zoomBtn = botCard.querySelector('.btn-zoom-annot');
      zoomBtn.addEventListener('click', () => {
        openMmImagePreview(showingAnnotated ? msg.annotated_image_url : msg.original_image_url, `Результат анализа YOLO: ${msg.filename || ''}`);
      });
      imgElem.addEventListener('click', () => {
        openMmImagePreview(showingAnnotated ? msg.annotated_image_url : msg.original_image_url, `Результат анализа YOLO: ${msg.filename || ''}`);
      });

      item.appendChild(botCard);
      MM_DOM.mmMessagesContainer.appendChild(item);
    });

    scrollToMmBottom();
  }

  function scrollToMmBottom() {
    if (MM_DOM.mmMessagesContainer) {
      MM_DOM.mmMessagesContainer.scrollTop = MM_DOM.mmMessagesContainer.scrollHeight;
    }
  }

  function openMmImagePreview(url, title) {
    if (MM_DOM.mmPreviewModalImg) MM_DOM.mmPreviewModalImg.src = url;
    if (MM_DOM.mmPreviewModalTitle) MM_DOM.mmPreviewModalTitle.textContent = title || 'Просмотр';
    if (MM_DOM.mmPreviewModalDownload) {
      MM_DOM.mmPreviewModalDownload.href = `${url}?download=1`;
    }
    openModal('modal-mm-preview');
  }

  function initMultimodalEvents() {
    if (MM_DOM.btnSectionRag) {
      MM_DOM.btnSectionRag.addEventListener('click', () => switchSection('rag'));
    }
    if (MM_DOM.btnSectionMm) {
      MM_DOM.btnSectionMm.addEventListener('click', () => switchSection('multimodal'));
    }

    if (MM_DOM.btnNewMmChat) {
      MM_DOM.btnNewMmChat.addEventListener('click', () => createMmChat());
    }
    if (MM_DOM.btnMmRenameChat) {
      MM_DOM.btnMmRenameChat.addEventListener('click', renameCurrentMmChat);
    }
    if (MM_DOM.btnMmDeleteChat) {
      MM_DOM.btnMmDeleteChat.addEventListener('click', () => {
        if (mmState.currentChatId) promptDeleteMmChat(mmState.currentChatId);
      });
    }

    if (MM_DOM.btnConfirmDeleteAction) {
      MM_DOM.btnConfirmDeleteAction.addEventListener('click', confirmDeleteMmChat);
    }

    if (MM_DOM.btnModeDetect) {
      MM_DOM.btnModeDetect.addEventListener('click', () => setMmMode('detect'));
    }
    if (MM_DOM.btnModeQa) {
      MM_DOM.btnModeQa.addEventListener('click', () => setMmMode('qa'));
    }
    if (MM_DOM.btnModeVideo) {
      MM_DOM.btnModeVideo.addEventListener('click', () => setMmMode('video'));
    }

    if (MM_DOM.mmConfSlider) {
      MM_DOM.mmConfSlider.addEventListener('input', (e) => {
        const val = parseFloat(e.target.value);
        mmState.confThreshold = val;
        if (MM_DOM.mmConfBadge) MM_DOM.mmConfBadge.textContent = `${Math.round(val * 100)}%`;
      });
    }

    if (MM_DOM.btnBrowseFile && MM_DOM.mmFileInput) {
      MM_DOM.btnBrowseFile.addEventListener('click', (e) => {
        e.stopPropagation();
        MM_DOM.mmFileInput.click();
      });
    }
    if (MM_DOM.dropzoneIdle && MM_DOM.mmFileInput) {
      MM_DOM.dropzoneIdle.addEventListener('click', (e) => {
        if (e.target.closest('#btn-browse-file')) return;
        MM_DOM.mmFileInput.click();
      });
    }
    if (MM_DOM.mmFileInput) {
      MM_DOM.mmFileInput.addEventListener('change', (e) => {
        if (e.target.files && e.target.files[0]) {
          const f = e.target.files[0];
          e.target.value = '';
          stageFile(f);
        }
      });
    }

    if (MM_DOM.btnMmAttach && MM_DOM.mmBottomFileInput) {
      MM_DOM.btnMmAttach.addEventListener('click', () => MM_DOM.mmBottomFileInput.click());
    }
    if (MM_DOM.mmBottomFileInput) {
      MM_DOM.mmBottomFileInput.addEventListener('change', (e) => {
        if (e.target.files && e.target.files[0]) {
          const f = e.target.files[0];
          e.target.value = '';
          stageFile(f);
          showToast(`Фото «${f.name}» прикреплено`, 'info');
        }
      });
    }

    if (MM_DOM.btnRemoveStaged) {
      MM_DOM.btnRemoveStaged.addEventListener('click', unstageFile);
    }
    if (MM_DOM.btnMiniRemove) {
      MM_DOM.btnMiniRemove.addEventListener('click', unstageFile);
    }

    if (MM_DOM.btnMmSampleTest) {
      MM_DOM.btnMmSampleTest.addEventListener('click', loadSampleBusImage);
    }
    if (MM_DOM.btnQuickBus) {
      MM_DOM.btnQuickBus.addEventListener('click', loadSampleBusImage);
    }

    if (MM_DOM.btnLaunchAnalysis) {
      MM_DOM.btnLaunchAnalysis.addEventListener('click', executeAnalysis);
    }
    if (MM_DOM.btnMmSend) {
      MM_DOM.btnMmSend.addEventListener('click', executeAnalysis);
    }
    if (MM_DOM.mmPromptInput) {
      MM_DOM.mmPromptInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          executeAnalysis();
        }
      });
    }
    if (MM_DOM.stagedQaInput) {
      MM_DOM.stagedQaInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          executeAnalysis();
        }
      });
    }

    if (MM_DOM.mmDropzone) {
      ['dragenter', 'dragover'].forEach(name => {
        MM_DOM.mmDropzone.addEventListener(name, (e) => {
          e.preventDefault();
          MM_DOM.mmDropzone.classList.add('drag-over');
        });
      });
      ['dragleave', 'drop'].forEach(name => {
        MM_DOM.mmDropzone.addEventListener(name, (e) => {
          e.preventDefault();
          MM_DOM.mmDropzone.classList.remove('drag-over');
        });
      });
      MM_DOM.mmDropzone.addEventListener('drop', (e) => {
        if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
          stageFile(e.dataTransfer.files[0]);
        }
      });
    }

    if (MM_DOM.btnMmMiniSidebarToggle && DOM.sidebar) {
      MM_DOM.btnMmMiniSidebarToggle.addEventListener('click', () => {
        if (window.innerWidth <= 768) {
          DOM.sidebar.classList.toggle('open');
        } else {
          DOM.sidebar.classList.toggle('collapsed');
        }
      });
    }
  }

  const AVATAR_CHATS_KEY = 'rag_webui_avatar_chats_v1';
  const AVATAR_ACTIVE_KEY = 'rag_webui_avatar_active_v1';

  const avatarState = {
    chats: [],
    activeChatId: null,
    selectedFile: null,
    stagedPreviewUrl: null,
    validatedFace: null,
    isGenerating: false,
    pollTimers: {},
    hwInfo: null,
  };

  function getAvatarVoiceLabel(voiceId) {
    return voiceId === 'titan_quest' ? 'Женский голос' : 'Мужской голос';
  }

  function saveAvatarChats() {
    try {
      localStorage.setItem(AVATAR_CHATS_KEY, JSON.stringify(avatarState.chats));
      if (avatarState.activeChatId) {
        localStorage.setItem(AVATAR_ACTIVE_KEY, avatarState.activeChatId);
      } else {
        localStorage.removeItem(AVATAR_ACTIVE_KEY);
      }
    } catch (e) {
      console.warn('Failed to persist avatar chats:', e);
    }
  }

  function updateAvatarHealthUI(data) {
    if (!data) return;
    avatarState.hwInfo = data;

    const dotLtx = document.querySelector('#status-ltx .status-dot');
    const badgeLtx = document.getElementById('badge-ltx');
    const itemLtx = document.getElementById('status-ltx');

    const dotLs = document.querySelector('#status-latentsync .status-dot');
    const badgeLs = document.getElementById('badge-latentsync');
    const itemLs = document.getElementById('status-latentsync');

    if (data.ltx_video && dotLtx && badgeLtx) {
      const color = data.ltx_video.color || 'gray';
      dotLtx.className = `status-dot dot-${color}`;
      badgeLtx.textContent = data.ltx_video.badge || 'offline';
      if (itemLtx) {
        itemLtx.title = `LTX-Video: ${data.ltx_video.device || ''} — ${data.ltx_video.message || ''}`;
      }
    }

    if (data.latentsync && dotLs && badgeLs) {
      const color = data.latentsync.color || 'gray';
      dotLs.className = `status-dot dot-${color}`;
      badgeLs.textContent = data.latentsync.badge || 'offline';
      if (itemLs) {
        itemLs.title = `LatentSync: ${data.latentsync.device || ''} — ${data.latentsync.message || ''}`;
      }
    }

    const headerGpuDot = document.getElementById('avatar-header-gpu-dot');
    const headerGpuLabel = document.getElementById('avatar-header-gpu-label');
    const connected = Boolean(data.remote_worker && data.remote_worker.connected);
    if (headerGpuDot) {
      headerGpuDot.style.background = connected ? '#27c93f' : 'var(--accent-lime)';
    }
    if (headerGpuLabel) {
      headerGpuLabel.textContent = connected ? 'GPU Подключен' : 'GPU Воркер';
    }
  }

  async function refreshAvatarEngineStatus() {
    try {
      const resp = await fetch('/api/avatar/status');
      if (resp.ok) {
        const data = await resp.json();
        updateAvatarHealthUI(data);
      }
    } catch (err) {
      console.warn('Avatar status check skipped:', err);
    }
  }

  function createAvatarThumbDataUrl(file) {
    return new Promise((resolve) => {
      const reader = new FileReader();
      reader.onload = (e) => {
        const img = new Image();
        img.onload = () => {
          const maxDim = 240;
          let w = img.width;
          let h = img.height;
          if (w > maxDim || h > maxDim) {
            if (w >= h) {
              h = Math.round((h * maxDim) / w);
              w = maxDim;
            } else {
              w = Math.round((w * maxDim) / h);
              h = maxDim;
            }
          }
          const canvas = document.createElement('canvas');
          canvas.width = w;
          canvas.height = h;
          const ctx = canvas.getContext('2d');
          ctx.drawImage(img, 0, 0, w, h);
          resolve(canvas.toDataURL('image/jpeg', 0.8));
        };
        img.onerror = () => resolve(e.target.result);
        img.src = e.target.result;
      };
      reader.onerror = () => resolve('');
      reader.readAsDataURL(file);
    });
  }

  async function stageAvatarFile(file) {
    if (!file) return;
    avatarState.selectedFile = file;
    avatarState.validatedFace = null;

    const miniBar = document.getElementById('avatar-staged-mini-bar');
    const miniThumb = document.getElementById('avatar-mini-thumb');
    const miniName = document.getElementById('avatar-mini-name');
    const miniStatus = document.getElementById('avatar-mini-status');

    if (miniName) miniName.textContent = file.name;
    if (miniStatus) miniStatus.textContent = `${Math.round(file.size / 1024)} KB · Проверка...`;
    if (miniBar) miniBar.style.display = 'flex';

    const thumbUrl = await createAvatarThumbDataUrl(file);
    if (avatarState.selectedFile !== file) return;
    avatarState.stagedPreviewUrl = thumbUrl;
    if (miniThumb && thumbUrl) miniThumb.src = thumbUrl;

    const fd = new FormData();
    fd.append('file', file);
    try {
      const resp = await fetch('/api/avatar/check-image', { method: 'POST', body: fd });
      const data = await resp.json();
      if (avatarState.selectedFile !== file) return;

      if (resp.ok && data.valid && data.face_detected) {
        avatarState.validatedFace = data;
        if (miniStatus) {
          miniStatus.textContent = `${data.width}x${data.height} px · Лицо найдено (${data.faces_count})`;
        }
      } else {
        if (miniStatus) {
          miniStatus.textContent = data.error || 'Лицо не распознано, фото можно заменить';
        }
      }
    } catch (err) {
      if (miniStatus) {
        miniStatus.textContent = `${Math.round(file.size / 1024)} KB · Готово к отправке`;
      }
    }
  }

  function unstageAvatarFile() {
    avatarState.selectedFile = null;
    avatarState.stagedPreviewUrl = null;
    avatarState.validatedFace = null;

    const miniBar = document.getElementById('avatar-staged-mini-bar');
    const miniThumb = document.getElementById('avatar-mini-thumb');
    const fileInput = document.getElementById('avatar-file-input');

    if (miniBar) miniBar.style.display = 'none';
    if (miniThumb) miniThumb.src = '';
    if (fileInput) fileInput.value = '';
  }

  async function loadSampleAvatarFace() {
    try {
      showToast('Загрузка тестового фото...', 'info');
      const resp = await fetch('/static/sample_avatar.jpg');
      if (!resp.ok) throw new Error('Файл sample_avatar.jpg не найден');
      const blob = await resp.blob();
      const file = new File([blob], 'sample_avatar.jpg', { type: 'image/jpeg' });
      await stageAvatarFile(file);
    } catch (err) {
      showToast(`Ошибка загрузки образца: ${err.message}`, 'error');
    }
  }

  function getActiveAvatarChat() {
    return avatarState.chats.find(c => c.id === avatarState.activeChatId) || null;
  }

  function loadAvatarHistory() {
    try {
      const raw = localStorage.getItem(AVATAR_CHATS_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      avatarState.chats = Array.isArray(parsed) ? parsed : [];
      const savedActive = localStorage.getItem(AVATAR_ACTIVE_KEY);
      if (savedActive && avatarState.chats.some(c => c.id === savedActive)) {
        avatarState.activeChatId = savedActive;
      } else if (avatarState.chats.length > 0) {
        avatarState.activeChatId = avatarState.chats[0].id;
      } else {
        avatarState.activeChatId = null;
      }
    } catch (e) {
      avatarState.chats = [];
      avatarState.activeChatId = null;
    }
    renderAvatarHistory();
    renderActiveAvatarChat();

    avatarState.chats.forEach(c => {
      (c.messages || []).forEach(m => {
        if (m.jobId && (m.status === 'pending' || m.status === 'processing')) {
          startAvatarPolling(c.id, m.id, m.jobId);
        }
      });
    });
  }

  function startNewAvatarChat() {
    avatarState.activeChatId = null;
    unstageAvatarFile();
    saveAvatarChats();
    renderAvatarHistory();
    renderActiveAvatarChat();
    const textInput = document.getElementById('avatar-text-input');
    if (textInput) {
      textInput.value = '';
      textInput.style.height = 'auto';
      textInput.focus();
    }
  }
  window.startNewAvatarChat = startNewAvatarChat;

  function selectAvatarChat(chatId) {
    avatarState.activeChatId = chatId;
    saveAvatarChats();
    renderAvatarHistory();
    renderActiveAvatarChat();
  }

  function deleteAvatarChat(chatId) {
    const targetId = chatId || avatarState.activeChatId;
    if (!targetId) return;
    const target = avatarState.chats.find(c => c.id === targetId);
    if (target) {
      (target.messages || []).forEach(m => {
        if (m.jobId && avatarState.pollTimers[m.jobId]) {
          clearInterval(avatarState.pollTimers[m.jobId]);
          delete avatarState.pollTimers[m.jobId];
        }
      });
    }
    avatarState.chats = avatarState.chats.filter(c => c.id !== targetId);
    if (avatarState.activeChatId === targetId) {
      avatarState.activeChatId = avatarState.chats.length > 0 ? avatarState.chats[0].id : null;
    }
    saveAvatarChats();
    renderAvatarHistory();
    renderActiveAvatarChat();
    showToast('Видео-чат удалён', 'info');
  }

  function renameActiveAvatarChat() {
    const chat = getActiveAvatarChat();
    if (!chat) {
      showToast('Сначала начните диалог', 'info');
      return;
    }
    const nextTitle = prompt('Новое название видео-чата:', chat.title || 'Видео-чат');
    if (nextTitle && nextTitle.trim()) {
      chat.title = nextTitle.trim();
      saveAvatarChats();
      renderAvatarHistory();
      renderActiveAvatarChat();
    }
  }

  function renderAvatarHistory() {
    const list = document.getElementById('avatar-history-list');
    const countBadge = document.getElementById('avatar-jobs-count');
    if (!list) return;

    if (countBadge) countBadge.textContent = avatarState.chats.length;

    if (avatarState.chats.length === 0) {
      list.innerHTML = '<div class="history-empty-hint">Нет видео-чатов</div>';
      return;
    }

    list.innerHTML = '';
    avatarState.chats.forEach(chat => {
      const item = document.createElement('div');
      item.className = `history-item ${chat.id === avatarState.activeChatId ? 'active' : ''}`;
      item.innerHTML = `
        <span class="history-title">${escapeHtml(chat.title || 'Видео-чат')}</span>
        <button type="button" class="btn-delete-history" title="Удалить чат">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/>
          </svg>
        </button>
      `;
      item.addEventListener('click', (e) => {
        if (e.target.closest('.btn-delete-history')) {
          e.stopPropagation();
          deleteAvatarChat(chat.id);
          return;
        }
        selectAvatarChat(chat.id);
      });
      list.appendChild(item);
    });
  }

  function renderActiveAvatarChat() {
    const titleEl = document.getElementById('avatar-chat-title');
    const welcomeHero = document.getElementById('avatar-welcome-hero');
    const streamEl = document.getElementById('avatar-chat-stream');
    const container = document.getElementById('avatar-messages-container');

    const chat = getActiveAvatarChat();
    if (titleEl) {
      titleEl.textContent = chat ? (chat.title || 'Видео / Аватар') : 'Новый видео-чат';
    }

    if (!chat || !chat.messages || chat.messages.length === 0) {
      if (welcomeHero) welcomeHero.style.display = 'flex';
      if (streamEl) {
        streamEl.innerHTML = '';
        streamEl.style.display = 'none';
      }
      return;
    }

    if (welcomeHero) welcomeHero.style.display = 'none';
    if (streamEl) {
      streamEl.style.display = 'flex';
      streamEl.innerHTML = '';

      chat.messages.forEach(msg => {
        const turn = document.createElement('div');
        turn.className = 'mm-message-item avatar-turn';
        turn.dataset.msgId = msg.id;

        const thumbHtml = msg.thumbUrl
          ? `<img class="mm-user-thumb" src="${msg.thumbUrl}" alt="${escapeHtml(msg.filename || 'Портрет')}" />`
          : '';

        const userCard = document.createElement('div');
        userCard.className = 'mm-user-query-card';
        userCard.innerHTML = `
          ${thumbHtml}
          <div class="mm-user-text">
            <div class="avatar-msg-meta-tag">ПОЛЬЗОВАТЕЛЬ · ${escapeHtml(getAvatarVoiceLabel(msg.voice))}</div>
            <strong>${escapeHtml(msg.text || '')}</strong>
          </div>
        `;
        turn.appendChild(userCard);

        const botCard = document.createElement('div');
        botCard.className = 'mm-bot-result-card';

        if (msg.status === 'completed' && msg.videoUrl) {
          botCard.innerHTML = `
            <div class="avatar-msg-bot-head">
              <span>AI АВАТАР · ГОТОВО</span>
              <span>${escapeHtml(getAvatarVoiceLabel(msg.voice))}</span>
            </div>
            <video class="avatar-chat-video" controls playsinline preload="metadata" src="${msg.videoUrl}"></video>
            <div class="avatar-bot-actions">
              <a href="${msg.videoUrl}?download=1" download="avatar_${escapeHtml(msg.jobId || 'video')}.mp4" class="mm-tool-btn">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                <span>Скачать MP4</span>
              </a>
            </div>
          `;
        } else if (msg.status === 'failed' || msg.status === 'cancelled') {
          const reason = msg.status === 'cancelled'
            ? 'Генерация отменена пользователем.'
            : (msg.error || 'Не удалось выполнить генерацию видео.');
          botCard.innerHTML = `
            <div class="avatar-msg-bot-head">
              <span>AI АВАТАР · ${msg.status === 'cancelled' ? 'ОТМЕНЕНО' : 'ОШИБКА'}</span>
            </div>
            <div class="avatar-error-note">${escapeHtml(reason)}</div>
          `;
        } else {
          const pct = Math.max(5, Math.min(100, Number(msg.progress) || 5));
          const stageName = msg.stageName || 'В очереди генерации...';
          const cancelBtnHtml = msg.jobId
            ? `<button type="button" class="btn-header-tool" data-cancel-job="${escapeHtml(msg.jobId)}">Отменить</button>`
            : '';
          botCard.innerHTML = `
            <div class="avatar-msg-bot-head">
              <span>AI АВАТАР · ОБРАБОТКА</span>
              <span>${pct}%</span>
            </div>
            <div class="avatar-progress-wrap">
              <div class="avatar-progress-track">
                <div class="avatar-progress-fill" style="width: ${pct}%;"></div>
              </div>
              <div class="avatar-status-row">
                <span>${escapeHtml(stageName)}</span>
                ${cancelBtnHtml}
              </div>
            </div>
          `;
        }

        turn.appendChild(botCard);
        streamEl.appendChild(turn);
      });
    }

    if (container) {
      requestAnimationFrame(() => {
        container.scrollTop = container.scrollHeight;
      });
    }
  }

  async function submitAvatarMessage() {
    if (!avatarState.selectedFile) {
      showToast('Прикрепите портретное фото через скрепку или тестовую кнопку', 'error');
      const dz = document.getElementById('avatar-welcome-dropzone');
      if (dz) {
        dz.classList.add('dragover');
        setTimeout(() => dz.classList.remove('dragover'), 700);
      }
      return;
    }

    const textInput = document.getElementById('avatar-text-input');
    const text = (textInput ? textInput.value : '').trim();
    if (!text) {
      showToast('Введите реплику для озвучивания', 'error');
      if (textInput) textInput.focus();
      return;
    }

    const voiceSelect = document.getElementById('avatar-voice-select');
    const voice = voiceSelect ? voiceSelect.value : 'jarvis';
    const fileToSend = avatarState.selectedFile;
    const thumbUrl = avatarState.stagedPreviewUrl || '';

    let chat = getActiveAvatarChat();
    if (!chat) {
      chat = {
        id: 'av_chat_' + Date.now(),
        title: text.length > 36 ? text.slice(0, 36) + '...' : text,
        createdAt: new Date().toISOString(),
        messages: [],
      };
      avatarState.chats.unshift(chat);
      avatarState.activeChatId = chat.id;
    }

    const msgId = 'av_msg_' + Date.now();
    const newMsg = {
      id: msgId,
      createdAt: new Date().toISOString(),
      text,
      voice,
      thumbUrl,
      filename: fileToSend.name,
      jobId: null,
      status: 'pending',
      progress: 5,
      stageName: 'Отправка в очередь...',
      videoUrl: null,
      error: null,
    };

    chat.messages.push(newMsg);
    if (textInput) {
      textInput.value = '';
      textInput.style.height = 'auto';
    }
    unstageAvatarFile();
    saveAvatarChats();
    renderAvatarHistory();
    renderActiveAvatarChat();

    const fd = new FormData();
    fd.append('image', fileToSend);
    fd.append('text', text);
    fd.append('voice', voice);

    try {
      const resp = await fetch('/api/avatar/generate', { method: 'POST', body: fd });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || data.message || 'Ошибка запуска генерации');
      }
      newMsg.jobId = data.job_id;
      newMsg.stageName = 'Задание создано, ожидание обработки...';
      saveAvatarChats();
      renderActiveAvatarChat();
      startAvatarPolling(chat.id, msgId, data.job_id);
    } catch (err) {
      newMsg.status = 'failed';
      newMsg.error = err.message;
      saveAvatarChats();
      renderActiveAvatarChat();
      showToast(`Ошибка: ${err.message}`, 'error');
    }
  }

  function startAvatarPolling(chatId, msgId, jobId) {
    if (avatarState.pollTimers[jobId]) {
      clearInterval(avatarState.pollTimers[jobId]);
    }
    avatarState.pollTimers[jobId] = setInterval(async () => {
      try {
        const resp = await fetch(`/api/avatar/jobs/${jobId}`);
        if (!resp.ok) return;
        const job = await resp.json();

        const chat = avatarState.chats.find(c => c.id === chatId);
        const msg = chat ? chat.messages.find(m => m.id === msgId) : null;
        if (!msg) {
          clearInterval(avatarState.pollTimers[jobId]);
          delete avatarState.pollTimers[jobId];
          return;
        }

        msg.progress = job.progress || msg.progress;
        msg.stageName = job.stage_name || job.status;
        msg.status = job.status;

        if (job.status === 'completed') {
          clearInterval(avatarState.pollTimers[jobId]);
          delete avatarState.pollTimers[jobId];
          msg.videoUrl = `/api/avatar/jobs/${jobId}/video`;
          showToast('Видео с аватаром готово!', 'success');
        } else if (job.status === 'failed' || job.status === 'cancelled') {
          clearInterval(avatarState.pollTimers[jobId]);
          delete avatarState.pollTimers[jobId];
          msg.error = job.error || '';
        }

        saveAvatarChats();
        if (avatarState.activeChatId === chatId) {
          renderActiveAvatarChat();
        }
      } catch (e) {
        console.warn('Avatar poll error:', e);
      }
    }, 1500);
  }

  async function cancelAvatarJob(jobId) {
    if (!jobId) return;
    try {
      await fetch(`/api/avatar/jobs/${jobId}/cancel`, { method: 'POST' });
      showToast('Запрос на отмену отправлен', 'info');
    } catch (e) {
      console.warn('Cancel error:', e);
    }
  }

  async function testAndSaveRemoteGpu() {
    const input = document.getElementById('input-remote-gpu-url');
    const statusBox = document.getElementById('gpu-conn-status-box');
    const title = document.getElementById('gpu-conn-title');
    const details = document.getElementById('gpu-conn-details');
    const btn = document.getElementById('btn-test-save-gpu');

    const url = input ? input.value.trim() : '';

    if (btn) btn.disabled = true;
    if (statusBox) {
      statusBox.style.display = 'block';
      statusBox.className = 'gpu-connection-status-box';
      if (title) title.textContent = 'Проверка подключения к воркеру...';
      if (details) details.textContent = 'Отправка запроса /health...';
    }

    try {
      const resp = await fetch('/api/avatar/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ remote_gpu_url: url })
      });
      const res = await resp.json();

      if (resp.ok && res.health) {
        const worker = res.health.remote_worker;
        if (worker && worker.connected) {
          if (statusBox) statusBox.className = 'gpu-connection-status-box success';
          if (title) title.textContent = `Успешно подключено (пинг: ${worker.latency_ms} мс)`;
          if (details) {
            const det = worker.details || {};
            details.textContent = `GPU: ${det.gpu_name || 'NVIDIA GPU'} | VRAM: ${det.vram_gb || '>=16GB'} | LTX-Video: Готов | LatentSync: Готов`;
          }
          showToast('Удаленный GPU-воркер успешно настроен!', 'success');
        } else if (!url) {
          if (statusBox) statusBox.className = 'gpu-connection-status-box';
          if (title) title.textContent = 'Конфигурация сброшена на локальный режим.';
          if (details) details.textContent = '';
          showToast('Адрес удаленного воркера очищен', 'info');
        } else {
          if (statusBox) statusBox.className = 'gpu-connection-status-box error';
          if (title) title.textContent = 'Ошибка подключения к воркеру';
          if (details) details.textContent = worker.error || 'Сервер не отвечает на порт /health. Убедитесь, что gpu_worker_server.py запущен.';
          showToast('Не удалось связаться с удаленным воркером', 'error');
        }
        updateAvatarHealthUI(res.health);
      }
    } catch (err) {
      if (statusBox) statusBox.className = 'gpu-connection-status-box error';
      if (title) title.textContent = 'Ошибка сети при обращении к серверу';
      if (details) details.textContent = err.message;
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function initAvatarEvents() {
    const btnAvatarMobileToggle = document.getElementById('btn-avatar-mobile-sidebar-toggle');
    if (btnAvatarMobileToggle && DOM.sidebar) {
      btnAvatarMobileToggle.addEventListener('click', () => {
        if (window.innerWidth <= 768) {
          DOM.sidebar.classList.toggle('open');
        } else {
          DOM.sidebar.classList.toggle('collapsed');
        }
      });
    }

    const btnSectionAvatar = document.getElementById('btn-section-avatar');
    if (btnSectionAvatar) {
      btnSectionAvatar.addEventListener('click', () => switchSection('avatar'));
    }

    const btnAvatarGpuModal = document.getElementById('btn-avatar-gpu-modal');
    if (btnAvatarGpuModal) {
      btnAvatarGpuModal.addEventListener('click', () => openModal('modal-gpu-worker'));
    }
    const btnTestGpu = document.getElementById('btn-test-save-gpu');
    if (btnTestGpu) {
      btnTestGpu.addEventListener('click', testAndSaveRemoteGpu);
    }

    const btnRenameAvatar = document.getElementById('btn-avatar-rename-chat');
    if (btnRenameAvatar) {
      btnRenameAvatar.addEventListener('click', renameActiveAvatarChat);
    }
    const btnDeleteAvatar = document.getElementById('btn-avatar-delete-chat');
    if (btnDeleteAvatar) {
      btnDeleteAvatar.addEventListener('click', () => {
        if (!avatarState.activeChatId) {
          showToast('Нет активного видео-чата для удаления', 'info');
          return;
        }
        deleteAvatarChat(avatarState.activeChatId);
      });
    }

    const fileInput = document.getElementById('avatar-file-input');
    const btnAttach = document.getElementById('btn-avatar-attach');
    const btnBrowse = document.getElementById('btn-avatar-browse');
    const welcomeDropzone = document.getElementById('avatar-welcome-dropzone');
    const btnMiniRemove = document.getElementById('btn-avatar-mini-remove');
    const btnQuickSample = document.getElementById('btn-avatar-quick-sample');

    if (btnAttach && fileInput) {
      btnAttach.addEventListener('click', () => fileInput.click());
    }
    if (btnBrowse && fileInput) {
      btnBrowse.addEventListener('click', (e) => {
        e.stopPropagation();
        fileInput.click();
      });
    }
    if (welcomeDropzone && fileInput) {
      welcomeDropzone.addEventListener('click', () => fileInput.click());
      ['dragenter', 'dragover'].forEach(evt => {
        welcomeDropzone.addEventListener(evt, (e) => {
          e.preventDefault();
          welcomeDropzone.classList.add('dragover');
        });
      });
      ['dragleave', 'drop'].forEach(evt => {
        welcomeDropzone.addEventListener(evt, (e) => {
          e.preventDefault();
          welcomeDropzone.classList.remove('dragover');
        });
      });
      welcomeDropzone.addEventListener('drop', (e) => {
        if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
          stageAvatarFile(e.dataTransfer.files[0]);
        }
      });
    }

    if (fileInput) {
      fileInput.addEventListener('change', (e) => {
        if (e.target.files && e.target.files[0]) {
          const f = e.target.files[0];
          e.target.value = '';
          stageAvatarFile(f);
        }
      });
    }

    if (btnMiniRemove) {
      btnMiniRemove.addEventListener('click', unstageAvatarFile);
    }
    if (btnQuickSample) {
      btnQuickSample.addEventListener('click', loadSampleAvatarFace);
    }

    const textArea = document.getElementById('avatar-text-input');
    const btnSend = document.getElementById('btn-send-avatar');
    if (textArea) {
      textArea.addEventListener('input', () => {
        textArea.style.height = 'auto';
        textArea.style.height = Math.min(textArea.scrollHeight, 140) + 'px';
      });
      textArea.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          submitAvatarMessage();
        }
      });
    }
    if (btnSend) {
      btnSend.addEventListener('click', submitAvatarMessage);
    }

    const msgContainer = document.getElementById('avatar-messages-container');
    if (msgContainer) {
      msgContainer.addEventListener('click', (e) => {
        const cancelBtn = e.target.closest('[data-cancel-job]');
        if (cancelBtn) {
          cancelAvatarJob(cancelBtn.dataset.cancelJob);
        }
      });
    }
  }

  function init() {
    loadFromStorage();
    initEventListeners();
    initMultimodalEvents();
    initAvatarEvents();

    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('demo') === '1') {
      const demoId = 'chat_demo_mock';
      state.chats[demoId] = {
        id: demoId,
        title: 'Разделение данных в базах...',
        created_at: new Date().toISOString(),
        messages: [
          {
            role: 'user',
            content: 'Объясни, для чего нужно разделение данных в базах?',
            timestamp: '18:42',
          },
          {
            role: 'assistant',
            content: `Разделение данных в базах данных — это способ организации и хранения информации, при котором данные распределяются по разным таблицам, схемам или базам. Это помогает:

1. **Упрощать управление** — легче поддерживать и обновлять данные.
2. **Повышать безопасность** — ограничивается доступ к разным частям данных.
3. **Уменьшать дублирование** — одна и та же информация хранится в одном месте.
4. **Ускорять работу** — запросы становятся эффективнее.
5. **Масштабировать систему** — проще добавлять новые данные и функции.

Например, в интернет-магазине можно разделить данные о пользователях, заказах и товарах на разные таблицы или даже базы данных. Это делает систему более гибкой, надёжной и удобной для работы.`,
            context: [
              { title: 'Разделение данных в БД — Википедия', chunk_number: 1, distance: 0.3421, content: 'Разделение данных позволяет оптимизировать индексы и горизонтальное масштабирование.' },
              { title: 'Проектирование баз данных — docs', chunk_number: 2, distance: 0.4812, content: 'Нормализация и декомпозиция схем улучшают целостность и снижают риски аномалий.' }
            ],
            metrics: { retrieval_sec: 0.12, generation_sec: 1.45, total_sec: 1.57, chunks_used: 2 },
            timestamp: '18:43'
          }
        ]
      };
      selectChat(demoId);
    } else {
      const chatIds = Object.keys(state.chats);
      if (chatIds.length > 0) {
        selectChat(chatIds[chatIds.length - 1]);
      } else {
        createNewChat();
      }
    }

    checkHealth();

    setInterval(checkHealth, 15000);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

})();
