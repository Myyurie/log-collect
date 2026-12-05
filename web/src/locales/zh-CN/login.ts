// Copyright 2026 Myyurie (https://github.com/Myyurie)
/** Login page and change-password dialog */
export default {
	login: {
		title: '日志哨兵',
		subtitle: 'LogCollect 管理平台',
		usernamePlaceholder: '请输入用户名',
		passwordPlaceholder: '请输入密码',
		usernameRequired: '请输入用户名',
		passwordRequired: '请输入密码',
		submit: '登 录',
		forgot: '忘记密码',
		forgotTitle: '忘记密码',
		forgotTip: '请联系管理员重置密码，重置方式：运行命令',
		copy: '复制命令',
		copied: '命令已复制',
		copyFailed: '复制失败，请手动选择命令复制'
	},

	setup: {
		title: '初始化超级管理员',
		subtitle: '首次使用，请设置超级管理员账号',
		email: '邮箱',
		emailPlaceholder: '请输入邮箱（即登录账号）',
		emailRequired: '请输入邮箱',
		emailInvalid: '邮箱格式不正确',
		password: '密码',
		passwordPlaceholder: '请输入密码',
		passwordRequired: '请输入密码',
		confirm: '确认密码',
		confirmPlaceholder: '请再次输入密码',
		confirmRequired: '请再次输入密码',
		confirmMismatch: '两次输入的密码不一致',
		submit: '完成初始化',
		success: '初始化成功，请登录',
		footerHint: '初始化完成后请使用该邮箱和密码登录'
	},

	password: {
		avatar: '密',
		subtitle: '修改成功后需重新登录',
		old: '原密码',
		oldPlaceholder: '请输入原密码',
		oldRequired: '请输入原密码',
		new: '新密码',
		newRequired: '请输入新密码',
		lengthHint: '长度 8-128 位，含字母和数字',
		confirm: '确认新密码',
		confirmPlaceholder: '再次输入新密码',
		confirmRequired: '请再次输入新密码',
		mismatch: '两次输入的密码不一致',
		submit: '确认修改'
	},
}
