const defaults = { enabled: true, showContext: true };
const enabled = document.getElementById("enabled");
const showContext = document.getElementById("showContext");
const status = document.getElementById("status");

function showStatus(message, kind = "info") {
  status.textContent = message;
  status.dataset.kind = kind;
}

chrome.storage.local.get(defaults, (settings) => {
  if (chrome.runtime.lastError) {
    showStatus("Não foi possível ler as configurações locais.", "error");
    return;
  }
  enabled.checked = settings.enabled;
  showContext.checked = settings.showContext;
});

function refreshStatus() {
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    const tab = tabs[0];
    if (!tab?.id || !tab.url?.includes("youtube.com")) {
      showStatus("Abra uma página do YouTube para iniciar.", "info");
      return;
    }
    chrome.tabs.sendMessage(tab.id, { type: "VOZUAL_GET_STATUS" }, (response) => {
      if (chrome.runtime.lastError) {
        showStatus("O script do Vozual não está ativo nesta aba. Recarregue a página do YouTube.", "error");
      } else if (response?.status) {
        showStatus(response.status, "ok");
      } else {
        showStatus("O YouTube não respondeu ao Vozual. Recarregue a página.", "error");
      }
    });
  });
}

function save() {
  const settings = { enabled: enabled.checked, showContext: showContext.checked };
  chrome.storage.local.set(settings, () => {
    if (chrome.runtime.lastError) {
      showStatus("Falha ao salvar as preferências.", "error");
      return;
    }
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      const tab = tabs[0];
      if (!tab?.id || !tab.url?.includes("youtube.com")) {
        showStatus("Preferências salvas. Abra um vídeo do YouTube.", "info");
        return;
      }
      chrome.tabs.sendMessage(tab.id, { type: "VOZUAL_SET_ENABLED", ...settings }, (response) => {
        if (chrome.runtime.lastError) {
          showStatus("Preferências salvas, mas o script não respondeu. Recarregue a aba.", "error");
        } else {
          showStatus(response?.status || "Preferências salvas.", "ok");
        }
      });
    });
  });
}

enabled.addEventListener("change", save);
showContext.addEventListener("change", save);
refreshStatus();
