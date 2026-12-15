<script setup lang="ts">
import {computed,ref,shallowRef,watch} from 'vue'
import {ElButton,ElCheckbox,ElCheckboxGroup,ElInputNumber,ElSelect,ElOption,ElRadioGroup,ElRadioButton} from 'element-plus'
import {FlaskConical,Play} from 'lucide-vue-next'
import {request,type Models} from './types'
const props=defineProps<{models:Models;selected:string[]}>()
type Score={accuracy:number;macro:number;matrix:number[][];rouge1:number;rouge2:number;rougeL:number;seconds:number;example:string;predictions:string[]}
type Report={size:number;labels?:string[];scores:Record<string,Score>;input:string;reference:string;files?:string[];truth:string[]}
const source=ref('test')
const filePage=ref(1)
const sourceSize=computed(()=>source.value==='selected'?props.selected.length:source.value==='demo'?props.models.demoSize:size.value)
const task=ref('classification'),methods=ref(['SVM','NB']),size=ref(120),seed=ref(42)
const sentences=ref(3),weight=ref(props.models.weight),result=shallowRef<Report>()
const busy=ref(false),error=ref(''),matrix=ref('SVM')
const cls=computed(()=>task.value==='classification')
const options=computed(()=>cls.value?['SVM','NB']:props.models.methods)
const max=computed(()=>cls.value?5976:1000)
const name=(m:string)=>m==='SVM'?'线性 SVM':m==='NB'?'多项式朴素贝叶斯':m
const pct=(v:number)=>(v*100).toFixed(2)+'%'
watch(task,()=>{methods.value=[...options.value];size.value=cls.value?120:30;source.value='test'},{flush:'sync'})
watch(methods,()=>{if(methods.value.includes('Lead-3'))sentences.value=3})
watch([task,size,methods,seed,weight,sentences,source,()=>props.selected],()=>{result.value=undefined;error.value='';filePage.value=1})
function useSelection(){
  task.value='classification'
  source.value='selected'
}
defineExpose({useSelection})
async function run(){
  busy.value=true;error.value='';result.value=undefined
  try{
    const report=await request<Report>('evaluate',{task:task.value,methods:methods.value,size:sourceSize.value,seed:seed.value??42,
      source:source.value,files:source.value==='selected'?props.selected:[],
      sentences:sentences.value||3,weight:weight.value??props.models.weight})
    if(source.value==='selected'&&report.files?.join()!==props.selected.join())return
    result.value=report
    matrix.value=methods.value[0]
  }catch(e){error.value=e instanceof Error?e.message:String(e)}
  finally{busy.value=false}
}
</script>
<template>
  <div class="workgrid">
    <div class="stack">
      <section>
        <h3>{{cls?'CNews · 六类新闻分类':'CNewSum · 抽取式摘要'}} <small>带标注测试语料</small></h3>
        <template v-if="source==='test'">
          <p>{{cls?'使用真实栏目标签，按类别轮流抽样。两种模型共用前 500 字符的 TF-IDF 特征。':'使用带人工参考摘要的固定测试子集。所有算法共用相同样本、切句和摘要句数，按字符计算 ROUGE F1。'}}</p>
          <small>可用 {{max.toLocaleString()}} 篇 · {{cls?`内置 ${models.demoSize} 篇也在此测试集中`:'工作区的新闻没有人工参考摘要'}}</small>
        </template>
        <p v-else>使用内置新闻的真实栏目标签逐篇核对。当前 {{sourceSize}} 篇，Macro-F1 按实际出现的真实和预测类别计算，不代表完整测试集。自导入新闻没有标注，不能直接评估。</p>
      </section>
      <section v-if="!result">
        <div class="empty"><FlaskConical :size="42"/><strong>{{busy?'正在本地推理并计算指标…':'等待运行评估'}}</strong>
          <span>{{error||`选择算法与样本数，运行后查看${cls?'准确率、Macro-F1 和混淆矩阵':'ROUGE-1、ROUGE-2 和 ROUGE-L'}。`}}</span></div>
      </section>
      <template v-else>
        <section>
          <h3>实测结果 <small>{{result.size}} 篇 · {{source==='test'?`随机种子 ${seed}`:'内置新闻逐篇评估'}}</small></h3>
          <div class="scroll"><table><thead><tr><th>方法</th>
            <template v-if="cls"><th>准确率</th><th>Macro-F1</th></template>
            <template v-else><th>ROUGE-1</th><th>ROUGE-2</th><th>ROUGE-L</th></template>
            <th>耗时</th></tr></thead>
            <tbody><tr v-for="(s,m) in result.scores" :key="m"><td>{{name(String(m))}}</td>
              <template v-if="cls"><td>{{pct(s.accuracy)}}</td><td>{{pct(s.macro)}}</td></template>
              <template v-else><td>{{s.rouge1.toFixed(5)}}</td><td>{{s.rouge2.toFixed(5)}}</td><td>{{s.rougeL.toFixed(5)}}</td></template>
              <td>{{(s.seconds*1000).toFixed(1)}} ms</td></tr></tbody>
          </table></div>
          <small>耗时仅计{{cls?'分类器预测，不含共用特征变换':'摘要生成，不含 ROUGE 打分'}}。小样本分数会随抽样变化。</small>
        </section>
        <section v-if="result.files?.length">
          <h3>逐篇核对 <small>标红表示预测错误</small></h3>
          <div class="scroll"><table><thead><tr><th>文件</th><th>真实类别</th><th v-for="m in methods" :key="m">{{name(m)}}</th></tr></thead>
            <tbody><tr v-for="(file,i) in result.files.slice((filePage-1)*10,filePage*10)" :key="file">
              <td>{{file}}</td><td>{{result.truth[(filePage-1)*10+i]}}</td>
              <td v-for="m in methods" :key="m" :class="{wrong:result.scores[m].predictions[(filePage-1)*10+i]!==result.truth[(filePage-1)*10+i]}">{{result.scores[m].predictions[(filePage-1)*10+i]}}</td>
            </tr></tbody></table></div>
          <div class="pager" v-if="result.size>10"><button class="link" :disabled="filePage===1" @click="filePage--">上一页</button>{{filePage}} / {{Math.ceil(result.size/10)}}<button class="link" :disabled="filePage*10>=result.size" @click="filePage++">下一页</button></div>
        </section>
        <section v-if="result.labels">
          <h3>混淆矩阵<ElSelect v-model="matrix" style="width:180px"><ElOption v-for="m in methods" :key="m" :label="name(m)" :value="m"/></ElSelect></h3>
          <small>行：真实类别 · 列：预测类别</small>
          <div class="scroll"><table><thead><tr><th>类别</th><th v-for="label in result.labels" :key="label">{{label}}</th></tr></thead>
            <tbody><tr v-for="(line,i) in result.scores[matrix].matrix" :key="i"><td>{{result.labels[i]}}</td>
              <td v-for="(n,j) in line" :key="j" :class="{diagonal:i===j}">{{n}}</td></tr></tbody></table></div>
        </section>
        <section><h3>首篇样本对照</h3><details><summary>查看输入文本</summary><p>{{result.input}}</p></details>
          <h4>{{cls?'真实类别':'人工摘要'}}</h4><p>{{result.reference}}</p>
          <template v-for="(s,m) in result.scores" :key="m"><h4>{{name(String(m))}}</h4><p>{{s.example}}</p></template>
        </section>
      </template>
    </div>
    <section class="config"><h3>评估设置</h3>
      <ElRadioGroup v-model="task" :disabled="busy"><ElRadioButton value="classification">新闻分类</ElRadioButton><ElRadioButton value="summary">文本摘要</ElRadioButton></ElRadioGroup>
      <template v-if="cls">
        <h4>评估数据来源</h4>
        <ElSelect v-model="source" :disabled="busy">
          <ElOption label="CNews 测试集 · 可抽样" value="test"/>
          <ElOption :label="`全部内置新闻 · ${models.demoSize} 篇`" value="demo"/>
          <ElOption :label="`勾选的内置新闻 · ${selected.length} 篇`" value="selected" :disabled="!selected.length"/>
        </ElSelect>
        <small v-if="!selected.length">可在新闻管理勾选内置新闻后评估。</small>
      </template>
      <h4>参与评估的算法</h4>
      <ElCheckboxGroup v-model="methods" :disabled="busy" class="checks">
        <ElCheckbox v-for="m in options" :key="m" :value="m">{{name(m)}}</ElCheckbox>
      </ElCheckboxGroup>
      <template v-if="source==='test'">
      <h4>抽样篇数 <button class="link" :disabled="busy" @click="size=max">全部 {{max}} 篇</button></h4>
      <ElInputNumber v-model="size" :disabled="busy" :min="cls?6:1" :max="max" :precision="0"/>
      <h4>随机种子</h4><ElInputNumber v-model="seed" :disabled="busy" :min="0" :max="999999" :precision="0"/>
      </template>
      <template v-if="!cls">
        <h4>摘要句数</h4><ElInputNumber v-model="sentences" :disabled="busy||methods.includes('Lead-3')" :min="1" :max="5" :precision="0"/>
        <small v-if="methods.includes('Lead-3')">包含 Lead-3 时固定为 3 句。</small>
        <template v-if="methods.includes('位置加权 TextRank')"><h4>位置权重</h4>
          <ElInputNumber v-model="weight" :disabled="busy" :min="0" :max="1" :step="0.05" :precision="2"/>
        </template>
      </template>
      <ElButton type="primary" :loading="busy" :disabled="!methods.length||!sourceSize||(source==='test'&&seed==null)||(!cls&&(!sentences||(methods.includes('位置加权 TextRank')&&weight==null)))" @click="run"><Play/>运行评估</ElButton>
    </section>
  </div>
</template>
