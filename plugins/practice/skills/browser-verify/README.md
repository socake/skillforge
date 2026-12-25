# browser-verify 2.0

Run a frontend flow in Chromium, compare a rendered value with its API response and inspect a local HTML report. The bundled demo uses synthetic data and requires no target service or account.

## Quick start

From this directory on Linux or macOS with Python 3.10+ and venv:

```sh
./install.sh
./bv test demo
./bv history demo
```

Open the printed index.html. The [sample report](examples/report.html) shows the count check, click, resulting text and request waterfall. Download the file to open it offline. The screenshot below comes from the [demo fixture](cases/demo.json).

![Synthetic dashboard after selecting Details](examples/screen.png)

## Use your own app

```sh
./bv run "$URL" --ready 'main table tbody tr' --mask '.private' --save dashboard
./bv test dashboard
./bv run "$URL" --matrix --dark
./bv diff "$BASELINE_DIR" "$CANDIDATE_DIR" --limit 0.1
```

Replace the selectors with business-specific checks. The CLI prints local artifact paths and never uploads reports. Review content before sharing. For a visible browser run `./desktop.sh start` and `./bv --engine cdp doctor`. See [installation and upgrades](references/cold-start.md), [workflow and CI](references/e2e-workflow.md) and [troubleshooting](references/troubleshooting.md).

## 中文快速开始

在本目录执行 `./install.sh` 安装独立 Python 环境和本地浏览器，再执行 `./bv test demo` 验证模拟页面。打开输出的 index.html 查看截图、断言结果和请求瀑布图。使用 `./bv run "$URL" --ready 'main table tbody tr'` 时，请把选择器替换成业务数据加载后的真实元素。

需要可视化桌面时运行 `./desktop.sh start`，通过本机 6080 端口访问 noVNC。VNC 密码保存在 assets/.secrets/vnc_password，请勿公开。远程调试端口仅限可信环境使用。生产操作须核实授权，报告分享前须检查敏感内容。
