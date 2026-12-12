// Copyright 2026 Myyurie (https://github.com/Myyurie)
import base from './ja/base'
import login from './ja/login'
import project from './ja/project'
import classification from './ja/classification'
import log from './ja/log'
import analysis from './ja/analysis'
import notification from './ja/notification'
import setting from './ja/setting'
import llm from './ja/llm'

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
