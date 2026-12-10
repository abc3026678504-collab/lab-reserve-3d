import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './styles/tokens.css'
import './styles/base.css'
import './styles/components.css'
import './styles/glass.css'
import { springList } from './composables/springList'
import { glideTabs } from './composables/glideTabs'

// 浏览器的原生校验提示随浏览器语言变化，项目表单统一使用中文。
document.addEventListener(
  'invalid',
  (event) => {
    const field = event.target
    if (
      !(
        field instanceof HTMLInputElement ||
        field instanceof HTMLTextAreaElement ||
        field instanceof HTMLSelectElement
      )
    )
      return
    const label = field.labels?.[0]?.firstChild?.textContent?.trim() || '此项'
    let message = '请检查' + label + '的内容。'
    if (field.validity.valueMissing) message = '请填写' + label + '。'
    else if (field instanceof HTMLInputElement && field.validity.tooShort)
      message = label + '至少需要 ' + field.minLength + ' 个字符。'
    else if (field.validity.patternMismatch) message = '用户名只能包含字母、数字、点、下划线和短横线。'
    field.setCustomValidity(message)
  },
  true,
)
document.addEventListener('input', (event) => {
  const field = event.target
  if (
    field instanceof HTMLInputElement ||
    field instanceof HTMLSelectElement ||
    field instanceof HTMLTextAreaElement
  )
    field.setCustomValidity('')
})
createApp(App)
  .directive('glide-tabs', glideTabs)
  .directive('spring-list', springList)
  .use(router)
  .mount('#app')
