const $ = id => document.getElementById(id)
const labels = {profiles:'Профили', athletes:'Спортсмены', olympiads:'Олимпиады'}
const reasons = {username:'одинаковый ник', full_name:'одинаковое имя', identical_avatar:'идентичные файлы аватаров', mention:'упоминание в описании'}
Object.assign(reasons,{identical_pixels:'одинаковые пиксели',same_bio:'совпадают описания'})
let mode = 'username', current, page, version = 0
function add(parent, tag, text) {
  const item = document.createElement(tag)
  item.textContent = text
  parent.append(item)
  return item
}
function link(parent, title, url) {
  const valid = /^https?:\/\//i.test(url)
  const el = add(parent, valid ? 'a' : 'b', title)
  if (valid) Object.assign(el, {href:url, target:'_blank', rel:'noopener noreferrer'})
}
async function api(path, body) {
  const res = await fetch('/'+path, body ? {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)} : {})
  const data = await res.json()
  if (!res.ok) throw Error(typeof data.detail === 'string' ? data.detail : 'Проверьте формат запроса.')
  return data
}
function hint() {
  $('hint').textContent = $('source').value === 'web' ? 'Ник будет отправлен на площадки Sherlock. Проверка может занять несколько минут.' : 'Поиск в CSV из папки private. Данные остаются на компьютере.'
}
function switchMode(next) {
  mode = next
  for (const id of ['username','name']) {
    $(id).classList.toggle('active', id === mode)
    $(id).setAttribute('aria-pressed', id === mode)
  }
  const name = mode === 'name'
  $('source').options[0].disabled = name
  $('source').value = name ? 'all' : 'web'
  $('query').placeholder = name ? 'Введите имя или ФИО' : 'Введите ник, например @northbyte'
  $('query').value = ''
  hint()
  preview()
}
const title = n => n.site || labels[n.source] || n.id
function draw() {
  const {edges, query} = current
  const nodes = selected()
  $('pages').replaceChildren()
  $('facts').replaceChildren()
  $('cards').replaceChildren()
  if (!nodes.length) {
    $('verdict').textContent='Нет выбранных записей'
    add($('facts'),'p','Выберите записи ниже, чтобы восстановить граф.')
    return
  }
  const size = innerWidth < 480 ? 2 : 3
  const group = nodes.slice(page*size,page*size+size)
  $('root').textContent = (query.mode === 'name' ? '' : '@') + query.value.replace(/^@/,'')
  $('pages').replaceChildren()
  if (nodes.length > size) {
    const max = Math.ceil(nodes.length/size)
    const move = delta => {page = (page + delta + max)%max; draw()}
    add($('pages'),'button','←').onclick = () => move(-1)
    add($('pages'),'span',(page+1)+' / '+max)
    add($('pages'),'button','→').onclick = () => move(1)
  }
  const cards = $('cards')
  cards.replaceChildren()
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg')
  svg.setAttribute('viewBox','0 0 100 100')
  svg.setAttribute('preserveAspectRatio','none')
  cards.append(svg)
  group.forEach((n,i) => {
    const x = (i+.5)*100/group.length
    svg.innerHTML += '<path d="M50 0 L'+x+' 48" stroke="#53dba0" vector-effect="non-scaling-stroke" stroke-width="2"/><path d="M'+x+' 52 L50 100" stroke="#919eb2" stroke-dasharray="6 5" vector-effect="non-scaling-stroke" stroke-width="2"/>'
    const card = add(cards,'button','')
    card.onclick = () => {
      $('list').parentElement.open = true
      $('find').value=''
      filterRows()
      const row = $('list').children[current.nodes.indexOf(n)]
      row.scrollIntoView({block:'center'})
      row.animate([{background:'#215b47'},{background:'transparent'}],1400)
    }
    card.className = 'card'
    add(card,'b',title(n))
    add(card,'span',n.online ? 'Ответ Sherlock' : n.username ? '@'+n.username.replace(/^@/,'') : n.name)
  })
  $('verdict').textContent = nodes.length > 1 ? 'Общий владелец не установлен' : 'Одна запись'
  $('facts').replaceChildren()
  add($('facts'),'p',query.mode === 'name' ? 'В каждой записи найдены все слова запроса. Среди результатов могут быть тёзки.' : 'Совпадение ника не доказывает, что аккаунты принадлежат одному человеку. Ответы сайтов могут быть ошибочными.')
  if(nodes.some(n=>n.online)) add($('facts'),'p','Sherlock проверяет доступность страницы. Заголовки, описания и превью могут быть общими для всего сайта.')
  const duplicates=add($('facts'),'div','')
  duplicates.id='repeated'
  drawDuplicates(group)
  const visible = new Map(group.map(n=>[n.id,title(n)]))
  const names = new Map(nodes.map(n=>[n.id,title(n)]))
  const extra = []
  for (const e of edges) {
    if(!names.has(e.from)||!names.has(e.to)) continue
    if (visible.has(e.from) && visible.has(e.to)) add($('facts'),'p',visible.get(e.from)+' ↔ '+visible.get(e.to)+' — '+e.reasons.map(r=>reasons[r.split(':')[0]]).join(', '))
    else if (visible.has(e.from) || visible.has(e.to)) extra.push(e)
  }
  if (extra.length) {
    const more = add($('facts'),'details','')
    add(more,'summary','Связи с другими страницами · '+extra.length)
    for (const e of extra) add(more,'p',names.get(e.from)+' ↔ '+names.get(e.to)+' — '+e.reasons.map(r=>reasons[r.split(':')[0]]).join(', '))
  }
}
function drawDuplicates(group){
  const box=$('repeated')
  if(!box) return
  box.replaceChildren()
  for(const item of current.review?.duplicates||[]){
    if(!group.some(n=>item.ids.includes(n.id))) continue
    const linked=selected().filter(n=>item.ids.includes(n.id))
    const label=item.kind==='image_ref'?'Общий URL превью':'Одинаковое описание'
    const names=linked.slice(0,6).map(n=>title(n)+' ['+n.id+']')
    add(box,'p',label+' — '+names.join(', ')+(linked.length>6?' и ещё '+(linked.length-6):''))
  }
}
async function load(query, web=false) {
  const token = ++version
  $('report').hidden = true
  $('status').textContent = web ? 'Проверяем площадки Sherlock…' : 'Читаем записи…'
  $('run').disabled = web
  try {
    const local = await api('records',query)
    if(token!==version) return
    let online=null, issue=''
    if(web){
      try {online=await api('search',{username:query.value})}
      catch(error){
        if(!local.nodes.length) throw error
        issue='Доступны только локальные записи. '+error.message
      }
    }
    if (token !== version) return
    const nodes = local.nodes.concat((online?.matches || []).map((n,i)=>({...n,online:true,id:'web'+i})))
    current = {...local,nodes,query,matches:online?.matches||[],exclude:new Set()}
    page = 0
    $('status').textContent = nodes.length ? issue : !web && !local.loaded.length ? 'Нет выбранных баз. Добавьте profiles.csv, athletes.csv или olympiads.csv в private/.' : 'Совпадений нет.'
    $('report').hidden = false
    $('badge').textContent = (query.demo ? 'ДЕМО · ' : '') + 'Записей ' + nodes.length
    $('list').replaceChildren()
    for (const n of nodes) {
      const row = add($('list'),'div','')
      const check = add(row,'input','')
      check.type='checkbox'
      check.checked=true
      check.setAttribute('aria-label','Включить в отчёт '+title(n)+' '+n.id)
      check.onchange=()=>{
        if(check.checked) current.exclude.delete(n.id)
        else current.exclude.add(n.id)
        refresh()
      }
      link(row,title(n),n.url)
      add(row,'span','  '+[n.name,n.username,n.id].filter(Boolean).join(' · '))
      if(n.description) add(row,'p',n.description)
      if(n.warning) add(row,'p',n.warning)
    }
    $('sources').textContent = 'Базы — '+(local.loaded.map(k=>labels[k]).join(', ') || 'нет')
    if (online) for (const [key,values] of [['Проверены',online.checked],['Ошибки',online.errors.map(e=>e.site)],['Пропущены',online.skipped]]) add($('sources'),'p',key+' ('+values.length+') — '+values.join(', '))
    for(const el of document.querySelectorAll('.canvas,article,#selection,#ai,#exports')) el.hidden = !nodes.length
    $('find').value=''
    if(nodes.length) {filterRows(); refresh()}
    else $('pages').replaceChildren()
  } catch(e) {if(token===version) $('status').textContent = e.message}
  finally {if(token===version) $('run').disabled = false}
}
function preview(){load({mode,value:mode==='name'?'Алексей Примеров':'northbyte',demo:true})}
$('username').onclick=()=>switchMode('username')
$('name').onclick=()=>switchMode('name')
$('source').onchange=hint
$('example').onclick=preview
$('search').onsubmit=e=>{
  e.preventDefault()
  const value=$('query').value.trim()
  if(!value) return
  const web=$('source').value==='web'
  load({mode,value,source:web?'all':$('source').value},web)
}
$('models').onclick=async()=>{
  $('model').replaceChildren()
  $('ask').hidden=true
  $('modelStatus').textContent='Проверяем локальную Ollama…'
  try {
    const data=await api('models')
    for(const model of data.models) add($('model'),'option',model).value=model
    $('ask').hidden=!data.models.length
    $('modelStatus').textContent=data.models.length?'Доступно моделей — '+data.models.length:'Локальные модели не найдены.'
  } catch(error){$('modelStatus').textContent=error.message}
}
$('ai').ontoggle=()=>{if($('ai').open) $('models').click()}
$('ask').onsubmit=async e=>{
  e.preventDefault()
  const token=++analysisId
  const session=current
  current.answer=''
  $('answer').textContent='Анализируем…'
  try {
    const data=await api('analysis',{...payload(),model:$('model').value,question:$('question').value})
    if(session===current && token===analysisId) {
      current.answer=data.answer
      $('answer').textContent=data.answer
    }
  } catch(error){if(session===current && token===analysisId) $('answer').textContent=error.message}
}
$('sites').onclick=async()=>{
  document.querySelector('dialog').showModal()
  try {
    const data=await api('sites')
    $('filter').oninput=()=>{
      $('directory').replaceChildren()
      for(const n of data.sites) if(n.site.toLowerCase().includes($('filter').value.toLowerCase())) link($('directory'),n.site,n.url)
    }
    $('filter').oninput()
  } catch(e){$('directory').textContent=e.message}
}
hint()
matchMedia('(max-width:479px)').onchange=()=>{
  if(current?.nodes.length){page=0; draw()}
}
preview()
let analysisId=0, reviewId=0
function payload(){
  return {...current.query,revision:current.revision,matches:current.matches,exclude:[...current.exclude]}
}
function selected(){
  return current.nodes.filter(n=>!current.exclude.has(n.id))
}
$('edit').onclick=()=>{
  $('selection').open=true
  $('selection').scrollIntoView({block:'start'})
}
function filterRows(){
  const term=$('find').value.trim().toLowerCase()
  let count=0
  for(const row of $('list').children){
    row.hidden=!row.textContent.toLowerCase().includes(term)
    if(!row.hidden) count++
  }
  $('count').textContent='Показано '+count+' из '+current.nodes.length+' · выбрано '+selected().length
}
$('find').oninput=filterRows
for(const action of ['all','none','bios','shown']){
  $(action).onclick=()=>{
    current.exclude.clear()
    current.nodes.forEach((n,i)=>{
      const row=$('list').children[i]
      const keep=action==='all'||(action==='bios'&&!!n.description?.trim())||(action==='shown'&&!row.hidden)
      row.querySelector('input').checked=keep
      if(!keep) current.exclude.add(n.id)
    })
    refresh()
  }
}
async function refresh(){
  page=0
  current.review=null
  draw()
  filterRows()
  const ticket=++reviewId
  const session=current
  analysisId++
  current.answer=''
  const nodes=selected()
  const output=$('summary')
  output.replaceChildren()
  $('download').disabled=true
  $('ai').hidden=nodes.length===0 || nodes.length>20
  $('answer').textContent='Модель получит выбранные записи и их описания. Используйте локальную модель Ollama.'
  if(!nodes.length){
    add(output,'p','Выберите хотя бы одну запись для анализа.')
    return
  }
  add(output,'p','Сопоставляем источники…')
  try {
    const review=await api('review',payload())
    if(ticket!==reviewId || session!==current) return
    output.replaceChildren()
    const stats=add(output,'div','')
    stats.className='stats'
    for(const [label,value] of [['Выбрано',nodes.length+' / '+current.nodes.length],['С описанием',review.descriptions],['Пар с одним фото',review.photo_pairs]]){
      const cell=add(stats,'div','')
      add(cell,'b',value)
      add(cell,'small',label)
    }
    const byId=new Map(nodes.map(n=>[n.id,n]))
    add(output,'h3','Что упоминается в описаниях')
    if(!Object.keys(review.topics).length) add(output,'p','По словарю тем совпадений нет. Проверьте исходные тексты.')
    for(const [topic,hits] of Object.entries(review.topics)){
      const line=add(output,'p','')
      add(line,'strong',topic+' · ')
      add(line,'span',hits.map(h=>title(byId.get(h.id))+' ['+h.id+'] «'+h.word+'»').join(', '))
    }
    add(output,'small','Темы определены по словам. Они не подтверждают профессию или интересы человека.')
    if(review.phrases.length){
      add(output,'h3','Повторяющиеся фразы')
      for(const phrase of review.phrases) add(output,'p','«'+phrase.text+'» — '+phrase.ids.join(', '))
      add(output,'small','Фразы приведены к нижнему регистру. Среди них могут быть шаблоны сайта.')
    }
    for(const duplicate of review.duplicates){
      const label=duplicate.kind==='image_ref'?'Одинаковая ссылка на превью (возможно, логотип сайта)':'Повторяется текст описания'
      add(output,'p',label+' — '+duplicate.ids.map(id=>title(byId.get(id))+' ['+id+']').join(', '))
    }
    const pairs=current.edges.filter(e=>byId.has(e.from)&&byId.has(e.to)&&e.reasons.some(r=>r.startsWith('identical_')||r.startsWith('mention:')))
    if(pairs.length){
      add(output,'h3','Совпадения между записями')
      for(const edge of pairs.slice(0,30)){
        add(output,'p',edge.from+' ↔ '+edge.to+' — '+edge.reasons.map(r=>reasons[r.split(':')[0]]).join(', '))
      }
      if(pairs.length>30) add(output,'p','Показано 30 из '+pairs.length+' пар.')
    }
    add(output,'h3','Что проверить')
    for(const note of review.notes) add(output,'p',note)
    add(output,'p','Проверьте, есть ли прямые ссылки между профилями. Совпадение по запросу само по себе не устанавливает владельца.')
    if(nodes.length>20) add(output,'p','Для Ollama оставьте до 20 записей.')
    current.review=review
    drawDuplicates(nodes.slice(0,innerWidth < 480 ? 2 : 3))
    $('download').disabled=false
  } catch(error){if(ticket===reviewId && session===current) output.textContent=error.message}
}
$('download').onclick=()=>{
  const {query,answer}=current
  const entries=selected().map(n=>({...n,label:title(n)}))
  const content=reportText(query,$('summary').innerText,entries,answer)
  const url=URL.createObjectURL(new Blob([content],{type:'text/plain;charset=utf-8'}))
  const a=document.createElement('a')
  a.href=url
  a.download='mentalist-'+Date.now()+'.txt'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
