(function(){
  const $ = (s) => document.querySelector(s);
  const promptEl = $('#prompt');
  const statusEl = $('#status');
  const iframeEl = $('#preview');
  const codeEl = $('#code');

  const sourcesContainerEl = $('#sources-container');
  const sourcesListEl = $('#sources-list');
  
  const agentFlowEl = $('#agent-flow');
  const componentsEl = $('#components-list');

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

  function renderAgentFlow(messages = []) {
    if (!messages || messages.length === 0) {
      agentFlowEl.classList.add('hidden');
      return;
    }

    const flowHtml = messages.map((msg, idx) => {
      const agentName = msg.agent || 'unknown';
      const action = msg.action || '';
      const content = msg.content || '';
      
      // Agent별 색상
      const colors = {
        'supervisor': 'bg-purple-100 text-purple-800 border-purple-300',
        'rag_specialist': 'bg-blue-100 text-blue-800 border-blue-300',
        'context7_specialist': 'bg-green-100 text-green-800 border-green-300',
        'code_generator': 'bg-orange-100 text-orange-800 border-orange-300'
      };
      const colorClass = colors[agentName] || 'bg-gray-100 text-gray-800 border-gray-300';
      
      return `
        <div class="flex items-start gap-3 mb-2">
          <div class="flex-shrink-0 w-8 h-8 rounded-full ${colorClass} flex items-center justify-center text-xs font-bold">
            ${idx + 1}
          </div>
          <div class="flex-1">
            <div class="text-sm font-semibold">${agentName}</div>
            <div class="text-xs text-gray-600">${action}</div>
            <div class="text-xs text-gray-500 mt-1">${content.substring(0, 100)}${content.length > 100 ? '...' : ''}</div>
          </div>
        </div>
      `;
    }).join('');

    agentFlowEl.innerHTML = flowHtml;
    agentFlowEl.classList.remove('hidden');
  }

  function renderComponents(components = []) {
    if (!components || components.length === 0) {
      componentsEl.classList.add('hidden');
      return;
    }

    componentsEl.innerHTML = components.map(comp => `
      <span class="inline-block px-2 py-1 text-xs font-semibold bg-indigo-100 text-indigo-800 rounded">${comp}</span>
    `).join(' ');
    componentsEl.classList.remove('hidden');
  }

  async function callA2A(){
    const query = (promptEl.value||'').trim();
    if (!query) {
      statusEl.textContent = '프롬프트를 입력하세요.';
      return;
    }

    const body = {
      query: query,
      enable_context7: false
    };
    
    statusEl.textContent = 'Multi-Agent 시스템 실행 중...';
    codeEl.textContent = '';
    renderSources([]);
    renderAgentFlow([]);
    renderComponents([]);

    try{
      const res = await fetch('/api/a2a/ask',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify(body)
      });

      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }

      const data = await res.json();
      
      if (data.error) {
        throw new Error(data.error);
      }

      const htmlContent = data.generated_code || '';

      codeEl.textContent = htmlContent;
      
      // iframe 미리보기
      const doc = iframeEl.contentWindow.document;
      doc.open();
      doc.write(`
        <html>
          <head>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
            <script src="https://cdn.tailwindcss.com"></script>
          </head>
          <body>${htmlContent}</body>
        </html>
      `);
      doc.close();

      // Agent 플로우 표시
      renderAgentFlow(data.messages || []);

      // 통계 표시
      const stats = `완료 (RAG: ${data.rag_docs_count || 0}개, 코드: ${htmlContent.length}글자)`;
      statusEl.textContent = stats;

      // 참고 자료 표시 (A2A는 sources 없지만 RAG docs가 있음)
      // 필요시 별도 처리
      
    }catch(err){
      console.error(err);
      statusEl.textContent = '오류 발생: ' + err.message;
    }
  }

  // 기존 API (Live Preview)
  async function callAsk(){
    const query = (promptEl.value||'').trim();
    if (!query) {
      statusEl.textContent = '프롬프트를 입력하세요.';
      return;
    }

    const body = { query };
    statusEl.textContent = '생성 중...';
    codeEl.textContent = '';
    renderSources([]);
    renderAgentFlow([]);

    try{
      const res = await fetch('/api/ask',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify(body)
      });

      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }

      const data = await res.json();
      const htmlContent = data.answer || '';

      codeEl.textContent = htmlContent;
      
      const doc = iframeEl.contentWindow.document;
      doc.open();
      doc.write(`
        <html>
          <head>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
            <script src="https://cdn.tailwindcss.com"></script>
          </head>
          <body>${htmlContent}</body>
        </html>
      `);
      doc.close();

      renderSources(data.sources);
      
      // 클래스 추천 표시
      if (data.selected_components) {
        renderComponents(data.selected_components);
      }
      
      statusEl.textContent = '완료';
    }catch(err){
      console.error(err);
      statusEl.textContent = '오류 발생: ' + err.message;
    }
  }

  // A2A 버튼이 있으면 연결
  const btnA2A = $('#btnA2A');
  if (btnA2A) {
    btnA2A.addEventListener('click', callA2A);
  }

  // Live Preview 버튼 (기존)
  const btnPreview = $('#btnPreview');
  if (btnPreview) {
    btnPreview.addEventListener('click', callAsk);
  }

  // LangGraph 버튼 (기존 유지)
  const btnGraph = $('#btnGraph');
  if (btnGraph) {
    btnGraph.addEventListener('click', async () => {
      const body = {
        question: (promptEl.value||'').trim()
      };
      const provider = $('#provider')?.value || 'openai';
      statusEl.textContent = 'LangGraph 생성 중...';
      try{
        const res = await fetch('/api/graph_ask?provider='+encodeURIComponent(provider),{
          method:'POST',
          headers:{'Content-Type':'application/json'},
          body: JSON.stringify(body)
        });
        const data = await res.json();
        codeEl.textContent = data.code || '';
        const html = `<html><head><script src="https://cdn.tailwindcss.com"></script></head><body>${data.code||''}</body></html>`;
        const doc = iframeEl.contentWindow.document;
        doc.open();
        doc.write(html);
        doc.close();
        
        if (data.selected_components) {
          renderComponents(data.selected_components);
        }
        
        statusEl.textContent = '완료';
      }catch(err){
        console.error(err);
        statusEl.textContent = '오류 발생: '+err;
      }
    });
  }

  // 복사 버튼
  const btnCopy = $('#btnCopy');
  if (btnCopy) {
    btnCopy.addEventListener('click', async () => {
      try{
        await navigator.clipboard.writeText(codeEl.textContent || '');
        statusEl.textContent = '코드 복사됨';
      }catch(e){
        statusEl.textContent = '클립보드 접근 실패';
      }
    });
  }
})();
