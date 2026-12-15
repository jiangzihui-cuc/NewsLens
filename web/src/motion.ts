import {computed, onBeforeUnmount, onMounted, ref, watch} from 'vue'

const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')
const systemReduced = ref(reduced.matches)
const enabled = ref(localStorage.getItem('newslens-motion') !== 'off')
export const motion = computed(()=>enabled.value && !systemReduced.value)

export function useMotion(){
  function toggle(){
    enabled.value=!enabled.value
    localStorage.setItem('newslens-motion',enabled.value?'on':'off')
  }
  function preference(){systemReduced.value=reduced.matches}
  let active:HTMLElement|null=null
  let frame=0
  function reset(){
    cancelAnimationFrame(frame)
    active?.classList.remove('tracking')
    active=null
  }
  function track(e:PointerEvent){
    if(e.pointerType!=='mouse'||!(e.target instanceof Element))return
    const card=e.target.closest<HTMLElement>('.metrics section,.welcome,.shortcut,.charts section,.config')
    if(active!==card)reset()
    if(!card)return
    active=card
    cancelAnimationFrame(frame)
    frame=requestAnimationFrame(()=>{
      const rect=card.getBoundingClientRect()
      const x=(e.clientX-rect.left)/rect.width
      const y=(e.clientY-rect.top)/rect.height
      card.style.setProperty('--mx',`${x*100}%`)
      card.style.setProperty('--my',`${y*100}%`)
      card.style.setProperty('--dx',String(x-.5))
      card.style.setProperty('--dy',String(y-.5))
      card.classList.add('tracking')
    })
  }
  function ripple(e:PointerEvent){
    if(e.button!==0||!(e.target instanceof Element))return
    const button=e.target.closest<HTMLElement>('nav button,.shortcut,.el-button,.metrics button,.preset')
    if(!button||button.matches(':disabled, .is-disabled'))return
    const box=button.getBoundingClientRect()
    const size=Math.hypot(box.width,box.height)*2
    const ink=document.createElement('span')
    ink.className='click-ink'
    Object.assign(ink.style,{width:`${size}px`,height:`${size}px`,
      left:`${e.clientX-box.left-size/2}px`,top:`${e.clientY-box.top-size/2}px`})
    button.append(ink)
    const wave=ink.animate([{transform:'scale(0)',opacity:.3},{transform:'scale(1)',opacity:0}],
      {duration:520,easing:'ease-out'})
    wave.onfinish=wave.oncancel=()=>ink.remove()
  }
  onMounted(()=>reduced.addEventListener('change',preference))
  onBeforeUnmount(()=>reduced.removeEventListener('change',preference))
  watch(motion,(on,_,cleanup)=>{
    document.documentElement.classList.toggle('motion',on)
    if(!on)return
    const controller=new AbortController()
    const opts={signal:controller.signal,passive:true}
    document.addEventListener('pointermove',track,opts)
    document.addEventListener('pointerdown',ripple,opts)
    document.documentElement.addEventListener('pointerleave',reset,opts)
    window.addEventListener('blur',reset,opts)
    cleanup(()=>{controller.abort();reset()})
  },{immediate:true})
  return {motion,systemReduced,toggle}
}
