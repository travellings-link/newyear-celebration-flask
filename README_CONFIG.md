# 网站配置说明

## site_config.json 配置文件

网站的所有可自定义内容都集中在 `site_config.json` 文件中，方便管理员进行配置。

### 配置文件位置
`site_config.json`（项目根目录）

### 配置项说明

```json
{
  "site_name": "新年庆祝网站",  // 网站名称，会显示在导航栏和页面标题中
  "menu_items": [                // 菜单项列表
    {
      "name": "留言板",          // 菜单项显示名称
      "url": "/",                // 路由地址（以/开头）或完整URL
      "type": "route"            // 类型：route（路由）/button（按钮）/link（链接）
    },
    {
      "name": "留空页面",
      "url": "/blank",
      "type": "route"
    },
    {
      "name": "🎆 放烟花",
      "url": "#",
      "type": "button",          // 按钮类型，会应用特殊样式
      "class": "fireworks-btn"   // 自定义CSS类名
    }
  ],
  "footer_text": "祝大家新年快乐！"  // 页脚文本
}
```

### 菜单项类型说明

1. **route** - 内部路由
   - `url` 应该是以 `/` 开头的路由路径
   - 例如：`"/"`, `"/blank"`, `"/admin"`

2. **button** - 按钮类型
   - 可以设置 `class` 属性来应用特殊样式
   - 例如：`"class": "fireworks-btn"`

3. **link** - 外部链接
   - `url` 应该是完整的URL
   - 例如：`"https://example.com"`

### 配置修改

1. 直接编辑 `site_config.json` 文件
2. 修改后需要重启Flask应用才能生效
3. 配置文件使用UTF-8编码，支持中文字符

### 示例配置

```json
{
  "site_name": "我的新年留言板",
  "menu_items": [
    {
      "name": "首页",
      "url": "/",
      "type": "route"
    },
    {
      "name": "关于",
      "url": "/blank",
      "type": "route"
    },
    {
      "name": "开往",
      "url": "https://travellings.cn",
      "type": "link"
    },
    {
      "name": "🎆 放烟花",
      "url": "#",
      "type": "button",
      "class": "fireworks-btn"
    }
  ],
  "footer_text": "愿新的一年充满美好！"
}
```

## 数据库削峰说明

### SQLite缓存队列

系统使用SQLite作为轻量化的快速数据库来削峰填谷，应对高并发时的留言提交。

- **主数据库**：MySQL（持久化存储）
- **缓存队列**：SQLite（快速写入，削峰）
- **同步机制**：后台线程自动将SQLite队列中的数据同步到MySQL

### 工作流程

1. 用户提交留言时，优先尝试写入MySQL
2. 如果MySQL写入失败（高并发），则写入SQLite队列
3. 后台同步线程定期将SQLite队列中的数据同步到MySQL
4. 同步成功后，从SQLite队列中删除已同步的数据

### 文件说明

- `cache_queue.db` - SQLite队列数据库文件（自动创建）
- `cache_queue.py` - 队列管理类
- `sync_queue.py` - 后台同步脚本

### 手动同步

如果需要手动同步队列数据，可以运行：

```bash
python sync_queue.py
```

或者后台运行：

```bash
nohup python sync_queue.py > sync.log 2>&1 &
```

### 监控队列状态

队列统计信息可以通过 `CacheQueue.get_stats()` 方法获取：
- `unsynced` - 未同步的消息数量
- `synced` - 已同步的消息数量
- `total` - 总消息数量

