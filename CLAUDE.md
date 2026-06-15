# sr-artset

崩坏：星穹铁道道具追踪项目

## 项目结构

```
SR/
├── CLAUDE.md          # 本文档
├── pyproject.toml    # uv项目配置
├── uv.lock           # 依赖锁定
├── data/             # 数据目录
│   ├── merged.csv    # 合并去重后的数据
│   ├── inventory_log.csv  # 主数据
│   ├── combaine.csv  # 合并数据
│   └── *.bak.csv     # 备份数据
├── src/              # 源代码
│   ├── __init__.py
│   ├── analyst.py    # 数据分析与可视化
│   ├── artset.py     # 数据抓取客户端
│   ├── filter.py     # 数据过滤工具
│   └── notifier.py   # Telegram通知Bot
└── .venv/            # 虚拟环境(uv)
```

## 依赖管理 (uv)

```bash
uv sync              # 安装依赖
uv add <package>     # 添加依赖
uv run python ...    # 运行脚本
```

## 模块说明

### src.analyst
数据分析与绘图，生成纪念册消耗曲线和指数拟合。

```python
from src.analyst import get_artset
get_artset()  # 返回PNG图片二进制数据
```

### src.artset
数据抓取客户端，定时从米哈游API获取道具库存。

```bash
uv run python -m src.artset
# 或
uv run python src/artset.py
```

### src.notifier
Telegram Bot，接收命令返回图表。

## 数据格式

CSV文件格式：
- `timestamp`: Unix时间戳
- `first_stage_left`: 第一阶段剩余
- `second_stage_left`: 第二阶段剩余
- `second_stage_extra_left`: 额外剩余
- `share_draw_left`: 分享抽奖剩余

## 注意事项

- `artset.py` 包含硬编码的API凭据，请勿分享
- 使用 `uv` 管理Python环境，不要直接pip安装
- 数据文件已移至 `data/` 目录