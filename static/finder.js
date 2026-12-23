// Choosing scouts on the home page: who it's for sets a first pick, and the price follows the choices.
const boxes = [...document.querySelectorAll('#scouts input')], start = document.getElementById('start')
const FIRST = { biz: ['bids', 'prices'], me: ['jobs', 'trends', 'recalls'] }

const total = () => {
  const picked = boxes.filter(box => box.checked), cost = picked.reduce((sum, box) => sum + Number(box.dataset.price), 0)
  const soon = picked.filter(box => box.dataset.price === '0').length, big = document.createElement('strong')
  const count = `${picked.length} scout${picked.length === 1 ? '' : 's'}`
  big.textContent = cost ? `$${cost}` : picked.length ? 'Coming soon' : 'Pick a scout'
  document.getElementById('price').replaceChildren(big, cost ? ` a month for ${count}${soon ? `, ${soon} coming soon` : ''}` : picked.length ? " We'll email you when they're ready." : '')
  start.textContent = cost ? 'Start' : 'Tell me when'
  start.hidden = !picked.length
}

document.getElementById('scouts').addEventListener('change', total)
for (const button of document.querySelectorAll('[data-for]')) button.addEventListener('click', () => {
  const who = button.dataset.for, list = document.querySelector('#scouts ul')
  for (const other of document.querySelectorAll('[data-for]')) other.setAttribute('aria-pressed', other === button)
  for (const box of boxes) box.checked = FIRST[who].includes(box.name)
  const suits = box => box.dataset.who.split(' ').includes(who)
  const rank = box => FIRST[who].includes(box.name) ? FIRST[who].indexOf(box.name) : suits(box) ? 10 : 20
  list.append(...[...boxes].sort((a, b) => rank(a) - rank(b)).map(box => box.closest('li')))
  total()
})
