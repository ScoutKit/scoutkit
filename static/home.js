// The kit on the home page: picking a tool opens its page in the example dashboard. Everything shown is made up.
const $ = id => document.getElementById(id), all = query => [...document.querySelectorAll(query)]
const kit = $('kit'), money = amount => '$' + amount.toLocaleString('en-US')

const open = name => {
  for (const view of all('.view')) view.hidden = view.id !== 'v-' + name
  for (const slot of all('.slot')) slot.setAttribute('aria-pressed', slot.dataset.open === name)
  for (const item of all('.side button')) item.toggleAttribute('aria-current', item.dataset.open === name)
  document.querySelector('.back').hidden = name === 'home'
}
for (const item of all('[data-open]')) item.addEventListener('click', () => {
  const again = item.matches('.slot[aria-pressed=true]')
  kit.classList.add('picked')
  open(again ? 'home' : item.dataset.open)
  if (innerWidth <= 700) kit.scrollIntoView()
})
open('home')

const press = (group, on) => { for (const each of group) each.setAttribute('aria-pressed', each === on) }
const answers = all('[data-answer]'), crews = all('[data-crew]')
for (const each of answers) each.addEventListener('click', () => {
  press(answers, each)
  $('verdict').textContent = each.dataset.answer === 'yes' ? 'It looks like you can bid. You meet all 4 of their must-haves.' : "Skip this one. They ask for that, and the bid would cost you days of work."
})
for (const each of crews) each.addEventListener('click', () => { press(crews, each); $('crew').textContent = each.dataset.crew; $('v-write').querySelector('h2').textContent = 'Your bid is written' })

$('slide').addEventListener('input', event => {
  const price = +event.target.value, keep = price - 3150
  $('price').textContent = money(price)
  $('keep').textContent = keep < 0 ? '-' + money(-keep) : money(keep)
  $('bar').lastElementChild.style.flex = Math.max(keep, 0)
  $('priced').textContent = keep < 0 ? `Too low. You would lose ${money(-keep)} every visit.` : keep < 300 ? 'Tight. One sick day could wipe this out.' : `This covers your costs and leaves you ${money(keep)} a visit.`
})

$('signed').addEventListener('click', () => {
  $('sign').className = 'ok'
  $('signed').hidden = true
  $('left').textContent = 'Your bid is ready to send'
  $('ready').textContent = 'Nothing left to fix. Next, we show you where to send it.'
})
