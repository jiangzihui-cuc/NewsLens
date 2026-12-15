<script setup lang="ts">
import {ref,computed,shallowRef,onMounted,watch,nextTick} from 'vue'
import {ElButton,ElDrawer,ElInput,ElInputNumber,ElMessage,ElOption,ElPagination,ElSelect,
  ElTabs,ElTabPane,ElCheckbox,ElCheckboxGroup,ElRadioGroup,ElRadioButton} from 'element-plus'
import {LayoutDashboard,Newspaper,FileSearch,ChartNetwork,FlaskConical,Download,Upload,ChevronRight,
  ScanText,RefreshCw,Search,ArrowRight,Play,ShieldCheck,Files,ListChecks,BookOpen,TextQuote} from 'lucide-vue-next'
import Dashboard from './Dashboard.vue'
import Evaluation from './Evaluation.vue'
import Result from './Result.vue'
import {tasks,request,lengthBand,lengthBands,type Row,type Article,type Models,type Batch} from './types'
import {Sparkles,ArrowUpRight} from 'lucide-vue-next'
import LensArt from './LensArt.vue'
import {useMotion} from './motion'

const {motion,systemReduced,toggle:toggleMotion}=useMotion()

const nav=[
  {title:'数据总览',icon:LayoutDashboard,sub:'查看当前语料规模与最近一次批量分析'},
  {title:'新闻管理',icon:Newspaper,sub:'搜索、预览并跨页勾选需要分析的新闻'},
  {title:'文本分析',icon:FileSearch,sub:'粘贴一篇中文新闻，按需提取信息'},
  {title:'话题探索',icon:ChartNetwork,sub:'从一组新闻中发现共享话题或相似文章'},
  {title:'模型评估',icon:FlaskConical,sub:'使用带标注的公开测试集，现场比较算法表现'}
]
const page=ref(0),models=shallowRef<Models>(),busy=ref(''),error=ref('')
const articles=shallowRef<Article[]>([]),source=ref('内置新闻'),picker=ref<HTMLInputElement>()
const rows=shallowRef<Row[]>([]),topicRows=shallowRef<Row[]>([]),notices=ref<string[]>([])
const byName=computed(()=>new Map(rows.value.map(r=>[r.FileName,r])))
const chosen=ref(new Set<string>()),scope=ref('first'),limit=ref(10)
const entity=ref('')
const lengthFilter=ref(''),longestFirst=ref(false)
const query=ref(''),category=ref(''),feeling=ref(''),word=ref(''),status=ref(''),current=ref(1)
const categories=computed(()=>[...new Set(rows.value.flatMap(r=>r.Category?[r.Category]:[]))])
const filtered=computed(()=>{
  const matches=articles.value.filter(a=>{
  const r=byName.value.get(a.name)
  return (!query.value||a.text.includes(query.value)||a.name.includes(query.value))&&
    (!lengthFilter.value||(!!r&&lengthBands[lengthBand(a.text.length)]===lengthFilter.value))&&
    (!entity.value||r?.Entities?.some(e=>e.text===entity.value))&&
    (!category.value||category.value===r?.Category)&&(!feeling.value||feeling.value===r?.Sentiment?.label)&&
    (!word.value||r?.Keywords?.includes(word.value))&&
    (!status.value||(status.value==='已勾选'?chosen.value.has(a.name):status.value==='已分析'?!!r:!r))
  })
  return longestFirst.value?matches.sort((a,b)=>b.text.length-a.text.length):matches
})
const visible=computed(()=>filtered.value.slice((current.value-1)*10,current.value*10))
const selected=computed(()=>articles.value.filter(a=>chosen.value.has(a.name)))
const builtIn=ref(true),evaluation=ref<InstanceType<typeof Evaluation>>()
const names=computed(()=>builtIn.value?selected.value.map(a=>a.name):[])
const progress=ref(0),stage=ref(''),sort=ref('desc')
const batch=computed(()=>{
  if(scope.value==='selected')return selected.value
  if(scope.value==='filtered')return filtered.value
  if(scope.value==='first')return articles.value.slice(0,limit.value||0)
  return articles.value
})
const method=ref(''),singleMethod=ref(''),count=ref(6),algorithm=ref<'Topic'|'Cluster'>('Topic')
const features=ref(['Category','Keywords','Summary','Entities','Sentiment','Topic','Cluster','Related'])
const multi=['Topic','Cluster','Related']
const singleFeatures=ref(['Category','Keywords','Summary','Entities','Sentiment','Tokens'])
const options=computed(()=>page.value===2?singleFeatures.value:features.value)
const text=ref(''),single=shallowRef<Row>(),tab=ref('original'),drawer=ref(false)
const preview=ref<Article>(),record=shallowRef<Row>()
const topicMode=ref<'Topic'|'Cluster'>('Topic')
const groups=computed(()=>{
  const data=new Map<number,NonNullable<Row['Topic']>&{items:Row[]}>()
  for(const r of topicRows.value){
    const g=r[topicMode.value]
    if(!g)continue
    const item=data.get(g.id)??{...g,items:[] as Row[]}
    item.items.push(r);data.set(g.id,item)
  }
  return [...data.values()].sort((a,b)=>{
    if(sort.value==='id')return a.id-b.id
    return (a.items.length-b.items.length)*(sort.value==='asc'?1:-1)||a.id-b.id
  })
})
const overview=computed(()=>[
  {label:'语料总数',n:articles.value.length,icon:Files,unit:'篇',hint:'浏览全部新闻',action:'all'},
  {label:'已勾选',n:chosen.value.size,icon:ListChecks,unit:'篇',hint:chosen.value.size?'查看勾选新闻':'去挑选新闻',action:'selected'},
  {label:'待分析',n:articles.value.length-rows.value.length,icon:BookOpen,unit:'篇',hint:'查看待分析新闻',action:'pending'},
  {label:'平均篇幅',n:Math.round(articles.value.reduce((n,a)=>n+a.text.length,0)/(articles.value.length||1)),icon:TextQuote,unit:'字符',hint:'按篇幅从长到短浏览',action:'length'}
])
const presets=computed(()=>[10,100].filter(n=>n<articles.value.length))
function browse(action:string){
  clear()
  if(action==='selected'&&chosen.value.size)status.value='已勾选'
  if(action==='pending')status.value='待分析'
  longestFirst.value=action==='length'
  go(1)
}
watch(page,()=>{
  if(motion.value)document.querySelector('.workspace')?.animate(
    [{opacity:.45,transform:'translateY(9px)'},{opacity:1,transform:'translateY(0)'}],
    {duration:260,easing:'ease-out'})
},{flush:'post'})
const grouped=computed(()=>page.value===3||options.value.some(k=>['Topic','Cluster'].includes(k)))
const disabled=computed(()=>page.value===2?!text.value.trim()||!singleFeatures.value.length:
  !batch.value.length||(page.value!==3&&!features.value.length)||
  (grouped.value&&batch.value.length>1&&!count.value)||
  (batch.value.length<2&&(page.value===3||features.value.every(k=>multi.includes(k)))))
watch([query,category,feeling,status,word],()=>{current.value=1})
watch(filtered,()=>{current.value=Math.min(current.value,Math.max(1,Math.ceil(filtered.value.length/10)))})
watch([text,singleMethod,singleFeatures],()=>{single.value=undefined})
function clear(){
  query.value=category.value=feeling.value=status.value=word.value=entity.value=lengthFilter.value=''
  longestFirst.value=false
  current.value=1
}
function go(i:number){page.value=i;window.scrollTo(0,0)}
function filter(key:string,value:string){
  clear()
  if(key==='category')category.value=value
  if(key==='feeling')feeling.value=value
  if(key==='word')word.value=value
  if(key==='entity')entity.value=value
  if(key==='length')lengthFilter.value=value
  go(1)
}
function toggle(list:Article[],checked:boolean){
  for(const a of list)checked?chosen.value.add(a.name):chosen.value.delete(a.name)
  scope.value='selected'
}
function inspect(article:Article,r?:Row){
  highlight.value=-1
  preview.value=article;record.value=r;tab.value=r?'analysis':'original';drawer.value=true
}
function openFile(file:string){
  const article=articles.value.find(a=>a.name===file)
  if(article)inspect(article,byName.value.get(file))
}
const highlight=ref(-1)
const parts=computed(()=>{
  const text=Array.from(preview.value?.text??'')
  const span=record.value?.SummarySpans?.[highlight.value]
  if(!span)return [preview.value?.text??'','','']
  return [text.slice(0,span[0]).join(''),text.slice(...span).join(''),text.slice(span[1]).join('')]
})
async function locate(i:number){
  highlight.value=i;tab.value='original'
  await nextTick()
  document.querySelector('.original mark')?.scrollIntoView({block:'center'})
}
function assess(){
  go(4);evaluation.value?.useSelection()
}
async function task(label:string,fn:()=>Promise<void>){
  busy.value=label;error.value=''
  try{await fn()}catch(e){error.value=e instanceof Error?e.message:String(e)}
  finally{busy.value='';stage.value='';progress.value=0}
}
function loadSource(input:Article[],label:string){
  articles.value=input;source.value=label;limit.value=Math.min(10,input.length);scope.value='first'
  chosen.value.clear();rows.value=[];topicRows.value=[];notices.value=[];text.value=''
  preview.value=record.value=undefined;clear()
}
function demo(){
  task('正在载入本地新闻…',async()=>{
    models.value=await request<Models>('models')
    method.value=singleMethod.value=models.value.default;count.value=6
    loadSource(await request<Article[]>('demo'),'内置新闻');builtIn.value=true;go(0)
  })
}
onMounted(demo)
async function importFiles(){
  const files=Array.from(picker.value!.files??[]).filter(f=>/\.txt$/i.test(f.name))
  picker.value!.value=''
  if(!files.length)return ElMessage.warning('该目录中没有 TXT 文件')
  if(files.length>1200||files.reduce((n,f)=>n+f.size,0)>12_000_000)return ElMessage.warning('每次限 1200 篇、12 MB')
  await task(`读取 ${files.length} 篇新闻…`,async()=>{
    const input:Article[]=[]
    const decoder=new TextDecoder('utf-8',{fatal:true})
    for(const file of files){
      let content:string
      try{content=decoder.decode(await file.arrayBuffer())}catch{continue}
      if(content.length>50000)throw Error(`${file.name} 超过单篇 5 万字符限制`)
      if(content.trim())input.push({name:file.webkitRelativePath||file.name,text:content})
    }
    if(!input.length)throw Error('没有读到有效的 UTF-8 新闻正文')
    loadSource(input,files[0].webkitRelativePath.split('/')[0])
    builtIn.value=false
    if(input.length<files.length)notices.value.push(`已跳过 ${files.length-input.length} 个空文件或非 UTF-8 文件`)
    go(1)
  })
}
function start(){
  const one=page.value===2,explore=page.value===3
  const docs=one?[{name:'输入新闻.txt',text:text.value}]:batch.value
  const keys=explore?[algorithm.value]:options.value.filter(k=>docs.length>1||!multi.includes(k))
  task(`正在本地分析 ${docs.length} 篇新闻…`,async()=>{
    const job=crypto.randomUUID()
    let active=true
    const timer=window.setInterval(async()=>{
      const info=await request<{stage:string;done:number}|null>(`progress/${job}`).catch(()=>null)
      if(active&&info){
        stage.value=`${info.stage} · ${info.done} / ${docs.length}`
        progress.value=info.done/docs.length
      }
    },800)
    const data=await request<Batch>('analyze',{articles:docs,method:one?singleMethod.value:method.value,
      count:count.value||6,tasks:keys,job}).finally(()=>{active=false;window.clearInterval(timer)})
    notices.value=data.notices
    if(one){single.value=data.rows[0];return}
    if(explore){
      topicRows.value=data.rows;topicMode.value=algorithm.value
      return
    }
    rows.value=data.rows
    topicRows.value=data.rows.filter(r=>r.Topic||r.Cluster)
    topicMode.value=topicRows.value[0]?.Topic?'Topic':'Cluster'
    if(scope.value!=='filtered')clear()
    go(0)
    ElMessage.success(`已完成 ${rows.value.length} 篇新闻分析`)
  })
}
function download(items:Row[],lines=false){
  const content=lines?items.map(item=>JSON.stringify(item)).join('\n')+'\n':JSON.stringify(items,null,2)
  const url=URL.createObjectURL(new Blob([content],{type:lines?'application/x-ndjson':'application/json'}))
  const link=document.createElement('a');link.href=url;link.download=lines?'result_log.jsonl':'result_log.json';link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
</script>
<template>
  <aside>
    <div class="brand"><i><ScanText :size="25"/></i><b>闻析 <span>NewsLens</span></b></div>
    <small class="navlabel">工作空间</small>
    <nav><button v-for="(link,i) in nav" :key="i" :class="{active:page===i}" :aria-current="page===i?'page':undefined" @click="go(i)">
      <component :is="link.icon" :size="19"/>{{link.title}}
    </button></nav>
    <div class="local"><ShieldCheck :size="20"/><div>本地运行<small>数据仅在本机处理</small></div></div>
  </aside>
  <main>
    <header><span>中文新闻文本分析系统</span><ChevronRight :size="15"/>{{nav[page].title}}
      <button class="motion-switch" :aria-pressed="motion" :disabled="systemReduced" @click="toggleMotion"
        :title="systemReduced?'系统已启用减少动态效果':'切换跟随光效、点击波纹和转场'">
        <Sparkles :size="15"/>动效{{motion?'开':'关'}}</button>
      <button class="link" @click="demo"><RefreshCw :size="15"/>恢复内置数据</button>
    </header>
    <div class="workspace">
      <div class="heading">
        <div><h1>{{nav[page].title}}</h1><small>{{nav[page].sub}}</small></div>
        <div v-if="![2,4].includes(page)" class="actions">
          <small>{{source}} · {{articles.length}} 篇</small>
          <ElButton @click="picker?.click()"><Upload/>导入目录</ElButton>
          <ElButton v-if="page===3?groups.length:rows.length" @click="download(page===3?topicRows:rows)"><Download/>导出 JSON</ElButton>
          <ElButton v-if="page===3?groups.length:rows.length" @click="download(page===3?topicRows:rows,true)">导出 JSONL</ElButton>
        </div>
      </div>
      <input hidden ref="picker" type="file" webkitdirectory multiple @change="importFiles">
      <p v-if="error" class="notice">{{error}} <button class="link" @click="error=''">关闭</button></p>
      <p v-if="models&&!models.available" class="notice">未找到本地分类模型，请使用完整便携包或先训练模型。</p>
      <p v-for="msg in notices" :key="msg" class="notice">{{msg}}</p>
      <Evaluation v-if="models" ref="evaluation" v-show="page===4" :models="models" :selected="names"/>
      <div v-if="page!==4" class="workgrid">
        <div class="stack">
          <template v-if="page===0">
            <template v-if="!rows.length">
              <div class="metrics"><section v-for="card in overview" :key="card.label" class="metric-link">
                <div><small>{{card.label}}</small><strong>{{card.n.toLocaleString()}}</strong> {{card.unit}}</div>
                <i><component :is="card.icon" :size="22"/></i>
                <button :aria-label="card.hint" :title="card.hint" @click="browse(card.action)"><ArrowUpRight :size="16"/></button>
              </section></div>
              <section class="welcome launch">
                <LensArt/>
                <div class="intro">
                  <small><ScanText :size="18"/> 批量分析</small>
                  <h2>从一组新闻开始</h2>
                  <p aria-live="polite">已选定 <b>{{batch.length.toLocaleString()}}</b> 篇。选择范围后，点击「开始分析」。</p>
                  <div class="ranges" role="group" aria-label="快速选择语料范围">
                    <button class="preset" v-for="n in presets" :key="n" :aria-pressed="scope==='first'&&limit===n"
                      @click="limit=n;scope='first'">前 {{n}} 篇</button>
                    <button class="preset" :aria-pressed="scope==='all'" @click="scope='all'">全部新闻</button>
                    <button class="link" @click="browse('all')">挑选新闻 <ArrowRight :size="16"/></button>
                  </div>
                </div>
              </section>
              <section><h3>快捷入口</h3>
                <button v-for="i in [2,3,4]" :key="i" class="shortcut" @click="go(i)">
                  <component :is="nav[i].icon" :size="21"/><b>{{nav[i].title}}</b><small>{{nav[i].sub}}</small><ChevronRight :size="17"/>
                </button>
              </section>
            </template>
            <template v-else>
              <section class="strip"><b>最近一次批量分析 · {{rows.length}} 篇</b>
                <button class="link" @click="clear();status='已分析';go(1)">查看逐篇结果 <ArrowRight :size="15"/></button></section>
              <section class="strip"><div class="tags"><span v-for="k in Object.keys(tasks).filter(k=>k in rows[0])" :key="k">{{tasks[k]}}</span></div>
                <button v-if="groups.length" class="link" @click="go(3)">查看分组</button></section>
              <Dashboard :rows="rows" @filter="filter"/>
            </template>
          </template>
          <section v-if="page===1">
            <div class="filters">
              <ElInput v-model="query" clearable placeholder="搜索文件名或正文" :prefix-icon="Search"/>
              <ElSelect v-model="status" placeholder="全部状态" clearable><ElOption v-for="s in ['已勾选','已分析','待分析']" :key="s" :value="s"/></ElSelect>
              <ElSelect v-if="categories.length" v-model="category" placeholder="全部类别" clearable><ElOption v-for="c in categories" :key="c" :value="c"/></ElSelect>
              <ElSelect v-if="rows[0]?.Sentiment" v-model="feeling" placeholder="全部情感" clearable><ElOption v-for="c in ['正面','中性','负面']" :key="c" :value="c"/></ElSelect>
              <button class="link" @click="clear">重置筛选</button>
              <button v-if="rows.length" class="link" @click="go(0)">返回分析图表</button>
            </div>
            <div class="tags" v-if="lengthFilter||longestFirst">
              <button @click="lengthFilter='';longestFirst=false;current=1">{{lengthFilter?`篇幅：${lengthFilter} 字符`:'篇幅从长到短'}} ×</button>
            </div>
            <div class="strip"><small>{{entity?`实体：${entity} · `:''}}{{word?`关键词：${word} · `:''}}已勾选 {{chosen.size}} 篇</small>
              <button class="link" @click="toggle(filtered,true)">勾选筛选结果 ({{filtered.length}})</button>
              <button v-if="names.length" class="link" @click="assess">评估勾选新闻</button>
              <button class="link" @click="chosen.clear()">清空勾选</button></div>
            <div class="scroll"><table><thead><tr><th><ElCheckbox aria-label="勾选本页" :model-value="!!visible.length&&visible.every(a=>chosen.has(a.name))" @change="toggle(visible,!!$event)"/></th>
              <th>文件名与正文预览</th><th>字符数</th><th>分析状态</th><th>操作</th></tr></thead>
              <tbody><tr v-for="a in visible" :key="a.name" @click="inspect(a,byName.get(a.name))">
                <td @click.stop><ElCheckbox :aria-label="a.name" :model-value="chosen.has(a.name)" @change="toggle([a],!!$event)"/></td>
                <td><b>{{a.name}}</b><small>{{a.text.slice(0,55)}}</small></td><td>{{a.text.length}}</td>
                <td>{{byName.get(a.name)?.Category||(byName.has(a.name)?'已分析':'待分析')}}</td>
                <td><button class="link">{{byName.has(a.name)?'查看结果':'查看原文'}}</button></td>
              </tr></tbody></table></div>
            <p v-if="!filtered.length">无匹配的新闻，请调整筛选条件。</p>
            <div class="pager">共 {{filtered.length}} 篇 <ElPagination v-model:current-page="current" background layout="prev,pager,next" :pager-count="5" :total="filtered.length"/></div>
          </section>
          <template v-if="page===2">
            <section><h3>新闻原文<button class="link" :disabled="!articles.length" @click="text=articles[0].text">载入示例</button></h3>
              <ElInput type="textarea" v-model="text" :rows="10" maxlength="50000" show-word-limit placeholder="在这里粘贴中文新闻正文…"/>
            </section>
            <section v-if="single"><h3>分析结果<button class="link" @click="download([single])">导出 JSON</button></h3><Result :row="single"/></section>
          </template>
          <template v-if="page===3">
            <section v-if="!groups.length" class="welcome"><ChartNetwork :size="40"/><h2>探索新闻之间的联系</h2>
              <p>选择至少两篇新闻和一种算法，运行后可按组查看代表词及相关文章。</p>
              <button class="link" @click="clear();go(1)">前往新闻管理勾选语料 <ArrowRight :size="16"/></button>
            </section>
            <div v-if="!groups.length" class="split">
              <section><h3>NMF 话题发现</h3><p>寻找经常共同出现的词项，按每篇新闻权重最高的话题归组，适合快速浏览报道主题。</p></section>
              <section><h3>K-means 文本聚类</h3><p>按新闻向量与聚类中心的距离分组，适合寻找内容相近的报道。</p></section>
            </div>
            <template v-else>
              <section class="strip"><b>{{topicMode==='Topic'?'NMF 话题':'K-means 聚类'}} · {{groups.length}} 组 / {{topicRows.length}} 篇</b>
                <ElSelect v-model="sort" style="width:145px" aria-label="分组排序">
                  <ElOption value="desc" label="篇数从多到少"/><ElOption value="asc" label="篇数从少到多"/><ElOption value="id" label="编号升序"/>
                </ElSelect>
                <button v-if="topicRows[0].Topic&&topicRows[0].Cluster" class="link" @click="topicMode=topicMode==='Topic'?'Cluster':'Topic'">切换到{{topicMode==='Topic'?'聚类':'话题'}}</button></section>
              <section v-for="g in groups" :key="g.id">
                <h3>{{g.name}}<small>{{topicMode==='Topic'?'话题':'聚类'}} {{g.id}} · {{g.items.length}} 篇 · {{(100*g.items.length/topicRows.length).toFixed(1)}}%</small></h3>
                <div class="tags"><span v-for="key in g.keywords" :key="key">{{key}}</span></div>
                <h4 v-if="g.extracts.length">组内摘要 <small>代表句摘录 · 点击核对原文</small></h4>
                <button v-for="item in g.extracts" :key="item.file" class="excerpt" @click="inspect({name:item.file,text:g.items.find(r=>r.FileName===item.file)!.Document})">
                  {{item.text}} <small>来源：{{item.file}}</small>
                </button>
                <details><summary>展开组内新闻</summary>
                  <button v-for="a in g.items" :key="a.FileName" class="shortcut" @click="inspect({name:a.FileName,text:a.Document})">{{a.FileName}} · {{a.Document.slice(0,34)}}…</button>
                </details>
              </section>
            </template>
          </template>
        </div>
        <section class="config">
          <h3>{{page===3?'探索设置':page===2?'单篇分析设置':'批量分析设置'}}</h3>
          <template v-if="page!==2">
            <h4>语料范围</h4>
            <ElSelect v-model="scope" aria-label="语料范围">
              <ElOption value="first" label="自定义篇数 · 从首篇开始"/>
              <ElOption value="selected" :label="`已勾选 · ${chosen.size} 篇`"/>
              <ElOption value="filtered" :label="`新闻管理筛选结果 · ${filtered.length} 篇`"/>
              <ElOption value="all" :label="`全部新闻 · ${articles.length} 篇`"/>
            </ElSelect>
            <ElInputNumber v-if="scope==='first'" v-model="limit" :min="1" :max="articles.length||1" :precision="0"/>
            <button v-if="page!==1" class="link" @click="go(1)">管理勾选（{{chosen.size}} 篇）</button>
          </template>
          <template v-if="page===3">
            <h4>探索算法</h4>
            <ElRadioGroup v-model="algorithm"><ElRadioButton value="Topic">NMF</ElRadioButton><ElRadioButton value="Cluster">K-means</ElRadioButton></ElRadioGroup>
          </template>
          <template v-else>
            <h4>分析项目 <small>可多选</small></h4>
            <ElCheckboxGroup v-if="page===2" v-model="singleFeatures" class="checks">
              <ElCheckbox v-for="k in Object.keys(tasks).filter(k=>!multi.includes(k))" :key="k" :value="k">{{tasks[k]}}</ElCheckbox>
            </ElCheckboxGroup>
            <ElCheckboxGroup v-else v-model="features" class="checks">
              <ElCheckbox v-for="(name,key) in tasks" :key="key" :value="key" :disabled="batch.length<2&&multi.includes(key)">{{name}}</ElCheckbox>
            </ElCheckboxGroup>
            <template v-if="options.includes('Summary')">
              <h4>摘要方法</h4>
              <ElSelect :model-value="page===2?singleMethod:method" @change="page===2?singleMethod=$event:method=$event"><ElOption v-for="m in models?.methods" :key="m" :value="m"/></ElSelect>
            </template>
          </template>
          <template v-if="grouped&&batch.length>1"><h4>分组数量 <small>最多 {{Math.min(20,batch.length)}} 组</small></h4>
            <ElInputNumber v-model="count" :min="2" :max="Math.min(20,batch.length)" :precision="0"/></template>
          <p v-if="page!==2">本次分析 <b>{{batch.length}}</b> 篇{{page===3?' · 仅生成分组结果':''}}</p>
          <small v-if="page!==3&&!options.length">请勾选至少一个分析项目。</small>
          <small v-if="page!==2&&batch.length<2">话题、聚类和相似新闻至少需要两篇新闻。</small>
          <ElButton type="primary" :disabled="disabled" @click="start"><Play/>{{page===3?'开始探索':'开始分析'}}</ElButton>
        </section>
      </div>
    </div>
  </main>
  <ElDrawer v-model="drawer" :title="preview?.name" size="min(680px,95vw)">
    <ElTabs v-model="tab">
      <ElTabPane v-if="record" label="分析结果" name="analysis"><Result :row="record" interactive @locate="locate" @related="openFile"/></ElTabPane>
      <ElTabPane label="新闻原文" name="original"><p class="original">{{parts[0]}}<mark v-if="parts[1]">{{parts[1]}}</mark>{{parts[2]}}</p></ElTabPane>
    </ElTabs>
  </ElDrawer>
  <div v-if="busy" class="busy"><RefreshCw :size="28"/>{{busy}}<template v-if="stage"><progress :value="progress" max="1"/>{{stage}}</template></div>
</template>
