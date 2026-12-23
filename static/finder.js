// The home page finder. Without it, the page still shows one trade and links to all of them.
const SHOWN = 6, DAY = 864e5
const at = id => document.getElementById(id)
const trade = at('trade'), state = at('state')
const cash = amount => amount >= 999500 ? `$${(amount / 1e6).toFixed(1)} million` : `$${Math.round(amount).toLocaleString('en-US')}`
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
  if (job.kit) {
    const kit = document.createElement('a')
    kit.className = 'kitlink'
    kit.href = job.kit
    kit.textContent = 'Get the Bid Kit'
    item.append(kit)
  }
  return item
}

const deal = past => {
  const item = document.createElement('li'), link = document.createElement('a'), title = document.createElement('b'), price = document.createElement('strong'), won = document.createElement('span')
  link.href = past.url
  title.textContent = past.title
  price.textContent = cash(past.amount)
  won.textContent = past.won
  link.append(title, price, won)
  item.append(link)
  return item
}

const show = async () => {
  const slug = trade.value, place = state.value
  let data, prices
  try {
    loading ??= Promise.all(['/contracts.json', '/prices.json'].map(file => fetch(file).then(answer => { if (!answer.ok) throw new Error(answer.status); return answer.json() })))
    ;[data, prices] = await loading
  } catch {
    loading = undefined
    location.href = `/contracts/${slug}/${place && `?state=${place}`}`
    return
  }
  if (slug !== trade.value || place !== state.value) return
  const open = data[slug].filter(job => new Date(job.due) - Date.now() > DAY)
  const here = open.filter(job => !place || job.state === place), blank = open.filter(job => !job.state).length
  const name = trade.selectedOptions[0].textContent, where = place && ` in ${state.selectedOptions[0].textContent}`
  at('count').textContent = here.length ? `${name}${where}: ${here.length} open` : `${name}${where}: nothing open today`
  at('note').textContent = here.length ? 'Jobs you can order a Bid Kit for come first' : blank ? `${blank} more don't say where the work is. Here are some of them.` : 'Try another state, or any state.'
  at('jobs').replaceChildren(...(here.length ? here : open.filter(job => !job.state)).sort((a, b) => !a.kit - !b.kit).slice(0, SHOWN).map(row))
  at('all').href = `/contracts/${slug}/${here.length && place ? `?state=${place}` : ''}`
  at('half').textContent = prices[slug].half
  at('deals').replaceChildren(...prices[slug].deals.map(deal))
  at('past').href = `/contracts/${slug}/#sold`
  history.replaceState(null, '', `?${new URLSearchParams({ trade: slug, ...(place && { state: place }) })}`)
}

const asked = new URLSearchParams(location.search)
for (const [name, box] of [['trade', trade], ['state', state]]) {
  if ([...box.options].some(option => option.value === asked.get(name))) box.value = asked.get(name)
}
trade.form.addEventListener('change', show)
if (asked.has('trade')) show()
