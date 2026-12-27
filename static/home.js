// The step tabs on the home page. Without this file every step shows, one under the other.
const tabs = [...document.querySelectorAll('[role=tab]')]
const choose = tab => { for (const each of tabs) { const on = each === tab; each.setAttribute('aria-selected', on); each.tabIndex = on ? 0 : -1; document.getElementById(each.getAttribute('aria-controls')).hidden = !on } }
for (const tab of tabs) {
  tab.addEventListener('click', () => choose(tab))
  tab.addEventListener('keydown', event => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key]
    if (step) { const next = tabs.at((tabs.indexOf(tab) + step) % tabs.length); choose(next); next.focus() }
  })
}
choose(tabs[0])
