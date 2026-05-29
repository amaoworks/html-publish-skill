---
name: html-publish
description: Publish HTML files to nginx via symlinks and generate accessible URLs. Use this skill when the user wants to make HTML files accessible via a web server, mentions publishing/deploying HTML to nginx, needs a URL for generated HTML reports/dashboards, or asks about serving static HTML files remotely. Also triggers on Chinese terms like 发布HTML, 生成网址, nginx部署, 静态文件访问.
---

# HTML Publisher

Publish HTML files to nginx-served locations via symlinks and generate accessible URLs.

## When to use this skill

- User has generated HTML files (reports, dashboards, visualizations) and wants to access them via browser
- User mentions publishing, deploying, or serving HTML files
- User needs a shareable URL for HTML content
- User asks about nginx, static file serving, or web access to local files

## Core workflow

1. **Read project config** (`.html-publish.json`) to get nginx root and domain
2. **Create symlink** from nginx root to the HTML directory
3. **Set permissions** so nginx can read the files
4. **Verify URL** is accessible via HTTP request
5. **Return the URL** to the user

## Configuration file

Each project needs a `.html-publish.json` in the project root:

```json
{
  "nginx_root": "/var/www/html-reports",
  "domain": "reports.example.com",
  "nginx_user": "www-data"
}
```

**Fields:**
- `nginx_root`: Directory where nginx serves files from (must exist and be writable)
- `domain`: Domain name configured in nginx (without protocol)
- `nginx_user`: User that nginx runs as (for permission setting, defaults to `www-data`)

If the config file doesn't exist, prompt the user for these values and create it.

## Publishing process

### Step 1: Validate inputs

- Check that the source HTML directory exists
- Check that it contains at least one `.html` file
- Read the config file (or create it if missing)
- Verify nginx_root exists

### Step 2: Generate link name

**Default**: Use timestamp format `YYYYMMDD_HHMMSS` (e.g., `20260529_143022`)

**Custom**: If user provides a name, sanitize it:
- Convert to lowercase
- Replace spaces with hyphens
- Remove special characters except `-`, `_`, `.`
- Limit to 64 characters

### Step 3: Create symlink

```bash
ln -sf /absolute/path/to/html/directory /nginx_root/link_name
```

Use absolute paths for the source directory. The `-f` flag ensures we overwrite if a link with that name already exists.

### Step 4: Set permissions

Make the source directory and all files readable by nginx:

```bash
chmod -R 755 /path/to/html/directory
# If running as root or with sudo access:
chown -R nginx_user:nginx_user /path/to/html/directory
```

**Why 755**: Directories need execute permission for nginx to traverse them. Files need read permission. Owner gets write permission.

If `chown` fails (permission denied), warn the user but continue — the symlink may still work if permissions are already correct.

### Step 5: Verify accessibility

Construct the URL: `http://{domain}/{link_name}/`

If the HTML directory has an `index.html`, test `http://{domain}/{link_name}/index.html`

Make an HTTP GET request. Success criteria:
- Status code 200
- Response contains HTML content

If verification fails:
- Check if nginx is running: `systemctl status nginx` or `service nginx status`
- Check nginx error logs: `tail -20 /var/log/nginx/error.log`
- Report the issue to the user with diagnostic info

### Step 6: Return result

Output format:

```
✓ Published successfully!

URL: http://reports.example.com/20260529_143022/
Link: /var/www/html-reports/20260529_143022 → /home/user/project/output

Verified: HTTP 200 OK
```

If verification failed, still show the URL but add a warning:

```
⚠ Published but verification failed

URL: http://reports.example.com/20260529_143022/
Link: /var/www/html-reports/20260529_143022 → /home/user/project/output

Issue: HTTP 404 Not Found
Check nginx config and logs for details.
```

## Cleaning up old links

Provide a cleanup command the user can run manually:

```bash
# Remove links older than 30 days
find /var/www/html-reports -type l -mtime +30 -delete

# Remove links older than 7 days
find /var/www/html-reports -type l -mtime +7 -delete

# Remove a specific link
rm /var/www/html-reports/20260529_143022
```

**Important**: This only removes the symlink, not the source HTML files. The source files remain untouched.

When the user asks about cleanup, explain these commands and let them choose the retention period.

## Error handling

**Config file missing**: Prompt for nginx_root, domain, and nginx_user, then create `.html-publish.json`

**Source directory doesn't exist**: Report error and ask user to verify the path

**No HTML files found**: Warn the user — they may have specified the wrong directory

**nginx_root doesn't exist**: Report error — nginx must be configured first

**Symlink creation fails**: Check permissions on nginx_root. User may need sudo.

**Permission setting fails**: Warn but continue — may still work if permissions are already correct

**URL verification fails**: Report the HTTP status code and suggest checking nginx config/logs

## Example usage

**Basic publish:**
```
User: "发布 ./output 目录的HTML"
Assistant: [reads config, creates symlink with timestamp, sets permissions, verifies]
Output: "✓ Published: http://reports.example.com/20260529_143022/"
```

**Custom name:**
```
User: "publish ./dashboard as 'q4-sales-report'"
Assistant: [creates symlink named 'q4-sales-report']
Output: "✓ Published: http://reports.example.com/q4-sales-report/"
```

**First-time setup:**
```
User: "publish this HTML to nginx"
Assistant: "I need some config info. What's your nginx root directory?"
User: "/var/www/reports"
Assistant: "And the domain?"
User: "reports.company.com"
Assistant: [creates .html-publish.json, then publishes]
```

## Tips for implementation

- Always use absolute paths for symlink sources (resolve relative paths first)
- Test HTTP with a reasonable timeout (5 seconds) to avoid hanging
- If the user is on a remote server, remind them the URL may only be accessible from certain networks
- When creating the config file, validate that nginx_root exists before saving
- If multiple HTML files exist but no index.html, mention this in the output — the user may need to specify which file to access
