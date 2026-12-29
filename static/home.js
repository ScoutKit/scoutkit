// The home page is the tool: open contracts, how you compare, your price, and the bid. Paying comes last.
const DAY = 864e5, $ = id => document.getElementById(id), all = query => [...document.querySelectorAll(query)]
const trade = $('trade'), state = $('state'), list = $('list'), detail = $('detail'), wide = matchMedia('(min-width:1024px)')
const safe = text => String(text).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`)
const usd = n => `$${Math.round(n).toLocaleString('en-US')}`

const S = { tab: 'finder', open: false, trade: '', state: '', find: '', url: '', said: {}, costs: { people: '', supplies: '', other: '' }, keep: 15 }
let jobs, shown = 40
try { Object.assign(S, JSON.parse(sessionStorage.getItem('scoutkit-tool'))) } catch {}
const keep = () => { try { sessionStorage.setItem('scoutkit-tool', JSON.stringify(S)) } catch {} }

const load = async () => {
  if (jobs) return
  const here = $('contracts')
  let data
  if (here) data = JSON.parse(here.textContent)
  else { const answer = await fetch('/contracts.json'); if (!answer.ok) throw new Error(answer.status); data = await answer.json() }
  jobs = data
}

// SAM.gov asks for at least 10 business days. Two more leave time to send the bid.
const workdays = due => { let n = 0; for (let on = Date.now() + DAY; on < new Date(due); on += DAY) n += new Date(on).getDay() % 6 > 0; return n }
const enough = job => workdays(job.due) >= 12
const option = (box, value) => [...box.options].find(one => one.value === value)?.textContent ?? ''
const date = due => new Date(`${due.slice(0, 10)}T12:00`).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
const LOW = new Set('a an and at by for from in of on or the to with'.split(' ')), CAPS = new Set('IT FY USMCFP HVAC VA US USA USDA FAA USCG NPS BIA BLM FBI DHS CBP ICE IRS GSA NASA NOAA EPA FEMA USGS IDIQ BPA VAMC CBOC HQ UPS II III IV LED AC'.split(' '))
// Agencies often type titles in capitals.
const title = job => /[a-z]/.test(job.title) ? job.title : job.title.replace(/[A-Z][A-Z']*/g, (word, at) => CAPS.has(word) || !/[AEIOUY]/.test(word) ? word : LOW.has(word.toLowerCase()) && at ? word.toLowerCase() : word[0] + word.slice(1).toLowerCase())
const where = job => option(state, job.state || '-')
const NEAR = Object.fromEntries('AL FL GA MS TN,AR LA MO MS OK TN TX,AZ CA CO NM NV UT,CA AZ NV OR,CO AZ KS NE NM OK UT WY,CT MA NY RI,DC MD VA,DE MD NJ PA,FL AL GA,GA AL FL NC SC TN,IA IL MN MO NE SD WI,ID MT NV OR UT WA WY,IL IA IN KY MO WI,IN IL KY MI OH,KS CO MO NE OK,KY IL IN MO OH TN VA WV,LA AR MS TX,MA CT NH NY RI VT,MD DC DE PA VA WV,ME NH,MI IN OH WI,MN IA ND SD WI,MO AR IA IL KS KY NE OK TN,MS AL AR LA TN,MT ID ND SD WY,NC GA SC TN VA,ND MN MT SD,NE CO IA KS MO SD WY,NH MA ME VT,NJ DE NY PA,NM AZ CO OK TX UT,NV AZ CA ID OR UT,NY CT MA NJ PA VT,OH IN KY MI PA WV,OK AR CO KS MO NM TX,OR CA ID NV WA,PA DE MD NJ NY OH WV,RI CT MA,SC GA NC,SD IA MN MT ND NE WY,TN AL AR GA KY MO MS NC VA,TX AR LA NM OK,UT AZ CO ID NM NV WY,VA DC KY MD NC TN WV,VT MA NH NY,WA ID OR,WI IA IL MI MN,WV KY MD OH PA VA,WY CO ID MT NE SD UT'.split(',').map(one => [one.slice(0, 2), one.slice(3)]))

const found = () => {
  const words = S.find.toLowerCase().split(/\s+/).filter(Boolean)
  const rank = job => (S.state && job.state === S.state ? -9 : 0) + (job.reserved && job.reserved !== 'small business' ? 4 : 0) + (job.state ? 0 : 2) - (NEAR[S.state]?.includes(job.state || '-') ? 2 : 0) + (enough(job) ? 0 : 1)
  // The Defense Department stays out until we can write those bids.
  return [...new Map(Object.entries(jobs).filter(([slug]) => !S.trade || slug === S.trade).flatMap(([, some]) => some)
    .filter(job => !job.stage && !job.agency.includes('Defense') && (job.state || job.agency !== 'Department of State') && new Date(job.due) - Date.now() > 3 * DAY).map(job => [job.url, job])).values()]
    .filter(job => { const text = `${title(job)} ${job.agency} ${where(job)}`.toLowerCase(); return words.every(word => text.includes(word)) })
    .sort((a, b) => rank(a) - rank(b) || new Date(a.due) - new Date(b.due))
}
const chosen = () => jobs && Object.values(jobs).flat().find(job => job.url === S.url)

// What the listing asks for, turned into questions only they can answer. One answer counts for every contract.
const GROUP = { 'service-disabled veterans': 'owned by a service-disabled veteran', veterans: 'owned by a veteran', '8(a) firms': 'in the 8(a) program', 'HUBZone firms': 'HUBZone certified', 'women-owned firms': 'certified as woman-owned', 'Native-owned firms': 'Native-owned' }
const asks = job => [
  job.reserved === 'small business' && { id: 'size', ask: 'Is your firm small?', no: 'Only small firms can bid on this one.' },
  job.reserved && job.reserved !== 'small business' && { id: job.reserved, ask: `Is your firm ${GROUP[job.reserved]}?`, no: 'Only those firms can bid on this one.' },
  { id: 'sam', ask: 'Are you signed up on SAM.gov?', no: enough(job) ? "Do this first. It's free and takes at least 10 business days." : 'Signing up takes at least 10 business days, and this one is due sooner.', stop: !enough(job) },
  job.state ? job.state !== S.state && { id: `at-${job.state}`, ask: `Can you work in ${where(job)}?`, no: "That's where the work is." } : { id: `at-${job.url}`, ask: 'Can you work where this job is?', more: "The short listing doesn't say where. SAM.gov does.", no: "Check the place on SAM.gov before you go on." },
  { id: 'past', ask: 'Have you done work like this?', no: 'Some buyers ask for past work. We look for that before writing.', stop: false },
].filter(Boolean)
const fit = job => {
  const list = asks(job), left = list.filter(q => !S.said[q.id]).length, no = list.filter(q => S.said[q.id] === 'no')
  if (no.some(q => q.stop ?? true)) return { kind: 'bad', tag: 'Skip', text: "We'd skip this one." }
  if (left) return { kind: left === list.length ? 'nil' : '', tag: left === list.length ? '\u2013' : `${left} to answer`, text: `Answer ${left === 1 ? 'one question' : `${left} questions`} to see your fit.` }
  return no.length ? { kind: 'mid', tag: `${no.length} to do`, text: `${no.length === 1 ? 'One thing' : 'Two things'} to sort out first.` } : { kind: 'good', tag: 'Good fit', text: 'This looks like a good fit.' }
}
const tag = ({ kind, tag }) => `<span class="tag ${kind}">${tag}</span>`

const amount = value => { const text = String(value).replace(/[$,\s]/g, ''); return text === '' ? 0 : /^\d+\.?\d*$|^\.\d+$/.test(text) && +text <= 1e8 ? +text : NaN }
const wrong = () => Object.values(S.costs).some(value => isNaN(amount(value)))
const cost = () => wrong() ? 0 : Object.values(S.costs).reduce((sum, value) => sum + amount(value), 0)

const drawList = () => {
  const some = found(), near = S.state && some.filter(job => job.state === S.state).length
  if (!some.some(job => job.url === S.url) && some[0]) S.url = some[0].url
  $('count').textContent = `${some.length.toLocaleString('en-US')} open contract${some.length === 1 ? '' : 's'}`
  const row = (job, at) => `${S.state && at === near ? `<p class="split">${near ? 'In other places' : `Nothing listed in ${safe(option(state, S.state))} today. These are in other places.`}</p>` : ''}<button class="row" data-job="${safe(job.url)}" aria-current="${job.url === S.url}"><span class="what"><b>${safe(title(job))}</b><span>${safe(job.agency)}</span></span><span class="place">${safe(where(job) || 'Not listed')}</span><span class="due">${date(job.due)}</span>${tag(fit(job))}</button>`
  list.innerHTML = some.slice(0, shown).map(row).join('') + (some.length > shown ? '<button class="more-rows" data-more>Show more</button>' : '') || '<p class="none">Nothing open for that today. Try other words, or all work.</p>'
}
const drawJob = () => {
  const job = chosen()
  for (const box of all('[data-job]:not(button)')) box.innerHTML = job ? `<p class="for"><b>${safe(title(job))}</b><span>${safe(job.agency)}</span></p>` : ''
  if (!job) return detail.innerHTML = ''
  const how = fit(job), facts = [['Buyer', job.agency], ['Place', where(job) || 'Not in the short listing'], ['Due', date(job.due)], ['Who can bid', job.reserved === 'small business' ? 'Small firms' : job.reserved ? job.reserved[0].toUpperCase() + job.reserved.slice(1) : 'Any firm']]
  detail.innerHTML = `<button class="link back" data-back>All contracts</button><h2>${safe(title(job))}</h2><dl>${facts.map(([a, b]) => `<dt>${a}</dt><dd>${safe(b)}</dd>`).join('')}</dl><a class="link" href="${safe(job.url)}" target="_blank" rel="noopener">View on SAM.gov</a>
    <h3>How you compare</h3><ul class="asks">${asks(job).map((q, at) => `<li><span id="q${at}">${safe(q.ask)}</span><span class="yn" role="group" aria-labelledby="q${at}">${['yes', 'no'].map(say => `<button data-say="${say}" data-q="${safe(q.id)}" aria-pressed="${S.said[q.id] === say}">${say === 'yes' ? 'Yes' : 'No'}</button>`).join('')}</span>${S.said[q.id] === 'no' ? `<small>${q.no}</small>` : q.more && !S.said[q.id] ? `<small>${q.more}</small>` : ''}</li>`).join('')}</ul>
    <div class="foot"><p class="how ${how.kind}" role="status">${how.text}</p><button class="btn" data-tab="price">Plan my price</button></div>`
}
const drawSum = () => {
  const spend = cost(), price = spend / (1 - S.keep / 100)
  $('part').textContent = `${S.keep}%`; $('keep').style.setProperty('--at', `${S.keep / 40 * 100}%`)
  $('sum').innerHTML = `<p class="cost">${usd(price)}</p><div class="bar" style="--cut:${100 - S.keep}fr ${S.keep}fr"${spend ? '' : ' data-empty'}><i></i><i></i></div><dl><dt>Your costs</dt><dd>${usd(spend)}</dd><dt>You keep, before taxes</dt><dd>${usd(price - spend)}</dd></dl>${wrong() ? '<p class="how bad">Use plain dollar amounts, like 2,500.</p>' : spend ? '' : '<p class="soft">Add a cost to see your price.</p>'}<button class="btn" data-tab="writer">Next: the bid</button>`
}
const AFTER = { won: [['Send proof of insurance', 'What to ask your insurer for'], ['Get ready for day one', 'What to do before work starts'], ['Get paid', 'How and when to send your bill']], lost: [['Ask the buyer why', 'What to say when you write to them'], ['See who won', 'And their price, once it is public'], ['Use it next time', 'What to change in your next bid']] }
const drawEnds = how => { for (const one of $('ends').children) one.ariaPressed = one.dataset.end === how; $('after').innerHTML = AFTER[how].map(([a, b]) => `<li><b>${a}</b><span>${b}</span></li>`).join('') }

const tabs = all('[role=tab]')
const draw = () => {
  for (const tab of tabs) { const on = tab.dataset.tab === S.tab; tab.ariaSelected = on; tab.tabIndex = on ? 0 : -1; $(`v_${tab.dataset.tab}`).hidden = !on }
  $('v_finder').classList.toggle('open', S.open); $('told').textContent = ''
  drawJob(); keep()
}
// Tabs and, on a phone, an open contract are steps in the browser's history, so Back works.
const go = (tab, open = false) => { if (tab === S.tab && open === S.open) return; S.tab = tab; S.open = open; history.pushState({ tab, open }, ''); draw(); if (!wide.matches) document.querySelector('.dash').scrollIntoView() }
addEventListener('popstate', event => { S.tab = event.state?.tab ?? 'finder'; S.open = event.state?.open ?? false; draw() })

const again = () => { shown = 40; S.url = ''; drawList(); list.scrollTop = 0; draw() }
trade.addEventListener('change', () => { S.trade = trade.value; again() })
state.addEventListener('change', () => { S.state = state.value; again() })
$('find').addEventListener('input', event => { S.find = event.target.value; again() })
$('start').addEventListener('submit', event => event.preventDefault())
document.querySelector('.tabs').addEventListener('keydown', event => {
  const by = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key]; if (!by) return
  event.preventDefault(); const next = tabs[(tabs.indexOf(event.target.closest('[role=tab]')) + by + tabs.length) % tabs.length]; go(next.dataset.tab); next.focus()
})
addEventListener('click', event => {
  const at = event.target.closest('button'); if (!at) return
  const d = at.dataset
  if (d.tab) { go(d.tab); if (at.role !== 'tab') $(`t-${d.tab}`).focus({ preventScroll: true }); return }
  if (d.job) {
    S.url = d.job; for (const row of all('.row')) row.ariaCurrent = row === at
    if (wide.matches) return draw()
    go('finder', true); detail.querySelector('.back').focus({ preventScroll: true }); return
  }
  if ('back' in d) return history.state?.open ? history.back() : go('finder')
  if ('more' in d) { const from = shown; shown += 40; drawList(); all('.row')[from]?.focus(); return }
  if (d.say) {
    S.said[d.q] = S.said[d.q] === d.say ? '' : d.say; const top = list.scrollTop; drawList(); list.scrollTop = top; draw()
    all('.asks button').find(one => one.dataset.q === d.q && one.dataset.say === d.say)?.focus({ preventScroll: true }); return
  }
  if (d.end) return drawEnds(d.end)
  if ('retry' in d) return begin()
  if (at.id === 'buy') $('told').textContent = "Bid writing isn't open yet, so nothing was charged."
})
addEventListener('input', event => {
  const at = event.target
  if (at.dataset.cost) S.costs[at.dataset.cost] = at.value
  else if (at.id === 'keep') S.keep = +at.value
  else return
  keep(); drawSum()
})

addEventListener('focusout', event => { const key = event.target.dataset?.cost, value = key && amount(event.target.value); if (value) { event.target.value = S.costs[key] = value.toLocaleString('en-US', { maximumFractionDigits: 2 }); keep() } })

const begin = async () => {
  try { await load() } catch { list.innerHTML = '<p class="none">We couldn\'t get the list. Check your connection. <button class="link" data-retry>Try again</button></p>'; return }
  drawList(); draw()
}
trade.value = S.trade; state.value = S.state; $('find').value = S.find; $('keep').value = S.keep
for (const box of all('[data-cost]')) box.value = S.costs[box.dataset.cost]
if (history.state?.tab) ({ tab: S.tab, open: S.open } = history.state); else { S.tab = 'finder'; S.open = false }
drawEnds('won'); drawSum(); draw(); begin()
