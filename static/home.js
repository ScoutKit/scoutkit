// The home page. The headline picks the contracts, and the practice bid carries each answer to the next step.
// Without this file the page still shows a few open contracts and every step as it starts.
const DAY = 864e5, at = id => document.getElementById(id), all = query => [...document.querySelectorAll(query)]
const usd = amount => `$${amount.toLocaleString('en-US')}`
const trade = at('trade'), state = at('state'), more = at('more')
let loading, shown = 4

const restart = (node, name) => { node.classList.remove(name); void node.offsetWidth; node.classList.add(name) }
const place = job => [...state.options].find(one => one.value && one.value === job.state)?.textContent
const only = job => job.reserved && `Only ${job.reserved === 'small business' ? 'small firms' : job.reserved} can bid`
const day = (job, month) => new Date(`${job.due.slice(0, 10)}T12:00`).toLocaleDateString('en-US', { month, day: 'numeric' })
// SAM.gov asks for at least 10 business days. Two more leave time to send the bid.
const enough = job => { let work = 0; for (let on = Date.now() + DAY; on < new Date(job.due); on += DAY) work += new Date(on).getDay() % 6 > 0; return work >= 12 }
const row = (job, n) => {
  const item = document.createElement('li'), link = document.createElement('a'), title = document.createElement('b'), about = document.createElement('span'), due = document.createElement('time')
  link.href = job.url
  title.textContent = job.title
  about.textContent = [job.agency, place(job), only(job)].filter(Boolean).join('. ')
  due.textContent = `Due ${day(job, 'short')}`
  link.append(title, about, due); item.append(link)
  item.className = 'new-row'; item.style.setProperty('--n', Math.min(n, 5))
  return item
}

const paid = deal => {
  const item = document.createElement('li'), link = document.createElement('a'), sum = document.createElement('strong'), title = document.createElement('b'), about = document.createElement('span')
  link.href = deal.url; link.target = '_blank'; link.rel = 'noopener'
  sum.textContent = usd(Math.round(deal.amount)); title.textContent = deal.title; about.textContent = deal.won
  link.append(sum, title, about); item.append(link)
  return item
}
const first = [...at('deals').children]

const picked = [...all('#jobs a')].map(link => link.href)
let listed = []

const show = async () => {
  for (const box of [trade, state]) { const word = document.querySelector(`[data-for=${box.id}]`), next = box.selectedOptions[0].textContent; if (word.textContent !== next) { word.textContent = next; restart(word, 'new-word') } }
  const asked = trade.value + state.value
  let data, prices
  try {
    loading ??= Promise.all(['/contracts.json', '/prices.json'].map(file => fetch(file).then(answer => { if (!answer.ok) throw new Error(answer.status); return answer.json() })))
    ;[data, prices] = await loading
  } catch {
    loading = undefined
    at('count').textContent = "We couldn't get the list. Try again in a minute."
    return
  }
  if (asked !== trade.value + state.value) return
  // First the ones most people could go for: open to any small firm, with a place, and time to sign up.
  const rank = job => !trade.value && !state.value && picked.includes(job.url) ? -1 : (job.reserved && job.reserved !== 'small business' ? 4 : 0) + (job.state ? 0 : 2) + (enough(job) ? 0 : new Date(job.due) - Date.now() > 4 * DAY ? 1 : 3)
  // The same rules as `biddable` in build.py.
  const jobs = new Map(Object.entries(data).filter(([slug]) => !trade.value || slug === trade.value).flatMap(([, found]) => found).filter(job => !job.stage && !job.agency.includes('Defense') && new Date(job.due) > Date.now() + DAY).map(job => [job.url, job]))
  const open = [...jobs.values()].sort((a, b) => rank(a) - rank(b) || new Date(a.due) - new Date(b.due)), here = open.filter(job => !state.value || job.state === state.value)
  const saved = here.filter(job => job.reserved === 'small business').length
  const who = trade.value && ` for ${trade.selectedOptions[0].textContent}`, where = state.value && ` in ${state.selectedOptions[0].textContent}`
  at('count').textContent = here.length ? `${here.length} open right now${who}${where}.${saved ? ` ${saved === here.length ? 'Only' : `On ${saved} of them, only`} small firms can bid.` : ''}` : `Nothing open${who}${where} today`
  const others = here.length < 4 ? open.filter(job => !here.includes(job)) : [], list = [...here, ...others]
  at('note').textContent = !others.length && here.length ? '' : others.length ? here.length ? `We added some from outside ${state.selectedOptions[0].textContent}.` : 'These are in other places.' : 'New ones come out every work day.'
  at('jobs').replaceChildren(...list.slice(0, shown).map(row))
  more.hidden = list.length <= shown
  listed = list
  const next = list.filter(enough)[1] ?? list[0]
  if (next) at('next').replaceChildren(row(next, 0))
  const deals = trade.value ? prices[trade.value].map(paid) : first
  at('deals').replaceChildren(...(deals.length ? deals : first))
  history.replaceState(null, '', `${trade.value || state.value ? `?${new URLSearchParams({ ...(trade.value && { trade: trade.value }), ...(state.value && { state: state.value }) })}` : location.pathname}${location.hash}`)
}
for (const box of [trade, state]) box.addEventListener('change', () => { shown = 4; show() })
trade.form.addEventListener('submit', event => event.preventDefault())
more.addEventListener('click', async () => { const from = shown; shown += 6; await show(); at('jobs').children[from]?.querySelector('a').focus() })
const asked = new URLSearchParams(location.search)
for (const box of [trade, state]) if ([...box.options].some(one => one.value === asked.get(box.id))) box.value = asked.get(box.id)
if (trade.value || state.value) show(); else more.hidden = false

// Tap a contract: who can bid, and is there time?
const check = at('check')
let job
const look = one => {
  job = one
  at('check-title').textContent = job.title
  at('check-about').textContent = [job.agency, place(job), `Due ${day(job, 'long')}`, only(job)].filter(Boolean).join('. ') + '.'
  at('check-link').href = job.url
  at('check-said').textContent = ''; at('check-next').hidden = true
  for (const each of all('[data-sam]')) each.setAttribute('aria-pressed', false)
  if (!check.open) check.showModal()
  check.scrollTop = 0; at('shut').focus()
}
for (const list of [at('jobs'), at('next')]) list.addEventListener('click', async event => {
  const link = event.target.closest('a')
  if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return
  event.preventDefault()
  if (!listed.length) await show()
  const found = listed.find(one => one.url === link.href)
  if (found) look(found); else window.open(link.href, '_blank', 'noopener')
})
for (const button of all('[data-sam]')) button.addEventListener('click', () => {
  for (const each of all('[data-sam]')) each.setAttribute('aria-pressed', each === button)
  const left = Math.floor((new Date(job.due) - Date.now()) / DAY), days = `${left} day${left === 1 ? '' : 's'}`, ready = button.dataset.sam === 'yes'
  const other = !ready && !enough(job) && listed.find(one => one !== job && enough(one) && [undefined, 'small business'].includes(one.reserved))
  at('check-said').textContent = ready ? `Good. You have ${days} to bid on this one.` : enough(job) ? `You have time. Sign up this week. It takes at least 10 business days, and this one is due in ${days}.` : `This one is too soon. Signing up takes at least 10 business days, and it's due in ${days}.`
  at('check-next').hidden = !other
  if (other) { at('check-next').textContent = 'Show me one I have time for'; at('check-next').onclick = () => look(other) }
})
at('shut').addEventListener('click', () => check.close())
check.addEventListener('click', event => { if (event.target === check) check.close() })
document.querySelector('.top .go').addEventListener('click', event => { event.preventDefault(); at('find').scrollIntoView(); trade.focus({ preventScroll: true }); try { trade.showPicker() } catch {} })

// The practice bid
const steps = all('.way a'), did = [0, 0, 0, 0]
const mark = (step, share) => { did[step] = Math.max(did[step], share); steps[step].style.setProperty('--done', `${did[step] * 100}%`) }
const SAID = {
  yes: ["Good. That rule won't stop them.", 'Ridgeline Cleaning has cleaned public buildings for more than two years. References are on page 4.'],
  no: ["Then we'd tell you to skip it, before you pay for a bid. Ridgeline has, so tap Yes to carry on.", 'Two years of experience is required. You said no, so we would tell you to skip this contract before you paid for a bid.'],
  unsure: ["Then we'd write a question for you to send the buyer.", '[We ask you about your experience here. We leave it blank until you tell us.]'],
}
for (const button of all('#decide .yn button')) button.addEventListener('click', () => {
  for (const each of all('#decide .yn button')) each.setAttribute('aria-pressed', each === button)
  const [answer, line] = SAID[button.dataset.say]
  at('said').textContent = answer
  at('line-experience').textContent = line
  restart(at('line-experience'), 'changed')
  mark(0, 1)
})
const slide = at('slide'), COST = 3150
const price = () => {
  const month = Number(slide.value), keep = month - COST
  slide.style.setProperty('--at', `${(month - slide.min) / (slide.max - slide.min) * 100}%`)
  at('price').textContent = usd(month)
  slide.setAttribute('aria-valuetext', `${usd(month)} a month`)
  at('keep').textContent = keep > 0 ? `You keep ${usd(keep)} a month.` : keep ? `You lose ${usd(-keep)} a month. Raise your price.` : 'You keep nothing. Raise your price.'
  at('keep').classList.toggle('lose', keep <= 0)
  for (const spot of all('[data-month]')) spot.textContent = usd(month)
  for (const spot of all('[data-year]')) spot.textContent = usd(month * 12)
}
slide.addEventListener('input', () => { price(); mark(1, 1) })
price()
const fixes = all('#fixes button')
for (const fix of fixes) fix.addEventListener('click', () => {
  fix.setAttribute('aria-pressed', fix.getAttribute('aria-pressed') !== 'true')
  const left = fixes.filter(one => one.getAttribute('aria-pressed') !== 'true').length
  at('left').textContent = left ? `${left} thing${left === 1 ? '' : 's'} to fix` : 'Ready to send'
  at('due').textContent = left ? 'Due January 20 at 2:00 PM' : 'You email it to the buyer by January 20 at 2:00 PM. We show you where.'
  at('fixes').closest('.card').classList.toggle('done', !left)
  at('real').hidden = left > 0
  did[3] = 0; mark(3, 1 - left / 3)
})
const seen = new IntersectionObserver(found => {
  for (const one of found) if (one.isIntersecting) {
    const step = steps.findIndex(link => link.hash === `#${one.target.id}`)
    steps.forEach((link, n) => n === step ? link.setAttribute('aria-current', 'step') : link.removeAttribute('aria-current'))
    mark(step, step === 2 ? 1 : .12)
  }
}, { rootMargin: '-45% 0px -50%' })
for (const step of all('.step')) seen.observe(step)
