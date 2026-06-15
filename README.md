# sr-artset

崩坏：星穹铁道纪念册道具追踪

## 项目结构

```
sr-artset/
├── CLAUDE.md          # 项目说明
├── README.md          # 本文档
├── pyproject.toml    # uv 项目配置
├── uv.lock           # 依赖锁定
├── .env              # 环境变量（Bot Token）
├── .venv/            # 虚拟环境
├── data/
│   ├── merged.csv    # 合并数据
│   └── analyst.png   # 分析图表
└── src/
    ├── __init__.py
    ├── analyst.py     # 数据分析与可视化
    ├── artset.py      # 数据抓取客户端
    ├── filter.py      # 数据过滤工具
    └── notifier.py    # Telegram Bot
```

## 环境配置

```bash
# 安装依赖
uv sync

# 设置环境变量
echo "SR_BOT_TOKEN=你的TelegramBotToken" > .env
```

## 使用方法

```bash
# 数据抓取（定时从米哈游API获取数据）
uv run python -m src.artset

# 生成分析图表
uv run python -c "from src.analyst import get_artset; print(len(get_artset()), 'bytes')"

# Telegram Bot
uv run python -m src.notifier

# 数据过滤（每天04:00采样）
uv run python -m src.filter
```

## 数据格式

CSV 字段：
- `timestamp`: Unix 时间戳
- `first_stage_left`: 第一阶段剩余
- `second_stage_left`: 第二阶段剩余
- `second_stage_extra_left`: 额外剩余
- `share_draw_left`: 分享抽奖剩余

## Telegram Bot 命令

发送 `/artset` 获取分析图表