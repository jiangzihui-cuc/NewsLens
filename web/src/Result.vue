<script setup lang="ts">
import type {Row} from './types'
import {computed} from 'vue'
const props=defineProps<{row:Row;interactive?:boolean}>()
const emit=defineEmits<{locate:[index:number];related:[file:string]}>()
const sentences=computed(()=>{
  const chars=Array.from(props.row.Document)
  return props.row.SummarySpans?.map(([a,b])=>chars.slice(a,b).join(''))
})
</script>
<template>
  <div class="result">
    <div class="tags"><b v-if="'Category' in row">{{row.Category||'未分类'}}</b><b v-if="row.Sentiment">{{row.Sentiment.label}} · 词典估计</b></div>
    <template v-if="row.Keywords"><h4>关键词</h4><div class="tags"><span v-for="w in row.Keywords" :key="w">{{w}}</span>{{row.Keywords.length?'':'未提取到关键词'}}</div></template>
    <template v-if="row.SummaryMethod">
    <h4>自动摘要 <small>{{row.SummaryMethod}}</small></h4>
    <template v-if="interactive&&sentences?.length">
      <small>点击摘要句定位原文</small>
      <button class="excerpt" v-for="(line,i) in sentences" :key="i" @click="emit('locate',i)">{{line}}</button>
    </template>
    <p v-else>{{row.Summary||'暂无可用句子'}}</p>
    </template>
    <template v-if="row.Entities"><h4>实体候选 <small>Jieba 词性标注</small></h4>
    <p v-for="kind in ['人物','地点','机构']" :key="kind">{{kind}}：
      {{row.Entities.filter(e=>e.type===kind).map(e=>`${e.text}（${e.count}）`).join('、')||'暂无'}}</p></template>
    <template v-if="row.Topic"><h4>话题 {{row.Topic.id}} · {{row.Topic.name}}</h4><p>{{row.Topic.keywords.join('、')}}</p></template>
    <template v-if="row.Cluster"><h4>聚类 {{row.Cluster.id}} · {{row.Cluster.name}}</h4><p>{{row.Cluster.keywords.join('、')}}</p></template>
    <template v-if="row.Related"><h4>相似新闻 <small>本批次 TF-IDF 余弦相似度</small></h4>
      <button v-for="r in row.Related" :key="r.file" class="shortcut" @click="emit('related',r.file)">{{r.file}} · {{(r.score*100).toFixed(1)}}%</button>
      <p v-if="!row.Related.length">本批没有共享词项的其他新闻。</p>
    </template>
    <template v-if="row.Sentiment"><h4>情感词命中 <small>正负词频差 {{row.Sentiment.score}}</small></h4>
    <p>{{Object.entries(row.Sentiment.terms).map(([key,n])=>`${key} × ${n}`).join('、')||'无命中'}}</p></template>
    <template v-if="row.Tokens"><h4>中文分词</h4><p>{{row.Tokens.join(' / ')}}</p></template>
  </div>
</template>
