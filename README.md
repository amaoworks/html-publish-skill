# HTML Publisher Skill

一个用于将 HTML 文件通过软链接发布到 nginx 的技能，自动生成可访问的 URL。

## 项目简介

当你在远程服务器上生成 HTML 文件（报告、仪表板、可视化等），但不方便直接查看时，这个 skill 可以：

1. 自动创建从 nginx root 到 HTML 目录的软链接
2. 设置正确的文件权限
3. 自动维护基础域名首页，列出所有已发布页面
4. 验证 URL 可访问性
5. 返回可直接访问的 URL（如 `http://reports.example.com/20260529_143022/`）

**核心优势**：
- 零文件拷贝（使用软链接）
- 即时生效
- 易于自动化
- 支持自定义 URL 名称
- 基础域名可作为入口页

## 前置条件

使用前需要确认：

- nginx 已安装并正在运行
- nginx 已配置一个静态站点 root
- 运行助手的用户可以写入该 root，或可以通过 sudo 创建软链接
- 发布目录至少包含一个 `.html` 文件
- 域名已经解析到当前服务器，或可以通过内网访问

如果使用软链接发布，nginx 配置必须允许跟随软链接。多数发行版默认允许；如果站点中显式配置了 `disable_symlinks`，需要设置为 `off` 或移除该限制。

## 使用方法

### 1. 安装 skill

```bash
# 如果已打包成 skill 文件
codex skill install html-publish.skill

# 或者从源码安装
codex skill install /path/to/html-publish/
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
- `nginx_root`: nginx 服务的静态文件根目录，必须存在
- `domain`: nginx 配置的域名，不含协议
- `nginx_user`: nginx 运行用户，用于设置文件权限，默认 `www-data`

**首次使用**：如果没有配置文件，skill 会提示你输入这些信息并自动创建。

### 3. 发布 HTML

在 Codex 中直接使用自然语言：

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

发布后访问：

- `http://reports.example.com/`: 自动生成的入口页，列出所有已发布页面
- `http://reports.example.com/q4-sales-report/`: 某个具体发布目录

### 4. 基础域名入口页

skill 会在 `nginx_root/index.html` 生成一个托管入口页。基础域名（例如 `https://a.b.com/`）打开后会显示发布列表，每个条目链接到对应目录（例如 `https://a.b.com/q4-sales-report/`）。

入口页默认由脚本生成：

```bash
python3 html-publish/scripts/generate_index.py /var/www/html-reports reports.example.com
```

脚本会扫描 `nginx_root` 第一层目录和软链接，忽略隐藏文件和入口页自身，并按更新时间倒序列出可访问的 HTML 发布目录。

入口页不是追加写入，而是每次根据当前发布目录重新生成完整列表。为了避免误伤已有主页，脚本带有保护规则：

- 如果 `nginx_root/index.html` 不存在，会创建新的入口页
- 如果 `index.html` 包含 `html-publish:managed-index` 标记，会安全覆盖并刷新列表
- 如果 `index.html` 已存在但不是 skill 生成的托管首页，会拒绝覆盖并保留原主页

需要强制替换已有主页时，可以显式加 `--force`：

```bash
python3 html-publish/scripts/generate_index.py /var/www/html-reports reports.example.com --force
```

### 5. 清理旧链接

手动清理时可以使用这些命令：

```bash
# 删除30天前的链接
find /var/www/html-reports -type l -mtime +30 -delete

# 删除7天前的链接
find /var/www/html-reports -type l -mtime +7 -delete

# 删除特定链接
rm /var/www/html-reports/20260529_143022
```

**注意**：这只删除软链接，不会删除源 HTML 文件。

清理后重新生成入口页：

```bash
python3 html-publish/scripts/generate_index.py /var/www/html-reports reports.example.com
```

## Nginx 配置示例

在使用此 skill 前，需要先配置 nginx。

### Ubuntu / Debian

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
    error_log /var/log/nginx/html-reports.error.log;
}
```

启用站点：

```bash
sudo ln -s /etc/nginx/sites-available/html-reports.conf /etc/nginx/sites-enabled/html-reports.conf
sudo nginx -t
sudo systemctl reload nginx
```

### CentOS / RHEL

CentOS/RHEL 常用 `/etc/nginx/conf.d/*.conf`：

```nginx
server {
    listen 80;
    server_name reports.example.com;

    root /var/www/html-reports;
    index index.html;

    location / {
        disable_symlinks off;
        try_files $uri $uri/ =404;
        add_header Cache-Control "no-cache, must-revalidate";
    }

    access_log /var/log/nginx/html-reports.access.log;
    error_log /var/log/nginx/html-reports.error.log;
}
```

验证并重载：

```bash
sudo nginx -t
sudo systemctl reload nginx
```

如果启用了 SELinux，软链接源目录可能还需要合适的安全上下文。常见处理方式：

```bash
sudo chcon -R -t httpd_sys_content_t /path/to/report-directory
```

### HTTPS 站点

如果站点使用 HTTPS，`domain` 仍然只写域名，skill 会优先构造 HTTP URL；实际访问时 nginx 可以跳转到 HTTPS。也可以在验证失败时手动检查 HTTPS：

```bash
curl -I https://reports.example.com/20260529_143022/
```

典型 HTTPS 配置：

```nginx
server {
    listen 80;
    server_name reports.example.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name reports.example.com;

    root /var/www/html-reports;
    index index.html;

    ssl_certificate /etc/letsencrypt/live/reports.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/reports.example.com/privkey.pem;

    location / {
        disable_symlinks off;
        try_files $uri $uri/ =404;
        add_header Cache-Control "no-cache, must-revalidate";
    }
}
```

**关键配置**：
- `disable_symlinks off`: 允许 nginx 跟随软链接
- `root`: 必须与 `.html-publish.json` 中的 `nginx_root` 一致
- `index index.html`: 目录 URL 可以直接打开首页
- `try_files $uri $uri/ =404`: 明确返回静态文件或目录

## 功能特性

- ✅ 自动创建软链接
- ✅ 自动设置文件权限（755）
- ✅ 自动维护基础域名入口页
- ✅ 验证 URL 可访问性（HTTP 200 检查）
- ✅ 支持时间戳命名（默认）
- ✅ 支持自定义名称
- ✅ 中英文双语支持
- ✅ 提供清理旧链接的方法
- ✅ 详细的错误诊断

## 测试与验收

仓库内置了 4 个 eval 用例，覆盖：

- 中文首次配置并使用默认时间戳发布
- 英文提示、自定义 URL 名称、指定 nginx 用户
- 读取已有配置、发布 dist 目录并返回 7 天清理命令
- 发布后更新基础域名入口页

### 本地模拟测试

可以在不改真实 nginx 配置的情况下验证核心文件操作：

```bash
mkdir -p /tmp/html-publish-test/source /tmp/html-publish-test/nginx-root
printf '<!doctype html><title>test</title>' > /tmp/html-publish-test/source/index.html
```

在测试项目根目录创建配置：

```json
{
  "nginx_root": "/tmp/html-publish-test/nginx-root",
  "domain": "localhost:8080",
  "nginx_user": "www-data"
}
```

然后要求助手发布 `/tmp/html-publish-test/source`。验收点：

- 在 `nginx_root` 下创建了软链接
- 软链接名称符合时间戳或自定义名称
- 源目录权限可被 nginx 读取
- 返回的 URL 与配置中的 domain、link name 一致
- `nginx_root/index.html` 已生成，并包含发布目录链接

### 真实 nginx 验证

真实站点验证时，推荐按以下顺序检查：

```bash
nginx -t
curl -I http://reports.example.com/link-name/
curl -I http://reports.example.com/link-name/index.html
curl -I http://reports.example.com/
tail -20 /var/log/nginx/error.log
```

验收标准：

- `nginx -t` 成功
- URL 返回 `200 OK`，或 HTTP 返回 `301/302` 且跳转后的 HTTPS 返回 `200 OK`
- 基础域名入口页返回 `200 OK`，页面里包含发布目录链接
- 响应内容类型是 `text/html` 或能返回 HTML 正文
- nginx error log 没有权限、软链接或路径错误

### Eval 人工评审

`html-publish/evals/evals.json` 是当前人工评审入口。评审时逐条执行 prompt，重点看：

- 是否先读取或创建 `.html-publish.json`
- 是否拒绝发布不存在的目录或没有 HTML 的目录
- 是否使用绝对路径创建软链接
- 是否发布后生成或更新 `nginx_root/index.html`
- 是否对自定义名称做安全清洗
- 是否在验证失败时仍返回诊断信息
- 是否明确说明清理命令只删除软链接

## 功能边界与后续增强

当前版本专注于单项目、单 nginx root 的 HTML 发布。以下能力尚未内置：

- HTTPS 优先验证：目前以 HTTP 验证为主，HTTPS 可作为失败后的手动检查
- HTTP Basic Auth：需要用户在 curl 验证时提供认证信息
- 自动发现 nginx 配置：当前依赖 `.html-publish.json`
- 批量发布多个目录：当前一次发布一个目录
- 发布历史记录：当前不维护 JSON 历史，只通过 nginx root 下的软链接和入口页体现
- CI/CD 集成：可在流水线中复用同样的 `ln -sfn`、`chmod`、`curl` 流程

## 项目结构

```
.
├── README.md
└── html-publish/
    ├── SKILL.md
    ├── scripts/
    │   └── generate_index.py
    └── evals/
        └── evals.json
```

## 技术细节

### 软链接 vs 硬链接

使用软链接（`ln -sfn`）而非硬链接的原因：
- 支持目录链接（硬链接不支持）
- 可以跨文件系统
- 更灵活，易于管理和删除

### 权限设置

使用 `755` 权限：
- 目录需要执行权限（x）才能被 nginx 遍历
- 文件需要读权限（r）
- 所有者保留写权限（w）

### URL验证

通过 HTTP GET 请求验证：
- 检查状态码是否为 200
- 检查响应是否包含 HTML 内容
- 5 秒超时避免挂起

如果验证失败，会检查：
- nginx 是否运行
- nginx 错误日志
- 提供诊断信息

### 命名规则

默认名称使用 `YYYYMMDD_HHMMSS`。自定义名称会被清洗：

- 转为小写
- 空格替换为 `-`
- 移除除 `-`、`_`、`.` 之外的特殊字符
- 截断到 64 个字符以内

### 覆盖行为

使用 `ln -sfn` 创建链接。如果同名链接已存在，会被替换为新的源目录。发布前应确认自定义名称不会覆盖仍在使用的链接。

### 入口页生成

`html-publish/scripts/generate_index.py` 会生成 `nginx_root/index.html`：

- 只扫描 `nginx_root` 第一层目录和目录软链接
- 跳过隐藏文件和入口页文件自身
- 仅列出包含 `index.html` 或至少一个 `.html` 文件的目录
- 使用相对链接 `./name/`，因此同时适配 HTTP、HTTPS 和反向代理
- 按目录更新时间倒序排列
- 在生成文件里写入 `html-publish:managed-index` 标记，后续只自动覆盖带标记的托管首页

如果根目录已有手写 `index.html`，脚本默认拒绝覆盖。需要保留手写首页时，可以把入口页写到其他文件：

```bash
python3 html-publish/scripts/generate_index.py /var/www/html-reports reports.example.com --output reports.html
```

这样基础域名仍显示原首页，入口页可通过 `http://reports.example.com/reports.html` 访问。

## 故障排查

### 1. 返回 404

常见原因：

- `.html-publish.json` 的 `nginx_root` 与 nginx `root` 不一致
- 软链接创建到了错误目录
- URL 名称和软链接名称不一致
- 目录里没有 `index.html`，而 nginx 未开启 `autoindex`
- 根目录入口页还没有重新生成
- HTTP 被跳转到 HTTPS，但 HTTPS server block 使用了不同 root

排查命令：

```bash
ls -la /var/www/html-reports
readlink -f /var/www/html-reports/link-name
nginx -T | grep -A20 'server_name reports.example.com'
curl -I http://reports.example.com/link-name/
curl -I http://reports.example.com/
```

### 2. 返回 403

常见原因：

- 源目录或上级目录缺少执行权限
- HTML 文件不可读
- nginx 用户无法访问软链接目标
- SELinux 阻止 nginx 读取目标目录

排查命令：

```bash
namei -l /path/to/report-directory/index.html
sudo -u www-data test -r /path/to/report-directory/index.html
tail -20 /var/log/nginx/error.log
```

修复方式：

```bash
chmod -R 755 /path/to/report-directory
sudo chown -R www-data:www-data /path/to/report-directory
```

CentOS/RHEL + SELinux：

```bash
sudo chcon -R -t httpd_sys_content_t /path/to/report-directory
```

### 3. 域名无法访问

常见原因：

- DNS 尚未生效
- 防火墙未开放 80/443
- 云厂商安全组未开放端口
- nginx 只监听了内网地址

排查命令：

```bash
dig reports.example.com
curl -I http://127.0.0.1/link-name/ -H 'Host: reports.example.com'
sudo ss -ltnp | grep nginx
```

### 4. 验证卡住或超时

skill 应使用短超时验证 URL。若出现超时：

- 先用 `curl --max-time 5` 手动复现
- 检查 nginx access log 是否收到请求
- 检查防火墙、安全组和反向代理
- 如果站点只允许内网访问，说明 URL 的可访问范围

## 常见问题

**Q: 为什么验证失败返回 404？**

A: 可能原因：
1. nginx 配置的 root 路径与 `.html-publish.json` 不一致
2. nginx 没有配置 `disable_symlinks off`
3. 防火墙阻止了 HTTP 访问
4. 域名 DNS 未正确解析

**Q: 权限设置失败怎么办？**

A: 如果 `chown` 失败，可能需要：
1. 使用 `sudo` 运行 Codex
2. 或者手动设置权限：`sudo chown -R www-data:www-data /path/to/html`

**Q: 可以发布到多个 nginx 服务器吗？**

A: 当前版本每个项目只支持一个配置。如果需要多服务器，可以：
1. 创建多个配置文件（如 `.html-publish-prod.json`, `.html-publish-staging.json`）
2. 在提示中指定使用哪个配置

**Q: 发布目录没有 `index.html` 可以吗？**

A: 可以，但目录 URL 可能无法直接打开。可以访问具体文件，例如 `http://reports.example.com/link-name/report.html`。如果希望目录可浏览，需要在 nginx 中开启 `autoindex on`。

**Q: 源目录移动或删除后 URL 还能访问吗？**

A: 不能。nginx root 下保存的是软链接，源目录移动或删除后链接会失效。需要重新发布新的源目录，或保持源目录路径稳定。

**Q: 清理旧链接会删除报告文件吗？**

A: 不会。`find /var/www/html-reports -type l -mtime +7 -delete` 只删除软链接，不删除软链接指向的源目录。

**Q: 自定义名称重复怎么办？**

A: 同名链接会被新发布覆盖。对需要长期保留的报告，建议使用带日期或版本号的名称，例如 `q4-sales-final-2026-05-30`。

**Q: 基础域名首页会显示什么？**

A: 首页会显示当前 nginx root 下的发布目录列表。点击条目会进入对应路径，例如基础域名是 `https://a.b.com/`，条目 `sales` 会链接到 `https://a.b.com/sales/`。

**Q: 根目录已有自己的 `index.html` 怎么办？**

A: 默认不会覆盖。脚本只会创建不存在的 `index.html`，或刷新带有 `html-publish:managed-index` 标记的托管首页。已有普通主页会被保留；需要替换时再手动使用 `--force`。

**Q: 每次发布新网页时，首页是追加还是覆盖？**

A: 是重生成，不是追加。脚本会重新扫描 nginx root 下的发布目录，然后生成一份新的完整列表。这样删除旧链接后，首页也能同步移除对应入口。

**Q: 可以把单个 HTML 文件发布出去吗？**

A: 当前 workflow 面向目录发布。推荐把单个文件放进一个目录，并命名为 `index.html`，这样 URL 可以稳定地指向目录。

**Q: 为什么不用复制文件到 nginx root？**

A: 软链接避免复制大文件，发布速度快，也能让原始构建产物保持在项目目录中。代价是源目录必须长期保留且权限正确。

## 贡献

欢迎提交issue和PR改进这个skill！

## 许可证

MIT License
