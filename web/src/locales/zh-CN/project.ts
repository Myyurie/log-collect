// Copyright 2026 Myyurie (https://github.com/Myyurie)
/** Project management: project list, project edit dialog, AI assistant panel */
export default {
	project: {
		list: {
			title: '我的项目',
			count: '共 {total} 条',
			newProject: '新建项目',
			searchPlaceholder: '搜索项目名称、描述、日志根目录',
			cols: {
				name: '项目名称',
				source: '日志来源',
				description: '描述',
				initLoad: '初始加载',
				status: '状态',
				fileCount: '监控文件',
				lastActive: '最新捕获',
				createdAt: '创建时间',
				actions: '操作'
			},
			filesTitle: '监控文件',
			files: {
				colPath: '文件路径',
				colUpdatedAt: '最近更新',
				colRecords: '日志记录数',
				searchPlaceholder: '按文件名搜索',
				search: '搜索',
				empty: '暂无文件'
			},
			sourceContainer: 'docker-container：{name}',
			load: '加载',
			skip: '跳过',
			enabled: '启用',
			deleted: '已删除',
			edit: '编辑',
			classification: '分类',
			delete: '删除',
			restore: '恢复',
			empty: '暂无项目，点击右上角新建',
			saveSuccess: '保存成功',
			createSuccess: '创建成功',
			deletedSuccess: '已删除',
			restored: '已恢复「{name}」',
			deleteConfirm: '确认删除项目「{name}」？删除后不可在列表中看到。',
			deleteTitle: '删除确认',
			deleteButton: '删除'
		},

		set: {
			avatar: '项',
			titleEdit: '编辑项目',
			titleCreate: '新建项目',
			subtitle: '填写项目基础信息，带 * 为必填项',
			tabBase: '基本信息',
			tabRule: '规则引擎',
			name: '项目名称',
			namePlaceholder: '请输入项目名称',
			sourceType: '项目类型',
			sourceTypeFile: '日志文件',
			sourceTypeContainer: 'Docker 容器',
			sourceTypeFileDesc: '采集宿主机日志目录',
			sourceTypeContainerDesc: '经 docker-api 采集容器日志',
			typeLockHint: '项目类型创建后不可更改',
			rootPath: '日志根目录',
			rootPathPlaceholder: '例如 /var/log/myapp',
			container: '容器',
			containerPlaceholder: '请选择要采集的容器',
			containerOption: '{label}（{state}）',
			stdoutLevel: 'stdout 默认级别',
			stderrLevel: 'stderr 默认级别',
			levelFallbackPlaceholder: '未命中分类时使用',
			initLoad: '初始化历史日志',
			initLoadMax: '初始化日志条数上限',
			initLoadMaxHint: '首次采集时最多回补的历史条数；0 = 只从当前末尾开始',
			description: '项目描述',
			descriptionPlaceholder: '请输入项目描述（选填）',
			initOptions: {
				load: '加载',
				loadDesc: '启动时回读历史日志',
				skip: '跳过',
				skipDesc: '只从当前末尾开始'
			},
			filenamePattern: '文件名匹配正则',
			aiAssistant: 'AI助手',
			aiFilenameHint: '给出文件名示例，让 AI 生成匹配正则',
			filenamePatternPlaceholder: '如 \\.log$ 只收 .log 文件；留空 = 不按文件名过滤',
			splitPattern: '日志分割正则',
			aiSplitHint: '粘贴日志内容，让 AI 推断该填什么',
			splitPatternPlaceholder: '留空 = 按换行分割（一行一条日志）',
			dateFormats: '日期格式（可多选）',
			dateFormatsHint: '可自建规则，勾选的格式会依次尝试；留空或全部不匹配时直接使用采集时间。示例（鼠标悬停查看格式）：',
			dateFormatsPlaceholder: '选择或输入格式后回车，如 %H:%M:%S %Y-%m-%d',
			smartDate: '智能日期识别',
			smartDateTip: '从路径/文件名智能识别',
			dateFormatsTip: '根据日志内容匹配',
			pathDateFormat: '文件名路径日期格式（可选）',
			pathDateFormatPlaceholder: '如 %Y/%m/%d 匹配 /2026/12/02.log',
			defaultLevel: '默认级别',
			defaultLevelPlaceholder: '选填',
			defaultRuleName: '默认规则',
			clearRule: '清空规则引擎',
			confirmCreate: '确认创建',
			rules: {
				nameRequired: '请输入项目名称',
				nameLength: '长度在 1 到 64 个字符',
				rootPathRequired: '请输入日志根目录',
				rootPathMax: '不能超过 512 个字符',
				containerRequired: '请选择容器',
				descriptionMax: '不能超过 400 个字符'
			},
			validationFailed: '请先完成基本信息中的必填项',
			ruleEmptyConfirm: '您还未编辑规则引擎，确认操作保存吗？',
			ruleEmptyTitle: '提示',
			ruleEmptyConfirmButton: '确认保存',
			composeRestartTitle: '采集路径需重启生效',
			composeRestartConfirm:
				'请进入终端：<br/>' +
				'1. <code>cd</code> 到项目的 <b>docker</b> 目录<br/>' +
				'2. 运行 <code>docker compose up -d app</code><br/><br/>' +
				'使新的日志路径生效。',
			composeRestartDone: '知道了'
		},

		aiRule: {
			title: 'AI 辅助填写',
			collapse: '收起',
			tip: '粘贴一段日志内容（整份文本或开头若干条均可），AI 会推断日志分割正则与日期格式。识别结果只填进表单，保存前你可以随时改。',
			placeholder:
				'在此粘贴日志内容，例如：\n2026-09-27 10:12:33 ERROR [order] create failed\n2026-09-27 10:12:34 INFO [order] created',
			analyzing: 'AI 分析中…',
			submit: '提交分析',
			reasonTag: '推断依据',
			emptyWarning: '请先粘贴日志内容',
			success: 'AI 分析完成，已填入表单'
		},

		aiFilename: {
			title: 'AI 文件名正则助手',
			tip: '给出几个文件名示例，AI 会反推出一个匹配正则并填入表单。第一组是你要采集的文件（必填），第二组是不想匹配的（选填，例如 .gz、.bak、其他服务的日志）。',
			includeLabel: '想匹配的文件名',
			required: '必填',
			excludeLabel: '不想匹配的文件名',
			optional: '选填',
			includePlaceholder: '每行一个，例如：\napp-2026-09-27.log\napp-2026-09-26.log',
			excludePlaceholder: '每行一个，例如：\napp-2026-09-27.log.gz\napp-2026-09-27.log.bak',
			generating: 'AI 生成中…',
			submit: '生成并填入',
			emptyWarning: '请至少填写一个想匹配的文件名',
			success: '已填入正则，命中 {matched}/{total} 条示例{extra}',
			misfire: '，注意误伤了 {files}',
			listSeparator: '、'
		}
	}
}
