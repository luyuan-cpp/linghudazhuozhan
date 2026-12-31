# 联调部署与恢复

当前身份来源和收据仍是沙箱。LH_ENV=production 只打开密钥等运行保护，缺少真实渠道身份和收据校验时禁止接入公网真实用户。日志、存档和备份不能提交 Git。

1. 在主控仓根目录运行。通过部署密钥管理注入 LH_SHARED_SECRET 和 LH_PUBLIC_WS_URL。将 LH_TRUSTED_PROXY_IP 设为容器实际看到的可信反向代理源地址，仅信任一个地址。未设置时所有客户端按直连源地址限流。
2. 用 docker compose -f deploy/docker-compose.yml config --quiet 验证编排，再用 docker compose -f deploy/docker-compose.yml up -d --build 启动。宿主仅通过回环地址暴露两个端口。首次启动确认 /data 可由应用用户写入，旧卷权限须单独检查。
3. 将 nginx-wss-cdn.conf 纳入 Nginx 的 http 段，替换示例域名，提供证书与私钥，按注释放置 WebGL 与版本化 CDN 资源。先执行 nginx -t。在受控环境检查 HTTPS、WSS、未知路径 404、CORS 预检和浏览器实际 Brotli/MIME。检查访问日志不包含 ticket 参数。
4. lh-backup 每六小时将原子 JSON 存档完整备份到 .local/backups。检查日志和磁盘，另做异机加密副本。本机卷没有容灾能力，尚无数据库增量备份。

## 单机文件存档恢复

停止平台服与定时备份，确保无并发写入。还原前会核对文件名中的摘要、解析结构，并保存现存文件。摘要只能检测损坏，必须使用可信来源。以实际存档位置和归档名替换示例参数。

~~~powershell
python deploy/state_backup.py .local/data/lh_lobby_state.json .local/backups
python deploy/state_backup.py .local/data/lh_lobby_state.json .local/backups --restore .local/backups/<UTC>.<SHA256>.json.gz
~~~

容器卷需在维护环境挂为读写并以应用用户执行同一恢复命令，保持文件属主与 0600 权限。恢复后先在隔离环境查询一名测试账号、重复提交已结算房间并核对余额，再放行入口。
