// "Start task" needs chrome.tabs, which content scripts can't use. That is this file's only job.
importScripts('rules.js');

chrome.runtime.onMessage.addListener((message, sender) => {
  if (message.type === 'start-task' && sender.tab) startTask(sender.tab);
});

async function startTask(shortTab) {
  const { task } = await chrome.storage.local.get('task');
  const url = AdaRules.cleanLink(task?.link);
  // The Short's own tab stays. ADA never closes one.
  await chrome.tabs.create({ windowId: shortTab.windowId, index: shortTab.index + 1, ...(url && { url }) });
}
