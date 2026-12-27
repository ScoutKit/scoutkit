// The free tools: what fits, how you compare, what to charge. Paying comes last, when they want the bid written.
const DAY = 864e5, $ = id => document.getElementById(id)
const app = $('app'), bar = $('bar'), top = $('top'), logo = top.innerHTML, trade = $('trade'), state = $('state')
const safe = text => String(text).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`)
const usd = n => `$${Math.round(n).toLocaleString('en-US')}`
const icon = path => `<svg viewBox="0 0 22 22" aria-hidden="true">${path}</svg>`
const BACK = '<svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M13.5 4.5 7 11l6.5 6.5"/></svg>'
const TICK = icon('<path d="m4 11.500 4.800 4.800L18 6"/>'), TODO = icon('<circle cx="11" cy="11" r="8"/><path d="M11 6.500v5M11 15.200v.1"/>')

const fresh = () => ({ page: '', trade: '', state: '', job: null, q: 0, said: {}, costs: { people: '', supplies: '', other: '' }, keep: 15, shown: 5 })
let S = fresh(), jobs, told = false
try { S = { ...S, ...JSON.parse(sessionStorage.getItem('scoutkit')) } } catch {}
const keep = () => { try { sessionStorage.setItem('scoutkit', JSON.stringify(S)) } catch {} }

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
const date = due => new Date(`${due.slice(0, 10)}T12:00`).toLocaleDateString('en-US', { month: 'long', day: 'numeric' })
const LOW = new Set('a an and at by for from in of on or the to with'.split(' ')), CAPS = new Set('IT HVAC VA US USA USDA FAA USCG NPS BIA BLM FBI DHS CBP ICE IRS GSA NASA NOAA EPA FEMA USGS IDIQ BPA VAMC CBOC HQ UPS II III IV LED AC'.split(' '))
// Agencies often type titles in capitals.
const title = job => /[a-z]/.test(job.title) ? job.title : job.title.replace(/[A-Z][A-Z']*/g, (word, at) => CAPS.has(word) || !/[AEIOUY]/.test(word) ? word : LOW.has(word.toLowerCase()) && at ? word.toLowerCase() : word[0] + word.slice(1).toLowerCase())
const where = job => option(state, job.state || '-')
const NEAR = Object.fromEntries('AL FL GA MS TN,AR LA MO MS OK TN TX,AZ CA CO NM NV UT,CA AZ NV OR,CO AZ KS NE NM OK UT WY,CT MA NY RI,DC MD VA,DE MD NJ PA,FL AL GA,GA AL FL NC SC TN,IA IL MN MO NE SD WI,ID MT NV OR UT WA WY,IL IA IN KY MO WI,IN IL KY MI OH,KS CO MO NE OK,KY IL IN MO OH TN VA WV,LA AR MS TX,MA CT NH NY RI VT,MD DC DE PA VA WV,ME NH,MI IN OH WI,MN IA ND SD WI,MO AR IA IL KS KY NE OK TN,MS AL AR LA TN,MT ID ND SD WY,NC GA SC TN VA,ND MN MT SD,NE CO IA KS MO SD WY,NH MA ME VT,NJ DE NY PA,NM AZ CO OK TX UT,NV AZ CA ID OR UT,NY CT MA NJ PA VT,OH IN KY MI PA WV,OK AR CO KS MO NM TX,OR CA ID NV WA,PA DE MD NJ NY OH WV,RI CT MA,SC GA NC,SD IA MN MT ND NE WY,TN AL AR GA KY MO MS NC VA,TX AR LA NM OK,UT AZ CO ID NM NV WY,VA DC KY MD NC TN WV,VT MA NH NY,WA ID OR,WI IA IL MI MN,WV KY MD OH PA VA,WY CO ID MT NE SD UT'.split(',').map(one => [one.slice(0, 2), one.slice(3)]))

const fits = () => {
  const rank = job => (job.reserved && job.reserved !== 'small business' ? 4 : 0) + (job.state ? 0 : 2) - (NEAR[S.state]?.includes(job.state || '-') ? 2 : 0) + (enough(job) ? 0 : 1)
  // The Defense Department stays out until we can write those bids.
  const open = [...new Map(Object.entries(jobs).filter(([slug]) => !S.trade || slug === S.trade).flatMap(([, found]) => found)
    .filter(job => !job.stage && !job.agency.includes('Defense') && (job.state || job.agency !== 'Department of State') && new Date(job.due) - Date.now() > 3 * DAY).map(job => [job.url, job])).values()]
    .sort((a, b) => rank(a) - rank(b) || new Date(a.due) - new Date(b.due))
  const near = open.filter(job => !S.state || job.state === S.state)
  return { near, list: [...near, ...open.filter(job => !near.includes(job))] }
}
const about = job => [job.agency, where(job) || 'place not listed', `due\u00a0${date(job.due).replaceAll(' ', '\u00a0')}`].filter(Boolean).join(', ')
const why = job => {
  const name = option(trade, S.trade), word = /^(IT|HVAC)/.test(name) ? name : name.toLowerCase(), place = where(job), good = []
  if (S.trade) good.push(`It's <mark>${safe(word)}</mark> work`)
  if (S.state && job.state === S.state) good.push(good.length ? `in <mark>${safe(place)}</mark>` : `It's in <mark>${safe(place)}</mark>`)
  const text = good.length ? `${good.join(' ')}. ` : ''
  return text + (job.reserved === 'small business' ? 'Only small firms can bid.' : job.reserved ? `Only ${safe(job.reserved)} can bid.` : 'Firms of any size can bid.')
}

// What the listing asks for, turned into questions only they can answer.
const GROUP = { 'service-disabled veterans': 'owned by a service-disabled veteran', veterans: 'owned by a veteran', '8(a) firms': 'in the 8(a) program', 'HUBZone firms': 'HUBZone certified', 'women-owned firms': 'certified as woman-owned', 'Native-owned firms': 'Native-owned' }
const asks = job => [
  job.reserved === 'small business' && { id: 'size', ask: 'Is your firm small?', more: 'Most are. The limit depends on the kind of work, and the listing gives it.', name: 'A small firm', no: "Only small firms can bid on this one." },
  job.reserved && job.reserved !== 'small business' && { id: job.reserved, ask: `Is your firm ${GROUP[job.reserved]}?`, more: 'Only those firms can bid on this one.', name: `A firm ${GROUP[job.reserved]}`, no: 'Only those firms can bid on this one.' },
  { id: 'sam', ask: 'Are you signed up on SAM.gov?', more: "It's the government's free sign-up for firms that want to bid.", name: 'Signed up on SAM.gov' },
  job.state && job.state !== S.state && { id: `at-${job.state}`, ask: `Can you do the work in ${where(job)}?`, more: "That's where the listing says the work is.", name: `Able to work in ${where(job)}`, no: `The work is in ${where(job)}.` },
  !job.state && { id: `at-${job.url}`, ask: 'Can you work where this job is?', more: `The short listing doesn't say where. <a class="link" href="${safe(job.url)}" target="_blank" rel="noopener">Look on SAM.gov</a>`, name: 'Able to work there', no: "The short listing doesn't say where the work is. SAM.gov does." },
  { id: 'past', ask: 'Have you done work like this before?', more: 'Work for private customers counts too.', name: 'Work like this before' },
].filter(Boolean)

const compare = job => {
  const list = asks(job).map(q => {
    const said = S.said[q.id]
    if (said === 'yes') return { ok: true, name: q.name, text: 'You have this.' }
    if (q.id === 'sam') return { name: q.name, stop: said === 'no' && !enough(job), text: enough(job) ? "Do this first. It's free and takes at least 10 business days." : 'Signing up takes at least 10 business days, and this one is due sooner.' }
    if (q.id === 'past') return { name: q.name, text: 'Some buyers ask for past work. We look for that before writing.' }
    return { name: q.name, stop: said === 'no', text: said === 'no' ? q.no : `Check this first. ${q.no}` }
  })
  if (S.state && job.state === S.state) list.push({ ok: true, name: `Work in ${where(job)}`, text: "That's where you work." })
  const stop = list.some(one => one.stop), open = list.filter(one => !one.ok).length
  return { list: list.sort((a, b) => !!a.ok - !!b.ok), stop, head: stop ? "We'd skip this one." : open ? `${open === 1 ? 'One thing' : `${['', '', 'Two', 'Three', 'Four'][open]} things`} to sort out first.` : 'This looks like a good fit.' }
}

const amount = value => { const text = String(value).replace(/[$,\s]/g, ''); return text === '' ? 0 : /^\d+\.?\d*$|^\.\d+$/.test(text) && +text <= 1e8 ? +text : NaN }
const wrong = () => Object.values(S.costs).some(value => isNaN(amount(value)))
const cost = () => wrong() ? 0 : Object.values(S.costs).reduce((sum, value) => sum + amount(value), 0)
const price = () => cost() / (1 - S.keep / 100)
const h1 = text => `<h1 tabindex="-1">${text}</h1>`
const button = (text, go, quiet) => `<button class="btn ${quiet ? 'quiet' : ''}" data-go="${go}">${text}</button>`
const sum = () => wrong() ? '<span class="soft">Use plain dollar amounts, like 2,500.</span>' : cost() ? `<b>${usd(price())}</b><span>You keep <mark>${usd(price() - cost())}</mark> before taxes.</span>` : '<span class="soft">Add a cost to see your price.</span>'

const PAGES = {
  fits: () => {
    const { near, list } = fits(), [best, ...rest] = list, spot = option(state, S.state)
    if (!best) return [h1('Nothing open for that today.') + '<p class="lead">New ones come out every work day.</p>', button('Try something else', 'home')]
    const row = job => `<li><button data-job="${safe(job.url)}"><b>${safe(title(job))}</b><span class="soft small">${safe(about(job))}</span></button></li>`
    return [`${h1(near.length ? "We'd start with this one." : `Nothing listed in ${safe(spot)} today.`)}${near.length ? '' : '<p class="lead">This one is somewhere else.</p>'}
      <button class="first" data-job="${safe(best.url)}"><b>${safe(title(best))}</b><span class="soft">${safe(about(best))}</span><span class="why">${why(best)}</span></button>
      ${rest.length ? `<h2>${near.length > 1 ? 'More to look at' : 'In other places'}</h2><ul class="rows">${rest.slice(0, S.shown).map(row).join('')}</ul>${rest.length > S.shown ? '<button class="link" data-more>Show five more</button>' : ''}` : ''}`]
  },
  compare: () => {
    const list = asks(S.job), q = list[S.q]
    if (q) return [`${h1(q.ask)}<p class="lead">${q.more}</p><div class="three">${[['yes', 'Yes'], ['no', q.id === 'sam' ? 'Not yet' : 'No'], ['unsure', 'Not sure']].map(([key, text]) => `<button class="btn quiet" data-say="${key}" aria-pressed="${S.said[q.id] === key}">${text}</button>`).join('')}</div>`]
    const { list: found, stop, head } = compare(S.job)
    return [`${h1(head)}<p class="lead">Here is how you compare to what they ask for.</p><ul class="side">${found.map(one => `<li class="${one.ok ? '' : 'do'}">${one.ok ? TICK : TODO}<div><b>${safe(one.name)}</b><span class="soft">${safe(one.text)}</span></div></li>`).join('')}</ul>
      <p class="soft small">This is from the short listing. We read every page before writing your bid.</p><p><a class="link" href="${safe(S.job.url)}" target="_blank" rel="noopener">See it on SAM.gov</a></p>`,
    stop ? button('Pick another one', 'fits') + button('Plan a price anyway', 'price', 1) : button('Plan my price', 'price')]
  },
  price: () => [`${h1('What should you charge?')}<p class="lead">Add what the whole job would cost you. A guess is fine.</p>
    <div class="costs">${[['people', 'Pay for people'], ['supplies', 'Supplies'], ['other', 'Everything else']].map(([key, text]) => `<label>${text}<span class="cash"><input inputmode="decimal" autocomplete="off" data-cost="${key}" value="${safe(S.costs[key])}"></span></label>`).join('')}</div>
    <label class="keep">How much of the price you keep: <span id="part">${S.keep}%</span><input type="range" id="keep" min="0" max="40" value="${S.keep}" style="--at:${S.keep / 40 * 100}%"></label><div class="sum" id="sum" aria-live="polite">${sum()}</div>`, S.job ? button('Next', 'write') : button('Find a contract', 'home')],
  write: () => [`${h1('Ready to have your bid written?')}<p class="lead">${safe(title(S.job))}${cost() ? `, at <mark>${usd(price())}</mark>` : ''}</p>
    <ul class="side">${[['The whole bid', 'In Word and PDF, ready for you to read and sign.'], ['The main government forms', 'Filled in with your details.'], ['A final check', 'We look for missing forms, prices and signatures before you send.'], ['Help after the result', 'Learn why you won or lost, and use it next time.']].map(([a, b]) => `<li>${TICK}<div><b>${a}</b><span class="soft">${b}</span></div></li>`).join('')}</ul>
    <p class="mid">$99 once, for this contract. No subscription.</p>${told ? '<p class="told mid" role="status">Bid writing isn\'t open yet, so nothing was charged.</p>' : ''}`, button('Write my bid', 'pay')],
}
const STEP = { fits: 1, compare: 2, price: 3, write: 4 }

const draw = (move = true) => {
  if (S.page && !['fits', 'price'].includes(S.page) && !S.job) S.page = 'fits'
  const on = !!S.page
  $('home').hidden = on; app.hidden = !on; document.body.classList.toggle('in', on)
  if (!on) { top.innerHTML = logo; bar.hidden = true; trade.value = S.trade; state.value = S.state; return }
  const [html, buttons] = PAGES[S.page](), n = STEP[S.page]
  top.innerHTML = `<button class="back" data-back aria-label="Back">${BACK}</button><span class="for">${S.page === 'fits' ? safe([option(trade, S.trade), option(state, S.state)].join(', ')) : S.job ? safe(title(S.job)) : 'Price planner'}</span><span class="steps" role="img" aria-label="Step ${n} of 4">${[1, 2, 3, 4].map(i => `<i class="${i <= n ? 'on' : ''}"></i>`).join('')}</span>`
  app.innerHTML = html; bar.innerHTML = buttons ?? ''; bar.hidden = !buttons
  app.classList.remove('go')
  if (move) { void app.offsetWidth; app.classList.add('go'); scrollTo(0, 0); app.querySelector('h1').focus({ preventScroll: true }) }
}
// Each page is a step in the browser's history, so Back works everywhere and keeps what they typed.
const go = (page, q = 0) => { S.page = page; S.q = q; told = false; keep(); history.pushState({ page, q, job: S.job }, ''); draw() }
addEventListener('popstate', event => { const at = event.state; S.page = at?.page ?? ''; S.q = at?.q ?? 0; S.job = at?.job ?? S.job; told = false; keep(); draw(); if (!S.page) scrollTo(0, 0) })

const open = async () => {
  try { await load() } catch { S.page = 'fits'; $('home').hidden = true; app.hidden = false; app.innerHTML = `${h1("We couldn't get the list.")}<p class="lead">Check your connection and try again.</p>`; bar.innerHTML = button('Try again', 'retry') + button('Go back', 'home', 1); bar.hidden = false; return false }
  return true
}
$('start').addEventListener('submit', async event => {
  event.preventDefault(); S.trade = trade.value; S.state = state.value; S.shown = 5
  if (await open()) go('fits')
})
addEventListener('click', async event => {
  const at = event.target.closest('button'); if (!at) return
  const d = at.dataset
  if (d.tab) return show(d.tab, at.role !== 'tab')
  if (d.says) { at.ariaChecked = at.ariaChecked !== 'true'; S.said[d.says === 'small' ? 'size' : d.says] = at.ariaChecked === 'true' ? 'yes' : 'no'; keep(); return judge() }
  if (d.end) { for (const one of at.parentNode.children) one.ariaPressed = one === at; $('after').innerHTML = AFTER[d.end].map(text => `<li>${text}</li>`).join(''); return }
  if (at.id === 'sign') { const on = $('sign-is').className === 'no'; $('sign-is').className = on ? 'ok' : 'no'; $('sign-is').innerHTML = on ? `${document.querySelector('#v-check .ok svg').outerHTML}Ready` : 'Missing'; $('ready').textContent = on ? 'Ready to send.' : 'One thing to fix.'; at.textContent = on ? 'Start over' : 'Add the signature'; return }
  if ('back' in d) return history.back()
  if ('more' in d) { const from = S.shown; S.shown += 5; keep(); draw(false); app.querySelectorAll('.rows button')[from]?.focus(); return }
  if (d.job) { S.job = fits().list.find(job => job.url === d.job); return go('compare') }
  if (d.say) { S.said[asks(S.job)[S.q].id] = d.say; return go('compare', S.q + 1) }
  if (d.go === 'retry') { if (await open()) go('fits'); return }
  if (d.go === 'pay') { told = true; draw(false); app.querySelector('.told').scrollIntoView({ block: 'center' }); return }
  if (d.go === 'home') return go('')
  if (d.go === 'write' && !cost()) { app.querySelector('[data-cost]').focus(); $('sum').scrollIntoView({ block: 'center' }); return }
  if (d.go) { if (d.go === 'price' && !S.page) S.job = null; go(d.go) }
})
// The tools you can try on the home page.
const AFTER = { won: ['Send proof of insurance', 'Know what to do before day one', 'Set up how you get paid'], lost: ['Ask the buyer why', 'Look up who won, and their price', 'Use it on your next bid'] }
const judge = () => { const open = document.querySelectorAll('#says [aria-checked=false]').length; $('verdict').textContent = open ? `${['', 'One thing', 'Two things', 'Three things'][open]} to sort out first.` : 'You look ready to bid.' }
const plan = () => { const cost = amount($('p-cost').value) || 0, keep = +$('p-keep').value, price = cost / (1 - keep / 100); $('p-is').textContent = `${usd(price - cost)}, or ${keep}%`; $('p-keep').style.setProperty('--at', `${keep / 40 * 100}%`); $('p-split').style.setProperty('--cut', `${100 - keep}fr ${keep}fr`); $('p-price').textContent = usd(price) }
$('p-cost').addEventListener('blur', event => { event.target.value = Math.round(amount(event.target.value) || 0).toLocaleString('en-US'); plan() })
for (const id of ['p-cost', 'p-keep']) $(id).addEventListener('input', plan)
const tabs = [...document.querySelectorAll('[role=tab]')]
const show = (name, move) => { for (const tab of tabs) { const on = tab.dataset.tab === name; tab.ariaSelected = on; tab.tabIndex = on ? 0 : -1; $(`v-${tab.dataset.tab}`).classList.toggle('on', on); if (on && move) tab.focus() } }
document.querySelector('.tabs').addEventListener('keydown', event => { const by = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key]; if (!by) return; event.preventDefault(); show(tabs[(tabs.indexOf(event.target.closest('[role=tab]')) + by + tabs.length) % tabs.length].dataset.tab, true) })
addEventListener('input', plan)
// The highlighter runs once, when the contract comes into view.
const law = $('law')
if (!matchMedia('(prefers-reduced-motion: reduce)').matches) { law.classList.add('wait'); new IntersectionObserver((seen, watch) => { if (seen.some(one => one.isIntersecting)) { law.classList.remove('wait'); watch.disconnect() } }, { threshold: .45 }).observe(law) }
addEventListener('input', event => {
  const at = event.target
  if (at.dataset.cost) S.costs[at.dataset.cost] = at.value
  else if (at.id === 'keep') { S.keep = +at.value; $('part').textContent = `${S.keep}%`; at.style.setProperty('--at', `${S.keep / 40 * 100}%`) }
  else return
  keep(); $('sum').innerHTML = sum()
})
// After a reload, carry on from the same page.
if (history.state?.page && await open()) { S.page = history.state.page; S.q = history.state.q; S.job = history.state.job ?? S.job; draw() } else { S.page = ''; draw() }
