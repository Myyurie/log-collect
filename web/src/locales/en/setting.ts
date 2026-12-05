// Copyright 2026 Myyurie (https://github.com/Myyurie)
export default {
	setting: {
		system: {
			title: 'System Settings',
			sectionRetention: 'Log Retention',
			retentionDays: 'Log retention (days)',
			retentionPlaceholder: '0 means no cleanup',
			retentionHint: 'Logs older than this many days are cleaned up periodically. Default 0 keeps logs forever.',
			daysUnit: 'days',
			indefinite: 'No cleanup (keep forever)',
			save: 'Save',
			saved: 'System settings saved',
			invalidRange: 'Retention days must be an integer between 0 and 36500'
		},
		dateRange: {
			to: 'to',
			start: 'Start time',
			end: 'End time'
		},
		log: {
			total: 'Total {total}',
			time: 'Time',
			user: 'Operator',
			result: 'Result',
			success: 'Success',
			failed: 'Failed'
		},
		user: {
			title: 'User Management',
			total: 'Total {total}',
			create: 'New User',
			username: 'Username',
			selfTag: 'You',
			name: 'Name',
			globalRole: 'Global Role',
			roleSuper: 'Super Admin',
			roleViewer: 'Read-only',
			projectPerm: 'Project Permissions',
			permAll: 'Read/write on all projects',
			permNone: 'No project permissions',
			permOverrides: '{count} customized',
			status: 'Status',
			lastLogin: 'Last Login',
			operation: 'Actions',
			edit: 'Edit',
			delete: 'Delete',
			empty: 'No users yet. Click the top-right button to create one.',
			saveSuccess: 'Saved',
			createSuccess: 'Created',
			enabled: 'Enabled',
			disabled: 'Disabled',
			deleteTitle: 'Confirm Deletion',
			deleteConfirm:
				'Delete user "{name}"? The account will be invalidated immediately and cannot sign in.',
			deleted: 'Deleted'
		},
		userSet: {
			avatar: 'U',
			editTitle: 'Edit User',
			createTitle: 'New User',
			subtitle: 'Configure the global role and per-project permissions. Fields marked * are required',
			tabBase: 'Basic Info',
			tabPerms: 'Permissions',
			username: 'Username',
			name: 'Name',
			globalRole: 'Global Role',
			usernamePlaceholder: 'Login account',
			passwordLabel: 'Password',
			passwordEditLabel: 'Reset Password (leave blank to keep)',
			passwordPlaceholder: 'At least 8 characters with letters and digits',
			passwordEditPlaceholder: 'Leave blank to keep unchanged',
			optional: 'Optional',
			email: 'Email',
			roleSuperDesc: 'Super Admin (read/write all)',
			roleViewerDesc: 'Read-only user (no projects by default)',
			roleHint: 'Super admins can read and write all projects by default and need no per-project configuration; read-only users have no project permissions by default and must be assigned individually.',
			superHint: 'Super admins have read/write access to all projects and need no per-project configuration.',
			matrixCount: '{count} / {total} configured as read/write or read-only',
			matrixHint: 'Projects without explicit configuration grant read-only users no permissions and are not persisted.',
			noProjects: 'No projects',
			permRw: 'Read/write',
			permViewer: 'Read-only',
			permNone: 'No access',
			saveEdit: 'Save Changes',
			createConfirm: 'Create',
			usernameRequired: 'Please enter username',
			usernameLength: '3 to 64 characters',
			passwordRequired: 'Please enter password',
			passwordMin: 'At least 8 characters with both letters and digits',
			passwordNeedLetterDigit: 'Password must contain both letters and digits',
			emailInvalid: 'Invalid email format'
		},
		loginLog: {
			title: 'Login Logs',
			userPlaceholder: 'Operator (exact match)',
			client: 'Client',
			message: 'Message',
			empty: 'No matching login logs'
		},
		operationLog: {
			title: 'Operation Logs',
			method: 'Method',
			path: 'Endpoint',
			detail: 'Description',
			empty: 'No matching operation logs'
		}
	}
}
