const $ = selector => document.querySelector(selector)
const narrow = matchMedia('(max-width:650px)')
const reduced = matchMedia('(prefers-reduced-motion:reduce)')
const panels = [...document.querySelectorAll('[data-art]')]
const log = $('[data-art=about]')
const statsPanel = $('[data-art=stats]')
let events, liveStats = null, observer

function applyLiveStats(panel) {
  if (!liveStats) return
  const svg = panel.querySelector('svg')
  if (!svg) return
  const valueTexts = [...svg.querySelectorAll('text[font-size="24"]')]
  if (valueTexts.length !== 4) return
  const tools = parseInt(valueTexts[2].textContent, 10) || 0
  const activeDays = parseInt(valueTexts[3].textContent, 10) || 0
  const values = [liveStats.repos, liveStats.stars, tools, activeDays]
  const maxVal = Math.max(...values, 1)
  const centers = narrow.matches ? [60, 180, 300, 420] : [120, 360, 600, 840]
  svg.querySelectorAll('rect.a').forEach(rect => rect.remove())
  const ns = 'http://www.w3.org/2000/svg'
  values.forEach((val, colIdx) => {
    const bars = Math.max(1, Math.min(12, Math.round(12 * Math.log1p(val) / Math.log1p(maxVal))))
    const cx = centers[colIdx]
    const textEl = valueTexts[colIdx]
    textEl.textContent = String(val)
    textEl.setAttribute('y', String(185 - (bars - 1) * 7 - 13))
    let anchor = textEl
    for (let i = 0; i < bars; i++) {
      const rect = document.createElementNS(ns, 'rect')
      rect.setAttribute('x', String(cx - 29))
      rect.setAttribute('y', String(185 - i * 7))
      rect.setAttribute('width', '58')
      rect.setAttribute('height', '6')
      rect.setAttribute('rx', '1.4')
      rect.setAttribute('fill', `rgb(${140 + i * 9},${12 + i * 4},${25 + i * 3})`)
      rect.setAttribute('style', `--t:${colIdx * 170 + i * 75}ms`)
      rect.setAttribute('class', 'a')
      anchor.after(rect)
      anchor = rect
    }
  })
  panel.setAttribute('aria-label', `${liveStats.repos} public non-fork repositories, ${liveStats.stars} stars, ${tools} tools, ${activeDays} active days.`)
}

function draw(panel) {
  // Only bundled SVG markup is inserted. GitHub responses are assigned as text.
  panel.innerHTML = assets[panel.dataset.art + (narrow.matches ? '-small' : '')]
  if (panel === statsPanel) {
    applyLiveStats(panel)
    return
  }
  if (panel !== log || !events) return
  panel.querySelectorAll('.push').forEach((link, i) => {
    const event = events[i]
    if (!event) { link.remove(); return }
    const [sha, repo, branch, date] = link.querySelectorAll('text')
    sha.textContent = event.payload.head.slice(0, 7)
    repo.textContent = event.repo.name.split('/')[1].slice(0, 29)
    branch.textContent = '↳ ' + event.payload.ref.replace('refs/heads/', '').slice(0, 20)
    date.textContent = event.created_at.slice(0, 10)
    link.setAttribute('href', 'https://github.com/' + event.repo.name + '/commit/' + event.payload.head)
  })
}
function replay() {
  observer?.disconnect()
  observer = new IntersectionObserver(entries => {
    for (const e of entries) {
      if (!e.isIntersecting) continue
      observer.unobserve(e.target)
      if (e.target.id === 'stack') renderStack()
      else draw(e.target)
    }
  }, {threshold: .06})
  for (const panel of [...panels, $('#stack')]) observer.observe(panel)
}
async function refresh() {
  if ($('#refresh').disabled) return
  $('#refresh').disabled = true
  $('#status').textContent = 'Checking GitHub…'
  try {
    async function github(path) {
      const response = await fetch('https://api.github.com' + path,
        {cache:'no-cache', signal:AbortSignal.timeout(10000)})
      if (response.status === 409 && path.includes('/commits?')) return []
      if (!response.ok) throw Error('GitHub request failed')
      return response.json()
    }
    const repos = []
    for (let page = 1; page <= 10; page++) {
      const batch = await github('/users/KriegSata/repos?type=owner&sort=pushed&per_page=100&page=' + page)
      repos.push(...batch)
      if (batch.length < 100) break
    }
    liveStats = {
      repos: repos.filter(repo => !repo.fork).length,
      stars: repos.reduce((sum, repo) => sum + (repo.stargazers_count || 0), 0)
    }
    if (statsPanel) draw(statsPanel)
    const recent = repos.filter(repo => !repo.fork && repo.name.toLowerCase() !== 'kriegsata').slice(0,4)
    const rows = (await Promise.all(recent.map(async repo =>
      (await github('/repos/' + repo.full_name + '/commits?per_page=6')).map(commit => ({
        repo: {name: repo.full_name},
        payload: {head: commit.sha, ref: repo.default_branch},
        created_at: commit.commit.committer.date
      }))
    ))).flat()
    if (!rows.length) throw Error()
    events = rows.sort((a,b) => b.created_at.localeCompare(a.created_at))
    draw(log)
    $('#status').textContent = 'Checked ' + new Date().toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'})
  } catch {
    $('#status').textContent = 'Offline or limited · cached'
  } finally {
    $('#refresh').disabled = false
  }
}

const categories = ['All','Languages','Cloud & Platforms','Database','Frameworks & Libraries','DevTools & DevOps']
const names = groups.flat()
const catalog = new Map(names.map((n,i) => [n,icons[i]]))
const pageSize = 18
const grid = $('#grid'), filter = $('#filter'), options = $('#options')
let selected = 0, page = 0, expanded = false
function menu(open) {
  options.hidden = !open
  filter.setAttribute('aria-expanded', String(open))
}
function renderStack() {
  const items = selected ? groups[selected-1] : names
  const start = expanded ? 0 : page * pageSize
  const visible = expanded ? items : items.slice(start, start+pageSize)
  $('#count').textContent = (selected ? categories[selected] : 'ls ~/stack') + ' · ' + items.length
  grid.replaceChildren()
  visible.forEach((name, i) => {
    const item = document.createElement('div'), image = new Image()
    image.src = catalog.get(name)
    image.alt = ''
    item.append(image, name)
    grid.append(item)
    if (!reduced.matches) item.animate(
      [{opacity:0, transform:'translateY(9px)'},{opacity:1,transform:'none'}],
      {duration:330,delay:Math.min(i,24)*25,fill:'backwards'})
  })
  Array.from(options.children).forEach((b,n)=>b.setAttribute('aria-pressed',String(n===selected)))
  $('#pager').hidden = items.length <= pageSize
  $('#range').textContent = (start+1) + '–' + (start+visible.length) + ' / ' + items.length
  $('#prev').disabled = !page || expanded
  $('#next').disabled = expanded || start + pageSize >= items.length
  $('#all').textContent = expanded ? 'Collapse' : 'Show all'
}
categories.forEach((category,i) => {
  const button = document.createElement('button'), count = document.createElement('span')
  count.textContent = i ? groups[i-1].length : names.length
  button.append(category, count)
  button.onclick = () => {
    selected = i; page = 0; expanded = false
    renderStack()
    menu(false)
    filter.focus({preventScroll:true})
  }
  options.append(button)
})
filter.onclick = () => menu(options.hidden)
document.addEventListener('click',e => {if (!options.contains(e.target) && !filter.contains(e.target)) menu(false)})
document.addEventListener('keydown',e => {if (e.key==='Escape' && !options.hidden) {menu(false);filter.focus()}})
$('#all').onclick = () => {
  page = 0
  expanded = !expanded
  renderStack()
  $('#stack').scrollIntoView({block:'start'})
}
for (const [selector,delta] of [['#prev',-1],['#next',1]]) {
  $(selector).onclick=()=>{
    page += delta
    renderStack()
    if (narrow.matches) $('#stack').scrollIntoView({block:'start'})
  }
}
for (const [repo,lang,desc] of projects) {
  const name = repo.includes('/') ? repo.split('/')[1] : repo
  const full = repo.includes('/') ? repo : 'KriegSata/' + repo
  const a = document.createElement('a'), img = new Image()
  a.href = 'https://github.com/' + full
  img.src = 'assets/' + name + '-small.svg'
  img.alt = name + ' · ' + lang + ' — ' + desc
  a.append(img)
  $('#repos').append(a)
}
$('#theme').onclick = () => {
  const light = document.body.classList.toggle('light')
  $('#theme').setAttribute('aria-pressed', String(light))
  $('#theme').textContent = light ? '☾' : '☼'
}
$('#replay').onclick = () => { window.scrollTo(0,0); replay() }
$('#refresh').onclick = refresh
narrow.onchange = () => panels.forEach(draw)
panels.forEach(draw)
renderStack()
refresh()
setInterval(()=>{if(!document.hidden)refresh()},300000)
