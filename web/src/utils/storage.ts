// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * window.localStorage permanent browser cache
 * @method setItem set cache
 * @method getItem get cache
 * @method removeItem remove cache
 * @method clear remove all cache
 */
export const Storage = {
	setItem(key: string, value: any) {
		if(typeof value == "object"){
			value = JSON.stringify(value);
		}
		window.localStorage.setItem(key, value)
	},
	getItem(key: string) {
		let json: any = window.localStorage.getItem(key)
		try {
			return JSON.parse(json);
		} catch(e) {
			return json;
		}
	},
	removeItem(key: string) {
		window.localStorage.removeItem(key)
	},
	clear() {
		window.localStorage.clear()
	}
}

/**
 * window.sessionStorage temporary browser cache
 * @method setItem set cache
 * @method getItem get cache
 * @method removeItem remove cache
 * @method clear remove all cache
 */
export const SessionStorage = {
	setItem(key: string, value: any) {
		if(typeof value == "object"){
			value = JSON.stringify(value);
		}
		window.sessionStorage.setItem(key, JSON.stringify(value))
	},
	getItem(key: string) {
		let json: any = window.sessionStorage.getItem(key)
		try {
			return JSON.parse(json);
		} catch(e) {
			return json;
		}
	},
	removeItem(key: string) {
		window.sessionStorage.removeItem(key)
	},
	clear() {
		window.sessionStorage.clear()
	}
}
