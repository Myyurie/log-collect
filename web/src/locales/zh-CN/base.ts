// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * Simplified Chinese messages. Keys are layered as "module.location", mirroring locales/en.ts one-to-one.
 */
export default {
	// ===== Common =====
	common: {
		confirm: '确认',
		cancel: '取消',
		save: '保存',
		reset: '重置',
		search: '搜索',
		refresh: '刷新',
		loading: '加载中',
		empty: '暂无数据',
		scrollLeft: '向左滚动，也可以使用鼠标滚轮',
		scrollRight: '向右滚动，也可以使用鼠标滚轮',
		underConstruction: '页面开发中，敬请期待',
		refreshTokenFailed: '刷新 token 失败',
		loginExpired: '登录已过期，请重新登录',
		requestFailed: '请求失败',
		networkError: '网络错误，请稍后重试',
		invalidEmail: '邮箱格式不正确',
		passwordTooShort: '密码至少 {len} 位',
		passwordNeedLetterDigit: '密码需同时包含字母和数字',
		close: '关闭',
		operationFailed: '操作失败',
		gotIt: '知道了',
		aiProviderMissing: 'AI 供应商未配置',
		goConfigure: '前往配置',
		unit: {
			item: '条',
			count: '个',
			piece: '项'
		}
	},


	// ===== Sidebar menu =====
	menu: {
		home: '首页',
		overview: '首页',
		project: '项目管理',
		projectList: '我的项目',
		classification: '日志分类',
		logs: '日志管理',
		logQuery: '日志查询',
		analysis: '分析报告',
		notification: '通知管理',
		notificationConfig: '配置',
		notificationChannel: '通道',
		systemLog: '系统日志',
		loginLog: '登录日志',
		operationLog: '操作日志',
		settings: '配置',
		userManage: '用户管理',
		llmProvider: 'AI模型供应商',
		systemConfig: '系统配置',
		noChild: '该菜单暂无子页面'
	},

	// ===== Layout shell =====
	shell: {
		refresh: '刷新',
		pageRefreshed: '页面已刷新',
		expandSidebar: '展开侧边栏',
		collapseSidebar: '收起侧边栏',
		home: '首页',
		refreshTab: '刷新当前页',
		closeTab: '关闭当前页',
		closeOtherTabs: '关闭其他页',
		closeAllTabs: '关闭全部页'
	},

	// ===== User menu =====
	user: {
		changePassword: '修改密码',
		changeLanguage: '更换语言',
		logout: '退出登录',
		loggedOut: '已退出登录',
		notLoggedIn: '未登录',
		passwordChanged: '密码已修改，请重新登录',
		languageZh: '简体中文',
		languageEn: 'English',
		languageJa: '日本語',
		themeLight: '明亮模式',
		themeDark: '暗黑模式'
	},

	// ===== Overview (home · data summary) =====
	overview: {
		title: '数据概览',
		updatedAt: '更新于 {time}',

		kpi: {
			todayTotal: '今日日志',
			todayError: '今日 error',
			todayWarn: '今日 warn',
			todaySent: '今日推送',
			projectCount: '启用项目',
			monitoredFiles: '监控文件'
		},

		health: {
			panelTitle: '运行状况',
			collectorTitle: '日志采集',
			collectorRunning: '当前采集程序运行状态良好',
			collectorInit: '采集程序正在初始化，正在扫描并登记日志文件',
			// Medium latency (yellow): above LATENCY_OK_SECONDS
			collectorFair: '当前采集程序运行状态中等',
			badgeFair: '延迟偏高',
			// Poor latency (orange): above LATENCY_SLOW_SECONDS
			collectorPoor: '当前采集程序运行状态较差',
			badgePoor: '延迟过高',
			// Appends ", collection latency X" after {status}
			collectorWithLatency: '{status}，采集延迟 {latency}',
			collectorStopped: '请检查采集程序的运行状态',
			badgeRunning: '运行中',
			badgeInit: '初始化中',
			badgeStopped: '已停止',
			diskTotal: '总容量',
			diskFree: '可用',
			chUsed: 'ClickHouse 占用',
			diskLabel: '磁盘 {path}',
			cpuCores: '逻辑核数',
			cpuLoad: '当前负载',
			cpuLabel: 'CPU 负载',
			memUsed: '已用',
			memTotal: '总量',
			memLabel: '内存占用'
		},

		trend: {
			title: '24 小时日志趋势',
			subtitle: '按级别堆叠',
			empty: '近 24 小时无日志',
			seriesUnit: '{value} 条'
		},

		latestErrors: {
			title: '最新 error 日志',
			more: '查看更多',
			empty: '暂无 error 日志'
		},

		latestNotifications: {
			title: '最近推送',
			empty: '暂无推送记录',
			statusSent: '成功',
			statusFailed: '失败'
		}
	},

	// ===== Backend error messages (keys match main/i18n/catalog.py) =====
	errors: {
		'error.internal': '服务器内部错误',
		'error.validation.failed': '参数校验失败',
		'error.auth.invalid_token': 'token 无效或已过期',
		'error.auth.session_expired': '会话已失效，请重新登录',
		'error.auth.credentials_stale': '凭证已失效，请重新登录',
		'error.auth.bad_credentials': '用户名或密码错误',
		'error.auth.locked': '尝试次数过多，账号已临时锁定，请稍后再试',
		'error.permission.denied': '无权限执行此操作',
		'error.permission.super_required': '需要超级管理员权限',
		'error.not_found.project': '项目不存在',
		'error.not_found.resource': '资源不存在',
		'error.project.type_immutable': '项目类型创建后不可更改',
		'error.project.container_no_root_path': '容器类型项目不使用日志根目录',
		'error.project.container_no_rule_engine': '容器类型项目不使用规则引擎',
		'error.classification.matcher_required': '匹配正则与关键词至少填一个'
	}
}
