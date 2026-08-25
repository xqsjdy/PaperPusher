# **PaperPusher 论文推送器**

---

## **简介**

PaperPusher 是一款面向大学生的学术论文推送工具。通过调用 arXiv 论文数据库，根据用户设定的研究方向每日自动获取并展示最新论文，帮助高效追踪领域内研究动态。项目包含
**桌面 GUI**、**Flask API** 与 **pytest 测试体系**，采用分层架构（core 核心逻辑 / gui 界面 / api 服务 / tests 测试）便于维护与扩展。

---

## **功能特性**

1. **每日论文推送**：根据研究方向自动获取 arXiv 最新论文，列表展示，点击标题直达原文。
2. **研究方向管理**：支持在界面添加 / 切换 / 删除研究方向，切换即时加载对应论文。
3. **论文收藏**：本地收藏感兴趣论文，数据存于 SQLite，删除推送列表中的论文不影响收藏夹。
4. **删除与自动补全**：删除论文后从候选池自动补充新论文；候选池为空时重新获取。
5. **设置窗口**：在界面直接配置每日推送篇数，保存后**即时生效**，无需手动改配置文件。
6. **窗口贴靠交互**：窗口默认贴靠屏幕右上角，鼠标移入展开、移出收回。
7. **Flask API**：提供 `GET /api/papers/today` 接口，可通过 HTTP 获取当日论文数据（支持 Postman 调试）。
8. **测试体系**：pytest 覆盖数据库层与抓取层，核心模块**行覆盖率 100%**。

---

## **项目结构**

```
PaperPusher/
├── gui/
│   └── gui.py            # 桌面界面入口（CustomTkinter）
├── core/
│   ├── database.py       # SQLite 数据层（收藏 / 删除 / 软删除）
│   ├── fetcher.py        # arXiv 抓取层（requests）
│   └── config.py         # 配置读写（config.json）
├── api.py                # Flask API 服务
├── tests/
│   ├── postman_collection.json     #Postman测试结果
│   ├── test_database.py  # 数据库层测试
│   └── test_fetcher.py   # 抓取层测试（mock 外部请求）
├── requirements.txt      # 依赖清单
├── PaperPusher.spec      # PyInstaller 打包配置
├── config.json           # 配置文件（程序运行时生成）
└── papers.db             # 收藏数据库（程序运行时生成）
```

---

## **使用说明**

1. 下载 `PaperPusher.exe`，双击运行；首次启动自动创建 `config.json`。
2. 搜索框输入英文研究方向关键词，点击"获取"查看论文列表。
3. 点击论文标题跳转原文；点击爱心收藏；点击删除图标移除，程序自动补全。
4. 点击方向标签切换方向；右上角"+ 添加"新增方向；标签上"✕"删除方向。
5. 右上角"⚙ 设置"打开设置窗口，可修改每日推送篇数，保存即生效。

---

## **配置说明**

可通过设置窗口修改，或直接编辑 `config.json`：

|      配置项      | 说明       | 默认值                                    |
|:-------------:|:---------|:---------------------------------------|
| `daily_count` | 每日推送论文数量 | `5`                                    |
| `directions`  | 研究方向列表   | `["multimodal", "deep learning", ...]` |

修改后保存，重启软件或重新获取即可生效。

---

## **API 说明**

启动 API 服务：

```
python api.py
```

接口：

| 方法  | 路径                  | 参数              | 说明       |
|:---:|:--------------------|:----------------|:---------|
| GET | `/api/papers/today` | `direction`（必填） | 返回当日论文列表 |

示例：`GET /api/papers/today?direction=computer vision`

返回：`{"count": N, "papers": [{"id", "title", "authors", ...}]}`

---

## **测试**

```
pip install -r requirements.txt
pytest tests/ -v
```

查看覆盖率：

```
pytest --cov=core --cov-report=term-missing tests/
```


---

## **许可协议**

本软件采用 MIT 许可证。

---

## **联系方式**

- 邮箱：3862764917@qq.com
- 提交 Issue

---

# 感谢支持 PaperPusher！
