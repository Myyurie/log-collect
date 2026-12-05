// Copyright 2026 Myyurie (https://github.com/Myyurie)
import base from './en/base'
import login from './en/login'
import project from './en/project'
import classification from './en/classification'
import log from './en/log'
import analysis from './en/analysis'
import notification from './en/notification'
import setting from './en/setting'
import llm from './en/llm'

// Each module exports an object (e.g. { project: {...}, classification: {...} });
// spreading here keeps the full key paths unchanged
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
