# HTML Publisher Skill

一个用于将HTML文件通过软链接发布到nginx的Claude Code技能，自动生成可访问的URL。

## 项目简介

当你在远程服务器上生成HTML文件（报告、仪表板、可视化等），但不方便直接查看时，这个skill可以：

1. 自动创建从nginx root到HTML目录的软链接
2. 设置正确的文件权限
3. 验证URL可访问性
4. 返回可直接访问的URL（如 `http://reports.example.com/20260529_143022/`）

**核心优势**：
- 零文件拷贝（使用软链接）
- 即时生效
- 易于自动化
- 支持自定义URL名称

## 使用方法

### 1. 安装skill

```bash
# 如果已打包成 .skill 文件
claude skill install html-publish.skill

# 或者从源码安装
claude skill install /path/to/html-publish/
```

### 2. 配置项目

在你的项目根目录创建 `.html-publish.json`：

```json
{
  "nginx_root": "/var/www/html-reports",
  "domain": "reports.example.com",
  "nginx_user": "www-data"
}
```

**配置说明**：
- `nginx_root`: nginx服务的静态文件根目录（必须存在且可写）
- `domain`: nginx配置的域名（不含协议）
- `nginx_user`: nginx运行的用户名（用于设置文件权限，默认 `www-data`）

**首次使用**：如果没有配置文件，skill会提示你输入这些信息并自动创建。

### 3. 发布HTML

在Claude Code中直接使用自然语言：

```
# 使用默认时间戳命名
"发布 ./output 目录的HTML"

# 使用自定义名称
"publish ./dashboard as 'q4-sales-report'"

# 发布并询问清理方法
"帮我把 ~/workspace/dist 发布出去，顺便告诉我怎么清理旧链接"
```

**输出示例**：
```
✓ Published successfully!

URL: http://reports.example.com/20260529_143022/
Link: /var/www/html-reports/20260529_143022 → /home/user/project/output

Verified: HTTP 200 OK
```

### 4. 清理旧链接

手动清理（skill会提供这些命令）：

```bash
# 删除30天前的链接
find /var/www/html-reports -type l -mtime +30 -delete

# 删除7天前的链接
find /var/www/html-reports -type l -mtime +7 -delete

# 删除特定链接
rm /var/www/html-reports/20260529_143022
```

**注意**：这只删除软链接，不会删除源HTML文件。

## Nginx配置示例

在使用此skill前，需要先配置nginx：

```nginx
server {
    listen 80;
    server_name reports.example.com;
    
    # 静态文件根目录
    root /var/www/html-reports;
    
    location / {
        # 跟随软链接
        disable_symlinks off;
        
        # 自动索引（可选）
        autoindex on;
        autoindex_exact_size off;
        autoindex_localtime on;
        
        # 默认首页
        index index.html;
        
        # 缓存控制
        add_header Cache-Control "no-cache, must-revalidate";
    }
    
    access_log /var/log/nginx/html-reports.access.log;
}
```

**关键配置**：
- `disable_symlinks off`: 允许nginx跟随软链接
- `root`: 必须与 `.html-publish.json` 中的 `nginx_root` 一致

配置后重启nginx：
```bash
sudo nginx -t  # 测试配置
sudo systemctl reload nginx
```

## 功能特性

- ✅ 自动创建软链接
- ✅ 自动设置文件权限（755）
- ✅ 验证URL可访问性（HTTP 200检查）
- ✅ 支持时间戳命名（默认）
- ✅ 支持自定义名称
- ✅ 中英文双语支持
- ✅ 提供清理旧链接的方法
- ✅ 详细的错误诊断

## 待办事项

### 测试相关
- [ ] 创建模拟nginx环境用于测试
- [ ] 运行3个测试用例（中文首次配置、英文自定义名称、已有配置+清理）
- [ ] 生成eval viewer供人工评审
- [ ] 根据反馈迭代改进skill

### 功能增强（可选）
- [ ] 支持HTTPS验证
- [ ] 支持基础认证（HTTP Basic Auth）
- [ ] 自动检测nginx配置文件位置
- [ ] 支持批量发布多个目录
- [ ] 添加发布历史记录（JSON文件）
- [ ] 集成到CI/CD流程的示例

### 文档完善
- [ ] 添加常见问题（FAQ）
- [ ] 添加故障排查指南
- [ ] 录制使用演示视频
- [ ] 添加更多nginx配置示例（CentOS、Ubuntu等）

## 项目结构

```
html-publish/
├── SKILL.md              # Skill定义和指令
├── README.md             # 本文档
└── evals/
    └── evals.json        # 测试用例
```

## 技术细节

### 软链接 vs 硬链接

使用软链接（`ln -sf`）而非硬链接的原因：
- 支持目录链接（硬链接不支持）
- 可以跨文件系统
- 更灵活，易于管理和删除

### 权限设置

使用 `755` 权限：
- 目录需要执行权限（x）才能被nginx遍历
- 文件需要读权限（r）
- 所有者保留写权限（w）

### URL验证

通过HTTP GET请求验证：
- 检查状态码是否为200
- 检查响应是否包含HTML内容
- 5秒超时避免挂起

如果验证失败，会检查：
- nginx是否运行
- nginx错误日志
- 提供诊断信息

## 常见问题

**Q: 为什么验证失败返回404？**

A: 可能原因：
1. nginx配置的root路径与 `.html-publish.json` 不一致
2. nginx没有配置 `disable_symlinks off`
3. 防火墙阻止了HTTP访问
4. 域名DNS未正确解析

**Q: 权限设置失败怎么办？**

A: 如果 `chown` 失败，可能需要：
1. 使用 `sudo` 运行Claude Code
2. 或者手动设置权限：`sudo chown -R www-data:www-data /path/to/html`

**Q: 可以发布到多个nginx服务器吗？**

A: 当前版本每个项目只支持一个配置。如果需要多服务器，可以：
1. 创建多个配置文件（如 `.html-publish-prod.json`, `.html-publish-staging.json`）
2. 在提示中指定使用哪个配置

## 贡献

欢迎提交issue和PR改进这个skill！

## 许可证

MIT License
