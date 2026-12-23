// The plan picker on the home page. Without it, the page still shows one example plan and links to every trade.
const SHOWN = 3, DAY = 864e5
const at = id => document.getElementById(id)
const trade = at('trade'), state = at('state')
let loading

const row = job => {
  const left = Math.floor((new Date(job.due) - Date.now()) / DAY)
  const item = document.createElement('li'), link = document.createElement('a'), days = document.createElement('span'), unit = document.createElement('small')
  const text = document.createElement('span'), title = document.createElement('b'), meta = document.createElement('span')
  link.href = job.url
  days.className = left < 5 ? 'left soon' : 'left'
  unit.textContent = left === 1 ? 'day left' : 'days left'
  days.append(String(left), unit)
  title.textContent = job.title
  meta.className = 'meta'
  meta.textContent = [job.stage, job.agency, job.state, job.reserved && `for ${job.reserved} only`].filter(Boolean).join(', ')
  text.append(title, meta)
  link.append(days, text)
  item.append(link)
  return item
}

const scouts = [...document.querySelectorAll('#scouts input')]
const kind = () => trade.selectedOptions[0].dataset
const slugOf = () => kind().picks ? kind().trade : trade.value

const total = () => {
  const slug = slugOf(), picked = scouts.filter(box => box.checked), waiting = picked.filter(box => box.dataset.price === '0')
  const cost = picked.reduce((sum, box) => sum + Number(box.dataset.price), 0)
  for (const part of document.querySelectorAll('[data-find]')) part.hidden = !picked.some(box => box.name === part.dataset.find)
  const names = waiting.map(box => box.parentElement.querySelector('b').textContent)
  at('wait').hidden = picked.length > 0 && !waiting.length
  at('wait').textContent = picked.length ? `We'll email you when ${new Intl.ListFormat('en').format(names)} ${names.length > 1 ? 'are' : 'is'} ready. You pay nothing for ${names.length > 1 ? 'them' : 'it'} now.` : 'Pick a scout to see what it finds.'
  const price = document.createElement('strong')
  price.textContent = `$${cost}`
  at('price').replaceChildren(price, cost ? ' a month' : ' for now')
  at('start').textContent = cost ? 'Start my plan' : 'Tell me when it\'s ready'
  at('start').hidden = !picked.length
  return slug
}

const show = async () => {
  const slug = total(), place = state.value
  history.replaceState(null, '', `?${new URLSearchParams({ trade: trade.value, ...(place && { state: place }) })}`)
  if (!slug) return
  const past = document.querySelector(`template[data-deals="${slug}"]`).content.cloneNode(true)
  at('deals').replaceChildren(...(past.children.length ? past.children : ['No prices reported for this trade yet.']))
  let data
  try {
    loading ??= fetch('/contracts.json').then(answer => { if (!answer.ok) throw new Error(answer.status); return answer.json() })
    data = await loading
  } catch {
    loading = undefined
    location.href = `/contracts/${slug}/${place && `?state=${place}`}`
    return
  }
  if (slug !== slugOf() || place !== state.value) return
  const open = data[slug].filter(job => new Date(job.due) - Date.now() > DAY)
  const here = open.filter(job => !place || job.state === place), blank = open.filter(job => !job.state)
  const where = place && ` in ${state.selectedOptions[0].textContent}`
  at('count').textContent = here.length ? `${here.length} open contract${here.length === 1 ? '' : 's'}${where}` : `Nothing open${where} today${blank.length ? `. ${blank.length} don't say where:` : ''}`
  at('jobs').replaceChildren(...(here.length ? here : blank).slice(0, SHOWN).map(row))
  at('all').href = `/contracts/${slug}/${here.length && place ? `?state=${place}` : ''}`
}

const suggest = () => {
  const picks = (kind().picks ?? 'bids prices').split(' '), slug = slugOf()
  for (const box of scouts) {
    const off = !slug && ['bids', 'prices'].includes(box.name)
    box.disabled = off
    box.closest('label').title = off ? 'For trades and services only, for now' : ''
    box.checked = picks.includes(box.name) && !off
  }
}

const asked = new URLSearchParams(location.search)
for (const [name, box] of [['trade', trade], ['state', state]]) {
  if ([...box.options].some(option => option.value === asked.get(name))) box.value = asked.get(name)
}
trade.addEventListener('change', () => { suggest(); show() })
state.addEventListener('change', show)
at('scouts').addEventListener('change', total)
if (asked.has('trade')) { suggest(); show() }
