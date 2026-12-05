// Copyright 2026 Myyurie (https://github.com/Myyurie)
import base from './zh-CN/base'
import login from './zh-CN/login'
import project from './zh-CN/project'
import classification from './zh-CN/classification'
import log from './zh-CN/log'
import analysis from './zh-CN/analysis'
import notification from './zh-CN/notification'
import setting from './zh-CN/setting'
import llm from './zh-CN/llm'

// Each module exports an object (e.g. { project: {...}, classification: {...} });
// spreading here keeps the full key paths unchanged (e.g. project.list.title)
export default {
	...base,
	...login,
	...project,
	...classification,
	...log,
	...analysis,
	...notification,
	...setting,
	...llm
}
