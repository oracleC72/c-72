# C-72 自助馆

一个游戏自助馆页面。本地保留单文件版（图标 / 海报 / 竖卡全部 base64 内嵌在 HTML 里，不依赖外部图床，方便拷走），线上版把图拆成独立文件，手机首屏才拉得动。

## 线上地址

- 站点：https://c72.xiaosiworks.top/
- 旧地址：https://oraclec72.github.io/c-72/
- 仓库：https://github.com/oraclec72/c-72 （分支 `main`，GitHub Pages 从根目录发布）

## 这个文件夹里都是什么

| 路径 | 作用 | 进仓库 |
|---|---|---|
| `index.html` | **线上入口**，约 0.7 MB：只有文字、代码和图片路径，别手改 | ✅ |
| `assets/img/` | 线上图片，756 张 WebP / PNG，由 `拆图上线.py` 生成，别手改 | ✅ |
| `CNAME` | GitHub Pages 自定义域名，内容为 `c72.xiaosiworks.top`，别删 | ✅ |
| `..\本机版本\C-72自助馆_vX.Y.html` | 本地版本文件（当前 `v4.01`），改版改这个，原画质、单文件 | ❌ |
| `拆图上线.py` | **默认**：拆成 `index.html` + `assets/img/*`（见下） | ✅ |
| `压缩上线.py` | 老办法：所有图焊进一个 33 MB 的 `index.html`，`发布.ps1 -Single` 时才用 | ✅ |
| `发布.ps1` | 一条命令：选最新版本 → 拆图 → 提交 → 推送（`-Single` 切回单文件版） | ✅ |
| `首次上线.ps1` | 建库 + 推送 + 开 Pages，只在第一次用 | ✅ |
| `..\archive\旧版本存档\` | 历史版本归档（`v3.47` 起，含更早的中间版） | ❌ |
| `原图_20261110/` | 原始素材与裁切后的横图 / 竖卡 / 图标 | ❌ |
| `预览/`、`交接文档.md`、`问题修改.txt` 等 | 本地工作资料 | ❌ |

## 改一版 + 发布

1. 在 `..\本机版本\C-72自助馆_v4.01.html` 上改出下一版（新版本号，别覆盖旧文件）。
2. 把上一版挪进 `..\archive\旧版本存档\`，本机版本目录只留最新一版。
3. 发布：

```powershell
.\发布.ps1 -Token ghp_xxxx          # 自动拆图、提交、推送
.\发布.ps1 -Token ghp_xxxx -Message "修 les 标签"
.\发布.ps1 -Token ghp_xxxx -Single  # 退回单个 33MB index.html 的老方式
```

4. 等约 3 分钟，https://c72.xiaosiworks.top/ 自动更新（仓库 Actions 页能看进度）。

本地看效果：双击 `index.html`（需和 `assets\` 同目录）或 `..\本机版本\C-72自助馆_v4.01.html`（原画质单文件）都能开，不用起服务器。

## 为什么线上拆图

单文件版 87.8 MB，`压缩上线.py` 压到 32.8 MB，但**整页 98% 的字节都是内嵌图片**（756 张 base64 占 32.1 MB，代码只有 0.58 MB）。手机端的问题就出在这：

- 32 MB 整包得先下完才能渲染，4G 上几十秒起步；
- 浏览器要把 32 MB 文本整个解析成 DOM 才算开始干活；
- 756 张图全在文档里，Firefox（尤其中低端安卓）一口气解码会把内存吃满，表现就是卡死。

改成拆图后，`index.html` 只剩 0.69 MB，图片变成 `assets/img/` 下的 756 个独立文件：

- 首屏只下十几张（约 1 MB 上下），滚到哪张拉哪张（卡片封面已加 `loading="lazy"`）；
- 每张图单独缓存，第二次进站基本不重新下载；
- 视觉参数和 `压缩上线.py` 完全一致（1.6–2 倍重采样、WebP q80），画面不变，只是不再焊在一起。

`拆图上线.py` 干的就是这件事：把 `data:image/...;base64,...` 换成 `assets/img/<哈希>.webp`，JPEG 转 WebP、PNG（带透明）原样保留，压缩参数沿用 `压缩上线.py`。原画质一直留在 `..\本机版本\` 的最新版本文件和原图库里。

## 仓库体积

线上图片一次约 24 MB，`index.html` 0.7 MB。好消息是没改过的图在 git 里是同一个对象，后续版本只增加改动过的那几张，不再每版重推 32 MB。真要接近 1 GB 软上限时，可以把历史压成一条（丢旧提交记录，站点内容不受影响）：

```powershell
git checkout --orphan fresh
git add index.html assets README.md .nojekyll .gitattributes 发布.ps1 首次上线.ps1 压缩上线.py 拆图上线.py
git commit -m "重建历史：只保留当前站点"
git branch -D main
git branch -m main
git push -f origin main
```

## 首次部署备忘

- 仓库 `oraclec72/c-72`，公开（Pages 免费版需要公开仓库）。
- Settings → Pages：Source = `Deploy from a branch`，Branch = `main` / `/ (root)`。
- 根目录 `.nojekyll` 别删，免得 Jekyll 去啃这个单文件。
- 首次上线：`.\首次上线.ps1 -Token ghp_xxxx`。跑完记得把 token 在 GitHub 上 revoke。

## 两个必须记住的坑

**代理**：这台机器直连 github.com:443 是通的不了（`git push` 报 `Failed to connect ... port 443`），但系统里挂着 `127.0.0.1:10090` 的本地代理。仓库里已写死 `git config http.proxy http://127.0.0.1:10090`，换机器要重新配一次。

**认证**：`git push` 只认 Basic，不认 Bearer——`Authorization: Bearer <token>` 会被 GitHub 回 `remote: invalid credentials`。正确写法由 `发布.ps1` 代劳：

```powershell
$b = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("x-access-token:$Token"))
git -c "http.extraHeader=Authorization: Basic $b" push
```

另外 token 勾 `repo` 就够；要往仓库里加 `.github/workflows/` 下的东西，还得额外勾 `workflow`。
