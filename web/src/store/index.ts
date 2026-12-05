// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { createPinia } from 'pinia'
import { userStore } from './modules/user'
import { routerStore } from './modules/router'
import { appStore } from './modules/app'
import { tabsStore } from './modules/tabs'

export const pinia = createPinia()

const store: any = {}

// Call after app.use(pinia) to mount each store instance to a unified export,
// for scenarios outside setup such as router guards
export const registerStore = () => {
	store.userStore = userStore()
	store.routerStore = routerStore()
	store.appStore = appStore()
	store.tabsStore = tabsStore()
}

export default store
