# AIアシスタントのバックエンド・サーバー

## 事前準備

1. <code>.env.development</code>を作る
```editorconfig
_JP_SPEAKING_APP_RUNNING_MODE=development
_JP_SPEAKING_APP_OPENAI_API_KEY=[あなたの OPENAI API KEY]
_JP_SPEAKING_APP_API_INVOKE_TOKEN=[あなたの MCPサーバーの BEARER TOKEN]
_JP_SPEAKING_APP_MCP_SERVER_URL=[あなたの MCPサーバーのMCPサーバーの SITE URL]
```

2. Python パッケージをインストールする
```bash
uv sync
```


## 起動する方法
```bash
./run.sh
```
