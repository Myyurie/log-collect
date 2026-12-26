// Copyright 2026 Myyurie (https://github.com/Myyurie)
/** Project management: project list, project edit dialog, AI helper panels */
export default {
	project: {
		list: {
			title: 'My Projects',
			count: '{total} total',
			newProject: 'New Project',
			searchPlaceholder: 'Search project name, description or log root path',
			cols: {
				name: 'Project Name',
				source: 'Log Source',
				description: 'Description',
				initLoad: 'Initial Load',
				status: 'Status',
				fileCount: 'Monitored Files',
				lastActive: 'Last Captured',
				createdAt: 'Created At',
				actions: 'Actions'
			},
			filesTitle: 'Monitored Files',
			files: {
				colPath: 'File Path',
				colUpdatedAt: 'Last Update',
				colRecords: 'Log Records',
				searchPlaceholder: 'Search by filename',
				search: 'Search',
				empty: 'No files'
			},
			sourceContainer: 'docker-container: {name}',
			load: 'Load',
			skip: 'Skip',
			enabled: 'Enabled',
			deleted: 'Deleted',
			edit: 'Edit',
			classification: 'Classify',
			delete: 'Delete',
			restore: 'Restore',
			empty: 'No projects yet. Click New Project at the top right.',
			saveSuccess: 'Saved',
			createSuccess: 'Created',
			deletedSuccess: 'Deleted',
			restored: 'Restored "{name}"',
			deleteConfirm: 'Delete project "{name}"? It will no longer appear in the list.',
			deleteTitle: 'Confirm Delete',
			deleteButton: 'Delete'
		},

		set: {
			avatar: 'P',
			titleEdit: 'Edit Project',
			titleCreate: 'New Project',
			subtitle: 'Fill in the basic project information. Fields marked * are required.',
			tabBase: 'Basic Info',
			tabRule: 'Rule Engine',
			name: 'Project Name',
			namePlaceholder: 'Enter project name',
			sourceType: 'Project Type',
			sourceTypeFile: 'Log Files',
			sourceTypeContainer: 'Docker Container',
			sourceTypeFileDesc: 'Collect logs from a host directory',
			sourceTypeContainerDesc: 'Collect container logs via docker-api',
			typeLockHint: 'Project type cannot be changed after creation',
			rootPath: 'Log Root Path',
			rootPathPlaceholder: 'e.g. /var/log/myapp',
			container: 'Container',
			containerPlaceholder: 'Select the container to collect',
			containerOption: '{label} ({state})',
			stdoutLevel: 'Default stdout Level',
			stderrLevel: 'Default stderr Level',
			levelFallbackPlaceholder: 'Used when no classification matches',
			initLoad: 'Load Historical Logs',
			initLoadMax: 'Max Historical Logs to Load',
			initLoadMaxHint:
				'Maximum historical entries to backfill on first collection; 0 = start from the current end only',
			description: 'Project Description',
			descriptionPlaceholder: 'Enter project description (optional)',
			initOptions: {
				load: 'Load',
				loadDesc: 'Read historical logs on startup',
				skip: 'Skip',
				skipDesc: 'Start from the current end only'
			},
			filenamePattern: 'Filename Match Regex',
			aiAssistant: 'AI Assistant',
			aiFilenameHint: 'Provide filename examples and let AI generate a matching regex',
			filenamePatternPlaceholder:
				'e.g. \\.log$ for .log files only; empty = no filename filtering',
			splitPattern: 'Log Split Regex',
			aiSplitHint: 'Paste log content and let AI infer what to fill in',
			splitPatternPlaceholder:
				'Empty = split by newline (one log entry per line)',
			dateFormats: 'Date Formats (multi-select)',
			dateFormatsHint:
				'You can add your own format. Selected formats are tried in order; if empty or nothing matches, the collection time is used. Examples (hover to see the format):',
			dateFormatsPlaceholder: 'Pick or type a format and press Enter, e.g. %H:%M:%S %Y-%m-%d',
			smartDate: 'Smart Date Detection',
			smartDateTip: 'Detect from path / filename',
			dateFormatsTip: 'Matched against the log content',
			pathDateFormat: 'Path Date Format (optional)',
			pathDateFormatPlaceholder: 'e.g. %Y/%m/%d matches /2026/12/02.log',
			defaultLevel: 'Default Level',
			defaultLevelPlaceholder: 'Optional',
			defaultRuleName: 'Default Rule',
			clearRule: 'Clear Rule Engine',
			confirmCreate: 'Create',
			rules: {
				nameRequired: 'Please enter project name',
				nameLength: 'Length must be between 1 and 64 characters',
				rootPathRequired: 'Please enter log root path',
				rootPathMax: 'Cannot exceed 512 characters',
				containerRequired: 'Please select a container',
				descriptionMax: 'Cannot exceed 400 characters'
			},
			validationFailed: 'Please complete the required fields in Basic Info first',
			ruleEmptyConfirm: 'You have not edited the rule engine. Save anyway?',
			ruleEmptyTitle: 'Notice',
			ruleEmptyConfirmButton: 'Save',
			composeRestartTitle: 'Restart Required',
			composeRestartConfirm:
				'Open a terminal and:<br/>' +
				'1. <code>cd</code> into the project\'s <b>docker</b> directory<br/>' +
				'2. Run <code>docker compose up -d app</code><br/><br/>' +
				'to apply the new log path.',
			composeRestartDone: 'Got it'
		},

		aiRule: {
			title: 'AI-Assisted Fill',
			collapse: 'Collapse',
			tip: 'Paste a block of log content (a full file or just the first few entries). AI will infer the log split regex and date formats. Results only fill the form; you can change them before saving.',
			placeholder:
				'Paste log content here, e.g.:\n2026-09-27 10:12:33 ERROR [order] create failed\n2026-09-27 10:12:34 INFO [order] created',
			analyzing: 'Analyzing…',
			submit: 'Analyze',
			reasonTag: 'Reasoning',
			emptyWarning: 'Please paste log content first',
			success: 'Analysis complete. The form has been filled in.'
		},

		aiFilename: {
			title: 'AI Filename Regex Assistant',
			tip: 'Provide a few filename examples and AI will derive a matching regex for the form. The first group is the files to collect (required); the second is files to exclude (optional, e.g. .gz, .bak, logs from other services).',
			includeLabel: 'Filenames to Match',
			required: 'Required',
			excludeLabel: 'Filenames to Exclude',
			optional: 'Optional',
			includePlaceholder: 'One per line, e.g.:\napp-2026-09-27.log\napp-2026-09-26.log',
			excludePlaceholder:
				'One per line, e.g.:\napp-2026-09-27.log.gz\napp-2026-09-27.log.bak',
			generating: 'Generating…',
			submit: 'Generate and Fill',
			emptyWarning: 'Please provide at least one filename to match',
			success: 'Pattern applied: matched {matched}/{total} examples{extra}',
			misfire: '; note it also matched {files}',
			listSeparator: ', '
		}
	}
}
