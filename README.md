# ISee Portal Monitor

ISee 是一个本地官方门户首页信息监控 MVP。它支持导入门户 URL、Playwright 截图和 HTML 证据保存、DOM 规则分块、人工拖拽标注、profile 激活、手动/定时监控、消息 diff、失败记录和运行日志。

## 环境

本项目使用独立 conda 环境：

```bash
conda activate ISee
python -m playwright install chromium
```

依赖已固化在 `requirements.txt`：

```bash
python -m pip install -r requirements.txt
```

## 启动 Web 后台

```bash
cd /Users/yekai/github/ISee
conda activate ISee
uvicorn isee.main:app --host 127.0.0.1 --port 8000
```

如果当前 shell 不能使用 `conda activate`，可以直接运行环境里的 `uvicorn`：

```bash
cd /Users/yekai/github/ISee
/Users/yekai/miniconda3/envs/ISee/bin/uvicorn isee.main:app --host 127.0.0.1 --port 8000
```

打开：

```text
http://127.0.0.1:8000
```

## CLI

```bash
conda activate ISee
python -m isee.cli init-db
python -m isee.cli import testurl_list.txt
python -m isee.cli capture --all
python -m isee.cli auto-activate --all
python -m isee.cli monitor
```

`auto-activate` 用于本地批量测试，会按规则给 blocks 自动分配 P1/P2/P3/Ignore。正式使用时建议通过 Web 标注页人工拖拽确认。

## 数据与证据

- SQLite: `data/isee.sqlite`
- 注册证据: `data/evidence/portals/{portal_key}/registration/{timestamp}/`
- 监控证据: `data/evidence/portals/{portal_key}/monitoring/{timestamp}/`
- 导入文件: `data/imports/`

每个门户默认保留最近 20 次 monitoring 证据包，注册证据默认保留。
