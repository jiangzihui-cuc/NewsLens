<script setup lang="ts">
import {computed} from 'vue'
import {Files,Layers3,Tags,TextQuote} from 'lucide-vue-next'
import Chart from './Chart.vue'
import {lengthBands,lengthBand,type Row} from './types'
const props=defineProps<{rows:Row[]}>()
const emit=defineEmits<{filter:[key:string,value:string]}>()
const palette=['#5269ed','#25bdaf','#9170ef','#ffac57','#4aa5fc','#f47795','#80c46e']
function frequencies(values:string[]){
  const counts=new Map<string,number>()
  for(const key of values)counts.set(key,(counts.get(key)??0)+1)
  return Array.from(counts,([name,value])=>({name,value})).sort((a,b)=>b.value-a.value)
}
const categories=computed(()=>frequencies(props.rows.map(r=>r.Category||'未分类')))
const terms=computed(()=>frequencies(props.rows.flatMap(r=>r.Keywords??[])))
const cards=computed(()=>[
  {label:'新闻总数',n:props.rows.length,unit:'篇',icon:Files},
  {label:'新闻类别',n:'Category' in props.rows[0]?categories.value.filter(c=>c.name!=='未分类').length:'—',unit:'类',icon:Layers3},
  {label:'关键词总数',n:props.rows[0].Keywords?terms.value.length:'—',unit:'个',icon:Tags},
  {label:'平均篇幅',n:Math.round(props.rows.reduce((n,r)=>n+r.Document.length,0)/props.rows.length),unit:'字符',icon:TextQuote}
])
const categoryChart=computed(()=>({
  color:palette,legend:{orient:'vertical',right:'5%',top:'center',icon:'circle',itemWidth:10,itemGap:16,
    formatter:(name:string)=>`${name}    ${categories.value.find(d=>d.name===name)?.value} 篇`},
  title:{text:String(props.rows.length),subtext:'全部新闻',left:'29%',top:'39%',textAlign:'center',itemGap:5,
    textStyle:{color:'#1b2945',fontSize:26}},
  series:[{type:'pie',center:['30%','50%'],radius:['48%','70%'],padAngle:2,itemStyle:{borderRadius:5},
    label:{show:false},data:categories.value}]
}))
const axis={axisLine:{show:false},axisTick:{show:false},axisLabel:{color:'#75839b'}}
const lengths=computed(()=>{
  const bins=lengthBands.map(()=>0)
  props.rows.forEach(r=>bins[lengthBand(r.Document.length)]++)
  return {grid:{top:26,right:18,left:38,bottom:52},
    xAxis:{...axis,type:'category',data:lengthBands,axisLabel:{...axis.axisLabel,rotate:26,interval:0,fontSize:11}},
    yAxis:{...axis,type:'value',minInterval:1,splitLine:{lineStyle:{color:'#eaeef6',type:'dashed'}}},
    series:[{name:'篇数',type:'bar',data:bins,barMaxWidth:36,label:{show:true,position:'top',color:'#566682'},
      itemStyle:{borderRadius:[6,6,0,0],color:{type:'linear',x:0,y:0,x2:0,y2:1,
        colorStops:[{offset:0,color:'#536df6'},{offset:1,color:'#a8b7ff'}]}}}]}
})
const cloud=computed(()=>({series:[{type:'wordCloud',shape:'square',width:'98%',height:'96%',gridSize:9,
  sizeRange:[13,38],rotationRange:[0,0],data:terms.value.slice(0,65).map((word,i)=>({
    ...word,textStyle:{color:palette[i%palette.length]}}))}]}))
const feelings=computed(()=>['正面','中性','负面'].map((label,i)=>({
  label,n:props.rows.filter(r=>r.Sentiment?.label===label).length,color:['#1db89a','#7288f9','#f27788'][i]
})))
const network=computed(()=>{
  const docs=props.rows.map(r=>new Set(r.Entities?.map(e=>e.text)))
  const nodes=frequencies(docs.flatMap(set=>Array.from(set))).slice(0,18)
  const links=nodes.flatMap(({name:source},i)=>nodes.slice(i+1).map(({name:target})=>({
    source,target,value:docs.filter(d=>d.has(source)&&d.has(target)).length
  }))).filter(l=>l.value).sort((a,b)=>b.value-a.value).slice(0,26)
  return {series:[{type:'graph',layout:'circular',roam:true,top:38,bottom:38,
    label:{show:true,position:'right',color:'#344267',backgroundColor:'#ffffffdf',padding:2},
    emphasis:{focus:'adjacency'},lineStyle:{color:'#9eabe4',curveness:0.15},
    data:nodes.map(n=>({...n,symbolSize:10+18*Math.sqrt(n.value/nodes[0].value),itemStyle:{color:'#5568e5'}})),
    links:links.map(l=>({...l,lineStyle:{width:1+3*l.value/links[0].value}}))}]}
})
</script>
<template>
  <div class="metrics">
    <section v-for="card in cards" :key="card.label">
      <div><small>{{card.label}}</small><strong>{{card.n.toLocaleString()}}</strong> {{card.unit}}</div>
      <i><component :is="card.icon" :size="23"/></i>
    </section>
  </div>
  <div class="charts">
    <section><h3>新闻篇幅分布 <small>点击柱形查看新闻</small></h3><Chart :option="lengths" @pick="emit('filter','length',$event)"/></section>
    <section v-if="'Category' in rows[0]"><h3>新闻分类分布 <small>点击扇区查看新闻</small></h3><Chart :option="categoryChart" @pick="emit('filter','category',$event)"/></section>
    <section v-if="rows[0].Keywords"><h3>热门关键词 <small>按覆盖篇数 · 点击筛选</small></h3>
      <Chart v-if="terms.length" :option="cloud" @pick="emit('filter','word',$event)"/><p v-else>暂无关键词</p>
    </section>
    <section v-if="rows[0].Sentiment"><h3>情感倾向 <small>词典规则估计</small></h3>
      <div class="feelings">
        <button v-for="f in feelings" :key="f.label" @click="emit('filter','feeling',f.label)">
          <span>{{f.label}}</span><span class="track"><b :style="{background:f.color,width:100*f.n/rows.length+'%'}"/></span>
          <span>{{f.n}} 篇</span><strong>{{(100*f.n/rows.length).toFixed(1)}}%</strong>
        </button>
        <small>按正负词频差估计，处理紧邻否定词，未命中或相抵记为中性。</small>
      </div>
    </section>
  </div>
  <section v-if="rows[0].Entities&&network.series[0].data.length>1">
    <h3>实体共现网络 <small>高频实体候选 · 点击节点查阅新闻</small></h3>
    <Chart class="network" :option="network" @pick="name=>network.series[0].data.some(n=>n.name===name)&&emit('filter','entity',name)"/>
    <small>节点大小表示覆盖篇数，线条表示同篇出现次数。共现不代表真实社会关系。</small>
  </section>
</template>
