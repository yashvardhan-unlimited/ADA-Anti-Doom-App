// "Start task" needs chrome.tabs, which content scripts can't use. That is this file's only job.
importScripts('rules.js');

chrome.runtime.onMessage.addListener((message, sender) => {
  if (message.type === 'start-task' && sender.tab) startTask(sender.tab);
});

async function startTask(shortTab) {
  const { task } = await chrome.storage.local.get('task');
  const url = AdaRules.cleanLink(task?.link);
  // Open the new tab first, so closing the Short can't close the whole window.
  await chrome.tabs.create({ windowId: shortTab.windowId, index: shortTab.index + 1, ...(url && { url }) });
  await chrome.tabs.remove(shortTab.id);
}
