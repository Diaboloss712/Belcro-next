(function(){
  const $ = (s) => document.querySelector(s);
  const promptEl = $('#prompt');
  const sourceEl = $('#source');
  const providerEl = $('#provider');
  const statusEl = $('#status');
  const iframeEl = $('#preview');
  const codeEditorEl = $('#code-editor'); // textarea

  const sourcesContainerEl = $('#sources-container');
  const sourcesListEl = $('#sources-list');

  // --- 유틸리티: Tailwind 색상 감지 ---
  function getTailwindColorStyle(className) {
    const colorMap = {
      'red': '#ef4444', 'orange': '#f97316', 'amber': '#f59e0b', 'yellow': '#eab308',
      'lime': '#84cc16', 'green': '#22c55e', 'emerald': '#10b981', 'teal': '#14b8a6',
      'cyan': '#06b6d4', 'sky': '#0ea5e9', 'blue': '#3b82f6', 'indigo': '#6366f1',
      'violet': '#8b5cf6', 'purple': '#a855f7', 'fuchsia': '#d946ef', 'pink': '#ec4899',
      'rose': '#f43f5e', 'slate': '#64748b', 'gray': '#6b7280', 'zinc': '#71717a',
      'neutral': '#737373', 'stone': '#78716c', 'black': '#000000', 'white': '#ffffff'
    };
    
    // 예: bg-red-500, text-blue-600
    const parts = className.split('-');
    let colorKey = null;
    let isBg = className.startsWith('bg-');
    let isText = className.startsWith('text-');
    
    for (const part of parts) {
      if (colorMap[part]) {
        colorKey = part;
        break;
      }
    }

    if (colorKey && isBg) {
      // 배경색 클래스인 경우: 해당 색상을 배경으로, 텍스트는 흰색/검은색 조정 필요하지만 간단히 흰색 처리
      return `background-color: ${colorMap[colorKey]}20; color: ${colorMap[colorKey]}; border-color: ${colorMap[colorKey]}40;`;
    } else if (colorKey && isText) {
      return `color: ${colorMap[colorKey]}; border-color: ${colorMap[colorKey]}40;`;
    }
    
    return ''; // 기본 스타일
  }

  // --- 유틸리티: 에디터 커서 위치에 텍스트 삽입 ---
  function insertAtCursor(text) {
    if (!codeEditorEl) return;
    
    const startPos = codeEditorEl.selectionStart;
    const endPos = codeEditorEl.selectionEnd;
    const originalValue = codeEditorEl.value;
    
    // 앞뒤에 공백 추가할지 여부? 클래스니까 앞에 공백 하나 정도 있으면 좋음 (단, 맨 처음이 아니면)
    const prefix = (startPos > 0 && originalValue[startPos-1] !== ' ' && originalValue[startPos-1] !== '"') ? ' ' : '';
    
    const newValue = originalValue.substring(0, startPos) + 
                     prefix + text + 
                     originalValue.substring(endPos);
    
    codeEditorEl.value = newValue;
    
    // 커서 위치 조정
    const newPos = startPos + prefix.length + text.length;
    codeEditorEl.selectionStart = newPos;
    codeEditorEl.selectionEnd = newPos;
    codeEditorEl.focus();
    
    // 미리보기 업데이트
    updatePreview(newValue);
  }

  // --- 렌더링 함수들 ---
  function renderSources(sources = []) {
    if (!sources || sources.length === 0) {
      sourcesContainerEl.classList.add('hidden');
      return;
    }

    sourcesListEl.innerHTML = sources.map(source => `
      <div class="border-l-4 border-blue-500 pl-3 text-xs">
        <a href="${source.url}" target="_blank" class="font-semibold text-blue-600 hover:underline">${source.title}</a>
        <p class="text-gray-600 mt-1 line-clamp-2">${source.snippet}</p>
      </div>
    `).join('');
    sourcesContainerEl.classList.remove('hidden');
  }

  function createOptionElement(opt, type='default') {
    const el = document.createElement('span');
    el.className = `inline-block px-2 py-1 text-xs font-mono rounded mr-1 mb-1 border cursor-pointer select-none transition-all active:scale-95`;
    el.textContent = opt;
    el.title = "클릭하여 커서 위치에 삽입";
    
    // 기본 스타일
    if (type === 'component') {
      el.className += " bg-blue-100 text-blue-800 border-blue-200 hover:bg-blue-200";
    } else if (type === 'hierarchy') {
      el.className += " bg-purple-100 text-purple-700 border-purple-200 hover:bg-purple-200";
    } else {
      // 일반/Horizontal 옵션: 동적 색상 적용
      const customStyle = getTailwindColorStyle(opt);
      if (customStyle) {
        el.style.cssText = customStyle;
        el.className += " bg-white hover:brightness-95";
      } else {
        el.className += " bg-gray-50 text-gray-700 border-gray-200 hover:bg-gray-100";
      }
    }
    
    el.onclick = () => insertAtCursor(opt);
    return el;
  }

  function renderComponents(components = []) {
    const componentsContainerEl = $('#components-container');
    const componentsEl = $('#components-list');
    
    if (!components || components.length === 0) {
      componentsContainerEl.classList.add('hidden');
      return;
    }
    
    componentsEl.innerHTML = '';
    components.forEach(comp => {
      componentsEl.appendChild(createOptionElement(comp, 'component'));
    });
    componentsContainerEl.classList.remove('hidden');
  }

  function renderHorizontalOptions(options = []) {
    const container = $('#horizontal-container');
    const list = $('#horizontal-list');
    
    if (!options || options.length === 0) {
      container.classList.add('hidden');
      return;
    }

    list.innerHTML = '';
    options.forEach(opt => {
      list.appendChild(createOptionElement(opt, 'horizontal'));
    });
    container.classList.remove('hidden');
  }

  function renderHierarchyOptions(options = []) {
    const container = $('#hierarchy-container');
    const list = $('#hierarchy-list');
    
    if (!options || options.length === 0) {
      container.classList.add('hidden');
      return;
    }

    list.innerHTML = '';
    options.forEach(opt => {
      list.appendChild(createOptionElement(opt, 'hierarchy'));
    });
    container.classList.remove('hidden');
  }

  function updatePreview(htmlContent) {
    const source = sourceEl.value || 'bootstrap';
    let cssLinks = '';
    
    if (source === 'bootstrap') {
      cssLinks = '<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">';
    } else if (source === 'tailwind') {
      cssLinks = '<script src="https://cdn.tailwindcss.com"></script>';
    }
    
    const doc = iframeEl.contentWindow.document;
    doc.open();
    doc.write(`
      <html>
        <head>
          ${cssLinks}
          <style>body { padding: 1rem; }</style>
        </head>
        <body>${htmlContent}</body>
      </html>
    `);
    doc.close();
  }

  async function callGenerate(){
    const body = {
      question: (promptEl.value||'').trim()
    };
    const provider = providerEl.value;
    const source = sourceEl.value || 'bootstrap';
    
    console.log('[Generate] 전송:', { question: body.question, provider, source });
    statusEl.textContent = `코드 생성 중... (${source})`;
    statusEl.className = "text-xs text-blue-600 mt-2 font-medium";
    
    // 초기화
    codeEditorEl.value = '';
    renderSources([]);
    renderComponents([]);
    renderHorizontalOptions([]);
    renderHierarchyOptions([]);
    
    try{
      const res = await fetch(`/api/graph_ask?provider=${encodeURIComponent(provider)}&source=${encodeURIComponent(source)}`,{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify(body)
      });
      
      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }
      
      const data = await res.json();
      const htmlContent = data.code || '';
      
      codeEditorEl.value = htmlContent;
      updatePreview(htmlContent);
      
      // 추천 옵션 렌더링
      if (data.selected_components) renderComponents(data.selected_components);
      if (data.horizontal_options) renderHorizontalOptions(data.horizontal_options);
      if (data.hierarchy_options) renderHierarchyOptions(data.hierarchy_options);
      
      statusEl.textContent = `완료 (${data.lines ? data.lines.length : 0} lines generated)`;
      statusEl.className = "text-xs text-green-600 mt-2 font-medium";
      
    }catch(err){
      console.error(err);
      statusEl.textContent = '오류 발생: ' + err.message;
      statusEl.className = "text-xs text-red-600 mt-2 font-medium";
    }
  }

  // Event Listeners
  $('#btnGenerate').addEventListener('click', callGenerate);
  
  // 에디터 내용 변경 시 미리보기 실시간 업데이트 (Debounce 적용 가능하나 일단 직관적으로)
  codeEditorEl.addEventListener('input', (e) => {
    updatePreview(e.target.value);
  });

  $('#btnCopy').addEventListener('click', async () => {
    try{
      await navigator.clipboard.writeText(codeEditorEl.value || '');
      const originalText = $('#btnCopy').textContent;
      $('#btnCopy').textContent = '복사됨!';
      setTimeout(() => $('#btnCopy').textContent = originalText, 2000);
    }catch(e){
      alert('클립보드 접근 실패');
    }
  });
})();
