import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './styles/tokens.css'
import './styles/base.css'
import './styles/components.css'
import './styles/glass.css'
import { glassLight } from './composables/glassLight'

createApp(App).directive('glass-light', glassLight).use(router).mount('#app')
