const defaults = { enabled: true, showContext: true };
const enabled = document.getElementById("enabled");
const showContext = document.getElementById("showContext");
const status = document.getElementById("status");

chrome.storage.local.get(defaults, (settings) => {
  enabled.checked = settings.enabled;
  showContext.checked = settings.showContext;
});

function save() {
  const settings = { enabled: enabled.checked, showContext: showContext.checked };
  chrome.storage.local.set(settings, () => {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      const tab = tabs[0];
      if (tab?.id && tab.url?.includes("youtube.com")) {
        chrome.tabs.sendMessage(tab.id, { type: "VOZUAL_SET_ENABLED", ...settings }, () => {
          if (chrome.runtime.lastError) status.textContent = "Recarregue a página do YouTube para ativar a extensão.";
          else status.textContent = settings.enabled ? "Vozual Live ativado neste vídeo." : "Legendas nativas restauradas.";
        });
      } else {
        status.textContent = "Configuração salva. Abra um vídeo do YouTube.";
      }
    });
  });
}

enabled.addEventListener("change", save);
showContext.addEventListener("change", save);
