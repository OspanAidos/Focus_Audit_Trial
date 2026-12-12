chrome.action.onClicked.addListener(async (tab) => {
  try {
    await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      files: ['trial.js']
    });
  } catch (err) {
    console.error("Не удалось запустить скрипт на этой странице.");
  }
});

chrome.runtime.onMessage.addListener((message, sender, reply) => {
  if (message.type !== 'trial-answer' || sender.id !== chrome.runtime.id) return;
  
  requestAnswer(message.text).then(reply).catch(() =>
    reply({error: 'Запустите локальную службу Focus Trial и повторите.'}));
  return true;
});

async function requestAnswer(text) {
  const response = await fetch('http://127.0.0.1:48138/answer', {
    method: 'POST',
    headers: {'Content-Type': 'application/json', 'X-Focus-Trial': '1'},
    body: JSON.stringify({text}),
    signal: AbortSignal.timeout(60000) // Увеличил таймаут до 60 сек для 6.2-sol, она может думать дольше
  });
  return response.json();
}