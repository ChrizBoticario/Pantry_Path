'use strict';

try {
  try {
    document.documentElement.dataset.theme = sessionStorage.getItem('pantrypath-theme') === 'dark' ? 'dark' : 'light';
  } catch {
    document.documentElement.dataset.theme = 'light';
  }
} catch {
  document.documentElement.dataset.theme = 'light';
}
