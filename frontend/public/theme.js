// Runs before the first paint, so the page never flashes the wrong theme.
try {
  var saved = localStorage.getItem('skillswap-theme')
  if (saved === 'light' || saved === 'dark') document.documentElement.dataset.theme = saved
} catch {
  /* Storage can be blocked. The default theme is used. */
}
