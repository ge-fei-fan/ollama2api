# Ollama2API

本项目是一个本机运行的 Ollama API 网关。第一版提供翻译接口：客户端提交原文和目标语言，服务调用 Ollama 模型 `transgemma4b`，返回译文，默认使用 SSE 流式输出。

## 功能

- `POST /v1/translate` 翻译接口。
- 支持 `stream: true` 的 SSE 流式响应。
- 支持 `stream: false` 的普通 JSON 响应。
- 默认目标语言为 `zh-CN`。
- API Key 鉴权，支持 `Authorization: Bearer <key>` 和 `X-API-Key: <key>`。
- 模型列表通过环境变量配置，后续可继续增加模型和接口。

## 本地启动

先确认 Ollama 已启动，并且本机有模型：

```bash
ollama pull transgemma4b
ollama serve
```

创建虚拟环境并安装依赖：

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
```

启动服务：

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

健康检查：

```bash
curl http://127.0.0.1:8000/healthz
```

## 翻译接口

非流式：

```bash
curl -s http://127.0.0.1:8000/v1/translate \
  -H 'Authorization: Bearer local-dev-key' \
  -H 'Content-Type: application/json' \
  -d '{"text":"Hello world","target_language":"zh-CN","stream":false}'
```

响应：

```json
{
  "model": "transgemma4b",
  "source_language": "auto",
  "target_language": "zh-CN",
  "translation": "你好，世界"
}
```

流式：

```bash
curl -N http://127.0.0.1:8000/v1/translate \
  -H 'Authorization: Bearer local-dev-key' \
  -H 'Content-Type: application/json' \
  -d '{"text":"Hello world","target_language":"zh-CN","stream":true}'
```

SSE 响应格式：

```text
event: delta
data: {"text":"你好"}

event: done
data: {"model":"transgemma4b","source_language":"auto","target_language":"zh-CN"}
```

## 配置

配置来自 `.env` 或 systemd 的环境变量：

```env
API_KEYS=local-dev-key
OLLAMA_BASE_URL=http://127.0.0.1:11434
DEFAULT_TRANSLATION_MODEL=transgemma4b
TRANSLATION_MODELS=transgemma4b
DEFAULT_TARGET_LANGUAGE=zh-CN
CONNECT_TIMEOUT_SECONDS=10
REQUEST_TIMEOUT_SECONDS=180
```

如果之后增加翻译模型，可以改成：

```env
TRANSLATION_MODELS=transgemma4b,qwen2.5:7b
DEFAULT_TRANSLATION_MODEL=transgemma4b
```

## systemd 部署

准备生产运行环境：

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
cp .env.example .env
```

编辑 `.env`，至少把 `API_KEYS` 改成自己的密钥。

安装服务：

```bash
sudo cp deploy/ollama2api.service /etc/systemd/system/ollama2api.service
sudo systemctl daemon-reload
sudo systemctl enable --now ollama2api
sudo systemctl status ollama2api
```

查看日志：

```bash
journalctl -u ollama2api -f
```

## 测试

```bash
pytest
```

