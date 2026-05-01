const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('buddyAPI', {
  chat: (messages, system) => ipcRenderer.invoke('chat', messages, system),
});
