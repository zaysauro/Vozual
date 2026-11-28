const defaults = { enabled: true, showContext: true };
const enabled = document.getElementById("enabled");
const showContext = document.getElementById("showContext");
const status = document.getElementById("status");

chrome.storage.local.get(defaults, (settings) => {
  enabled.checked = settings.enabled;
  showContext.checked = settings.showContext;
});

chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
  const tab = tabs[0];
  if (!tab?.id || !tab.url?.includes("youtube.com")) {
    status.textContent = "Abra um vídeo do YouTube para começar.";
    return;
  }
  chrome.tabs.sendMessage(tab.id, { type: "VOZUAL_GET_STATUS" }, (response) => {
    if (chrome.runtime.lastError) {
      status.textContent = "Recarregue a página do YouTube após instalar a extensão.";
    } else if (response?.status) {
      status.textContent = response.status;
    }
  });
});

function save() {
  const settings = { enabled: enabled.checked, showContext: showContext.checked };
  chrome.storage.local.set(settings, () => {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      const tab = tabs[0];
      if (tab?.id && tab.url?.includes("youtube.com")) {
        chrome.tabs.sendMessage(tab.id, { type: "VOZUAL_SET_ENABLED", ...settings }, (response) => {
          if (chrome.runtime.lastError) status.textContent = "Recarregue a página do YouTube para aplicar as alterações.";
          else status.textContent = response?.status || "Configurações salvas.";
        });
      } else {
        status.textContent = "Configurações salvas. Abra um vídeo do YouTube.";
      }
    });
  });
}

enabled.addEventListener("change", save);
showContext.addEventListener("change", save);
