// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * Container command to reset the super admin password.
 * Shown in the login page's "forgot password"; the backend provides no online reset endpoint, so when the super admin password is forgotten,
 * ops runs this command in the host's docker/ directory (see main/web_api/reset_super_password.py).
 */
export const RESET_SUPER_PASSWORD_COMMAND =
	'docker compose exec web_api python -m web_api.reset_super_password'
