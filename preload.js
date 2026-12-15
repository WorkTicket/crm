const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('desktop', {
  openPath: p => ipcRenderer.invoke('open-path', String(p)),
  restart: () => ipcRenderer.invoke('restart')
});
