<script setup lang="ts">
import {ref,onMounted,onBeforeUnmount,watch} from 'vue'
import * as echarts from 'echarts'
import 'echarts-wordcloud'
import {motion} from './motion'

const props = defineProps<{option:object}>()
const emit = defineEmits<{pick:[name:string]}>()
const target = ref<HTMLElement>()
let chart:echarts.ECharts
const observer = new ResizeObserver(()=>chart?.resize())
onMounted(()=>{
  chart = echarts.init(target.value!)
  chart.on('click',e=>{if(e.dataType!=='edge')emit('pick',e.name)})
  observer.observe(target.value!)
  draw()
})
function draw(){
  chart.setOption({animation:motion.value,animationDuration:420,textStyle:{fontFamily:'Microsoft YaHei, sans-serif'},
    tooltip:{trigger:'item',renderMode:'richText'},...props.option},true)
}
watch(()=>props.option,draw)
watch(motion,draw)
onBeforeUnmount(()=>{observer.disconnect();chart?.dispose()})
</script>
<template><div class="chart" ref="target"></div></template>
