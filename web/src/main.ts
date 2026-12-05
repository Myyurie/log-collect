// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/dark/css-vars.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'
import { pinia, registerStore } from './store'
import { scheduleTokenRefresh } from './utils/request'
import i18n from './i18n'
import { setupElementLocale } from './i18n/element'
import 'virtual:svg-icons-register'
import './styles/index.css'
import { applyTheme, initialTheme } from './theme'

// Apply theme before mounting to avoid a flash of light color on refresh
applyTheme(initialTheme)

const app = createApp(App)

// Globally register Element Plus icons, for dynamic use by name in menu JSON
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
	app.component(key, component)
}

app.use(i18n)
app.use(ElementPlus)
// Element Plus built-in text (pagination, date picker, etc.) follows current language, no refresh needed when switching
setupElementLocale(app)
app.use(pinia)
// Register store instances (must be after pinia install), for router guards and other scenarios outside setup
registerStore()
// Restore last session's token active-refresh schedule (no-op when token not expired)
scheduleTokenRefresh()
app.use(router)
app.mount('#app')
