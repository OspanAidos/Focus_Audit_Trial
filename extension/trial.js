(() => {
  if (globalThis.focusTrialPanel) {
    globalThis.focusTrialPanel.toggle();
    return true;
  }

  let active = false;
  let host = null;
  let shadow = null;
  let output = null;
  let controller = null;
  let revision = 0;

  function buildPanel() {
    controller = new AbortController();
    const options = {signal: controller.signal};

    host = document.createElement('div');
    // Окошко 100px, слева внизу
    host.style.cssText = 'position:fixed;bottom:16px;left:16px;z-index:2147483647;transition:opacity 0.2s';
    shadow = host.attachShadow({mode: 'closed'});
    
    shadow.innerHTML = `
      <style>
        section{box-sizing:border-box;width:100px;padding:8px;padding-top:20px;position:relative;
          border:1px solid #226358;border-radius:8px;color:#153c34;background:#f5fcfa;
          font:11px/1.3 system-ui;box-shadow:0 4px 10px #0003}
        h2{font-size:11px;margin:0 0 4px 0;text-align:center;}
        p{max-height:15vh;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;margin:0;text-align:center;}
        .close{position:absolute;top:2px;right:4px;font-size:14px;font-weight:bold;
          cursor:pointer;color:#5a7a72;border:none;background:none;padding:0;}
        .close:hover{color:#d9534f;}
      </style>
      <section aria-label="Аудит">
        <button class="close" id="stop" title="Закрыть">×</button>
        <h2>Focus</h2>
        <p id="response" role="status">Выдели текст</p>
      </section>`;
    document.documentElement.append(host);
    output = shadow.querySelector('#response');

    document.addEventListener('mouseup', onRelease, options);
    
    // Кнопка-крестик закрывает панель навсегда
    shadow.querySelector('#stop').onclick = () => {
      revision++;
      controller.abort();
      host.remove();
      active = false;
      delete globalThis.focusTrialPanel;
    };

    active = true;
  }

  function toggle() {
    if (!active) {
      buildPanel();
    } else {
      // Переключаем видимость
      if (host.style.display === 'none') {
        host.style.display = 'block';
      } else {
        host.style.display = 'none';
      }
    }
  }

  async function onRelease(event) {
    if (!active || host.style.display === 'none') return;
    if (event.button !== 0 || event.composedPath().includes(host)) return;
    const text = window.getSelection()?.toString().trim();
    if (!text) return;
    
    const current = ++revision;
    if (text.length > 4000) {
      output.textContent = 'Максимум 4000 символов!';
      return;
    }
    output.textContent = 'Думает...';
    
    let result;
    try {
      result = await chrome.runtime.sendMessage({type: 'trial-answer', text});
    } catch {
      result = {error: 'Ошибка. Запущен ли Python?'};
    }
    
    if (current !== revision || !active || host.style.display === 'none') return;
    output.textContent = result?.answer || result?.error || 'Нет ответа';
  }

  globalThis.focusTrialPanel = {toggle};
  toggle();
  return true;
})();