# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Message catalog: bilingual table of user-visible text.

Key convention `<domain>.<semantic>`; values support str.format placeholders.
When adding text, fill in both languages, otherwise it falls back to Chinese.
"""

MESSAGES: dict[str, dict[str, str]] = {
    # ---------- General ----------
    "error.internal": {
        "zh-CN": "服务器内部错误",
        "en": "Internal server error",
    },
    "error.validation.failed": {
        "zh-CN": "参数校验失败",
        "en": "Invalid request parameters",
    },
    # ---------- Authentication ----------
    "error.auth.invalid_token": {
        "zh-CN": "token 无效或已过期",
        "en": "Invalid or expired token",
    },
    "error.auth.token_invalid": {
        "zh-CN": "token 无效",
        "en": "Invalid token",
    },
    "error.auth.token_session_mismatch": {
        "zh-CN": "token 与会话不匹配",
        "en": "Token does not match the session",
    },
    "error.auth.session_expired": {
        "zh-CN": "会话已失效，请重新登录",
        "en": "Session expired, please sign in again",
    },
    "error.auth.credentials_stale": {
        "zh-CN": "凭证已失效，请重新登录",
        "en": "Credentials are no longer valid, please sign in again",
    },
    "error.auth.failed": {
        "zh-CN": "认证失败",
        "en": "Authentication failed",
    },
    "error.auth.bad_credentials": {
        "zh-CN": "用户名或密码错误",
        "en": "Incorrect username or password",
    },
    "error.auth.locked": {
        "zh-CN": "尝试次数过多，账号已临时锁定，请稍后再试",
        "en": "Too many attempts. Account temporarily locked, please try again later.",
    },
    "error.auth.admin_disabled": {
        "zh-CN": "管理员不存在或已禁用",
        "en": "Administrator does not exist or is disabled",
    },
    "error.auth.refresh_invalid": {
        "zh-CN": "refresh token 无效或已过期",
        "en": "Invalid or expired refresh token",
    },
    "error.auth.refresh_revoked": {
        "zh-CN": "refresh token 已失效",
        "en": "Refresh token is no longer valid",
    },
    # ---------- First-time setup ----------
    "error.setup.already_initialized": {
        "zh-CN": "系统已完成初始化，请直接登录",
        "en": "Setup already completed, please sign in directly",
    },
    # ---------- Permissions ----------
    "error.permission.denied": {
        "zh-CN": "无权限执行此操作",
        "en": "Permission denied",
    },
    "error.permission.super_required": {
        "zh-CN": "需要超级管理员权限",
        "en": "Super administrator required",
    },
    "error.permission.roles_required": {
        "zh-CN": "缺少权限 : {roles}",
        "en": "Missing permission: {roles}",
    },
    "error.permission.project_denied": {
        "zh-CN": "项目 {project_id} 权限不足（当前: {role}）",
        "en": "Insufficient permission on project {project_id} (current: {role})",
    },
    "error.permission.project_write_denied": {
        "zh-CN": "项目 {project_id} 无写权限",
        "en": "No write permission on project {project_id}",
    },
    # ---------- Resources ----------
    "error.not_found.resource": {
        "zh-CN": "资源不存在",
        "en": "Resource not found",
    },
    "error.not_found.project": {
        "zh-CN": "项目不存在",
        "en": "Project not found",
    },
    "error.not_found.classification": {
        "zh-CN": "分类不存在",
        "en": "Classification not found",
    },
    "error.not_found.admin": {
        "zh-CN": "管理员不存在",
        "en": "Administrator not found",
    },
    "error.not_found.log_record": {
        "zh-CN": "日志不存在",
        "en": "Log record not found",
    },
    "error.not_found.notification_channel": {
        "zh-CN": "通知通道不存在",
        "en": "Notification channel not found",
    },
    "error.not_found.notification_config": {
        "zh-CN": "通知配置不存在",
        "en": "Notification config not found",
    },
    "error.not_found.provider": {
        "zh-CN": "供应商不存在",
        "en": "Provider not found",
    },
    # ---------- AI providers ----------
    "error.ai.provider_missing": {
        "zh-CN": "尚未启用模型供应商，请先在「AI模型供应商」中配置并开启一个",
        "en": "No model provider is enabled. Configure and enable one in AI Providers first",
    },
    "error.ai.model_missing": {
        "zh-CN": "生效的模型供应商还没有选择模型，请先编辑它并勾选一个模型",
        "en": "The active provider has no model selected. Edit it and pick a model first",
    },
    # ---------- Projects ----------
    "error.project.type_immutable": {
        "zh-CN": "项目类型创建后不可更改",
        "en": "Project type cannot be changed after creation",
    },
    "error.project.container_no_root_path": {
        "zh-CN": "容器类型项目不使用日志根目录",
        "en": "Container projects do not use a log root path",
    },
    "error.project.container_no_rule_engine": {
        "zh-CN": "容器类型项目不使用规则引擎",
        "en": "Container projects do not use the rule engine",
    },
    "error.project.file_no_container": {
        "zh-CN": "文件类型项目不接受容器配置",
        "en": "File projects do not accept container settings",
    },
    "error.project.last_super_protected": {
        "zh-CN": "系统需保留至少一个启用的超级管理员，无法删除该账号",
        "en": "At least one active super administrator must remain",
    },
    "error.project.last_super_demote": {
        "zh-CN": "系统需保留至少一个启用的超级管理员，无法降级或禁用该账号",
        "en": "At least one active super administrator must remain; cannot demote or disable this account",
    },
    "error.project.admin_enable_forbidden": {
        "zh-CN": "仅超级管理员可启用或停用项目",
        "en": "Only a super administrator can enable or disable projects",
    },
    # ---------- Classifications ----------
    "error.classification.matcher_required": {
        "zh-CN": "匹配正则与关键词至少填一个",
        "en": "At least one of match pattern and keywords is required",
    },
    "error.classification.level_invalid": {
        "zh-CN": "不支持的日志级别: {value}",
        "en": "Unsupported log level: {value}",
    },
    # ---------- Users / providers / notifications ----------
    "error.admin.username_exists": {
        "zh-CN": "用户名已存在",
        "en": "Username already exists",
    },
    "error.admin.wrong_password": {
        "zh-CN": "原密码错误",
        "en": "Incorrect current password",
    },
    "error.provider.name_exists": {
        "zh-CN": "供应商名称已存在: {name}",
        "en": "Provider name already exists: {name}",
    },
    "error.channel.name_exists": {
        "zh-CN": "通道名称已存在: {name}",
        "en": "Channel name already exists: {name}",
    },
    "error.config.name_exists": {
        "zh-CN": "配置名称已存在: {name}",
        "en": "Config name already exists: {name}",
    },
    # ---------- Operation results ----------
    "ok.created": {
        "zh-CN": "创建成功",
        "en": "Created",
    },
    "ok.deleted": {
        "zh-CN": "已删除",
        "en": "Deleted",
    },
    "ok.logged_out": {
        "zh-CN": "已登出",
        "en": "Signed out",
    },
    "ok.password_changed": {
        "zh-CN": "密码已修改，请重新登录",
        "en": "Password changed, please sign in again",
    },
    "ok.saved": {
        "zh-CN": "保存成功",
        "en": "Saved",
    },
    "ok.test_ok": {
        "zh-CN": "测试成功",
        "en": "Test succeeded",
    },
    "ok.switched": {
        "zh-CN": "切换成功",
        "en": "Switched",
    },
    "ok.analysis_started": {
        "zh-CN": "分析已开始",
        "en": "Analysis started",
    },
    "ok.cancelled": {
        "zh-CN": "已取消",
        "en": "Cancelled",
    },
    "ok.ai_rule_filled": {
        "zh-CN": "AI辅助规则填入完成",
        "en": "AI rule suggestions applied",
    },
    "ok.ai_filename_generated": {
        "zh-CN": "AI 已生成文件名匹配正则",
        "en": "AI generated the filename pattern",
    },
    "ok.ai_classification_count": {
        "zh-CN": "AI 已给出 {count} 条分类建议",
        "en": "AI suggested {count} classification(s)",
    },
    # ---------- Audit log details ----------
    "audit.admin.create": {"zh-CN": "创建管理员", "en": "Create administrator"},
    "audit.admin.update": {"zh-CN": "更新管理员", "en": "Update administrator"},
    "audit.admin.delete": {"zh-CN": "删除管理员", "en": "Delete administrator"},
    "audit.channel.create": {"zh-CN": "新增通知通道 {name}", "en": "Create notification channel {name}"},
    "audit.channel.update": {"zh-CN": "更新通知通道 {name}", "en": "Update notification channel {name}"},
    "audit.channel.delete": {"zh-CN": "删除通知通道", "en": "Delete notification channel"},
    "audit.channel.restore": {"zh-CN": "恢复通知通道 {name}", "en": "Restore notification channel {name}"},
    "audit.config.create": {"zh-CN": "新增通知配置 {name}", "en": "Create notification config {name}"},
    "audit.config.update": {"zh-CN": "更新通知配置 {name}", "en": "Update notification config {name}"},
    "audit.config.delete": {"zh-CN": "删除通知配置", "en": "Delete notification config"},
    "audit.config.restore": {"zh-CN": "恢复通知配置 {name}", "en": "Restore notification config {name}"},
    "audit.project.create": {"zh-CN": "新增项目 {name}", "en": "Create project {name}"},
    "audit.project.update": {"zh-CN": "更新项目 {name}", "en": "Update project {name}"},
    "audit.project.delete": {"zh-CN": "删除项目", "en": "Delete project"},
    "audit.classification.create": {"zh-CN": "新增分类 {name}", "en": "Create classification {name}"},
    "audit.classification.update": {"zh-CN": "更新分类 {name}", "en": "Update classification {name}"},
    "audit.classification.delete": {"zh-CN": "删除分类 {name}", "en": "Delete classification {name}"},
    "audit.provider.create": {"zh-CN": "新增LLM供应商 {name}", "en": "Create LLM provider {name}"},
    "audit.provider.update": {"zh-CN": "更新LLM供应商 {name}", "en": "Update LLM provider {name}"},
    "audit.provider.delete": {"zh-CN": "删除LLM供应商 {name}", "en": "Delete LLM provider {name}"},
    "audit.provider.restore": {"zh-CN": "恢复LLM供应商 {name}", "en": "Restore LLM provider {name}"},
    "audit.provider.enable": {"zh-CN": "启用LLM供应商 {name}", "en": "Enable LLM provider {name}"},
    "audit.provider.disable": {"zh-CN": "停用LLM供应商 {name}", "en": "Disable LLM provider {name}"},
    "audit.docker.run": {"zh-CN": "运行容器 {name}（{image}）", "en": "Run container {name} ({image})"},
    "audit.system.update_retention": {"zh-CN": "日志保留 {days} 天", "en": "Log retention {days} day(s)"},
    "audit.system.disable_cleanup": {"zh-CN": "关闭日志清理", "en": "Disable log cleanup"},
    "login.locked": {"zh-CN": "账号已锁定，尝试次数过多", "en": "Account locked: too many attempts"},
    "login.bad_credentials": {"zh-CN": "用户名或密码错误", "en": "Incorrect username or password"},
    "login.no_account": {"zh-CN": "账号不存在或已禁用", "en": "Account does not exist or is disabled"},
    # ---------- Validation ----------
    "error.validation.time_range": {"zh-CN": "开始时间不能晚于结束时间", "en": "Start time must not be later than end time"},
    "error.validation.matcher_required": {"zh-CN": "匹配正则与关键词至少填一个", "en": "At least one of match pattern and keywords is required"},
    "error.validation.project_root_required": {"zh-CN": "文件类型项目必须填写 root_path", "en": "File projects must set root_path"},
    "error.validation.project_no_container": {"zh-CN": "文件类型项目不接受 container 配置", "en": "File projects do not accept container settings"},
    "error.validation.project_container_required": {"zh-CN": "容器类型项目必须选择容器", "en": "Container projects must select a container"},
    "error.validation.project_no_rule_engine": {"zh-CN": "容器类型项目不使用规则引擎，请留空", "en": "Container projects do not use the rule engine"},
    "error.validation.format_too_long": {"zh-CN": "时间格式过长: {fmt}", "en": "Time format too long: {fmt}"},
    "error.validation.format_bad_directive": {"zh-CN": "时间格式 {fmt} 含不支持的指令: {directives}", "en": "Time format {fmt} contains unsupported directives: {directives}"},
    "error.validation.timezone_invalid": {"zh-CN": "不支持的时区: {value}", "en": "Unsupported timezone: {value}"},
    # ---------- LLM ----------
    "error.llm.truncated": {"zh-CN": "输出被截断（达到 max_tokens={max_tokens} 上限，{detail}）。请重试，或改用上限更高 / 不进行长思考的模型", "en": "Output truncated (hit max_tokens={max_tokens} limit, {detail}). Retry, or use a model with a higher limit / no long reasoning"},
    "error.llm.truncated_empty": {"zh-CN": "未生成任何正文", "en": "no body generated"},
    "error.llm.truncated_short": {"zh-CN": "正文仅 {chars} 字符", "en": "body only {chars} chars"},
    "error.llm.models_unsupported": {"zh-CN": "{name} 不支持拉取模型列表", "en": "{name} does not support listing models"},
    "error.llm.request_failed": {"zh-CN": "请求失败: {error}", "en": "Request failed: {error}"},
    "error.llm.endpoint_unavailable": {"zh-CN": "{what}不可用，已尝试: {tried}", "en": "{what} unavailable, tried: {tried}"},
    "error.llm.bad_response": {"zh-CN": "响应结构异常: {data}", "en": "Unexpected response structure: {data}"},
    "error.llm.http_status": {"zh-CN": "HTTP {code}: {snippet}", "en": "HTTP {code}: {snippet}"},
    "error.llm.bad_regex": {"zh-CN": "AI 给出的{what}不是合法正则: {error}", "en": "AI-provided {what} is not a valid regex: {error}"},
    "what.split_pattern": {"zh-CN": "日志分割正则", "en": "log split regex"},
    "what.filename_pattern": {"zh-CN": "文件名匹配正则", "en": "filename match regex"},
    "what.model_list_endpoint": {"zh-CN": "模型列表接口", "en": "model list endpoint"},
    "what.endpoint": {"zh-CN": "接口", "en": "endpoint"},
    "ai.reject.unsupported_directive": {"zh-CN": "{fmt}（不支持指令 {directives}）", "en": "{fmt} (unsupported directives: {directives})"},
    "ai.reject.unparseable": {"zh-CN": "{fmt}（无法解析）", "en": "{fmt} (unparseable)"},
    "ai.reject.no_sample_match": {"zh-CN": "{fmt}（在日志样本里匹配不到）", "en": "{fmt} (no match in the log sample)"},
    "ai.skip.not_object": {"zh-CN": "第{index}条不是对象", "en": "item {index} is not an object"},
    "ai.skip.no_name": {"zh-CN": "第{index}条缺少名称", "en": "item {index} is missing a name"},
    "ai.skip.no_matcher": {"zh-CN": "「{name}」缺少匹配正则和关键词", "en": "\"{name}\" is missing both match pattern and keywords"},
    "ai.skip.bad_regex": {"zh-CN": "「{name}」的正则不合法({error})", "en": "\"{name}\" has an invalid regex ({error})"},
    "ai.reason.rejected_appended": {"zh-CN": "{reason}（{detail}，已忽略）", "en": "{reason} ({detail}, ignored)"},
    # ---------- Alert notification content ----------
    "notif.title": {"zh-CN": "[{app}]-【{project}】告警", "en": "[{app}]-[{project}] Alert"},
    "notif.project": {"zh-CN": "项目: {name}", "en": "Project: {name}"},
    "notif.level": {"zh-CN": "级别: {level}", "en": "Level: {level}"},
    "notif.window": {"zh-CN": "窗口: 最近 {minutes} 分钟", "en": "Window: last {minutes} min"},
    "notif.error_fingerprint": {"zh-CN": "错误指纹: {key}", "en": "Error fingerprint: {key}"},
    "notif.occurrences": {"zh-CN": "出现次数: {count}", "en": "Occurrences: {count}"},
    "notif.sample": {"zh-CN": "样本内容:\n{sample}", "en": "Sample:\n{sample}"},
    "notif.type_count": {"zh-CN": "错误类型数: {types}，日志总数: {total}", "en": "Error types: {types}, total logs: {total}"},
    "notif.summary_line": {"zh-CN": "{i}. [{fp}] 次数 {count}，样本: {sample}", "en": "{i}. [{fp}] count {count}, sample: {sample}"},
    "notif.more_errors": {"zh-CN": "... 及另外 {count} 个错误", "en": "... and {count} more errors"},
    # Agent prompt placeholder shown to the user (copied into AI coding tools)
    "ai.empty.none": {"zh-CN": "（暂无）", "en": "(none)"},
    "error.llm.unexpected_structure": {"zh-CN": "AI 返回结构不符合预期: {data}", "en": "AI returned an unexpected structure: {data}"},
    "error.provider.fetch_models_failed": {"zh-CN": "拉取模型列表失败: {error}", "en": "Failed to fetch model list: {error}"},
    "error.docker.unreachable": {"zh-CN": "Docker 代理不可达: {error}", "en": "Docker proxy unreachable: {error}"},
    "error.docker.bad_status": {"zh-CN": "Docker 代理返回 {status}: {detail}", "en": "Docker proxy returned {status}: {detail}"},
    "error.docker.failed": {"zh-CN": "Docker 操作失败", "en": "Docker operation failed"},
    "error.docker.unknown": {"zh-CN": "未知错误", "en": "Unknown error"},
    "error.llm.unsupported_format": {"zh-CN": "不支持的 API 格式: {format}", "en": "Unsupported API format: {format}"},
    "error.llm.api_call_failed": {"zh-CN": "AI 调用失败: {error}", "en": "AI call failed: {error}"},
    "error.llm.json_unparseable": {"zh-CN": "AI 返回内容无法解析为 JSON", "en": "AI response could not be parsed as JSON"},
    "error.llm.no_split_pattern": {"zh-CN": "AI 未给出日志分割正则，请重试或换用更强的模型", "en": "AI did not provide a split pattern; retry or use a stronger model"},
    "error.llm.no_suggestions": {"zh-CN": "AI 未给出任何分类建议，请重试或换用更强的模型", "en": "AI provided no classification suggestions; retry or use a stronger model"},
    "error.llm.rule_engine_missing": {"zh-CN": "该项目尚未配置规则引擎，请先在项目编辑页的「规则引擎」中配置", "en": "This project has no rule engine configured yet; configure it on the project edit page first"},
    "error.llm.split_pattern_missing": {"zh-CN": "该项目的规则引擎缺少「日志分割正则」，请先补全后再使用 AI 助手进行分类", "en": "This project's rule engine lacks a split pattern; complete it before using the AI assistant"},
    "error.llm.need_filename_sample": {"zh-CN": "请至少填写一个想匹配的文件名示例", "en": "Provide at least one filename example to match"},
    "error.llm.no_pattern": {"zh-CN": "AI 未给出正则，请重试或换用更强的模型", "en": "AI did not provide a pattern; retry or use a stronger model"},
    "error.llm.pattern_missed": {"zh-CN": "AI 给出的正则漏掉了想匹配的样例（{missed}），请重试或补充更明确的示例", "en": "The AI pattern missed examples that should match ({missed}); retry or add clearer examples"},
    "error.llm.no_features": {"zh-CN": "AI 未能给出可用的日志特征正则，请重试或换用更强的模型", "en": "AI could not produce a usable log feature regex; retry or use a stronger model"},
    "error.llm.bad_analysis": {"zh-CN": "AI 归因结果结构不符合预期", "en": "AI analysis result has an unexpected structure"},
    "analysis.failed.interrupted": {"zh-CN": "分析进程已中断（服务可能已重启），请重新提交", "en": "Analysis was interrupted (the service may have restarted); please resubmit"},
    "analysis.failed.cancelled": {"zh-CN": "分析已被取消", "en": "Analysis was cancelled"},
    "analysis.failed.admin_missing": {"zh-CN": "发起分析的管理员不存在", "en": "The administrator who started the analysis does not exist"},
    "analysis.failed.no_logs": {"zh-CN": "该筛选条件下没有日志，请调整时间范围或日志级别", "en": "No logs match these filters; adjust the time range or log levels"},
    "analysis.failed.provider_invalid": {"zh-CN": "运行期间模型供应商配置已失效，请检查「AI模型供应商」后重新提交", "en": "The model provider config became invalid during the run; check AI Providers and resubmit"},
    "analysis.failed.exception": {"zh-CN": "分析过程发生异常，请稍后重试", "en": "An error occurred during analysis; please retry later"},
    "error.llm.suggestions_invalid": {"zh-CN": "AI 给出的分类建议都不合法（{detail}），请重试", "en": "All AI classification suggestions were invalid ({detail}); please retry"},
    "error.llm.no_rule_fmt": {"zh-CN": "AI 判定日志含日期但未给出可用的时间格式{detail}", "en": "AI decided the log has dates but gave no usable time format{detail}"},
    "error.llm.rejected_formats": {"zh-CN": "（被丢弃的格式：{formats}）", "en": "(discarded formats: {formats})"},
    # ---------- Providers / key ----------
    "error.provider.select_model_first": {"zh-CN": "请先在编辑中勾选一个模型再启用该供应商", "en": "Select a model in the editor before enabling this provider"},
    "error.provider.no_api_key": {"zh-CN": "未提供有效的 api_key，且没有可复用的已保存配置", "en": "No valid api_key provided and no saved config to reuse"},
    "error.provider.not_found_for_key": {"zh-CN": "供应商不存在，无法复用已保存的 api_key", "en": "Provider not found; cannot reuse the saved api_key"},
    "error.provider.no_saved_key": {"zh-CN": "该供应商尚未保存 api_key，请先填写", "en": "This provider has no api_key saved yet; please fill it in"},
    "error.provider.key_undecryptable": {"zh-CN": "已保存的 api_key 无法解密，请重新填写密钥", "en": "The saved api_key cannot be decrypted; please re-enter the key"},
    "error.provider.model_not_in_list": {"zh-CN": "模型 {model} 不在该供应商的模型列表中", "en": "Model {model} is not in this provider's model list"},
    # ---------- Notifications ----------
    "error.channel.unimplemented": {"zh-CN": "未实现的通知通道类型: {type}", "en": "Unimplemented notification channel type: {type}"},
    "error.channel.config_incomplete": {"zh-CN": "通道配置不完整：{detail}", "en": "Channel config incomplete: {detail}"},
    "error.channel.send_failed": {"zh-CN": "发送失败：{error}", "en": "Send failed: {error}"},
    "error.channel.disabled": {"zh-CN": "通知通道不存在或已禁用", "en": "Notification channel not found or disabled"},
    "error.config.channel_bound": {"zh-CN": "配置{names}已绑定该通道，请先解除", "en": "Config(s) {names} are bound to this channel; unbind them first"},
    "error.config.project_write_denied": {"zh-CN": "以下项目无写权限: {projects}", "en": "No write permission on projects: {projects}"},
    "error.config.project_missing": {"zh-CN": "项目不存在: {projects}", "en": "Projects not found: {projects}"},
    "error.config.level_invalid": {"zh-CN": "非法的日志级别: {levels}", "en": "Invalid log levels: {levels}"},
    "error.config.docker_unconfigured": {"zh-CN": "Docker 代理未配置（DOCKER_API_URL 为空）", "en": "Docker proxy not configured (DOCKER_API_URL is empty)"},
    "error.crypto.key_undecryptable": {"zh-CN": "api_key 解密失败（密钥文件可能已更换）", "en": "api_key decryption failed (the key file may have changed)"},
    "error.crypto.key_file_create": {"zh-CN": "无法创建 LLM 密钥文件 {path}: {exc}。请确认挂载点可写，或显式设置 LLM_KEY_FILE 指向可写路径。", "en": "Cannot create LLM key file {path}: {exc}. Ensure the mount is writable, or set LLM_KEY_FILE to a writable path."},
}

DEFAULT_LOCALE = "zh-CN"
LOCALES = ("zh-CN", "en")


def normalize_locale(raw: str | None) -> str:
    """Accept-Language -> supported locale.

    Walk the preferences in order: `zh*` maps to zh-CN, `en*` to en. If none of the
    supported languages match, fall back to English.
    """
    if not raw:
        return "en"
    for part in raw.split(","):
        tag = part.split(";")[0].strip().lower()
        if tag.startswith("zh"):
            return "zh-CN"
        if tag.startswith("en"):
            return "en"
    return "en"


def translate(key: str, locale: str = DEFAULT_LOCALE, **params) -> str:
    """Look up text by locale; if the key is missing, return the key itself to make gaps easy to spot."""
    entry = MESSAGES.get(key)
    if entry is None:
        return key
    text = entry.get(locale) or entry.get(DEFAULT_LOCALE) or key
    if params:
        try:
            return text.format(**params)
        except (KeyError, IndexError, ValueError):
            return text
    return text
